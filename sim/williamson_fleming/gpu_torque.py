"""torque_check.Heavy on an OpenCL graphics card: the same equations and grid, in double precision.

Long intervals are solved at once by gpu_stages.Stages. What follows is about march(), the plain Runge-Kutta steps for when that
will not do and to check it against.

At each stage of a step the momentum must be inverted for B. What the present guess at B leaves over is measured in
double precision. The correction is then found in single precision by Chebyshev steps and added to B. Single is enough
there: it loses about one part in 10^7 of the correction, which is itself a small part of B. Where that is not enough,
what is left is measured again and corrected again.

The correction b lives in Fourier space, where curls, the part without divergence and the average momentum operator are
plain products. Only the uneven resistance to turning, G, needs real space. So one Chebyshev step is five kernels:

    back        spectrum of v = curl b, along the last axis, to real v
    turn        (G v + a^2 curl(G curl v))/g worked out as it is read, then transformed along the last axis
    across      along the middle axis
    middle      along the first axis, the Chebyshev step itself, and back along the first axis
    across      back along the middle axis

The time goes on moving numbers to and from the card's memory, not on arithmetic. So each kernel does as much as it can
between one read and one write, and neighbouring items work on neighbouring numbers.

Vectors in double precision are stored as [3][n][n][n]. In single precision the components of a plane come together: v
and G as [n][4][n][2(n/2+1)] and spectra as [n][3][n][n/2+1]. Two rows of real numbers are transformed as one complex row.
"""
from __future__ import annotations

import itertools
import math
import warnings

import numpy as np
import torch

from sim.williamson_fleming import full_aether as fa
from sim.williamson_fleming.gpu_backend import get_gpu_context
from sim.williamson_fleming.gpu_stages import Stages

