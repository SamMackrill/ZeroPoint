"""Long time steps for gpu_torque.HeavyGPU: a whole interval, usually ten solver steps, is solved at once.

collocation.py has the equations. A sweep works out in double precision what B at the stages leaves of the last of them, and
takes it off by a few cheap rounds in single precision. So the inner solve and the steps in time converge at once. Three
things keep the sweeps down to about three:

  * The first guess is the mixture of past intervals whose starting states best make up this one. The equations are nearly
    linear in the light and in the charge's shaking, so the same mixture of their answers is nearly the answer. A charge
    handed on between intervals is part of the starting state, so it needs no special care.
  * The rounds solve the equations of the whole interval for a small change, with the pairs as stiff as they are midway. A
    small change b in B at the stages lines the pairs up by H A v, where v = curl b, and that pulls back on b:

        b + H A loss b + curl[(G v + a^2 curl(G curl v))/g + (H A)^2 (F v + p (dF/dq) dq)] = what is left,  dq = 2 p.v

    Mixing the stages so that A becomes its eigenvalues leaves separate complex fields, two of them for four stages. Each is
    solved by Chebyshev steps in Fourier space, as gpu_torque does for a single stage.
  * The sweeps stop at the accuracy that is worth having.
"""
from __future__ import annotations

import math
import weakref

import numpy as np

from sim.williamson_fleming import full_aether as fa
from sim.williamson_fleming.collocation import STAGES, Pace, Stuck, carry, cover, gauss, least

GROUPS, ITEMS = 128, 64     # for sums over the grid


