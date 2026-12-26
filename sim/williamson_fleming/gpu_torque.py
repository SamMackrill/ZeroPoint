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

#define CURL_B(v,o) o[0]=(v[c+2*N3]-v[c+2*N3+jm]-v[c+N3]+v[c+N3+km])*IH; o[1]=(v[c]-v[c+km]-v[c+2*N3]+v[c+2*N3+im])*IH; \
  o[2]=(v[c+N3]-v[c+N3+im]-v[c]+v[c+jm])*IH;
kernel void curl(global const real *B, global real *v) { WHERE real t[3]; CURL_B(B,t) for(int d=0;d<3;d++) v[c+d*N3]=t[d]; }
kernel void curlS(global const real *B, global float *v) { WHERE real t[3]; CURL_B(B,t) for(int d=0;d<3;d++) v[c+d*N3]=t[d]; }
/* Curl of v = (x, y, z), times h, through the face next to c spanned by two steps, and four times the average of G there. */
#define CX(c,j,k) (z[(c)+j]-z[c]-y[(c)+k]+y[c])
#define CY(c,k,i) (x[(c)+k]-x[c]-z[(c)+i]+z[c])
#define CZ(c,i,j) (y[(c)+i]-y[c]-x[(c)+j]+x[c])
#define AT4(c,a,b) (G[c]+G[(c)+a]+G[(c)+b]+G[(c)+a+b])
/* s = [G v + a^2 curl(G curl v)]/g */
#define TURN(name, T, ROW) kernel void name(global const T *v, global const T *G, global T *s) { WHERE \
  global const T *x=v, *y=v+N3, *z=v+2*N3; T most=(T)(A2*IH*IH/4/GG), half_=(T)(.5/GG); int r=c/N; \
  T wx=AT4(c,jp,kp)*CX(c,jp,kp), wy=AT4(c,kp,ip)*CY(c,kp,ip), wz=AT4(c,ip,jp)*CZ(c,ip,jp); \
  T s0=half_*(G[c]+G[c+ip])*x[c]+most*(wz-AT4(c+jm,ip,-jm)*CZ(c+jm,ip,-jm)-wy+AT4(c+km,-km,ip)*CY(c+km,-km,ip)); \
  T s1=half_*(G[c]+G[c+jp])*y[c]+most*(wx-AT4(c+km,jp,-km)*CX(c+km,jp,-km)-wz+AT4(c+im,-im,jp)*CZ(c+im,-im,jp)); \
  T s2=half_*(G[c]+G[c+kp])*z[c]+most*(wy-AT4(c+im,kp,-im)*CY(c+im,kp,-im)-wx+AT4(c+jm,-jm,kp)*CX(c+jm,-jm,kp)); \
  s[r*(ROW)+k]=s0; s[(r+N*N)*(ROW)+k]=s1; s[(r+2*N*N)*(ROW)+k]=s2; }
TURN(turn, float, 2*H)
TURN(turn2, real, N)
/* What B leaves of the momentum: Pi - B - curl s. */
kernel void remains(global const real *Pi, global const real *B, global const real *v, global float *o) { WHERE
  global const real *x=v, *y=v+N3, *z=v+2*N3; real t[3]={CX(c,jp,kp),CY(c,kp,ip),CZ(c,ip,jp)};
  for(int d=0;d<3;d++) o[(c/N+d*N*N)*2*H+k]=Pi[c+d*N3]-B[c+d*N3]-t[d]*IH; }

/* F, G = F^beta and Y = beta G (dF/dq)/F/g at the vertices, from the polynomials of law_table(). top[0] collects the largest q,
   as float bits. */