SOURCE = r"""
#define N3 (N*N*N)
#define H (N/2+1)
/* Cell c and how far away its neighbours up and down each axis are. */
#define UP(a) ((a)+1==N?1-N:1)
#define DN(a) ((a)==0?N-1:-1)
#define CELL(PLANE,ROW) int i=c/(N*N), j=(c/N)%N, k=c%N; \
  int ip=UP(i)*(PLANE), im=DN(i)*(PLANE), jp=UP(j)*(ROW), jm=DN(j)*(ROW), kp=UP(k), km=DN(k);
#define WHERE int c=get_global_id(0); if(c>=N3) return; CELL(N*N,N)
/* In single precision the components of a plane come together, [n][4][n][2H], with G as the fourth. Rows of 2H also keep
   neighbours from falling on the same place in the caches when n is a power of 2. */
#define ROWS (2*H)
#define PART (N*ROWS)
#define SINGLE(c) (((c)/(N*N)*4*N+((c)/N)%N)*ROWS+(c)%N)
#define SQ(x) ((x)*(x))

#define CURL_B(v,o) o[0]=(v[c+2*N3]-v[c+2*N3+jm]-v[c+N3]+v[c+N3+km])*IH; o[1]=(v[c]-v[c+km]-v[c+2*N3]+v[c+2*N3+im])*IH; \
  o[2]=(v[c+N3]-v[c+N3+im]-v[c]+v[c+jm])*IH;
kernel void curl(global const real *B, global real *v) { WHERE real t[3]; CURL_B(B,t) for(int d=0;d<3;d++) v[c+d*N3]=t[d]; }
kernel void curlS(global const real *B, global float *V) { WHERE real t[3]; CURL_B(B,t)
  for(int d=0;d<3;d++) V[SINGLE(c)+d*PART]=t[d]; }
/* Curl of v = (x, y, z), times h, through the face next to c spanned by two steps, and four times the average of G there. */
#define CX(c,j,k) (z[(c)+j]-z[c]-y[(c)+k]+y[c])
#define CY(c,k,i) (x[(c)+k]-x[c]-z[(c)+i]+z[c])
#define CZ(c,i,j) (y[(c)+i]-y[c]-x[(c)+j]+x[c])
/* s = [G v + a^2 curl(G curl v)]/g at cell c. The sums of G over a face share their pairs along an edge. */
#define TURNED(name, T, PLANE, ROW, NEXT) static inline void name(global const T *x, global const T *G, int c, T *s) { \
  CELL(PLANE,ROW) const T face=(T)(A2*IH*IH/4/GG), edge=(T)(.5/GG); \
  c=i*(PLANE)+j*(ROW)+k; x+=c; G+=c; c=0; global const T *y=x+(NEXT), *z=y+(NEXT); \
  T gi=G[0]+G[ip], gj=G[0]+G[jp], gk=G[0]+G[kp]; \
  T wx=(gk+(G[jp]+G[jp+kp]))*CX(c,jp,kp), wy=(gi+(G[kp]+G[kp+ip]))*CY(c,kp,ip), wz=(gj+(G[ip]+G[ip+jp]))*CZ(c,ip,jp); \
  s[0]=edge*gi*x[c]+face*(wz-wy-(gi+(G[jm]+G[jm+ip]))*CZ(c+jm,ip,-jm)+(gi+(G[km]+G[km+ip]))*CY(c+km,-km,ip)); \
  s[1]=edge*gj*y[c]+face*(wx-wz-(gj+(G[km]+G[km+jp]))*CX(c+km,jp,-km)+(gj+(G[im]+G[im+jp]))*CZ(c+im,-im,jp)); \
  s[2]=edge*gk*z[c]+face*(wy-wx-(gk+(G[im]+G[im+kp]))*CY(c+im,kp,-im)+(gk+(G[jm]+G[jm+kp]))*CX(c+jm,-jm,kp)); }
TURNED(turned, float, 4*PART, ROWS, PART)
TURNED(turned2, real, N*N, N, N3)
kernel void turn2(global const real *v, global const real *G, global real *s) { int c=get_global_id(0); if(c>=N3) return;
  real t[3]; turned2(v,G,c,t); for(int d=0;d<3;d++) s[c+d*N3]=t[d]; }
/* What B leaves of the momentum: Pi - B - curl s. */
static inline void remains(global const real *Pi, global const real *B, global const real *s, int c, float *o) { CELL(N*N,N)
  global const real *x=s, *y=s+N3, *z=s+2*N3; real t[3]={CX(c,jp,kp),CY(c,kp,ip),CZ(c,ip,jp)};
  for(int d=0;d<3;d++) o[d]=Pi[c+d*N3]-B[c+d*N3]-t[d]*IH; }
/* The same in double precision, and the largest number in a field. */
kernel void rest(global const real *Pi, global const real *B, global const real *s, global real *o) { WHERE
  global const real *x=s, *y=s+N3, *z=s+2*N3; real t[3]={CX(c,jp,kp),CY(c,kp,ip),CZ(c,ip,jp)};
  for(int d=0;d<3;d++) o[c+d*N3]=Pi[c+d*N3]-B[c+d*N3]-t[d]*IH; }
kernel void largest(global const real *x, volatile global int *top) { int c=get_global_id(0); if(c>=3*N3) return;
  float a=fabs(x[c]); int bits=as_int(isfinite(a)?a:INFINITY); atomic_max(top, bits); }

/* Add the correction to B. A large one comes as a potential, whose curl is taken in double precision. Then rounding gives B no
   divergence, which the loss would pass on to Pi and no later correction could take out again. */
kernel void add(global const float *V, global real *B, int potential) { int at=get_global_id(0), c=at; if(c>=N3) return;
  CELL(4*PART,ROWS) global const float *A=V+SINGLE(c); c=0;
  if(!potential) { for(int d=0;d<3;d++) B[at+d*N3]+=A[d*PART]; return; }
  B[at]+=IH*((real)A[2*PART+jp]-A[2*PART]-A[PART+kp]+A[PART]); B[at+N3]+=IH*((real)A[kp]-A[0]-A[2*PART+ip]+A[2*PART]);
  B[at+2*N3]+=IH*((real)A[PART+ip]-A[PART]-A[jp]+A[0]); }

/* F, G = F^beta and Y = beta G (dF/dq)/F/g at the vertices, from the polynomials of law_table(). top[0] collects the largest q,
   as float bits. */
#define POLY(T, c, t) (c[0]+(T)(t)*(c[1]+(T)(t)*(c[2]+(T)(t)*(c[3]+(T)(t)*(c[4]+(T)(t)*(c[5]+(T)(t)*(c[6]+(T)(t)*c[7])))))))
kernel void align(global const real *p, global const real *f, global const real *g, global const float *y,
                  global real *F, global real *G, global float *V, global float *Y, volatile global int *top) { WHERE
  global const real *u=p+N3, *w=p+2*N3;
  real x=1-(SQ(p[c])+SQ(p[c+im])+SQ(u[c])+SQ(u[c+jm])+SQ(w[c])+SQ(w[c+km]))/2; float q=1-x;
  int full=!(q<1), bits=as_int(!full?q:isfinite(q)?2.0f:4.0f); atomic_max(top, bits); if(full) x=1;
  int at=min(as_int((float)x), 0x3f7fffff)>>18, row=at-ROW0; real t=(x-as_float(at<<18|1<<17))*as_float(260-(at>>5)<<23);
  f+=8*row; g+=8*row; y+=8*row;
  real a=POLY(real,f,t), b=BETA==1?a:POLY(real,g,t); F[c]=a; if(BETA!=1) G[c]=b; V[SINGLE(c)+3*PART]=b; Y[c]=POLY(float,y,t); }

/* pull at the vertices = F - Y (energy of turning per unit G) */
kernel void pull(global const float *V, global const real *F, global const float *Y, global real *o) {
  int at=get_global_id(0), c=at; if(c>=N3) return;
  if(BETA==0) { o[c]=F[c]; return; }
  CELL(4*PART,ROWS) global const float *x=V+SINGLE(c), *y=x+PART, *z=y+PART; c=0;
  float T=(SQ(x[c])+SQ(x[c+im])+SQ(y[c])+SQ(y[c+jm])+SQ(z[c])+SQ(z[c+km]))/2;
  T+=(float)(A2*IH*IH/4)*(
     SQ(CX(c,jp,kp))+SQ(CX(c+jm,-jm,kp))+SQ(CX(c+km,jp,-km))+SQ(CX(c+jm+km,-jm,-km))
    +SQ(CY(c,kp,ip))+SQ(CY(c+km,-km,ip))+SQ(CY(c+im,kp,-im))+SQ(CY(c+km+im,-km,-im))
    +SQ(CZ(c,ip,jp))+SQ(CZ(c+im,-im,jp))+SQ(CZ(c+jm,ip,-jm))+SQ(CZ(c+im+jm,-im,-jm)));
  o[at]=F[at]-(real)(Y[at]*T); }

/* The rates dp/dt = curl B and dPi/dt = -curl(pull p) - sigma B, used at once for the next state of the step:
   (p, Pi) + dt rates, or at the last stage the end of the step, which the three states before it add up to. */
kernel void next(global const real *q, global const real *P, global const real *B, constant real *sigma, global real *p,
                 global real *Pi, global real *po, global real *Pio, global const real *p2, global const real *Pi2,
                 global const real *p3, global const real *Pi3, real dt, int last) { WHERE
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
kernel void hand(global real *p, global const real *change, real share) { int c=get_global_id(0); if(c<3*N3) p[c]+=share*change[c]; }
kernel void zero(global real *o) { int c=get_global_id(0); if(c<3*N3) o[c]=0; }

#define MUL(a,b) ((float2)((a).x*(b).x-(a).y*(b).y,(a).x*(b).y+(a).y*(b).x))
#define MULC(a,b) ((float2)((a).x*(b).x+(a).y*(b).y,(a).y*(b).x-(a).x*(b).y))
#define CONJ(a) ((float2)((a).x,-(a).y))
/* One Chebyshev step at one wave: b += keep (last change in b) + gain (what is left)/(average operator).
   *x, *y, *z hold what was left at first (step 1), or its curl (step 0), or the turning term of the present b. They become curl b, and after the last
   step b (last = 1) or the potential whose curl is b (2). D is the symbol of a difference up each axis. A difference down is
   -CONJ(D). b has no divergence, so two of its components give the third. Only those two are kept: not the one along the axis
   where D is largest, so that working it out never divides by a small number. The axes are taken in turn from there, as P, Q, R. */
static inline void chebyshev(float2 *x, float2 *y, float2 *z, int i, int at, constant float2 *D, global float2 *left,
                             global const float2 *b, global float2 *old, float mean, float keep, float gain, int step, int last) {
  int c=(i*2*N+at/H)*H+at%H, S=N*H; float2 I=D[i], J=D[at/H], K=D[at%H], r[3], t[3];
  float ii=dot(I,I), jj=dot(J,J), kk=dot(K,K), q=ii+jj+kk, over=q>0?1/q:0; gain/=1+mean*(q+(float)A2*q*q)/(float)GG;
  int a=ii>=jj&&ii>=kk?0:jj>=kk?1:2;
#define PICK(x,y,z) (a==0?(x):a==1?(y):(z))
  float2 P=PICK(I,J,K), Q=PICK(J,K,I), R=PICK(K,I,J), u=PICK(*x,*y,*z), v=PICK(*y,*z,*x), w=PICK(*z,*x,*y);
#define DOWNWARD(o,x,y,z) o[0]=MULC(y,R)-MULC(z,Q); o[1]=MULC(z,P)-MULC(x,R); o[2]=MULC(x,Q)-MULC(y,P);
  if(step==1) { DOWNWARD(t,u,v,w) u=t[0]; v=t[1]; w=t[2]; }
  if(step<2) { u*=over; v*=over; w*=over; }     /* curl curl/q leaves the part without divergence */
  t[1]=MUL(R,u)-MUL(P,w); t[2]=MUL(P,v)-MUL(Q,u);
  for(int d=1;d<3;d++, c+=S) {
    if(step<2) { left[c]=t[d]; r[d]=gain*t[d]; }
    else { float2 now=b[c]; r[d]=now+gain*(left[c]-now-t[d])+keep*(step>2?now-old[c]:now); }
    old[c]=r[d]; r[d]*=(last<2?1:over)/N3; }
  r[0]=MULC(MUL(Q,r[1])+MUL(R,r[2]),P)*(q>0?-1/dot(P,P):0);
  DOWNWARD(t,r[0],r[1],r[2]) u=last==1?r[0]:t[0]; v=last==1?r[1]:t[1]; w=last==1?r[2]:t[2];
  *x=PICK(u,w,v); *y=PICK(v,u,w); *z=PICK(w,v,u); }
"""