def source(s, turns, back, n, slots, linear):
    """Kernels for s stages. `turns` mixes the stages into complex fields and `back` undoes that."""
    each = lambda form, sep="": sep.join(form.replace("#", str(j)) for j in range(s))
    lit = lambda x: f"({float(x)!r}f)"
    waves = len(turns)
    part = lambda row: "+".join(f"{lit(x)}*l{q}" for q, x in enumerate(row))
    mix = " ".join(f"Z[WAVE({a},i,j,k)+d*SHEET]=(float2)({part(row.real)},{part(row.imag)});" for a, row in enumerate(turns))
    lines = "\n    ".join
    # Sums over the stages by the weights A, and back from the complex fields to the stages.
    ahead = lines(f"P{i}[m]=b+{'+'.join(f'A[{i*s+j}]*v[{j}][d]' for j in range(s))};" for i in range(s))
    left = lines(f"P{i}[m]=b+{'+'.join(f'A[{i*s+j}]*r{j}' for j in range(s))}-B{i}[m]-t[{i}][d]*IH;" for i in range(s))
    curls = lines(f"{{ global const float2 *x=Z+WAVE({a},i,j,k), *y=x+SHEET, *z=y+SHEET;"
                  f" t[{a}][0]=WIDE(z,jp,y,kp); t[{a}][1]=WIDE(x,kp,z,ip); t[{a}][2]=WIDE(y,ip,x,jp); }}" for a in range(waves))
    taken = lines(f"B{q}[m]+=IH*({'+'.join(f'({x.real!r})*t[{a}][d].x-({x.imag!r})*t[{a}][d].y' for a, x in enumerate(row))});"
                  for q, row in enumerate(back.tolist()))
    mixed = lines(f"t[{3*i}+d]+={'+'.join(f'w[{i*s+j}]*a{j}' for j in range(s))};" for i in range(s))
    bends = lines(f"global const float2 *y{a}=Z+WAVE({a},i,j,k)+f*SHEET;"
                  f" float2 z{a}=(6*y{a}[0]-y{a}[ip]-y{a}[im]-y{a}[jp]-y{a}[jm]-y{a}[kp]-y{a}[km])*(float)(IH*IH);" for a in range(waves))
    squares = "+".join(f"SQ({'+'.join(f'{lit(x.real)}*z{a}.x-{lit(x.imag)}*z{a}.y' for a, x in enumerate(row))})" for row in back)
    stiffer = "" if linear else lines(
        ["float2 q=DQ(0,0,im,Im,jm,km);"]+[f"e[{d}]+=M[{at}]/2*(q+DQ({o}));" for d, (at, o) in enumerate((
            ("0", "ip,Ip,-ip,-Ip,jm,km"), ("SHEET", "jp,jp,im,Im,-jp,km"), ("2*SHEET", "kp,kp,im,Im,jm,-kp")))])
    return f"""
#define SLOTS {slots}
#define PAST {3*s+6}
#define THIN {4 if n % 4 == 0 else 1}
#define CUBE int c=get_global_id(0); if(c>=N3) return;
#define EACH CUBE for(int d=0;d<3;d++)
/* A complex vector field for each pair of stages: [waves*n][3][n][ROW]. The gap at the end of a row keeps neighbours from
   falling on the same place in the caches. */
#define ROW (N+2)
#define SHEET (N*ROW)
#define WAVE(a,i,j,k) ((((a)*N+(i))*3*N+(j))*ROW+(k))

/* p_i = p + H sum_j A_ij curl B_j at every stage, and v_i = curl B_i in single precision. */
kernel void spread(global const real *p, {each('global const real *B#, global real *P#, global float *V#, ')}
    constant double *A) {{ WHERE
  real v[{s}][3]; {each('{ CURL_B(B#,v[#]) } ')}
  for(int d=0;d<3;d++) {{ int m=c+d*N3; real b=p[m];
    {each('V#[SINGLE(c)+d*PART]=v[#][d]; ')}
    {ahead} }} }}
/* p and Pi at the end of the interval. */
kernel void finish(global real *p, global real *Pi, {each('global const real *B#, global const real *R#, ')}
    constant double *b) {{ WHERE
  real v[{s}][3]; {each('{ CURL_B(B#,v[#]) } ')}
  for(int d=0;d<3;d++) {{ int m=c+d*N3; p[m]+={each('b[#]*v[#][d]', '+')}; Pi[m]+={each('b[#]*R#[m]', '+')}; }} }}
/* dPi/dt = -curl(pull p) - sigma B */
kernel void rate(global const real *p, global const real *P, global const real *B, constant real *sigma, global real *o) {{ WHERE
  global const real *x=p+c, *y=x+N3, *z=y+N3; P+=c; real w[3];
  real fx=(P[0]+P[ip])*x[0], fy=(P[0]+P[jp])*y[0], fz=(P[0]+P[kp])*z[0];
  w[0]=(P[jp]+P[jp+kp])*z[jp]-fz-(P[kp]+P[jp+kp])*y[kp]+fy;
  w[1]=(P[kp]+P[ip+kp])*x[kp]-fx-(P[ip]+P[ip+kp])*z[ip]+fz;
  w[2]=(P[ip]+P[ip+jp])*y[ip]-fy-(P[jp]+P[ip+jp])*x[jp]+fx;
  for(int d=0;d<3;d++) {{ int m=c+d*N3; o[m]=-w[d]*IH/2-(sigma[3*d*N+i]+sigma[(3*d+1)*N+j]+sigma[(3*d+2)*N+k])*B[m]; }} }}
/* What B leaves of the momentum at the stages, Pi + H sum_j A_ij R_j - B_i - curl s_i. */
kernel void leftover(global const real *Pi,
    {each('global const real *R#, global const real *B#, global const real *S#, global real *P#, ')}constant double *A) {{ WHERE
  real t[{s}][3];
  {each('{ global const real *x=S#, *y=x+N3, *z=y+N3; t[#][0]=CX(c,jp,kp); t[#][1]=CY(c,kp,ip); t[#][2]=CZ(c,ip,jp); } ')}
  for(int d=0;d<3;d++) {{ int m=c+d*N3; real {each('r#=R#[m]', ', ')}, b=Pi[m];
    {left} }} }}
/* Its curl, as complex fields. The edge leaves a divergence in Pi that has no meaning but would soon drown the rest in single
   precision. */
kernel void whorl({each('global const real *P#, ')}global float2 *Z) {{ WHERE real t[{s}][3]; {each('{ CURL_B(P#,t[#]) } ')}
  for(int d=0;d<3;d++) {{ float {', '.join(f'l{i}=(float)t[{i}][d]' for i in range(s))};
    {mix} }} }}
/* p, G, F and dF/dq midway through the interval: [n][6][n][ROW]. */
#define MIDST(c) (((c)/(N*N)*6*N+((c)/N)%N)*ROW+(c)%N)
kernel void midst(global const real *P, global const real *O, global const real *f, global const real *g, global const float *y,
    global float *M) {{ WHERE real u[3], q=0;
  for(int d=0;d<3;d++) {{ int m=c+d*N3, b=d==0?im:d==1?jm:km; u[d]=(P[m]+O[m])/2; q+=(SQ(u[d])+SQ(P[m+b]+O[m+b])/4)/2; }}
  real x=q<1?1-q:1;
  int at=min(as_int((float)x), 0x3f7fffff)>>18, row=at-ROW0; real t=(x-as_float(at<<18|1<<17))*as_float(260-(at>>5)<<23);
  f+=8*row; g+=8*row; y+=8*row; c=MIDST(c); for(int d=0;d<3;d++) M[c+d*SHEET]=u[d];
  M[c+3*SHEET]=POLY(real,g,t); M[c+4*SHEET]=POLY(real,f,t); M[c+5*SHEET]=POLY(float,y,t); }}
#define AROUND int ip=UP(i)*3*SHEET, im=DN(i)*3*SHEET, jp=UP(j)*ROW, jm=DN(j)*ROW, kp=UP(k), km=DN(k);
/* A round works on one complex field: b, v = curl b, then the edge field e in the equation above, whose curl is taken last.
   `wave` holds w = H times the eigenvalue, and w^2. The offsets with a capital are for the midst. */
#define FIELD(X) int i=c/(N*N), j=(c/N)%N, k=c%N; AROUND \
  global const float2 *x=X+WAVE(0,i,j,k), *y=x+SHEET, *z=y+SHEET;
kernel void whirl(global const float2 *b, global float2 *v) {{ CUBE FIELD(b) v+=WAVE(0,i,j,k);
  v[0]=(z[0]-z[jm]-y[0]+y[km])*(float)IH; v[SHEET]=(x[0]-x[km]-z[0]+z[im])*(float)IH;
  v[2*SHEET]=(y[0]-y[im]-x[0]+x[jm])*(float)IH; }}
#define DQ(o,O,di,Di,dj,dk) (M[(O)+5*SHEET]*(M[O]*x[o]+M[(O)+(Di)]*x[(o)+(di)]+M[(O)+SHEET]*y[o]+M[(O)+(dj)+SHEET]*y[(o)+(dj)] \
  +M[(O)+2*SHEET]*z[o]+M[(O)+(dk)+2*SHEET]*z[(o)+(dk)]))
kernel void strain(global const float2 *v, global const float *M, constant float *wave, int a, global float2 *E) {{ CUBE FIELD(v)
  E+=WAVE(0,i,j,k); M+=MIDST(c); global const float *G=M+3*SHEET, *F=G+SHEET; int Ip=2*ip, Im=2*im;
  float2 o[3], ww=(float2)(wave[4*a+2],wave[4*a+3]);
  const float face=(float)(A2*IH*IH/4/GG), edge=(float)(.5/GG);
  float gi=G[0]+G[Ip], gj=G[0]+G[jp], gk=G[0]+G[kp];
  float2 wx=(gk+(G[jp]+G[jp+kp]))*CX(0,jp,kp), wy=(gi+(G[kp]+G[kp+Ip]))*CY(0,kp,ip), wz=(gj+(G[Ip]+G[Ip+jp]))*CZ(0,ip,jp);
  o[0]=edge*gi*x[0]+face*(wz-wy-(gi+(G[jm]+G[jm+Ip]))*CZ(jm,ip,-jm)+(gi+(G[km]+G[km+Ip]))*CY(km,-km,ip));
  o[1]=edge*gj*y[0]+face*(wx-wz-(gj+(G[km]+G[km+jp]))*CX(km,jp,-km)+(gj+(G[Im]+G[Im+jp]))*CZ(im,-im,jp));
  o[2]=edge*gk*z[0]+face*(wy-wx-(gk+(G[Im]+G[Im+kp]))*CY(im,kp,-im)+(gk+(G[jm]+G[jm+kp]))*CX(jm,-jm,kp));
  float2 e[3]={{(F[0]+F[Ip])/2*x[0],(F[0]+F[jp])/2*y[0],(F[0]+F[kp])/2*z[0]}};
  {stiffer}
  for(int d=0;d<3;d++) E[d*SHEET]=o[d]+MUL(ww,e[d]); }}
static inline void bent(global const float2 *E, global const float2 *b, constant float *wave, constant float *loss, int a, int c, float2 *o) {{
  FIELD(E) b+=WAVE(0,i,j,k); float2 w=(float2)(wave[4*a],wave[4*a+1]), t[3]={{CX(0,jp,kp),CY(0,kp,ip),CZ(0,ip,jp)}};
  for(int d=0;d<3;d++) o[d]=t[d]*(float)IH+(loss[3*d*N+i]+loss[(3*d+1)*N+j]+loss[(3*d+2)*N+k])*MUL(w,b[d*SHEET]); }}
#define RATIO(a,b) (MULC(a,b)/dot((b),(b)))
/* One Chebyshev step for a complex field, as chebyshev() has it. *x, *y, *z hold the curl of what was
   left at first (step 1) or all of the left side of the equation but b itself. They become the present b,
   or after the last step the potential whose curl is b. Step 0 only turns a field into the potential of its part without
   divergence. */
static inline void chebyshevZ(float2 *x, float2 *y, float2 *z, int i, int at, constant float2 *D, global float2 *left, global const float2 *b,
                              global float2 *old, constant float *wave, int a, float mean, float soak, float keep, float gain, int step, int last) {{
  int j=at/N, k=at%N, c=(i*2*N+j)*N+k; float2 I=D[i], J=D[j], K=D[k], r[3], t[3];
  float ii=dot(I,I), jj=dot(J,J), kk=dot(K,K), q=ii+jj+kk, over=q>0?1/q:0; wave+=4*a;
  float2 whole=(float2)(1+mean*(q+(float)A2*q*q)/(float)GG,0)+soak*(float2)(wave[0],wave[1])+mean*q*(float2)(wave[2],wave[3]);
  float2 part=RATIO(((float2)(gain,0)),whole);
  int m=ii>=jj&&ii>=kk?0:jj>=kk?1:2;
#undef PICK
#define PICK(x,y,z) (m==0?(x):m==1?(y):(z))
  float2 P=PICK(I,J,K), Q=PICK(J,K,I), R=PICK(K,I,J), u=PICK(*x,*y,*z), v=PICK(*y,*z,*x), w=PICK(*z,*x,*y);
  if(step!=1) {{ DOWNWARD(t,u,v,w) u=t[0]; v=t[1]; w=t[2]; }}
  if(step==0) {{ over/=N3; u*=over; v*=over; w*=over; *x=PICK(u,w,v); *y=PICK(v,u,w); *z=PICK(w,v,u); return; }}
  u*=over; v*=over; w*=over;
  t[1]=MUL(R,u)-MUL(P,w); t[2]=MUL(P,v)-MUL(Q,u);
  for(int d=1;d<3;d++, c+=N*N) {{
    if(step==1) {{ left[c]=t[d]; r[d]=MUL(part,t[d]); }}
    else {{ float2 now=b[c]; r[d]=now+MUL(part,(left[c]-now-t[d]))+keep*(step>2?now-old[c]:now); }}
    old[c]=r[d]; r[d]*=(last?over:1)/N3; }}
  r[0]=MULC(MUL(Q,r[1])+MUL(R,r[2]),P)*(q>0?-1/dot(P,P):0);
  if(last) {{ DOWNWARD(t,r[0],r[1],r[2]) for(int d=0;d<3;d++) r[d]=t[d]; }}
  *x=PICK(r[0],r[2],r[1]); *y=PICK(r[1],r[0],r[2]); *z=PICK(r[2],r[1],r[0]); }}
#define WIDE(z,j,y,k) (convert_double2(z[j])-convert_double2(z[0])-convert_double2(y[k])+convert_double2(y[0]))
/* B += the corrections, which come as potentials. Their curl is taken in double precision, so that rounding gives B no divergence.
   The loss would pass that on to Pi, and no later sweep could take it out again. */
kernel void improve(global const float2 *Z, {each('global real *B#', ', ')}) {{ CUBE
  int i=c/(N*N), j=(c/N)%N, k=c%N, ip=UP(i)*3*SHEET, jp=UP(j)*ROW, kp=UP(k); double2 t[{waves}][3];
    {curls}
  for(int d=0;d<3;d++) {{ int m=c+d*N3;
    {taken} }} }}
/* The past holds B at the stages of each interval, then p and Pi at its start. The box may have moved since, so each has its own
   offset. */
static inline int moved(int i, int j, int k, constant int *o) {{ return (((i+o[0])%N)*N+(j+o[1])%N)*N+(k+o[2])%N; }}
kernel void keepB({each('global const real *B#, ')}global float *past, int slot, global const float *twin, int other) {{
  global float *o=past+(ulong)slot*PAST*N3; global const float *t=twin+(ulong)max(other,0)*PAST*N3; EACH {{
  int i=c+d*N3; {each('o[i+#*3*N3]=(float)(other<0?B#[i]:B#[i]-t[i+#*3*N3]); ')}}} }}
kernel void keepP(global const real *p, global const real *Pi, global float *past, int slot, global const float *twin, int other) {{
  global float *o=past+((ulong)slot*PAST+{3*s})*N3; global const float *t=twin+((ulong)max(other,0)*PAST+{3*s})*N3; EACH {{
  int e=c+d*N3; o[e]=(float)(other<0?p[e]:p[e]-t[e]); o[e+3*N3]=(float)(other<0?Pi[e]:Pi[e]-t[e+3*N3]); }} }}
kernel void recall(global const float *past, constant double *share, constant int *offset, constant int *slot, int slots,
    global const float *twin, int other, global float2 *Z) {{
  CUBE int i=c/(N*N), j=(c/N)%N, k=c%N; double t[{3*s}]; for(int d=0;d<{3*s};d++) t[d]=0;
  for(int m=0;m<slots;m++) {{ global const float *x=past+(ulong)slot[m]*PAST*N3+moved(i,j,k,offset+3*m); constant double *w=share+m*{s*s};
    for(int d=0;d<3;d++) {{ {each('float a#=x[(d+#*3)*N3]; ')}
    {mixed} }} }}
  global const float *u=twin+(ulong)max(other,0)*PAST*N3;
  for(int d=0;d<3;d++) {{ float {', '.join(f'l{i}=other<0?t[{3*i}+d]:t[{3*i}+d]+u[c+(d+{3*i})*N3]' for i in range(s))};
    {mix} }} }}
/* The largest change of log(1 - q) between two stages. */
kernel void swing(global const real *p, global const real *o, global int *most) {{ WHERE real a=0, b=0;
  for(int d=0;d<3;d++) {{ int m=c+d*N3, e=d==0?im:d==1?jm:km; a+=(SQ(p[m])+SQ(p[m+e]))/2; b+=(SQ(o[m])+SQ(o[m+e]))/2; }}
  atomic_max(most, a<1 && b<1 ? as_int(fabs(log((float)((1-a)/(1-b))))) : as_int(1e9f)); }}
/* Dot products of one slot of the past with several, over a quarter of the rows. The rows stay put when the box moves. */
#define TOTAL(...) local double L[{ITEMS}*SLOTS]; int g=get_group_id(0), me=get_local_id(0), part=N3/THIN; \\
  int from=(int)((long)fields*part*g/{GROUPS}), to=(int)((long)fields*part*(g+1)/{GROUPS}); \\
  double t[SLOTS]; for(int m=0;m<slots;m++) t[m]=0; \\
  for(int e=from+me;e<to;e+={ITEMS}) {{ int f=e/part, r=e%part, k=r%N, row=r/N; \\
    int i=row/(N/THIN), j=(row%(N/THIN))*THIN+i%THIN; __VA_ARGS__ }} \\
  for(int m=0;m<slots;m++) L[me*SLOTS+m]=t[m]; \\
  barrier(CLK_LOCAL_MEM_FENCE); \\
  if(me<slots) {{ double s=0; for(int a=0;a<{ITEMS};a++) s+=L[a*SLOTS+me]; out[g*slots+me]=THIN*s; }}
kernel void dots(global const float *x, int slot, constant int *other, constant int *offset, int slots, int first, int fields,
    global double *out) {{
  global const float *base=x+((ulong)slot*PAST+first)*N3;
  TOTAL(double y=base[(ulong)f*N3+moved(i,j,k,offset)];
    for(int m=0;m<slots;m++) t[m]+=y*x[((ulong)other[m]*PAST+first+f)*N3+moved(i,j,k,offset+3*m+3)];) }}
/* The size, squared, of curl B at the stages, and of the change to it, from its potential. B itself would hardly show what is
   wrong in short waves. */
#define TOTALS(FIELDS, ...) const int slots=1, fields=FIELDS; TOTAL(__VA_ARGS__)
kernel void speed({each('global const float *V#, ')}global double *out) {{ TOTALS(3, int c=(i*4*N+j)*ROWS+k+f*PART; t[0]+={each('SQ(V#[c])', '+')};) }}
kernel void gauge(global const float2 *Z, global double *out) {{ TOTALS(3, AROUND
    {bends}
    t[0]+={squares};) }}
"""