#define POLY(T, c, t) (c[0]+(T)(t)*(c[1]+(T)(t)*(c[2]+(T)(t)*(c[3]+(T)(t)*(c[4]+(T)(t)*(c[5]+(T)(t)*(c[6]+(T)(t)*c[7])))))))
kernel void align(global const real *p, global const real *f, global const real *g, global const float *y,
                  global real *F, global real *G, global float *GS, global float *Y, volatile global int *top) { WHERE
  global const real *u=p+N3, *w=p+2*N3;
  real x=1-(SQ(p[c])+SQ(p[c+im])+SQ(u[c])+SQ(u[c+jm])+SQ(w[c])+SQ(w[c+km]))/2; float q=1-x;
  int full=!(q<1), bits=as_int(full?2.0f:q); if(bits>*top) atomic_max(top, bits); if(full) x=1;
  int at=min(as_int((float)x), 0x3f7fffff)>>18, row=at-ROW0; real t=(x-as_float(at<<18|1<<17))*as_float(260-(at>>5)<<23);
  f+=8*row; g+=8*row; y+=8*row;
  real a=POLY(real,f,t), b=BETA==1?a:POLY(real,g,t); F[c]=a; if(BETA!=1) G[c]=b; GS[c]=b; Y[c]=POLY(float,y,t); }

