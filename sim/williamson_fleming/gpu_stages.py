"""Long time steps for gpu_torque.HeavyGPU: a whole interval, usually ten solver steps, is solved at once.

collocation.py has the equations. A sweep works out what is left of the last of them at every stage and takes it off with one
Fourier solve a stage, so the inner solve and the steps in time converge at once. Four things keep the sweeps few:

  * The first guess is the mixture of past intervals whose starting states best make up this one. The equations are nearly
    linear in the light and in the charge's shaking, so the same mixture of their answers is nearly the answer. A charge
    handed on between intervals is part of the starting state, so it needs no special care.
  * The Fourier solve knows the waves of open space over the whole interval, how stiff the pairs are close to the charge, and
    the edge that absorbs. The stages are mixed so that the interval's matrix is diagonal, which also packs them into fewer
    transforms.
  * Each sweep is combined with the earlier ones so as to leave least (Anderson's method).
  * The sweeps stop at the accuracy that is worth having.
"""
from __future__ import annotations

import math
import weakref

import numpy as np

from sim.williamson_fleming import full_aether as fa
from sim.williamson_fleming.collocation import STAGES, Pace, Stuck, carry, cover, gauss, least, mixed

GROUPS, ITEMS = 128, 64     # for sums over the grid


def source(s, turns, back, n, slots):
    """Kernels for s stages. `turns` mixes the stages into complex fields and `back` undoes that."""
    each = lambda form, sep="": sep.join(form.replace("#", str(j)) for j in range(s))
    lit = lambda x: f"({float(x)!r}f)"
    total = lambda form: "+".join(form)
    braid = "".join(f"    Z[c+{3*a}*N3+d*N3]=(float2)({total(f'{lit(x.real)}*r{j}' for j, x in enumerate(row))},"
                    f"{total(f'{lit(x.imag)}*r{j}' for j, x in enumerate(row))});\n" for a, row in enumerate(turns))
    unbraid = "".join(f"    o[i+{3*j}*N3]={total(f'{lit(x.real)}*z[{a}].x-{lit(x.imag)}*z[{a}].y' for a, x in enumerate(row))};\n"
                      for j, row in enumerate(back))
    waves = len(turns)
    return f"""
#define SLOTS {slots}
#define PAST {3*s+6}
#define THIN {4 if n % 4 == 0 else 1}
#define VECF(name) global const float *name##y=name+N3, *name##z=name+2*N3;
#define EACH int c=get_global_id(0); if(c>=N3) return; for(int d=0;d<3;d++)
/* x_i = x + sum_j A_ij v_j for every stage. */
kernel void spread(global const real *x, {each('global const real *v#, ')}{each('global real *o#, ')}constant double *A) {{ EACH {{
  int i=c+d*N3; real {each('a#=v#[i]', ', ')}, b=x[i];
  {''.join(f"o{i}[i]=b+{total(f'A[{i*s+j}]*a{j}' for j in range(s))}; " for i in range(s))} }} }}
/* x += sum_j b_j v_j */
kernel void finish(global real *x, {each('global const real *v#, ')}constant double *b) {{ EACH {{
  int i=c+d*N3; x[i]+={each('b[#]*v#[i]', '+')}; }} }}
/* What is left at the stages to complex fields, and back to one correction for each stage. */
kernel void braid({each('global const real *x#, ')}global float2 *Z) {{ EACH {{
    {each('float r#=(float)x#[c+d*N3]; ')}
{braid} }} }}
/* The inverse for open space, N0 = 1/(1 + turn + l^2 q), is mended close to the charge and in the edge that absorbs. Where the
   pairs are stiff it is N0 - S near(x) S, with S^2 = N0 - N1 and N1 the inverse for the stiffest place. The place comes in between
   the two halves because the stiffness does too: it stands between the curls. In the edge it is N0 + soak(x) (N2 - N0). */
#define TIMES(a,b) ((float2)((a).x*(b).x-(a).y*(b).y,(a).x*(b).y+(a).y*(b).x))
#define RATIO(a,b) ((float2)((a).x*(b).x+(a).y*(b).y,(a).y*(b).x-(a).x*(b).y)/dot((b),(b)))
#define ONE ((float2)(1,0))
static inline float2 root(float2 z) {{ float r=length(z), x=sqrt(max((r+z.x)/2,0.0f)), y=sqrt(max((r-z.x)/2,0.0f)); return (float2)(x,z.y<0?-y:y); }}
static inline void inverses(global const real *K, int c, constant double *w, int a, float *q, float2 *inv) {{
  int i=c/(N*N), j=(c/N)%N, k=c%N; *q=(float)(K[i]+K[j]+K[k]); float turn=(float)((*q+A2**q**q)/GG);
  for(int m=0;m<3;m++) {{ constant double *u=w+m*{1+4*waves};
    inv[m]=RATIO(ONE,((float2)(1+(float)u[0]*turn+(float)u[4*a+1]**q+(float)u[4*a+3],(float)u[4*a+2]**q+(float)u[4*a+4]))); }} }}
kernel void halfway(global float2 *Z, global float2 *Y, global const real *K, constant double *inner) {{ int c=get_global_id(0); if(c>=N3) return;
  for(int a=0;a<{waves};a++) {{ float q; float2 V[3]; inverses(K,c,inner,a,&q,V); float2 S=root(V[0]-V[1]);
    for(int d=0;d<3;d++) {{ int e=c+(3*a+d)*N3; float2 z=c==0?0:Z[e]/(q*(float)N3); Z[e]=z; Y[e]=TIMES(S,z); }} }} }}
kernel void middle(global float2 *Y, global const real *G, double most) {{ int c=get_global_id(0); if(c>=N3) return; int i=c/(N*N), j=(c/N)%N, k=c%N;
  real f[3]; face(G,i,j,k,f); for(int d=0;d<3;d++) {{ float near=most>1.001?(float)((1-1/f[d])/(1-1/most)):0;
    for(int a=0;a<{waves};a++) Y[c+(3*a+d)*N3]*=near/(float)N3; }} }}
kernel void siftC(global float2 *Z, global const float2 *Y, global const real *K, constant double *inner) {{ int c=get_global_id(0); if(c>=N3) return;
  for(int a=0;a<{waves};a++) {{ float q; float2 V[3]; inverses(K,c,inner,a,&q,V); float2 S=root(V[0]-V[1]); q=c==0?0:1/q;
    for(int d=0;d<3;d++) {{ int e=c+(3*a+d)*N3; float2 z=Z[e]; Z[e]=q*(TIMES(V[0],z)-TIMES(S,Y[e])); Z[e+{3*waves}*N3]=q*TIMES(V[2]-V[0],z); }} }} }}
kernel void unbraid(global const float2 *Z, global const float *loss, constant double *edge, global float *o) {{ WHERE
  float2 y[{waves}][3]; for(int a=0;a<{waves};a++) {{ float2 t[2][3]; for(int m=0;m<2;m++) {{ global const float2 *v=Z+3*(a+{waves}*m)*N3, *vy=v+N3, *vz=vy+N3;
      t[m][0]=vz[c]-vz[jm]-vy[c]+vy[km]; t[m][1]=v[c]-v[km]-vz[c]+vz[im]; t[m][2]=vy[c]-vy[im]-v[c]+v[jm]; }}
    for(int d=0;d<3;d++) {{ float2 s=(float2)((float)edge[2*a],(float)edge[2*a+1])*loss[c+d*N3]; s=RATIO(s,(ONE+s));
      s=TIMES(s,(float2)((float)edge[2*a+{2*waves}],(float)edge[2*a+1+{2*waves}])); y[a][d]=(t[0][d]+TIMES(s,t[1][d]))*(float)IH; }} }}
  for(int d=0;d<3;d++) {{ int i=c+d*N3; float2 z[{waves}]; for(int a=0;a<{waves};a++) z[a]=y[a][d];
{unbraid} }} }}
/* The correction is a curl, so it has no divergence whatever the blend. */
kernel void whirl(global const float *y, global float *all, int slot) {{ WHERE global float *o=all+(ulong)slot*{3*s}*N3;
  for(int m=0;m<{s};m++) {{ global const float *v=y+m*3*N3; VECF(v) global float *u=o+m*3*N3;
    u[c]=(vz[jp]-vz[c]-vy[kp]+vy[c])*(float)IH; u[c+N3]=(v[kp]-v[c]-vz[ip]+vz[c])*(float)IH; u[c+2*N3]=(vy[ip]-vy[c]-v[jp]+v[c])*(float)IH; }} }}
/* B += the corrections so far, each times its share. */
kernel void apply(global const float *all, constant double *share, int slots, {each('global real *B#', ', ')}) {{ EACH {{
  int i=c+d*N3; {each('double t#=0; ')}
  for(int m=0;m<slots;m++) {{ global const float *x=all+(ulong)m*{3*s}*N3+i; {each('t#+=share[m]*x[#*3*N3]; ')}}}
  {each('B#[i]+=t#; ')}}} }}
/* The past holds B at the stages of each interval, then p and Pi at its start. The box may have moved since, so each has
   its own offset. */
static inline int moved(int i, int j, int k, constant int *o) {{ return ID((i+o[0])%N,(j+o[1])%N,(k+o[2])%N); }}
kernel void keepB({each('global const real *B#, ')}global float *past, int slot, global const float *twin, int other) {{
  global float *o=past+(ulong)slot*PAST*N3; global const float *t=twin+(ulong)max(other,0)*PAST*N3; EACH {{
  int i=c+d*N3; {each('o[i+#*3*N3]=(float)(other<0?B#[i]:B#[i]-t[i+#*3*N3]); ')}}} }}
/* Also collects the largest q, as align() does. */
kernel void keepP(global const real *p, global const real *Pi, global float *past, int slot, global const float *twin, int other, global int *flag) {{ WHERE VEC(p)
  real q=(p[c]*p[c]+p[im]*p[im]+py[c]*py[c]+py[jm]*py[jm]+pz[c]*pz[c]+pz[km]*pz[km])/2; atomic_max(flag, q<1 ? as_int((float)q) : as_int(2.0f));
  global float *o=past+((ulong)slot*PAST+{3*s})*N3; global const float *t=twin+((ulong)max(other,0)*PAST+{3*s})*N3;
  for(int d=0;d<3;d++) {{ int e=c+d*N3; o[e]=(float)(other<0?p[e]:p[e]-t[e]); o[e+3*N3]=(float)(other<0?Pi[e]:Pi[e]-t[e+3*N3]); }} }}
kernel void recall(global const float *past, constant double *share, constant int *offset, constant int *slot, int slots, {each('global real *B#, ')}global const float *twin, int other) {{
  int c=get_global_id(0); if(c>=N3) return; int i=c/(N*N), j=(c/N)%N, k=c%N; double t[{3*s}]; for(int d=0;d<{3*s};d++) t[d]=0;
  for(int m=0;m<slots;m++) {{ global const float *x=past+(ulong)slot[m]*PAST*N3+moved(i,j,k,offset+3*m); constant double *w=share+m*{s*s};
    for(int d=0;d<3;d++) {{ {each('float a#=x[(d+#*3)*N3]; ')}
      {''.join(f"t[{3*i}+d]+={total(f'w[{i*s+j}]*a{j}' for j in range(s))}; " for i in range(s))}}} }}
  global const float *u=twin+(ulong)max(other,0)*PAST*N3;
  for(int d=0;d<3;d++) {{ {each('B#[c+d*N3]=other<0?t[#*3+d]:t[#*3+d]+u[c+(d+#*3)*N3]; ')}}} }}
/* The largest change of log(1 - q) between two stages. */
kernel void swing(global const real *p, global const real *o, global int *most) {{ WHERE VEC(p) VEC(o)
  real a=(p[c]*p[c]+p[im]*p[im]+py[c]*py[c]+py[jm]*py[jm]+pz[c]*pz[c]+pz[km]*pz[km])/2;
  real b=(o[c]*o[c]+o[im]*o[im]+oy[c]*oy[c]+oy[jm]*oy[jm]+oz[c]*oz[c]+oz[km]*oz[km])/2;
  atomic_max(most, a<1 && b<1 ? as_int(fabs(log((float)((1-a)/(1-b))))) : as_int(1e9f)); }}
/* Dot products of one slot with several, over a quarter of the rows. The rows stay put when the box moves. The last
   number out is the largest q seen. */
kernel void dots(global const float *x, int slot, constant int *other, constant int *offset, int slots, int size, int first, int fields,
    global double *out, global const int *flag) {{
  local double L[{ITEMS}*SLOTS]; int g=get_group_id(0), me=get_local_id(0), part=N3/THIN;
  int from=(int)((long)fields*part*g/{GROUPS}), to=(int)((long)fields*part*(g+1)/{GROUPS});
  double t[SLOTS]; for(int m=0;m<slots;m++) t[m]=0;
  global const float *base=x+((ulong)slot*size+first)*N3;
  for(int e=from+me;e<to;e+={ITEMS}) {{ int f=e/part, r=e%part, k=r%N, row=r/N, i=row/(N/THIN), j=(row%(N/THIN))*THIN+i%THIN;
    double y=base[(ulong)f*N3+moved(i,j,k,offset)];
    for(int m=0;m<slots;m++) t[m]+=y*x[((ulong)other[m]*size+first+f)*N3+moved(i,j,k,offset+3*m+3)]; }}
  for(int m=0;m<slots;m++) L[me*SLOTS+m]=t[m];
  barrier(CLK_LOCAL_MEM_FENCE);
  if(me<slots) {{ double s=0; for(int a=0;a<{ITEMS};a++) s+=L[a*SLOTS+me]; out[g*slots+me]=s; }}
  if(g==0 && me==0) out[{GROUPS}*slots]=as_float(flag[0]); }}
"""