def transforms(n):
    """The kernels that transform one complex field, and their sizes."""
    from sim.williamson_fleming.gpu_torque import Lines
    w, rows = Lines(n), 3*n*n
    get, put = lambda at: f"Z[at*ROW+{at}]", lambda at, v: f"if(on) X[at*ROW+{at}]={v};"
    for name, sign, shift in (("rowsF", -1, "Z"), ("rowsB", 1, "X")):       # one end of each holds all the fields
        w.kernel(name, "global const float2 *Z, global float2 *X, int a", rows,
                 f"  {shift}+=a*{3*n}*SHEET;\n"+w.run(sign, get, put), rows=True)
    w.kernel("bend", "global const float2 *E, global const float2 *Y, constant float *wave, constant float *loss, int a, "
             "global float2 *X", n*n,
             "  int to=(at/N*3+col/LINES)*N+at%N;\n"+w.run(-1, None, lambda at, v: f"if(on) X[to*ROW+{at}]={v};"),
             rows=True, enter="bent(E,Y,wave,loss,a,c,o);", real=False)
    for name, sign in (("columnsF", -1), ("columnsB", 1)):
        w.kernel(name, "global float2 *X", rows, "  X+=at/N*N*ROW+at%N;\n"+w.run(
            sign, lambda at: f"X[({at})*ROW]", lambda at, v: f"if(on) X[({at})*ROW]={v};"))
    w.there_and_back("core", "global float2 *X, constant float2 *D, global float2 *left, global const float2 *now, global float2 *old, "
                     "constant float *wave, int a, float mean, float soak, float keep, float gain, int step, int last", n*n,
                     lambda d, at: f"X[WAVE(0,{at},at/N,at%N)+{d}*SHEET]",
                     lambda x, i: f"chebyshevZ(&{x[0]},&{x[1]},&{x[2]},{i},at,D,left,now,old,wave,a,mean,soak,keep,gain,step,last);")
    return w.code, w.sizes