/* pull at the vertices = F - Y (energy of turning per unit G) */
kernel void pull(global const float *v, global const real *F, global const float *Y, global real *o) { WHERE
  if(BETA==0) { o[c]=F[c]; return; }
  global const float *x=v, *y=v+N3, *z=v+2*N3;
  float T=(SQ(x[c])+SQ(x[c+im])+SQ(y[c])+SQ(y[c+jm])+SQ(z[c])+SQ(z[c+km]))/2;
  T+=(float)(A2*IH*IH/4)*(
     SQ(CX(c,jp,kp))+SQ(CX(c+jm,-jm,kp))+SQ(CX(c+km,jp,-km))+SQ(CX(c+jm+km,-jm,-km))
    +SQ(CY(c,kp,ip))+SQ(CY(c+km,-km,ip))+SQ(CY(c+im,kp,-im))+SQ(CY(c+km+im,-km,-im))
    +SQ(CZ(c,ip,jp))+SQ(CZ(c+im,-im,jp))+SQ(CZ(c+jm,ip,-jm))+SQ(CZ(c+im+jm,-im,-jm)));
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
    if(last) { p[m]=(p2[m]+2*p3[m]+q[m]-p[m])*(1.0/3)+dt*u[d]; Pi[m]=(Pi2[m]+2*Pi3[m]+Pio[m]-Pi[m])*(1.0/3)+dt*r; }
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


OCTAVES = 26        # how near to full alignment the tables go: 1-q = 2^-26


def law_table(law, beta, g):
    """F, G = F^beta and beta G (dF/dq)/F/g as polynomials of degree 7 in x = 1-q, on 32 intervals for each halving of x. Each
    runs over t = -1 to 1 there, and gives F to rounding."""
    low = np.ldexp(1+np.arange(32)/32, np.arange(-OCTAVES, 0)[:, None]).reshape(-1, 1)
    half = np.ldexp(1/64, np.arange(-OCTAVES, 0)).repeat(32)[:, None]
    q = 1-(low+half*(1+np.cos(np.pi*(np.arange(8)+.5)/8)))
    powers = ((1-q-low)/half-1)[..., None]**np.arange(8)
    fit = lambda y: np.linalg.solve(powers, y[..., None])[..., 0]
    F = fa.stiffness(q, law)
    f = fit(F)
    slope = -np.einsum("inm,im->in", powers[..., :7], f[:, 1:]*np.arange(1, 8))/half
    return f, fit(F**beta), fit(beta*F**(beta-1)*slope/g).astype(np.float32)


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
    def kernel(name, args, count, body, parts=1, rows=False):
        nonlocal code
        lines = next(w for w in (16, 8, 4, 2, 1) if w*items <= 256 and w*n*8*parts <= 32768)
        sizes[name] = -(-count//lines), lines*items
        code += (f"kernel void {name}({args}, constant float2 *tw) {{ local float2 L[{parts*n*lines}];\n"
                 f"#define AT(at) {f'col*{n}+(at)' if rows else f'(at)*{lines}+col'}\n"
                 f"  int me=get_local_id(0), b=me{'%' if rows else '/'}{items if rows else lines}, col=me{'/' if rows else '%'}{items if rows else lines}, "
                 f"at=get_group_id(0)*{lines}+col, on=at<{count}; if(!on) at=0;\n{body}#undef AT\n}}\n")
    local = lambda part=0: (lambda at: f"L[AT({at}+{part*n})]", lambda at, v: f"L[AT({at}+{part*n})]={v};")
    block = lambda r, text: f"  if(b<{n//r}) {{ {text} }}\n"
    def run(sign, read, write):
        """All the passes, from `read` to `write`."""
        order, out = passes[::1 if sign < 0 else -1], ""
        for i, (r, m) in enumerate(order):
            get, put = local()
            out += block(r, one_pass(n, r, m, sign, read if i == 0 else get, write if i == len(order)-1 else put))
            out += barrier if i < len(order)-1 else ""
        return out
    pair = "  int r1=2*at, r2=r1+1, two=r2<3*N*N;\n"
    pairs = (3*n*n+1)//2
    kernel("forth", "global float2 *X", pairs, pair+"  global float *v=(global float *)X;\n"+run(-1, lambda at: f"(float2)(v[r1*2*H+{at}],two?v[r2*2*H+{at}]:0)", local()[1])
           +barrier+f"""  if(on) for(int k=b;k<H;k+={items}) {{
    float2 s=L[AT(k)], t=L[AT(k?N-k:0)]; X[r1*H+k]=(float2)(s.x+t.x,s.y-t.y)/2; if(two) X[r2*H+k]=(float2)(s.y+t.y,t.x-s.x)/2; }}\n""", rows=True)
    # The halves of the spectra of two real rows, x and y, put together as that of x + i y.
    code += """static inline float2 both(global const float2 *X, int r1, int r2, int two, int k) {
  int up=k>N/2; if(up) k=N-k; float2 x=X[r1*H+k], y=two?X[r2*H+k]:0; return up?(float2)(x.x+y.y,y.x-x.y):(float2)(x.x-y.y,x.y+y.x); }\n"""
    for name, args, put in (("back", "global float *v", "="), ("backB", "global real *v", "+=")):
        kernel(name, "global const float2 *X, "+args, pairs, pair+run(
            1, lambda at: f"both(X,r1,r2,two,{at})", lambda at, v: f"if(on) {{ v[r1*N+{at}]{put}{v}.x; if(two) v[r2*N+{at}]{put}{v}.y; }}"), rows=True)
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
            N=n, IH=lit(1/cpu.h), A2=lit(cpu.a**2), GG=lit(cpu.g), BETA=lit(cpu.beta), ROW0=32*(127-OCTAVES)).items())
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
        self.buffers |= zip(("f", "g", "y"), map(ctx.from_numpy, law_table(cpu.law, cpu.beta, cpu.g)))
        self.buffers["top"] = ctx.from_numpy(np.zeros(1, np.int32))
        self.kernels = {}

    def run(self, name, *args, items=None):
        """Each distinct call keeps its own kernel object, so only real numbers that have changed are passed again."""
        args = [self.buffers[a] if isinstance(a, str) else a for a in args]
        real = [a for a in args if isinstance(a, float)]
        key = name, *(a for a in args if not isinstance(a, float))
        k, last = self.kernels.get(key, (None, None))
        if real != last:
            new = k is None
            k = k or self.ctx.kernel(self.program, name)
            self.kernels[key] = k, real
            for i, a in enumerate(args):
                if isinstance(a, float):
                    (k.set_f32 if name == "middle" else k.set_f64)(i, a)
                elif new:
                    (k.set_i32 if isinstance(a, int) else k.set_buf)(i, a)
        groups, local = self.sizes.get(name, (-(-(items or self.n3)//64), 64))
        k.launch_1d(self.queue, groups*local, local)

    def swap(self, a, b):
        self.buffers[a], self.buffers[b] = self.buffers[b], self.buffers[a]

    def correct(self, Pi, rounds):
        """Take what B leaves of the momentum Pi and bring B closer by some Chebyshev rounds."""
        self.run("curl", "B", "v")
        self.run("turn2", "v", "G", "s")
        self.run("remains", Pi, "B", "s", "X")
        for i, (keep, gain) in enumerate(self.plan[:rounds], 1):
            if i > 1:
                self.run("back", "X", "V", "tw")
                self.run("turn", "V", "GS", "X")
            self.run("forth", "X", "tw")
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
        self.run("align", p, "f", "g", "y", "F", "G", "GS", "Y", "top")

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