def edge_loss(cpu):
    """The absorbing edge's loss where p sits. Heavy has it where B sits, as a sum of one ramp along each axis."""
    n = cpu.n
    if cpu.sigma is None:
        return np.zeros((3,)+(n,)*3)
    loss, m = [x.expand(n, n, n).numpy() for x in cpu.sigma], n//2
    along = lambda x: [x[:, m, m], x[m, :, m], x[m, m, :]]
    ramps = [[along(loss[(i+(i == d)) % 3 if i != d else (i+1) % 3])[i] if i == d else along(loss[i])[i] for i in range(3)] for d in range(3)]
    return np.stack([x[:, None, None]+y[None, :, None]+z[None, None, :] for x, y, z in ramps])


class Room(dict):
    """Working space that every solver of one size can use in turn."""


ROOMS = weakref.WeakValueDictionary()


class Stages:
    """Carries p and Pi of one HeavyGPU over whole intervals."""

    def __init__(self, gpu, s=STAGES, keep=16, sweeps=12, tolerance=1e-6, log=None):
        """`keep` past intervals serve for guesses, or fewer if the card is too small. `tolerance` is for solver steps of 0.01
        and falls with them as their error does."""
        space = .75*gpu.ctx.vram_bytes/gpu.n3-(1250+48*sweeps+2*500)     # bytes a cell for the past of two copies
        keep = max(3, min(keep, int(space/(8*(3*s+6)))-1))
        self.gpu, self.s, self.keep, self.sweeps, self.log = gpu, s, keep, sweeps, log
        self.tolerance = max(1e-9, tolerance*(gpu.dt/.01)**4)
        self.c, self.b, self.A = gauss(s)
        l, V = np.linalg.eig(self.A.astype(complex))
        U = np.linalg.inv(V)
        pick = [i for i in range(s) if l[i].imag > -1e-12]        # the others are mirror images of these
        self.l, self.waves, n3, ctx = l[pick], len(pick), gpu.n3, gpu.ctx
        slots = max(keep+1, sweeps)
        text = source(s, U[pick], V[:, pick]*np.where(abs(l[pick].imag) < 1e-12, 1, 2), gpu.n, slots)
        self.program = ctx.get_program(f"stages {s} {slots} {gpu.head}", gpu.head+gpu.source+text, "float64")
        room = ROOMS.get((id(ctx), n3, s, sweeps))
        if room is None:
            ROOMS[id(ctx), n3, s, sweeps] = room = Room({f"{name}{i}": ctx.empty(24*n3) for name in "BvRPQ" for i in range(s)})
            room |= {f"G{i}": ctx.empty(8*n3) for i in range(s)}
            room |= {"Z": ctx.empty(48*self.waves*n3), "Y": ctx.empty(24*self.waves*n3), "y": ctx.empty(12*s*n3), "all": ctx.empty(12*s*sweeps*n3)}
        self.room = room
        gpu.buffers |= room
        gpu.buffers |= {k: ctx.empty(v) for k, v in dict(
            past=4*(3*s+6)*(keep+1)*n3, A=8*s*s, end=8*s, inner=24*(1+4*self.waves), edge=32*self.waves, share=8*s*s*slots, mix=8*sweeps, slot=4*slots,
            offset=12*(slots+1), out=8*(GROUPS*slots+1), most=4).items()}
        gpu.buffers["loss"] = ctx.from_numpy(edge_loss(gpu.cpu).astype(np.float32))
        gpu.buffers |= {"rows": ctx.from_numpy(np.arange(slots, dtype=np.int32)), "still": ctx.from_numpy(np.zeros(3*slots+3, np.int32))}
        self.gone, self.gram = np.zeros(3, int), np.zeros((keep+1,)*2)
        self.twin, self.leader, self.other, gpu.buffers["twin"] = None, None, -1, gpu.buffers["past"]
        self.time, self.short, self.parts, self.pace = 0., 0, 1, Pace(gpu.cpu)
        self.rounds = self.intervals = self.evaluations = 0
        self.forget()

    def follow(self, twin):
        """This is the same as `twin` but for some light, and always moves on after it. Then the guess is the twin's answer
        plus light from its own past, and the twin need be no more exact than the light is."""
        self.twin, twin.leader, self.gpu.buffers["twin"] = twin, self, twin.gpu.buffers["past"]

    def forget(self):
        self.past, self.size, self.top = [], 0., 0.

    def run(self, name, *args, **more):
        """HeavyGPU.run, for this program's own kernels."""
        self.gpu.run(name, *args, program=self.program, **more)

    def write(self, name, x):
        self.gpu.buffers[name].write(self.gpu.queue, np.ascontiguousarray(x))

    def names(self, x):
        return [f"{x}{i}" for i in range(self.s)]

    def dots(self, x, slot, others, size, first, fields, slots="rows", offsets="still"):
        """Dot products of a slot of x with others, and the largest q since the flag was cleared."""
        g, m = self.gpu, len(others)
        self.run("dots", x, slot, slots, offsets, m, size, first, fields, "out", "flag", items=GROUPS*ITEMS, local=ITEMS)
        out = g.buffers["out"].read(g.queue, np.empty(GROUPS*m+1))
        self.write("flag", np.zeros(1, np.int32))
        return (4 if g.n % 4 == 0 else 1)*out[:-1].reshape(GROUPS, m).sum(0), float(out[-1])

    def flow(self):
        """From B at the stages: how fast p and Pi change there."""
        run = self.gpu.run
        for i in range(self.s):
            run("curlB", f"B{i}", f"v{i}")
        self.run("spread", "p", *self.names("v"), *self.names("P"), "A")
        for i in range(self.s):
            run("curlE", f"v{i}", "w")
            run("align", f"P{i}", "F", f"G{i}", "D", "flag")
            run("pull", f"v{i}", "w", "F", f"G{i}", "D", "pull")
            run("force", f"P{i}", "pull", "s")
            run("slope", "s", "sigma", f"B{i}", f"R{i}")
        self.evaluations += self.s

    def fourier(self, name, x, blocks=1):
        g = self.gpu
        for stride in (1, g.n, g.n*g.n):
            g.run(name, x, "twS", stride, items=3*blocks*self.waves*g.n*g.n*g.width, local=g.width)

    def correct(self, k):
        """One Fourier solve a stage for what is left. Fills slot k of `all`."""
        run = self.gpu.run
        self.run("spread", "Pi", *self.names("R"), *self.names("Q"), "A")
        for i in range(self.s):
            run("weigh", f"v{i}", f"G{i}", "w")
            run("turning", f"v{i}", "w", f"G{i}", "s")
            run("residual", f"Q{i}", f"B{i}", "s", "r")
            run("curlB", "r", "s")
            run("curlE", "s", f"Q{i}")
        self.run("braid", *self.names("Q"), "Z")
        self.fourier("lineFS", "Z")
        self.run("halfway", "Z", "Y", "K", "inner")
        self.fourier("lineBS", "Y")
        self.run("middle", "Y", "G0", self.most)
        self.fourier("lineFS", "Y")
        self.run("siftC", "Z", "Y", "K", "inner")
        self.fourier("lineBS", "Z", 2)
        self.run("unbraid", "Z", "loss", "edge", "y")
        self.run("whirl", "y", "all", k)
        self.rounds += self.s

    def under(self):
        return "twin", self.other

    def fit(self, H, new):
        """[(past interval, share)] that together start where this one does, and how much of the start they miss."""
        self.run("keepP", "p", "Pi", "past", new, *self.under(), "flag")
        use = [q for q in self.past if q["H"] > .99*H and q["whole"] == (self.other < 0)]
        slots = [q["slot"] for q in use]+[new]
        self.write("slot", np.array(slots, np.int32))
        self.write("offset", (-np.array([self.gone, *(q["gone"] for q in use), self.gone]) % self.gpu.n).astype(np.int32))
        dot, self.top = self.dots("past", new, slots, 3*self.s+6, 3*self.s, 6, "slot", "offset")
        M = self.gram
        M[new, slots] = M[slots, new] = dot
        if not self.top < 1:
            raise FloatingPointError("The pairs passed full alignment")
        if not use:
            return [], 1.
        base, rest, new = slots[-2:-1], slots[:-2], slots[-1:]
        if self.other >= 0:     # the light alone, which grows in proportion
            share = least(M[np.ix_(slots[:-1], slots[:-1])], M[slots[:-1], new[0]], 1e-10)
            y = M[slots[:-1], new[0]]
            return list(zip(use, share)), math.sqrt(max(0., 1+(share@M[np.ix_(slots[:-1], slots[:-1])]@share-2*share@y)/max(M[new[0], new[0]], 1e-300)))
        # Differences from the latest interval, so that the shares add up to one.
        less = lambda a, b: M[np.ix_(a, b)]-M[np.ix_(a, base)]-M[np.ix_(base, b)]+M[np.ix_(base, base)]
        whole, share, left = less(new, new)[0, 0], np.zeros(0), 1.
        if rest:
            N, y = less(rest, rest), less(rest, new)[:, 0]
            share = least(N, y, 1e-10)
            left = math.sqrt(max(0., 1+(share@N@share-2*share@y)/max(whole, 1e-300)))
        return list(zip(use, [*share, 1-share.sum()])), left

    def guess(self, mixture, H):
        g = self.gpu
        if not mixture:
            for x in self.names("B"):
                self.write(x, np.zeros(3*g.n3))
            return
        self.write("share", np.array([w*(np.eye(self.s) if abs(q["H"]-H) < 1e-9 else carry(self.c*q["H"], self.c*H)) for q, w in mixture]))
        self.write("offset", np.array([(self.gone-q["gone"]) % g.n for q, _ in mixture], np.int32))
        self.write("slot", np.array([q["slot"] for q, _ in mixture], np.int32))
        self.run("recall", "past", "share", "offset", "slot", len(mixture), *self.names("B"), *self.under())

    def go(self, steps):
        """Move p and Pi on by a number of solver steps, in as few intervals as is safe."""
        cpu, top = self.gpu.cpu, self.gpu.highest()
        if self.leader:         # both have to take the same intervals
            top = max(top, self.leader.gpu.highest())
        self.parts = self.twin.parts if self.twin else max(x.pace.parts(top, steps) for x in (self, self.leader) if x)
        cover(steps, self.parts, lambda m: self.interval(m*cpu.dt), lambda m: self.march(m*cpu.dt))

    def march(self, H):
        self.gpu.march(1, H)
        self.time += H
        self.short += 1

    def interval(self, H):
        """Solve one interval and move p and Pi to its end. Raises Stuck, with both as they were, if it is too long."""
        s = self.s
        new = min(set(range(self.keep+1))-{q["slot"] for q in self.past})
        self.write("flag", np.zeros(1, np.int32))
        self.other = -1
        if self.twin is not None:
            self.other = next((q["slot"] for q in self.twin.past if abs(q["at"]-self.time)+abs(q["H"]-H) < 1e-7 and (q["gone"] == self.gone).all()), -1)
        mixture, misfit = self.fit(H, new)
        self.guess(mixture, H)
        self.write("A", H*self.A)
        self.write("end", H*self.b)
        F = float(fa.stiffness(np.array([min(1.02*self.top, .999)]), self.gpu.cpu.law)[0])
        self.most = math.ceil(100*F**self.gpu.cpu.beta)/100
        near, loss = H*H*self.l**2, 30*H*self.l
        level = lambda G, spring, loss: [[G], np.stack([spring.real, spring.imag, loss.real, loss.imag], -1).ravel()]
        self.write("inner", np.concatenate(level(1., near, 0*near)+level(self.most, near*F, 0*near)+level(1., near, loss)))
        self.write("edge", np.concatenate([np.stack([x.real, x.imag], -1).ravel() for x in (H*self.l, (1+loss)/loss)]))
        floor = max(1e-6*math.sqrt(self.gram[new, new]), self.leader.size if self.leader else 0.)
        M, left, changes = np.zeros((self.sweeps,)*2), [], []
        for k in range(self.sweeps):
            self.flow()
            self.correct(k)
            dot, top = self.dots("all", k, range(k+1), 3*s, 0, 3*s)
            if not (top < 1 and np.isfinite(dot).all()):
                raise Stuck
            self.top = max(self.top, top)
            M[k, :k+1] = M[:k+1, k] = dot
            left.append(math.sqrt(dot[k]))
            changes.append(mixed(M, changes))
            self.write("mix", np.pad(changes[-1], (0, self.sweeps-k-1)))
            self.run("apply", "all", "mix", k+1, *self.names("B"))
            size = max(floor, self.size, left[0])
            if left[k]*(min(1, left[k]/left[k-1]) if k and left[k-1] else 1) <= self.tolerance*size:
                break
            if k > 4 and left[k] > .5*left[k-4]:
                raise Stuck
        else:
            raise Stuck
        self.flow()
        self.write("most", np.zeros(1, np.int32))
        self.run("swing", "P0", f"P{s-1}", "most")
        self.pace.check(float(self.gpu.buffers["most"].read(self.gpu.queue, np.empty(1, np.float32))[0]), H)
        self.run("finish", "p", *self.names("v"), "end")
        self.run("finish", "Pi", *self.names("R"), "end")
        # Put this interval in the place that was free, and free the oldest.
        self.run("keepB", *self.names("B"), "past", new, *self.under())
        self.write("slot", np.array([new], np.int32))
        self.size = math.sqrt(self.dots("past", new, [new], 3*s+6, 0, 3*s, "slot")[0][0])
        self.past = self.past[-(self.keep-1):]+[dict(slot=new, H=H, gone=self.gone.copy(), at=self.time, whole=self.other < 0)]
        self.time += H
        self.intervals += 1
        if self.log is not None:
            self.log.append((H, misfit, [x/size if size else 0. for x in left]))