MISS = 1e-4         # warn when Runge-Kutta steps leave this much of the momentum. They are planned to leave a few 1e-6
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


def one_pass(n, r, m, sign, read, write, wait=""):
    """One pass of a transform of length n: butterfly `b` of n/r, of r numbers each, after passes that made up m. A transform
    back runs the same passes in reverse, so the last pass forward and the first one back hold the same numbers. `wait` goes
    between reading and writing, for when both use the same memory."""
    spread, packed = [f"b+{a*(n//r)}" for a in range(r)], [f"o+{d*m}" for d in range(r)]
    if sign > 0:
        spread, packed = packed, spread
    x = [f"t{next(names)}" for _ in range(r)]
    times = "MUL" if sign > 0 else "MULC"
    twiddle = lambda x: "".join(f"{x[a]}={times}({x[a]},tw[low*{a*(n//(m*r))}]);" for a in range(1, r) if m > 1)
    code, y = butterfly(x, sign)
    return (f"{{ int low=b%{m}, o=b/{m}*{m*r}+low; float2 {','.join(x)};\n    if(b<{n//r}) {{ "
            +"".join(f"{v}={read(at)};" for v, at in zip(x, spread))+f" }} {wait}\n    if(b<{n//r}) {{ "
            +(twiddle(x) if sign < 0 else "")+code+(twiddle(y) if sign > 0 else "")
            +"".join(write(at, v) for at, v in zip(packed, y))+" } }\n")


