"""torque_check.Heavy on an OpenCL graphics card: the same equations, grid and time step, in double precision.

At each stage of a step the momentum must be inverted for B. What the present guess at B leaves over is measured in
double precision. The correction is then found in single precision by Chebyshev steps and added to B. Single is enough
there: it loses one part in 10^7 of the correction, which is itself a small part of B.

The correction b lives in Fourier space, where curls, the part without divergence and the average momentum operator are
plain products. Only the uneven resistance to turning, G, needs real space. So one Chebyshev step is five kernels:

    back        spectrum of v = curl b, along the last axis, to real v
    turn        (G v + a^2 curl(G curl v))/g worked out as it is read, then transformed along the last axis
    across      along the middle axis
    middle      along the first axis, the Chebyshev step itself, and back along the first axis
    across      back along the middle axis

Vectors are stored as [3][n][n][n], and their spectra as [3][n][n][n/2+1]. Two rows of real numbers are transformed as
one complex row.
"""
from __future__ import annotations

import itertools
import math

import numpy as np
import torch

from sim.williamson_fleming import full_aether as fa
from sim.williamson_fleming.gpu_backend import get_gpu_context

SOURCE = r"""
#define N3 (N*N*N)
#define H (N/2+1)
/* Cell c and how far away its neighbours up and down each axis are. */
#define UP(a) ((a)+1==N?1-N:1)
#define DN(a) ((a)==0?N-1:-1)
#define AROUND(i,j,k) int ip=UP(i)*N*N, im=DN(i)*N*N, jp=UP(j)*N, jm=DN(j)*N, kp=UP(k), km=DN(k);
#define WHERE int c=get_global_id(0); if(c>=N3) return; int i=c/(N*N), j=(c/N)%N, k=c%N; AROUND(i,j,k)
#define SQ(x) ((x)*(x))

/* For one number of row `row` of a vector: its component a, the two others in turn, b and e, and the steps along each. */
#define PICK(x,y,z) (a==0?(x):a==1?(y):(z))
#define TURNS int a=row/(N*N), i=(row/N)%N, j=row%N, c=(row%(N*N))*N+k; AROUND(i,j,k) \
  int b=PICK(1,2,0)*N3+c, e=PICK(2,0,1)*N3+c, ua=PICK(ip,jp,kp), ub=PICK(jp,kp,ip), ue=PICK(kp,ip,jp), db=PICK(jm,km,im), de=PICK(km,im,jm);

/* [G v + a^2 curl(G curl v)]/g. The second part sums over the four faces that meet at this edge. */
#define TURNED(name, T) static inline T name(global const T *v, global const T *G, int row, int k) { TURNS \
  global const T *x=v+a*N3+c, *y=v+b, *z=v+e; G+=c; T g=G[0]+G[ua]; \
  return (g/2*x[0]+(T)(A2*IH*IH/4)*( \
     (g+G[ub]+G[ub+ua])*(y[ua]-y[0]-x[ub]+x[0])-(g+G[db]+G[db+ua])*(y[db+ua]-y[db]-x[0]+x[db]) \
    -(g+G[ue]+G[ue+ua])*(x[ue]-x[0]-z[ua]+z[0])+(g+G[de]+G[de+ua])*(x[0]-x[de]-z[de+ua]+z[de])))/(T)GG; }
TURNED(turned, float)
TURNED(turned2, real)

/* What B leaves of the momentum: Pi - B - curl s. */
static inline float remains(global const real *Pi, global const real *B, global const real *s, int row, int k) { TURNS
  return Pi[a*N3+c]-B[a*N3+c]-(s[e+ub]-s[e]-s[b+ue]+s[b])*IH; }

#define CURL_B(v,o) o[0]=(v[c+2*N3]-v[c+2*N3+jm]-v[c+N3]+v[c+N3+km])*IH; o[1]=(v[c]-v[c+km]-v[c+2*N3]+v[c+2*N3+im])*IH; \
  o[2]=(v[c+N3]-v[c+N3+im]-v[c]+v[c+jm])*IH;
kernel void curl(global const real *B, global real *v) { WHERE real t[3]; CURL_B(B,t) for(int d=0;d<3;d++) v[c+d*N3]=t[d]; }
kernel void curlS(global const real *B, global float *v) { WHERE real t[3]; CURL_B(B,t) for(int d=0;d<3;d++) v[c+d*N3]=t[d]; }
kernel void turn2(global const real *v, global const real *G, global real *s) { int c=get_global_id(0); if(c<3*N3) s[c]=turned2(v,G,c/N,c%N); }

/* F, G = F^beta and Y = beta G (dF/dq)/F/g at the vertices. over[0] collects the largest q, as float bits. */
kernel void align(global const real *p, global real *F, global real *G, global float *GS, global float *Y, volatile global int *over) { WHERE
  global const real *y=p+N3, *z=p+2*N3;
  real q=(SQ(p[c])+SQ(p[c+im])+SQ(y[c])+SQ(y[c+jm])+SQ(z[c])+SQ(z[c+km]))/2;
  int bits=q<1?as_int((float)q):as_int(2.0f); if(bits>*over) atomic_max(over, bits); if(!(q<1)) q=0;
#if LAW==0
  real f=1/(1-q), d=f;
#elif LAW==1
  real s=sqrt(q); real f=q<1e-8?1+q/3:atanh(s)/s, d=q<1e-4?1.0/3+q*(2.0/5-1.0/9):(1/(1-q)-f)/(2*q*f);
#else
  real f=1, d=0;
#endif
  real g=BETA==0?1:BETA==1?f:pow(f,(real)BETA); F[c]=f; if(BETA!=1) G[c]=g; GS[c]=g; Y[c]=BETA*g*d/GG; }

/* pull at the vertices = F - Y (energy of turning per unit G) */
kernel void pull(global const float *v, global const real *F, global const float *Y, global real *o) { WHERE
  if(BETA==0) { o[c]=F[c]; return; }
  global const float *y=v+N3, *z=v+2*N3;
#define WX(c,j,k) SQ(z[(c)+j]-z[c]-y[(c)+k]+y[c])
#define WY(c,k,i) SQ(v[(c)+k]-v[c]-z[(c)+i]+z[c])
#define WZ(c,i,j) SQ(y[(c)+i]-y[c]-v[(c)+j]+v[c])
  float T=(SQ(v[c])+SQ(v[c+im])+SQ(y[c])+SQ(y[c+jm])+SQ(z[c])+SQ(z[c+km]))/2;
  T+=(float)(A2*IH*IH/4)*(WX(c,jp,kp)+WX(c+jm,-jm,kp)+WX(c+km,jp,-km)+WX(c+jm+km,-jm,-km)
     +WY(c,kp,ip)+WY(c+km,-km,ip)+WY(c+im,kp,-im)+WY(c+km+im,-km,-im)+WZ(c,ip,jp)+WZ(c+im,-im,jp)+WZ(c+jm,ip,-jm)+WZ(c+im+jm,-im,-jm));
  o[c]=F[c]-(real)(Y[c]*T); }

/* The rates dp/dt = curl B and dPi/dt = -curl(pull p) - sigma B, used at once for the next state of the step:
   (p, Pi) + dt rates, or at the last stage the end of the step, which the three states before it add up to. */
kernel void next(global const real *q, global const real *P, global const real *B, constant real *sigma, global real *p, global real *Pi,
                 global real *po, global real *Pio, global const real *p2, global const real *Pi2, global const real *p3, global const real *Pi3,
                 real dt, int last) { WHERE
  global const real *x=q+c, *y=x+N3, *z=y+N3; P+=c; real u[3], w[3]; CURL_B(B,u)
  real fx=(P[0]+P[ip])*x[0], fy=(P[0]+P[jp])*y[0], fz=(P[0]+P[kp])*z[0];
  w[0]=(P[jp]+P[jp+kp])*z[jp]-fz-(P[kp]+P[jp+kp])*y[kp]+fy;
  w[1]=(P[kp]+P[ip+kp])*x[kp]-fx-(P[ip]+P[ip+kp])*z[ip]+fz;
  w[2]=(P[ip]+P[ip+jp])*y[ip]-fy-(P[jp]+P[ip+jp])*x[jp]+fx;
  for(int d=0;d<3;d++) { int m=c+d*N3; real r=-w[d]*IH/2-(sigma[3*d*N+i]+sigma[(3*d+1)*N+j]+sigma[(3*d+2)*N+k])*B[m];
    if(last) { p[m]=(p2[m]+2*p3[m]+q[m]-p[m])/3+dt*u[d]; Pi[m]=(Pi2[m]+2*Pi3[m]+Pio[m]-Pi[m])/3+dt*r; }
    else { po[m]=p[m]+dt*u[d]; Pio[m]=Pi[m]+dt*r; } } }

/* Carry B half a step on, along the parabola through its last three half steps, writing over the oldest. The full parabola
   would let rounding errors in the divergence of B, which no correction can reach, grow. advance() also clears them. */
kernel void leap(global const real *B, global const real *half1, global real *half2) {
  int c=get_global_id(0); if(c<3*N3) half2[c]=B[c]+0.98*(2*B[c]-3*half1[c]+half2[c]); }
kernel void zero(global real *o) { int c=get_global_id(0); if(c<3*N3) o[c]=0; }

#define MUL(a,b) ((float2)((a).x*(b).x-(a).y*(b).y,(a).x*(b).y+(a).y*(b).x))
#define MULC(a,b) ((float2)((a).x*(b).x+(a).y*(b).y,(a).y*(b).x-(a).x*(b).y))
#define CONJ(a) ((float2)((a).x,-(a).y))
/* One Chebyshev step at one wave: b += keep (last change in b) + gain (what is left)/(average operator).
   x, y, z hold what was left at first (step 1) or the turning term of the present b. They become curl b, or b itself after the
   last step. D is the symbol of a difference up each axis. A difference down is -CONJ(D). */
static inline void chebyshev(float2 *x, float2 *y, float2 *z, int i, int at, constant float2 *D, global float2 *left, global const float2 *b,
                             global float2 *old, float mean, float keep, float gain, int step, int last) {
  int c=i*N*H+at, S=N*N*H; float2 I=D[i], J=D[at/H], K=D[at%H], r[3], t[3];
  float q=dot(I,I)+dot(J,J)+dot(K,K); gain/=1+mean*(q+(float)A2*q*q)/(float)GG;
  if(step==1) {
    float2 s=q>0?(MUL(I,*x)+MUL(J,*y)+MUL(K,*z))/q:0;
    r[0]=q>0?*x-MULC(s,I):0; r[1]=q>0?*y-MULC(s,J):0; r[2]=q>0?*z-MULC(s,K):0;
    for(int d=0;d<3;d++) { left[c+d*S]=r[d]; r[d]*=gain; }
  } else {
    t[0]=MUL(J,*z)-MUL(K,*y); t[1]=MUL(K,*x)-MUL(I,*z); t[2]=MUL(I,*y)-MUL(J,*x);
    for(int d=0;d<3;d++) { float2 now=b[c+d*S]; r[d]=now+gain*(left[c+d*S]-now-t[d])+keep*(step>2?now-old[c+d*S]:now); }
  }
  for(int d=0;d<3;d++) { old[c+d*S]=r[d]; r[d]*=1.0f/N3; }
  *x=last?r[0]:MULC(r[1],K)-MULC(r[2],J); *y=last?r[1]:MULC(r[2],I)-MULC(r[0],K); *z=last?r[2]:MULC(r[0],J)-MULC(r[1],I); }
"""