def ramps(cpu):
    """The loss of the absorbing edge for each component of B, as a sum of one function of each coordinate."""
    n = cpu.n
    if cpu.sigma is None:
        return np.zeros((3, 3, n))
    m = n//2        # there is none midway along an axis
    return np.array([[y[:, m, m], y[m, :, m], y[m, m, :]] for y in (x.expand(n, n, n).numpy() for x in cpu.sigma)])


class Room(dict):
    """Working space that every solver of one size can use in turn."""


ROOMS = weakref.WeakValueDictionary()


class Stages:
    """Carries p and Pi of one HeavyGPU over whole intervals."""

    def __init__(self, gpu, s=STAGES, keep=16, sweeps=9, tolerance=1e-7, most=5, log=None, copies=2):
        """`keep` past intervals serve for guesses, or fewer if the card is too small for the past of this many copies. `tolerance`
        is for solver steps of 0.01 and falls with them as their error does."""
        space = .75*gpu.ctx.vram_bytes/gpu.n3-500*copies-800        # bytes a cell for the past
        keep = max(3, min(keep, int(space/(4*copies*(3*s+6)))-1))
        self.gpu, self.s, self.keep, self.sweeps, self.most, self.log = gpu, s, keep, sweeps, most, log
        self.give_up = .3       # an interval is too long if a sweep leaves more than this much of what the last one found
        self.tolerance = max(1e-9, tolerance*(gpu.dt/.01)**4)
        self.c, self.b, self.A = gauss(s)
        l, V = np.linalg.eig(self.A.astype(complex))
        U = np.linalg.inv(V)
        pick = [i for i in range(s) if l[i].imag > -1e-12]        # the others are mirror images of these
        self.l, waves, n, n3, ctx = l[pick], len(pick), gpu.n, gpu.n3, gpu.ctx
        from sim.williamson_fleming.gpu_torque import SOURCE, law_table
        lines, self.sizes = transforms(n)
        text = source(s, U[pick], V[:, pick]*np.where(abs(l[pick].imag) < 1e-12, 1, 2), n, keep+1, gpu.cpu.law == "plain")
        self.program = ctx.get_program(f"stages {s} {keep} {gpu.cpu.law} {gpu.head}", gpu.head+SOURCE+text+lines, "float64")
        half, wide = 16*n*n*(n//2+1), 24*n*n*(n+2)
        room = ROOMS.get((id(ctx), n, s))
        if room is None:
            ROOMS[id(ctx), n, s] = room = Room({f"{name}{i}": ctx.empty(24*n3) for name in "BRPS" for i in range(s)})
            room |= {f"V{i}": ctx.empty(2*half) for i in range(s)}
            room |= {"Z": ctx.empty(waves*wide)} | {name: ctx.empty(wide) for name in ("M", "X", "curl", "E")}
            room |= {name: ctx.empty(16*n3) for name in ("first", "now", "old")}
        self.room = room
        gpu.buffers |= room
        gpu.buffers |= {k: ctx.empty(v) for k, v in dict(
            past=4*(3*s+6)*(keep+1)*n3, A=8*s*s, end=8*s, wave=16*waves, share=8*s*s*(keep+1), slot=4*(keep+1), offset=12*(keep+2),
            out=8*GROUPS*(keep+1), most=4).items()}
        loss = ramps(gpu.cpu)
        gpu.buffers["loss"], self.soak = ctx.from_numpy(loss.astype(np.float32)), float(loss.max(-1).sum(-1).max())/4
        gpu.buffers["slope"] = ctx.from_numpy(law_table(gpu.cpu.law, 1., 1.)[2])
        self.gram = np.zeros((keep+1,)*2)
        self.twin, self.leader, self.other, gpu.buffers["twin"] = None, None, -1, gpu.buffers["past"]
        self.rounds = self.intervals = self.evaluations = self.short = 0
        self.forget()

    def forget(self):
        """Start afresh from another state."""
        self.gone, self.time, self.parts, self.pace = np.zeros(3, int), 0., 1, Pace(self.gpu.cpu)
        self.past, self.size, self.top = [], 0., 0.

    def follow(self, twin):
        """This is the same as `twin` but for some light, and always moves on after it. Then the guess is the twin's answer
        plus light from its own past, and the twin need be no more exact than the light is."""
        self.twin, twin.leader, self.gpu.buffers["twin"] = twin, self, twin.gpu.buffers["past"]

    def run(self, name, *args, **more):
        """HeavyGPU.run, for this program's own kernels."""
        self.gpu.run(name, *args, program=self.program, sizes=self.sizes, single=True, **more)

    def write(self, name, x):
        self.gpu.buffers[name].write(self.gpu.queue, np.ascontiguousarray(x))

    def names(self, *kinds):
        return [f"{x}{i}" for i in range(self.s) for x in kinds]

    def total(self, name, *args, slots=1):
        """Run a kernel that adds up over the grid."""
        g = self.gpu
        g.run(name, *args, "out", program=self.program, sizes={name: (GROUPS, ITEMS)})
        return g.buffers["out"].read(g.queue, np.empty((GROUPS, slots))).sum(0)

    def flow(self, last=False):
        """From B at the stages: the state there, how fast Pi changes and, but for the last time, the turning term of the momentum."""
        g = self.gpu
        self.run("spread", "p", *self.names("B", "P", "V"), "A")
        for i in range(self.s):
            g.run("align", f"P{i}", "f", "g", "y", "F", "G", f"V{i}", "Y", "top")
            g.run("pull", f"V{i}", "F", "Y", "pull")
            self.run("rate", f"P{i}", "pull", f"B{i}", "sigma", f"R{i}")
            if not last:
                g.run("curl", f"B{i}", "v")
                g.run("turn2", "v", "G", f"S{i}")
        self.evaluations += self.s

    def correct(self, first):
        """Take what B leaves of the momentum at the stages and take it off. Returns the size of the change to curl B."""
        run, g = self.run, self.gpu
        if first:
            run("midst", f"P{self.s//2-1}", f"P{self.s//2}", "f", "g", "slope", "M")
        run("leftover", "Pi", *self.names("R", "B", "S", "P"), "A")
        run("whorl", *self.names("P"), "Z")
        for a in range(len(self.l)):
            run("rowsF", "Z", "X", a, "tw")
            for i, (keep, gain) in enumerate(self.plan, 1):
                if i > 1:
                    run("rowsB", "X", "X", 0, "tw")
                    run("whirl", "X", "curl")
                    run("strain", "curl", "M", "wave", a, "E")
                    run("bend", "E", "X", "wave", "loss", a, "X", "tw")
                run("columnsF", "X", "tw")
                run("core", "X", "D", "first", "now", "old", "wave", a, self.mean, self.soak, keep, gain, i, int(i == len(self.plan)),
                    "tw")
                g.swap("now", "old")
                run("columnsB", "X", "tw")
            run("rowsB", "X", "Z", a, "tw")
        run("improve", "Z", *self.names("B"))
        self.rounds += self.s*len(self.plan)
        return math.sqrt(self.total("gauge", "Z")[0])

    def tune(self, H):
        """Plan the rounds. See HeavyGPU.tune()."""
        G = float(fa.stiffness(np.array([min(1.02*self.top, .999)]), self.gpu.cpu.law)[0])
        self.mean = math.ceil(50+50*G)/100
        s = max((self.mean-1)/self.mean, .3)      # the loss in the edge needs that much too
        c = (1-math.sqrt(1-s*s))/s
        self.plan, rho = [(0., 1.)], s
        for _ in range(min(self.most, math.ceil(math.log(.001)/math.log(c)))-1):
            new = 1/(2/s-rho)
            self.plan.append((new*rho, 2*new/s))
            rho = new
        w = H*self.l
        self.write("wave", np.stack([w.real, w.imag, (w*w).real, (w*w).imag], -1).astype(np.float32))

    def fit(self, H, new):
        """[(past interval, share)] that together start where this one does, and how much of the start they miss."""
        self.run("keepP", "p", "Pi", "past", new, "twin", self.other)
        # Take the products with every interval kept, also those that are no use here. A later one may use two of them together.
        slots = [q["slot"] for q in self.past]+[new]
        self.write("slot", np.array(slots, np.int32))
        self.write("offset", (-np.array([self.gone, *(q["gone"] for q in self.past), self.gone]) % self.gpu.n).astype(np.int32))
        M, m = self.gram, len(slots)
        M[new, slots] = M[slots, new] = self.total("dots", "past", new, "slot", "offset", m, 3*self.s, 6, slots=m)
        use = [q for q in self.past if q["H"] > .99*H and q["whole"] == (self.other < 0)]
        slots = [q["slot"] for q in use]+[new]
        if not use:
            return [], 1.
        base, rest, new = slots[-2:-1], slots[:-2], slots[-1:]
        if self.other >= 0:     # the light alone, which grows in proportion
            N, y = M[np.ix_(slots[:-1], slots[:-1])], M[slots[:-1], new[0]]
            share = least(N, y, 1e-10)
            return list(zip(use, share)), math.sqrt(max(0., 1+(share@N@share-2*share@y)/max(M[new[0], new[0]], 1e-300)))
        # Differences from the latest interval, so that the shares add up to one.
        less = lambda a, b: M[np.ix_(a, b)]-M[np.ix_(a, base)]-M[np.ix_(base, b)]+M[np.ix_(base, base)]
        whole, share, left = less(new, new)[0, 0], np.zeros(0), 1.
        if rest:
            N, y = less(rest, rest), less(rest, new)[:, 0]
            share = least(N, y, 1e-10)
            left = math.sqrt(max(0., 1+(share@N@share-2*share@y)/max(whole, 1e-300)))
        return list(zip(use, [*share, 1-share.sum()])), left

    def guess(self, mixture, H):
        """A first guess at B: a mixture of past intervals, on top of the twin's answer if there is one.

        The past is kept in single precision, so the mixture has some divergence, more of it the larger the shares. The sweeps
        cannot see that. Left in, it would be kept for the next guess and grow, and the loss would pass it on to Pi. So only a
        potential of the rest is used, like that of a correction."""
        for x in self.names("B"):
            self.gpu.run("zero", x, items=3*self.gpu.n3)
        if not mixture and self.other < 0:
            return
        same = lambda q: abs(q["H"]-H) < 1e-9
        if mixture:
            self.write("share", np.array([w*(np.eye(self.s) if same(q) else carry(self.c*q["H"], self.c*H)) for q, w in mixture]))
            self.write("offset", np.array([(self.gone-q["gone"]) % self.gpu.n for q, _ in mixture], np.int32))
            self.write("slot", np.array([q["slot"] for q, _ in mixture], np.int32))
        self.run("recall", "past", "share", "offset", "slot", len(mixture), "twin", self.other, "Z")
        for a in range(len(self.l)):
            self.run("rowsF", "Z", "X", a, "tw")
            self.run("columnsF", "X", "tw")
            self.run("core", "X", "D", "first", "now", "old", "wave", a, 0., 0., 0., 0., 0, 1, "tw")
            self.run("columnsB", "X", "tw")
            self.run("rowsB", "X", "Z", a, "tw")
        self.run("improve", "Z", *self.names("B"))

    def go(self, steps):
        """Move p and Pi on by a number of solver steps, in as few intervals as is safe."""
        dt, self.top = self.gpu.dt, self.gpu.highest()
        if self.leader:         # both have to take the same intervals
            self.top = max(self.top, self.leader.gpu.highest())
        self.parts = self.twin.parts if self.twin else max(x.pace.parts(self.top, steps) for x in (self, self.leader) if x)
        cover(steps, self.parts, lambda m: self.interval(m*dt), lambda m: self.march(m*dt))

    def march(self, H):
        self.gpu.march(1, H)
        self.time += H
        self.short += 1

    def highest(self):
        """The largest q at the stages just worked out."""
        try:
            return self.gpu.most()()
        except FloatingPointError:
            raise Stuck from None

    def interval(self, H):
        """Solve one interval and move p and Pi to its end. Raises Stuck, with both as they were, if it is too long."""
        g, s = self.gpu, self.s
        new = min(set(range(self.keep+1))-{q["slot"] for q in self.past})
        self.other = -1
        if self.twin is not None:
            same = lambda q: abs(q["at"]-self.time)+abs(q["H"]-H) < 1e-7 and (q["gone"] == self.gone).all()
            self.other = next((q["slot"] for q in self.twin.past if same(q)), -1)
        mixture, misfit = self.fit(H, new)
        self.guess(mixture, H)
        self.write("A", H*self.A)
        self.write("end", H*self.b)
        self.tune(H)
        # What to measure a correction by when nearly all is still.
        floor, left = max(1e-6*math.sqrt(self.gram[new, new]), self.leader.size if self.leader else 0.), []
        for k in range(self.sweeps):
            self.flow()
            left.append(self.correct(k == 0))
            self.top = max(self.top, self.highest())
            if not math.isfinite(left[k]) or k > 1 and left[k] > self.give_up*left[k-1]:
                if self.log is not None:
                    self.log.append(("stuck", H, left))
                raise Stuck
            size = max(floor, self.size, left[0])
            # The next sweep would find about this much. Later sweeps gain less than the first, so don't count on too much.
            if left[k]*max(.05, left[k]/left[k-1] if k and left[k-1] else 0) <= self.tolerance*size:
                break
        else:
            raise Stuck
        self.flow(last=True)
        self.top = max(self.top, self.highest())
        self.write("most", np.zeros(1, np.int32))
        self.run("swing", "P0", f"P{s-1}", "most")
        self.pace.check(float(g.buffers["most"].read(g.queue, np.empty(1, np.float32))[0]), H)
        self.run("finish", "p", "Pi", *self.names("B", "R"), "end")
        # Put this interval in the place that was free, and free the oldest.
        self.run("keepB", *self.names("B"), "past", new, "twin", self.other)
        self.size = math.sqrt(self.total("speed", *self.names("V"))[0])
        self.past = self.past[-(self.keep-1):]+[dict(slot=new, H=H, gone=self.gone.copy(), at=self.time, whole=self.other < 0)]
        self.time += H
        self.intervals += 1
        if self.log is not None:
            self.log.append((H, misfit, [x/size if size else 0. for x in left]))