BARRIER = "barrier(CLK_LOCAL_MEM_FENCE);\n"


class Lines:
    """Writes kernels that transform along an axis. `sizes` has (number of work-groups, items in a group) for each.

    Items share the lines of their group and swap numbers through local memory. Lines that are not contiguous are taken
    a cache line's worth at a time."""

    def __init__(self, n):
        self.n, self.code, self.sizes, self.passes, m = n, "", {}, [], 1
        for r in split(n):
            self.passes.append((r, m))
            m *= r
        self.items = n//min(r for r, _ in self.passes)

    def kernel(self, name, args, count, body, parts=1, rows=False, enter=None, real=True):
        """`count` lines, `parts` numbers held for each place on them. With `enter`, code that works out o, a vector at cell c, a
        group holds all three components of its lines, which are pairs of rows if o is real."""
        n, items, many = self.n, self.items, 3 if enter else 1
        lines = next(w for w in (16, 8, 4, 2, 1) if w*many*items <= 256 and w*many*n*8*parts <= 32768)
        size = lines*many*items
        self.sizes[name] = -(-count//lines), size
        at = f"col*{n}+(at)" if rows else f"(at)*{lines}+col"
        place = f"b=me%{items}, col=me/{items}" if rows else f"b=me/{lines}, col=me%{lines}"
        self.code += f"""#undef AT\n#define AT(at) ({at})\nkernel void {name}({args}, constant float2 *tw) {{
  local float2 L[{parts*many*n*lines}]; int me=get_local_id(0), g=get_group_id(0), {place};
  int at=g*{lines}+col%{lines}, on=at<{count}; if(!on) at=0;\n"""
        if enter and real:
            self.code += f"""  for(int e=me;e<{2*lines*n};e+={size}) {{
    int r=e/N, k=e%N, c=g*{2*lines*n}+e; float o[3]={{0,0,0}}; if(c<N3) {{ {enter} }}
    for(int d=0;d<3;d++) ((local float *)L)[2*((d*{lines}+r/2)*N+k)+r%2]=o[d]; }}\n  """+BARRIER
        elif enter:
            self.code += f"""  for(int e=me;e<{lines*n};e+={size}) {{
    int c=g*{lines*n}+e; float2 o[3]={{0,0,0}}; if(c<{count*n}) {{ {enter} }} for(int d=0;d<3;d++) L[d*{lines*n}+e]=o[d]; }}\n  """+BARRIER
        self.code += body.replace("LINES", str(lines))+"}\n"

    def run(self, sign, read=None, write=None):
        """All the passes, from `read` to `write`, or in local memory."""
        local = lambda at: f"L[AT({at})]", lambda at, v: f"L[AT({at})]={v};"
        order, out = self.passes[::1 if sign < 0 else -1], ""
        for i, (r, m) in enumerate(order):
            get, put = i == 0 and read or local[0], i == len(order)-1 and write or local[1]
            out += (BARRIER if i else "")+one_pass(self.n, r, m, sign, get, put, BARRIER if (get, put) == local else "")
        return out

    def there_and_back(self, name, args, count, far, between):
        """Three components along an axis and back. `far(d, at)` is where component d lies, and between(names, index) works on
        the three of them at one place in the spectrum."""
        n, passes = self.n, self.passes
        outside = lambda d: (lambda at: far(d, at), lambda at, v: f"if(on) {far(d, at)}={v};")
        near = lambda d: (lambda at: f"L[AT({at}+{d*n})]", lambda at, v: f"L[AT({at}+{d*n})]={v};")
        def three(i, sign, get, put):
            r, m = passes[i]
            wait = BARRIER if get == put == near else ""
            return "".join(one_pass(n, r, m, sign, get(d)[0], put(d)[1], wait) for d in range(3))
        last = len(passes)-1
        r, m = passes[last]
        held = [[f"w{d}_{a}" for a in range(r)] for d in range(3)]
        kept = lambda d: (lambda at, x=iter(held[d]): next(x), lambda at, v, x=iter(held[d]): f"{next(x)}={v};")
        body = "".join(three(i, -1, near if i else outside, near)+BARRIER for i in range(last))
        body += "float2 "+",".join(sum(held, []))+";"+three(last, -1, near if last else outside, kept)
        body += f"if(on && b<{n//r}) {{ int o=b%{m}+b/{m}*{m*r};"+"".join(
            between([f"w{d}_{a}" for d in range(3)], f"o+{a*m}") for a in range(r))+"}\n"
        body += three(last, 1, kept, near if last else outside)
        body += "".join(BARRIER+three(i, 1, near, near if i else outside) for i in range(last-1, -1, -1))
        self.kernel(name, args, count, body, 3)


def line_kernels(n):
    """The kernels that transform real fields, and their sizes."""
    w = Lines(n)
    items, half = w.items, n//2+1
    for name, args, enter in (("begin", "global const real *Pi, global const real *B, global const real *s", "remains(Pi,B,s,c,o);"),
                              ("resume", "global const real *v", "for(int d=0;d<3;d++) o[d]=v[c+d*N3];"),
                              ("turn", "global const float *V", "turned(V,V+3*PART,c,o);")):
        # Row r of plane i goes to row r + (2i + component) n of the spectrum.
        w.kernel(name, args+", global float2 *X", (n*n+1)//2, w.run(-1)+f"""  {BARRIER}  int r1=2*at, r2=r1+1, two=r2<N*N;
  r1+=(r1/N*2+col/LINES)*N; r2+=(r2/N*2+col/LINES)*N;
  if(on) for(int k=b;k<H;k+={items}) {{ float2 s=L[AT(k)], t=L[AT(k?N-k:0)];
    X[r1*H+k]=(float2)(s.x+t.x,s.y-t.y)/2; if(two) X[r2*H+k]=(float2)(s.y+t.y,t.x-s.x)/2; }}\n""", rows=True, enter=enter)
    # The halves of the spectra of two real rows, x and y, put together as that of x + i y.
    w.code += """static inline float2 both(global const float2 *X, int r1, int r2, int two, int k) {
  int up=k>N/2; if(up) k=N-k; float2 x=X[r1*H+k], y=two?X[r2*H+k]:0;
  return up?(float2)(x.x+y.y,y.x-x.y):(float2)(x.x-y.y,x.y+y.x); }\n"""
    to = "V[(r{0}/(3*N)*4*N+r{0}%(3*N))*ROWS+{1}]={2};"
    store = lambda at, v: f"if(on) {{ {to.format(1, at, v+'.x')} if(two) {to.format(2, at, v+'.y')} }}"
    w.kernel("back", "global const float2 *X, global float *V", (3*n*n+1)//2, "  int r1=2*at, r2=r1+1, two=r2<3*N*N;\n"
             +w.run(1, lambda at: f"both(X,r1,r2,two,{at})", store), rows=True)
    for name, sign in (("acrossF", -1), ("acrossB", 1)):
        w.kernel(name, "global float2 *X", 3*n*half, "  X+=at/H*N*H+at%H;\n"+w.run(
            sign, lambda at: f"X[({at})*H]", lambda at, v: f"if(on) X[({at})*H]={v};"))
    # Along the first axis and back, with the Chebyshev step between.
    w.there_and_back("middle", "global float2 *X, constant float2 *D, global float2 *left, global const float2 *now, global float2 *old, "
                     "float mean, float keep, float gain, int step, int last", n*half, lambda d, at: f"X[(({at})*3+{d})*N*H+at]",
                     lambda x, i: f"chebyshev(&{x[0]},&{x[1]},&{x[2]},{i},at,D,left,now,old,mean,keep,gain,step,last);")
    return w.code, w.sizes


class HeavyGPU:
    """Carries the state of a Heavy on. Everything else (energy, starting state) stays with the CPU class."""

    def __init__(self, cpu, rounds=None):
        """With `rounds` given, every step is by Runge-Kutta with that many rounds in each inner solve."""
        ctx = get_gpu_context("float64")
        if ctx is None:
            raise RuntimeError("No graphics card with double precision")
        n = cpu.n
        self.cpu, self.ctx, self.n, self.n3, self.dt = cpu, ctx, n, n**3, cpu.dt
        self.queue = ctx.queue()
        self.fixed, self.stages, self.top, self.change = rounds, None, None, None
        lit = lambda x: f"({float(x)!r})"
        head = "".join(f"#define {k} {v}\n" for k, v in dict(
            N=n, IH=lit(1/cpu.h), A2=lit(cpu.a**2), GG=lit(cpu.g), BETA=lit(cpu.beta), ROW0=32*(127-OCTAVES)).items())
        lines, self.sizes = line_kernels(n)
        self.head = head
        self.program = ctx.get_program(f"torque {head}", head+SOURCE+lines, "float64")
        real, waves = 24*self.n3, 24*n*n*(n//2+1)
        # p, Pi: the start of the step. p1 to p3: its later stages. X, left, now, old: spectra. V: curl B in single precision.
        self.buffers = {k: ctx.empty(real) for k in ("p", "Pi", "p1", "Pi1", "p2", "Pi2", "p3", "Pi3", "B", "v", "s", "half", "whole", "change")}
        self.buffers |= {k: ctx.empty(waves if k == "X" else waves//3*2) for k in ("X", "left", "now", "old")}
        self.buffers |= {k: ctx.empty(real//3) for k in ("F", "pull")}
        self.buffers |= {"V": ctx.empty(waves//3*4), "Y": ctx.empty(real//6)}
        self.buffers["G"] = self.buffers["F"] if cpu.beta == 1 else ctx.empty(real//3)
        sigma = np.zeros((3, 3, n))         # the loss is a sum of one function of each coordinate
        for x, out in zip(cpu.sigma or (), sigma):
            for i in range(3):
                out[i] = x.movedim(i, 0)[:, 0, 0]-x[0, 0, 0]*2/3
        self.buffers["sigma"] = ctx.from_numpy(sigma)
        t, pair = np.exp(2j*np.pi*np.arange(n)/n), lambda z: ctx.from_numpy(np.stack([z.real, z.imag], -1).astype(np.float32))
        self.buffers["tw"], self.buffers["D"] = pair(t), pair((t-1)/cpu.h)
        self.buffers |= zip(("f", "g", "y"), map(ctx.from_numpy, law_table(cpu.law, cpu.beta, cpu.g)))
        self.buffers |= {k: ctx.from_numpy(np.zeros(1, np.int32)) for k in ("top", "rest", "size")}
        self.none = np.zeros(1, np.int32)
        self.kernels = {}

    def run(self, name, *args, items=None, program=None, sizes=None, single=False):
        """Each distinct call keeps its own kernel object, so only real numbers that have changed are passed again."""
        args = [self.buffers[a] if isinstance(a, str) else a for a in args]
        real = [a for a in args if isinstance(a, float)]
        key = program, name, *(a for a in args if not isinstance(a, float))
        k, last = self.kernels.get(key, (None, None))
        if real != last:
            new = k is None
            k = k or self.ctx.kernel(program or self.program, name)
            self.kernels[key] = k, real
            for i, a in enumerate(args):
                if isinstance(a, float):
                    (k.set_f32 if single or name == "middle" else k.set_f64)(i, a)
                elif new:
                    (k.set_i32 if isinstance(a, int) else k.set_buf)(i, a)
        groups, local = (sizes or self.sizes).get(name, (-(-(items or self.n3)//256), 256))
        k.launch_1d(self.queue, groups*local, local)

    def swap(self, a, b):
        self.buffers[a], self.buffers[b] = self.buffers[b], self.buffers[a]

    def correct(self, Pi, rounds, more=False):
        """Take what B leaves of the momentum Pi, in double precision, and bring B closer by some Chebyshev rounds in single.
        `more` says that another go follows, so that this one is large. With no Pi, the curl of what is left is already in v."""
        if Pi:
            self.run("curl", "B", "v")
            self.run("turn2", "v", "G", "s")
            self.run("begin", Pi, "B", "s", "X", "tw")
        else:
            self.run("resume", "v", "X", "tw")
        for i, (keep, gain) in enumerate(self.plan[:rounds], 1):
            if i > 1:
                self.run("back", "X", "V", "tw")
                self.run("turn", "V", "X", "tw")
            self.run("acrossF", "X", "tw")
            self.run("middle", "X", "D", "left", "now", "old", self.mean, keep, gain, i if Pi or i > 1 else 0, (1+more)*(i == rounds), "tw")
            self.swap("now", "old")
            self.run("acrossB", "X", "tw")
        self.run("back", "X", "V", "tw")
        self.run("add", "V", "B", int(more))

    def measure(self, Pi, spare):
        """Work out what B leaves of the momentum Pi, for missed(). Its curl is left in v."""
        for x, name in ((Pi, "size"), ("B", "rest")):
            self.run("curl", x, "v")
            if x == "B":
                self.run("turn2", "v", "G", "s")
                self.run("rest", Pi, "B", "s", spare)
                self.run("curl", spare, "v")
            self.run("largest", "v", name, items=3*self.n3)

    def missed(self):
        """The largest curl of what was left since the last time, as a share of that of the momentum itself."""
        rest, size = self.taken("rest"), self.taken("size")
        return rest/size if size else 0.

    def taken(self, name):
        """Read one of the largest numbers and set it back to nothing."""
        x = float(self.buffers[name].read(self.queue, np.empty(1, np.float32))[0])
        self.buffers[name].write(self.queue, self.none)
        return x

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

    def stage(self, i, dt):
        """Stage i of a step, from the state it starts at to the next one. The last one gives the largest |p|^2 of the four."""
        at = str(i or "")
        self.align("p"+at)
        top = self.most() if i == 3 else None
        if self.fresh:
            self.run("zero", "B", items=3*self.n3)
            self.correct("Pi"+at, min(2, len(self.plan)), more=True)
            self.fresh, self.steps = False, 0
        goes = self.rounds[i > 0 if self.steps else 2]
        self.guess(i)
        for j, rounds in enumerate(goes, 1):
            self.correct("Pi"+at, rounds, more=j < len(goes))
        if self.cpu.beta:
            self.run("curlS", "B", "V")
        self.run("pull", "V", "F", "Y", "pull")
        to = str(min(i+1, 3))
        self.run("next", "p"+at, "pull", "B", "sigma", "p", "Pi", "p"+to, "Pi"+to, "p1", "Pi1", "p2", "Pi2",
                 dt*(.5, .5, 1., 1/6)[i], int(i == 3))
        return top and top()

    def align(self, p):
        self.run("align", p, "f", "g", "y", "F", "G", "V", "Y", "top")

    def most(self):
        """Ask for the largest |p|^2 since the last time, or 4 where it is not a number. The answer is a function that waits
        for it, so that the card can be given more to do meanwhile. Always call it, or the card may write to memory that has been let go."""
        wait = self.buffers["top"].read_later(self.queue, np.zeros(1, np.float32))
        self.buffers["top"].write(self.queue, self.none, blocking=False)
        def answer(limit=1):
            top = float(wait()[0])
            if top >= limit:
                raise FloatingPointError("The pairs passed full alignment")
            return top
        return answer

    def tune(self, top):
        """Plan the inner solve. After the average operator is inverted what is left lies within 1 -/+ s for the
        largest G, so Chebyshev steps shrink the error by about c a round."""
        G = float(fa.stiffness(torch.tensor([min(1.1*top, .999)], dtype=torch.float64), self.cpu.law)[0])**self.cpu.beta
        self.mean = math.ceil(50+50*G)/100
        s = max((self.mean-1)/self.mean, 1e-3)
        c = (1-math.sqrt(1-s*s))/s
        # The first guess is good to about 1e-3 at the start of a step and 1e-2 within it, or 1e-1 with no history. One go in
        # single precision leaves at least about 1e-6 of the error, or 1e-7 mean^2 where G is very uneven. Where less is asked for,
        # the rounds are shared out over goes that each start from what is really left. Starting again costs a factor 2.
        # Within a step one more round makes up for the rounding in the last transform, about 1e-7 of the correction.
        self.rounds = []
        for x, more in ((5e-5, 0), (5e-6, 1), (5e-7, 0)):
            floor = max(1e-6, min(1e-7*self.mean**2, .1))
            goes = max(1, math.ceil(math.log(x)/math.log(floor))) if self.cpu.beta and not self.fixed else 2
            rounds = self.fixed or max(2, math.ceil(math.log(x/2**(goes-1))/math.log(c))+more) if self.cpu.beta else 2
            self.rounds.append([-(-rounds//goes)]*goes)
        self.plan, rho = [(0., 1.)], s
        for _ in range(max(map(max, self.rounds))-1):
            new = 1/(2/s-rho)
            self.plan.append((new*rho, 2*new/s))
            rho = new

    def advance(self, p, Pi, steps):
        if steps == 0:
            return p, Pi
        self.load(p, Pi)
        self.go(steps)
        return self.state()

    def load(self, p, Pi, fresh=True):
        """Put a state on the card. If it is not `fresh` but a small change to the one there, past intervals still help."""
        for k, x in (("p", p), ("Pi", Pi)):
            for i in range(3):
                self.buffers[k].write(self.queue, x[i].numpy(), offset=i*8*self.n3)
        self.top = None
        if self.stages and fresh:
            self.stages.forget()

    def state(self):
        out = np.empty((2, 3)+(self.n,)*3)
        for k, x in zip(("p", "Pi"), out):
            self.buffers[k].read(self.queue, x, blocking=False)
        self.ctx.finish(self.queue)
        self.highest()
        return tuple(list(torch.from_numpy(x)) for x in out)

    def highest(self):
        """The largest q now. Raises if p is not a number."""
        if self.top is None:
            self.align("p")
            self.top = self.most()(4)
        return self.top

    def go(self, steps):
        """Move p and Pi on by a number of solver steps."""
        if self.fixed is None:
            self.stages = self.stages or Stages(self)
            self.stages.go(steps)
        else:
            self.march(steps, self.dt)
        self.top = None

    def march(self, steps, dt):
        """Runge-Kutta steps."""
        self.top = None
        self.tune(self.highest())
        self.fresh = True       # solve once from scratch, which drops any divergence that rounding has left in B
        for _ in range(steps):
            top = [self.stage(i, dt) for i in range(4)][-1]
            self.measure("Pi3", "p1")
            self.tune(top)
        self.top = None
        left = self.missed()
        if not left < MISS:
            warnings.warn(f"Runge-Kutta steps of {dt:g} left {left:.0e} of the momentum unsolved", RuntimeWarning, stacklevel=2)

    def solved(self):
        """B now, solved closely from nothing."""
        self.tune(self.highest())
        self.align("p")
        self.run("zero", "B", items=3*self.n3)
        self.find("Pi", "p1")
        self.most()(math.inf)          # any alignment will do here
        return list(torch.from_numpy(self.buffers["B"].read(self.queue, np.empty((3,)+(self.n,)*3))))

    def find(self, Pi, spare, close=1e-9, enough=1e-7):
        """Correct B until next to nothing is left of the momentum Pi, or no less than before. The part of Pi with divergence, which
        only the edge makes, is dropped in double precision here, or it would keep single precision from getting that far."""
        last = math.inf
        while True:
            self.measure(Pi, spare)
            left = self.missed()
            if left <= close:
                return
            if not left < .5*last:
                break
            self.correct(None, len(self.plan), more=True)
            last = left
        if not left < enough:
            raise RuntimeError(f"The field was not found: {left:.0e} of the momentum is left")

    # Stages and handover.simulate() keep the state on the card between moves.

    def hand(self, change, share):
        """Add a share of a change {axis: field} to p. Returns the largest q after it."""
        if change is not self.change:
            self.change = change
            x = np.zeros((3,)+(self.n,)*3)
            for i, y in change.items():
                x[i] = y.numpy()
            self.buffers["change"].write(self.queue, x)
        self.run("hand", "p", "change", float(share), items=3*self.n3)
        self.top = None
        return self.highest()

    def roll(self, cells, axis):
        """Move the box on by whole cells."""
        for k in ("p", "Pi"):
            x = self.buffers[k].read(self.queue, np.empty((3,)+(self.n,)*3))
            self.buffers[k].write(self.queue, np.roll(x, -cells, axis+1))
        if self.stages:
            self.stages.gone[axis] += cells

    def follow(self, twin):
        """See Stages.follow()."""
        for x in (self, twin):
            x.stages = x.stages or Stages(x)
        self.stages.follow(twin.stages)