def split(n):
    """The fewest factors of at most 16 that make up n, as even as possible, largest first."""
    ways = lambda n, top: [()] if n == 1 else [(r,)+rest for r in range(2, top+1) if n % r == 0 and r not in (7, 11, 13, 14)
                                               for rest in ways(n//r, r)]
    if not ways(n, 16):
        raise ValueError("The grid must be a product of 2, 3 and 5")
    return min(ways(n, 16), key=lambda w: (len(w), sum(w)))


names = itertools.count()


def butterfly(x, sign):
    """Code for a short Fourier transform of the variables x, and the names of its results."""
    code = []
    lit = lambda v: f"({float(v)!r}f)"
    def new(value):
        code.append(f"float2 t{next(names)}={value};")
        return code[-1][7:].split("=")[0]
    def turn(v, k, r):          # v times exp(sign 2 pi i k/r)
        if k == 0:
            return v
        if 4*k % r:
            return new(f"MUL({v},(float2)({lit(math.cos(math.tau*k/r))},{lit(sign*math.sin(math.tau*k/r))}))")
        return new((f"(float2)(-{v}.y,{v}.x)", f"-{v}", f"(float2)({v}.y,-{v}.x)")[(sign*4*k//r) % 4-1])
    def go(x):
        r = len(x)
        if r == 2:
            return [new(f"{x[0]}+{x[1]}"), new(f"{x[0]}-{x[1]}")]
        if r in (3, 5):
            pairs = range(1, r//2+1)
            up, down = [new(f"{x[a]}+{x[-a]}") for a in pairs], [new(f"{x[a]}-{x[-a]}") for a in pairs]
            out = [new("+".join([x[0]]+up))]+[None]*(r-1)
            for k in pairs:
                even = new(x[0]+"".join(f"+{lit(math.cos(math.tau*a*k/r))}*{u}" for a, u in zip(pairs, up)))
                odd = turn(new("+".join(f"{lit(math.sin(math.tau*a*k/r))}*{d}" for a, d in zip(pairs, down))), 1, 4)
                out[k], out[-k] = new(f"{even}+{odd}"), new(f"{even}-{odd}")
            return out
        a = next(f for f in (4, 2, 3, 5) if r % f == 0 and r > f)
        parts = [[turn(y, c*k, r) for k, y in enumerate(go(x[c::a]))] for c in range(a)]
        rows = [go([p[k] for p in parts]) for k in range(r//a)]
        return [rows[k % (r//a)][k//(r//a)] for k in range(r)]
    out = go(x)
    return "".join(code), out


def one_pass(n, r, m, sign, read, write):
    """One pass of a transform of length n: butterfly `b` of n/r, of r numbers each, after passes that made up m. A transform
    back runs the same passes in reverse, so the last pass forward and the first one back hold the same numbers."""
    spread, packed = [f"b+{a*(n//r)}" for a in range(r)], [f"o+{d*m}" for d in range(r)]
    if sign > 0:
        spread, packed = packed, spread
    x = [f"t{next(names)}" for _ in range(r)]
    twiddle = lambda x: "".join(f"{x[a]}={'MUL' if sign > 0 else 'MULC'}({x[a]},tw[low*{a*(n//(m*r))}]);" for a in range(1, r) if m > 1)
    before = twiddle(x) if sign < 0 else ""
    code, y = butterfly(x, sign)
    return (f"int low=b%{m}, o=b/{m}*{m*r}+low;"+"".join(f"float2 {v}={read(at)};" for v, at in zip(x, spread))+before+code
            +(twiddle(y) if sign > 0 else "")+"".join(write(at, v) for at, v in zip(packed, y)))


def line_kernels(n):
    """The kernels that transform along an axis, and for each (number of work-groups, items in a group).

    Items share the lines of their group and swap numbers through local memory. Lines that are not contiguous are taken
    a cache line's worth at a time."""
    code, sizes = "", {}
    passes, m = [], 1
    for r in split(n):
        passes.append((r, m))
        m *= r
    items, half = n//min(r for r, _ in passes), n//2+1
    barrier = "barrier(CLK_LOCAL_MEM_FENCE);\n"
    def kernel(name, args, count, body, parts=1):
        nonlocal code
        lines = next(w for w in (16, 8, 4, 2, 1) if w*items <= 256 and w*n*8*parts <= 32768)
        sizes[name] = -(-count//lines), lines*items
        code += (f"kernel void {name}({args}, constant float2 *tw) {{ local float2 L[{parts*n*lines}];\n"
                 f"  int me=get_local_id(0), b=me/{lines}, col=me%{lines}, at=get_group_id(0)*{lines}+col, on=at<{count}; if(!on) at=0;\n"
                 f"{body.replace('LINES', str(lines))}}}\n")
    local = lambda part=0: (lambda at: f"L[({at}+{part*n})*LINES+col]", lambda at, v: f"L[({at}+{part*n})*LINES+col]={v};")
    block = lambda r, text: f"  if(b<{n//r}) {{ {text} }}\n"
    def run(sign, read, write):
        """All the passes, from `read` to `write`."""
        order, out = passes[::1 if sign < 0 else -1], ""
        for i, (r, m) in enumerate(order):
            get, put = local()
            out += block(r, one_pass(n, r, m, sign, read if i == 0 else get, write if i == len(order)-1 else put))
            out += barrier if i < len(order)-1 else ""
        return out
    rows = "  int r1=2*at, r2=r1+1, two=r2<3*N*N;\n"
    pairs = (3*n*n+1)//2
    for name, args, value in (("load", "global const real *Pi, global const real *B, global const real *s", "remains(Pi,B,s,{},{})"),
                              ("turn", "global const float *v, global const float *G", "turned(v,G,{},{})")):
        read = lambda at: f"(float2)({value.format('r1', at)},two?{value.format('r2', at)}:0)"
        kernel(name, args+", global float2 *X", pairs, rows+run(-1, read, local()[1])+barrier+f"""  if(on) for(int k=b;k<H;k+={items}) {{
    float2 s=L[k*LINES+col], t=L[(k?N-k:0)*LINES+col]; X[r1*H+k]=(float2)(s.x+t.x,s.y-t.y)/2; if(two) X[r2*H+k]=(float2)(s.y+t.y,t.x-s.x)/2; }}\n""")
    # The halves of the spectra of two real rows, x and y, put together as that of x + i y.
    code += """static inline float2 both(global const float2 *X, int r1, int r2, int two, int k) {
  int up=k>N/2; if(up) k=N-k; float2 x=X[r1*H+k], y=two?X[r2*H+k]:0; return up?(float2)(x.x+y.y,y.x-x.y):(float2)(x.x-y.y,x.y+y.x); }\n"""
    for name, args, put in (("back", "global float *v", "="), ("backB", "global real *v", "+=")):
        kernel(name, "global const float2 *X, "+args, pairs, rows+run(
            1, lambda at: f"both(X,r1,r2,two,{at})", lambda at, v: f"if(on) {{ v[r1*N+{at}]{put}{v}.x; if(two) v[r2*N+{at}]{put}{v}.y; }}"))
    for name, sign in (("acrossF", -1), ("acrossB", 1)):
        kernel(name, "global float2 *X", 3*n*half, "  X+=at/H*N*H+at%H;\n"+run(
            sign, lambda at: f"X[({at})*H]", lambda at, v: f"if(on) X[({at})*H]={v};"))
    # Along the first axis and back, with the Chebyshev step between, all three components together.
    far = lambda d: (lambda at: f"X[({at}+{d*n})*N*H+at]", lambda at, v: f"if(on) X[({at}+{d*n})*N*H+at]={v};")
    first, (r, m) = passes[:-1], passes[-1]
    body = ""
    for i, (s, k) in enumerate(first):
        body += block(s, "".join("{"+one_pass(n, s, k, -1, (far if i == 0 else local)(d)[0], local(d)[1])+"}" for d in range(3)))+barrier
    source, target = (local, local) if first else (far, far)
    text, held = "", [[f"w{d}_{a}" for a in range(r)] for d in range(3)]
    text += "float2 "+",".join(sum(held, []))+";"
    for d in range(3):
        slot = iter(held[d])
        text += "{"+one_pass(n, r, m, -1, source(d)[0], lambda at, v: f"{next(slot)}={v};")+"}"
    text += "int low=b%M, o=b/M*M*R+low;".replace("M", str(m)).replace("R", str(r))
    for a in range(r):
        text += f"chebyshev(&w0_{a},&w1_{a},&w2_{a},o+{a*m},at,D,left,now,old,mean,keep,gain,step,last);"
    for d in range(3):
        slot = iter(held[d])
        text += "{"+one_pass(n, r, m, 1, lambda at: next(slot), target(d)[1])+"}"
    body += block(r, text)
    for i, (s, k) in enumerate(first[::-1]):
        body += barrier+block(s, "".join("{"+one_pass(n, s, k, 1, local(d)[0], (far if i == len(first)-1 else local)(d)[1])+"}" for d in range(3)))
    kernel("middle", "global float2 *X, constant float2 *D, global float2 *left, global const float2 *now, global float2 *old, "
           "float mean, float keep, float gain, int step, int last", n*half, body, 3)
    return code, sizes


class HeavyGPU:
    """advance() for Heavy. Everything else (energy, starting state) stays with the CPU class."""

    LAWS = {"barrier": 0, "share": 1, "plain": 2}

    def __init__(self, cpu, rounds=None):
        ctx = get_gpu_context("float64")
        if ctx is None:
            raise RuntimeError("No graphics card with double precision")
        n = cpu.n
        self.cpu, self.ctx, self.n, self.n3, self.dt = cpu, ctx, n, n**3, cpu.dt
        self.queue = ctx.queue()
        self.fixed = rounds
        lit = lambda x: f"({float(x)!r})"
        head = "".join(f"#define {k} {v}\n" for k, v in dict(
            N=n, IH=lit(1/cpu.h), A2=lit(cpu.a**2), GG=lit(cpu.g), BETA=lit(cpu.beta), LAW=self.LAWS[cpu.law]).items())
        lines, self.sizes = line_kernels(n)
        self.program = ctx.get_program(f"torque {head}", head+SOURCE+lines, "float64")
        real, waves = 24*self.n3, 24*n*n*(n//2+1)
        # p, Pi: the start of the step. p1 to p3: its later stages. X, left, now, old: spectra. V: curl B in single precision.
        self.buffers = {k: ctx.empty(real) for k in ("p", "Pi", "p1", "Pi1", "p2", "Pi2", "p3", "Pi3", "B", "v", "s", "half", "whole")}
        self.buffers |= {k: ctx.empty(waves) for k in ("X", "left", "now", "old")}
        self.buffers |= {k: ctx.empty(real//3) for k in ("F", "pull")}
        self.buffers |= {"V": ctx.empty(real//2), "GS": ctx.empty(real//6), "Y": ctx.empty(real//6)}
        self.buffers["G"] = self.buffers["F"] if cpu.beta == 1 else ctx.empty(real//3)
        sigma = np.zeros((3, 3, n))         # the loss is a sum of one function of each coordinate
        for x, out in zip(cpu.sigma or (), sigma):
            for i in range(3):
                out[i] = x.movedim(i, 0)[:, 0, 0]-x[0, 0, 0]*2/3
        self.buffers["sigma"] = ctx.from_numpy(sigma)
        t, pair = np.exp(2j*np.pi*np.arange(n)/n), lambda z: ctx.from_numpy(np.stack([z.real, z.imag], -1).astype(np.float32))
        self.buffers["tw"], self.buffers["D"] = pair(t), pair((t-1)/cpu.h)
        self.buffers["top"] = ctx.from_numpy(np.zeros(1, np.int32))
        self.kernels = {}

    def run(self, name, *args, items=None):
        """Each distinct set of buffers keeps its own kernel object, so they are bound once."""
        args = [self.buffers[a] if isinstance(a, str) else a for a in args]
        key = name, *(a for a in args if not isinstance(a, (int, float)))
        k, new = self.kernels.get(key), False
        if k is None:
            k, new = self.kernels.setdefault(key, self.ctx.kernel(self.program, name)), True
        for i, a in enumerate(args):
            if isinstance(a, int):
                k.set_i32(i, a)
            elif isinstance(a, float):
                (k.set_f32 if name == "middle" else k.set_f64)(i, a)
            elif new:
                k.set_buf(i, a)
        groups, local = self.sizes.get(name, (-(-(items or self.n3)//64), 64))
        k.launch_1d(self.queue, groups*local, local)

    def swap(self, a, b):
        self.buffers[a], self.buffers[b] = self.buffers[b], self.buffers[a]

    def correct(self, Pi, rounds):
        """Take what B leaves of the momentum Pi and bring B closer by some Chebyshev rounds."""
        self.run("curl", "B", "v")
        self.run("turn2", "v", "G", "s", items=3*self.n3)
        self.run("load", Pi, "B", "s", "X", "tw")
        for i, (keep, gain) in enumerate(self.plan[:rounds], 1):
            if i > 1:
                self.run("back", "X", "V", "tw")
                self.run("turn", "V", "GS", "X", "tw")
            self.run("acrossF", "X", "tw")
            self.run("middle", "X", "D", "left", "now", "old", self.mean, keep, gain, i, int(i == rounds), "tw")
            self.swap("now", "old")
            self.run("acrossB", "X", "tw")
        self.run("backB", "X", "B", "tw")

    def guess(self, stage):
        """A first guess at B for this stage. The stages fall at 0, 1/2, 1/2 and 1 of the step, so only the second
        and last move on in time. `whole` and `half` hold B at the start and middle of the latest step."""
        if stage in (1, 3):
            late, early = ("half", "whole") if stage == 1 else ("whole", "half")
            if self.steps:
                self.run("leap", "B", late, early, items=3*self.n3)
                self.swap("B", early)
            else:
                self.buffers["B"].copy_to(self.queue, self.buffers[early])
        self.steps += stage == 3

    def stage(self, i):
        """Stage i of a step, from the state it starts at to the next one."""
        at = str(i or "")
        self.align("p"+at)
        if self.fresh:
            self.run("zero", "B", items=3*self.n3)
            self.correct("Pi"+at, min(2, max(self.rounds)))
            self.fresh, self.steps = False, 0
        else:
            self.guess(i)
        self.correct("Pi"+at, self.rounds[i > 0 if self.steps else 2])
        if self.cpu.beta:
            self.run("curlS", "B", "V")
        self.run("pull", "V", "F", "Y", "pull")
        to = str(min(i+1, 3))
        self.run("next", "p"+at, "pull", "B", "sigma", "p", "Pi", "p"+to, "Pi"+to, "p1", "Pi1", "p2", "Pi2",
                 self.dt*(.5, .5, 1., 1/6)[i], int(i == 3))

    def align(self, p):
        self.run("align", p, "F", "G", "GS", "Y", "top")

    def most(self):
        """The largest |p|^2 since it was last asked for."""
        top = float(self.buffers["top"].read(self.queue, np.zeros(1, np.int32)).view(np.float32)[0])
        self.buffers["top"].write(self.queue, np.zeros(1, np.int32))
        if top >= 1:
            raise FloatingPointError("The pairs passed full alignment")
        return top

    def tune(self, top):
        """Plan the inner solve. After the average operator is inverted what is left lies within 1 -/+ s for the
        largest G, so Chebyshev steps shrink the error by about c a round."""
        G = float(fa.stiffness(torch.tensor([min(1.1*top, .999)], dtype=torch.float64), self.cpu.law)[0])**self.cpu.beta
        self.mean = math.ceil(50+50*G)/100
        s = max((self.mean-1)/self.mean, 1e-3)
        c = (1-math.sqrt(1-s*s))/s
        # The first guess is good to about 1e-3 at the start of a step and 1e-2 within it, or 1e-1 with no history.
        # With beta = 0 the average operator is the operator, and one round is enough.
        self.rounds = [self.fixed or max(2, math.ceil(math.log(x)/math.log(c))) if self.cpu.beta else 1 for x in (5e-5, 5e-6, 5e-7)]
        self.plan, rho = [(0., 1.)], s
        for _ in range(max(self.rounds)-1):
            new = 1/(2/s-rho)
            self.plan.append((new*rho, 2*new/s))
            rho = new

    def advance(self, p, Pi, steps):
        if steps == 0:
            return p, Pi
        size = 8*self.n3
        for k, x in (("p", p), ("Pi", Pi)):
            for i in range(3):
                self.buffers[k].write(self.queue, x[i].numpy(), offset=i*size)
        self.align("p")
        self.tune(self.most())
        self.fresh = True       # solve once from scratch, which drops any divergence that rounding has left in B
        for step in range(steps):
            for i in range(4):
                self.stage(i)
            self.tune(self.most())
        out = [[torch.from_numpy(self.buffers[k].read(self.queue, np.empty((self.n,)*3), offset=i*size)) for i in range(3)]
               for k in ("p", "Pi")]
        if not all(bool(x.isfinite().all()) for x in out[0]):
            raise FloatingPointError("The pairs passed full alignment")
        return tuple(out)
