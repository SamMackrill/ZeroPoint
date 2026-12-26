"""Long time steps for gpu_torque.HeavyGPU: a whole interval, usually ten solver steps, is solved at once.

Runge-Kutta steps of 0.01 ask for B four times a step, and each time B is found from the momentum afresh, by rounds of a
Fourier solve. But nothing here turns more than about six times per T0, so much longer steps are accurate enough. An
interval of length H is solved by collocation at Gauss's points (order 2s for s stages, and no damping at all):

    p_i = p + H sum_j A_ij curl B_j        Pi_i = Pi + H sum_j A_ij R(p_j, B_j)        momentum(G(p_i)) B_i = Pi_i

All three are corrected together. A sweep works out what is left of the last equation at every stage and takes it off with
one Fourier solve a stage, so the inner solve and the steps in time converge at once. Four things keep the sweeps few:

  * The first guess is the mixture of past intervals whose starting states best make up this one. The equations are nearly
    linear in the light and in the charge's shaking, so the same mixture of their answers is nearly the answer. A charge
    handed on between intervals is part of the starting state, so it needs no special care.
  * The Fourier solve knows the waves of open space over the whole interval as well as the average resistance to turning.
    The stages are mixed so that the interval's matrix is diagonal, which also packs them into fewer transforms.
  * Each sweep is combined with the earlier ones so as to leave least (Anderson's method).
  * The sweeps stop at the accuracy that is worth having.
"""
from __future__ import annotations

import math
import weakref

import numpy as np

from sim.williamson_fleming import full_aether as fa

LONGEST = .45       # an interval lasts at most this many turns of the fastest swing the pairs may have, at a solver step of 0.01

GROUPS, ITEMS = 128, 64     # for sums over the grid


def gauss(s):
    """Points, weights and matrix of Gauss's collocation method with s stages on [0, 1]."""
    x, w = np.polynomial.legendre.leggauss(s)
    c, power = (x+1)/2, np.arange(1, s+1)
    return c, w/2, (c[:, None]**power/power)@np.linalg.inv(np.vander(c, s, increasing=True))


def carry(c, t):
    """Matrix from the values of a polynomial at the points c to its values at t."""
    return np.vander(t, len(c), increasing=True)@np.linalg.inv(np.vander(c, len(c), increasing=True))


def source(s, turns, back, n, slots):
    """Kernels for s stages. `turns` mixes the stages into complex fields and `back` undoes that."""
    each = lambda form, sep="": sep.join(form.replace("#", str(j)) for j in range(s))
    lit = lambda x: f"({float(x)!r}f)"
    total = lambda form: "+".join(form)
    braid = "".join(f"    Z[c+{3*a}*N3+d*N3]=(float2)({total(f'{lit(x.real)}*r{j}' for j, x in enumerate(row))},"
                    f"{total(f'{lit(x.imag)}*r{j}' for j, x in enumerate(row))});\n" for a, row in enumerate(turns))
    unbraid = "".join(f"    o[i+{3*j}*N3]={total(f'{lit(x.real)}*z{a}.x-{lit(x.imag)}*z{a}.y' for a, x in enumerate(row))};\n"
                      for j, row in enumerate(back))
    blend = "".join(f"""    {{ float2 x=Z[c+({3*a}+d)*N3], y=Z[c+({3*a+3*len(turns)}+d)*N3]-x, z=Z[c+({3*a+6*len(turns)}+d)*N3]-x;
      float2 s=(float2)((float)edge[{2*a}],(float)edge[{2*a+1}])*loss; s=RATIO(s,((float2)(1,0)+s)); s=TIMES(s,(float2)((float)edge[{2*a+2*len(turns)}],(float)edge[{2*a+1+2*len(turns)}]));
      z{a}=x+near*y+TIMES(s,z); }}\n""" for a in range(len(turns)))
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
/* Three inverses, for open space, close to the charge and in the edge that absorbs, are blended by how stiff the pairs are
   and how much is absorbed at each place. Each has a stiffness to turning, then a complex spring and loss for each field. */
kernel void siftC(global float2 *Z, global const real *K, constant double *inner) {{ int c=get_global_id(0); if(c>=N3) return;
  int i=c/(N*N), j=(c/N)%N, k=c%N; float q=(float)(K[i]+K[j]+K[k]), turn=(float)((q+A2*q*q)/GG);
  for(int a=0;a<{waves};a++) {{ float2 y[3]; for(int m=0;m<3;m++) {{ constant double *w=inner+m*{1+4*waves};
      y[m]=(float2)(1+(float)w[0]*turn+(float)w[4*a+1]*q+(float)w[4*a+3],(float)w[4*a+2]*q+(float)w[4*a+4]); y[m]*=c==0?0:1/(dot(y[m],y[m])*q*(float)N3); }}
    for(int d=0;d<3;d++) {{ int e=c+(3*a+d)*N3; float2 z=Z[e];
      for(int m=0;m<3;m++) Z[e+m*{3*waves}*N3]=(float2)(z.x*y[m].x+z.y*y[m].y,z.y*y[m].x-z.x*y[m].y); }} }} }}
#define TIMES(a,b) ((float2)((a).x*(b).x-(a).y*(b).y,(a).x*(b).y+(a).y*(b).x))
#define RATIO(a,b) ((float2)((a).x*(b).x+(a).y*(b).y,(a).y*(b).x-(a).x*(b).y)/dot((b),(b)))
kernel void unbraid(global const float2 *Z, global const real *G, global const float *sig, double most, constant double *edge, global float *o) {{ WHERE
  int up[3]={{ip,jp,kp}}; for(int d=0;d<3;d++) {{
    int i=c+d*N3; float loss=sig[i], near=most>1.001?clamp((float)((1-2/(G[c]+G[up[d]]))/(1-1/most)),0.0f,1.0f):0; float2 {', '.join(f'z{a}' for a in range(waves))};
{blend}{unbraid} }} }}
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
/* Dot products of one slot with several, over a quarter of the rows. The rows stay put when the box moves. What is in the
   absorbing edge counts for less by `ease`. The last number out is the largest q seen. */
kernel void dots(global const float *x, int slot, constant int *other, constant int *offset, int slots, int size, int first, int fields,
    double ease, global const float *loss, global double *out, global const int *flag) {{
  local double L[{ITEMS}*SLOTS]; int g=get_group_id(0), me=get_local_id(0), part=N3/THIN;
  int from=(int)((long)fields*part*g/{GROUPS}), to=(int)((long)fields*part*(g+1)/{GROUPS});
  double t[SLOTS]; for(int m=0;m<slots;m++) t[m]=0;
  global const float *base=x+((ulong)slot*size+first)*N3;
  for(int e=from+me;e<to;e+={ITEMS}) {{ int f=e/part, r=e%part, k=r%N, row=r/N, i=row/(N/THIN), j=(row%(N/THIN))*THIN+i%THIN;
    double y=base[(ulong)f*N3+moved(i,j,k,offset)];
    if(ease>0) {{ float w=1+(float)ease*loss[(f%3)*N3+ID(i,j,k)]; y/=w*w; }}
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


class Stuck(Exception):
    """The sweeps do not converge, or pass full alignment, over an interval this long."""


class Room(dict):
    """Working space that every solver of one size can use in turn."""


ROOMS = weakref.WeakValueDictionary()


class Stages:
    """Carries p and Pi of one HeavyGPU over whole intervals."""

    def __init__(self, gpu, s=4, keep=16, sweeps=14, tolerance=1e-5, spring=1., damp=1., ease=1., log=None):
        self.gpu, self.s, self.keep, self.sweeps, self.tolerance, self.spring, self.damp, self.ease, self.log = gpu, s, keep, sweeps, tolerance, spring, damp, ease, log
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
            room |= {"Z": ctx.empty(72*self.waves*n3), "y": ctx.empty(12*s*n3), "all": ctx.empty(12*s*sweeps*n3)}
        self.room = room
        gpu.buffers |= room
        gpu.buffers |= {k: ctx.empty(v) for k, v in dict(
            past=4*(3*s+6)*(keep+1)*n3, A=8*s*s, end=8*s, inner=24*(1+4*self.waves), edge=32*self.waves, share=8*s*s*slots, mix=8*sweeps, slot=4*slots,
            offset=12*(slots+1), out=8*(GROUPS*slots+1)).items()}
        gpu.buffers["loss"] = ctx.from_numpy(edge_loss(gpu.cpu).astype(np.float32))
        gpu.buffers |= {"rows": ctx.from_numpy(np.arange(slots, dtype=np.int32)), "still": ctx.from_numpy(np.zeros(3*slots+3, np.int32))}
        self.gone, self.gram = np.zeros(3, int), np.zeros((keep+1,)*2)
        self.twin, self.leader, self.other, gpu.buffers["twin"] = None, None, -1, gpu.buffers["past"]
        self.time, self.short, self.parts = 0., 0, 1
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

    def dots(self, x, slot, others, size, first, fields, slots="rows", offsets="still", ease=0.):
        """Dot products of a slot of x with others, and the largest q since the flag was cleared."""
        g, m = self.gpu, len(others)
        self.run("dots", x, slot, slots, offsets, m, size, first, fields, float(ease), "loss", "out", "flag", items=GROUPS*ITEMS, local=ITEMS)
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

    def correct(self, k):
        """One Fourier solve a stage for what is left. Fills slot k of `all`."""
        run, g = self.gpu.run, self.gpu
        G = self.most
        self.run("spread", "Pi", *self.names("R"), *self.names("Q"), "A")
        for i in range(self.s):
            run("weigh", f"v{i}", f"G{i}", "w")
            run("turning", f"v{i}", "w", f"G{i}", "s")
            run("residual", f"Q{i}", f"B{i}", "s", "r")
            run("curlB", "r", f"Q{i}")
        self.run("braid", *self.names("Q"), "Z")
        for name in ("lineFS", "lineBS"):
            for stride in (1, g.n, g.n*g.n):
                run(name, "Z", "twS", stride, items=(1 if name == "lineFS" else 3)*3*self.waves*g.n*g.n*g.width, local=g.width)
            if name == "lineFS":
                self.run("siftC", "Z", "K", "inner")
        self.run("unbraid", "Z", "G0", "loss", G, "edge", "y")
        self.run("whirl", "y", "all", k)
        self.rounds += self.s

    def under(self):
        return "twin", self.other

    def fit(self, H, new):
        """[(past interval, share)] that together start where this one does, and how much of the start they miss."""
        self.run("keepP", "p", "Pi", "past", new, *self.under(), "flag")
        use = [q for q in self.past if q["H"] > .99*H]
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

    def longest(self, top):
        """How long an interval may be when the largest q is `top`. Pairs near full alignment swing faster along the field."""
        cpu, q = self.gpu.cpu, min(max(top, 0.), .9999)
        F = float(fa.stiffness(np.array([q]), cpu.law)[0])
        stiff = {"share": 1/(1-q), "barrier": (1+q)/(1-q)**2, "plain": 1.}[cpu.law]
        return cpu.dt*min(10., 100*LONGEST/(fa.band_top(cpu.a)*math.sqrt(stiff/F**cpu.beta)))

    def go(self, steps):
        """Move p and Pi on by a number of solver steps, in as few intervals as is safe."""
        dt, top = self.gpu.cpu.dt, self.gpu.highest()
        if self.leader:         # both have to take the same intervals
            top = max(top, self.leader.gpu.highest())
        self.parts = self.twin.parts if self.twin else math.ceil(steps*dt/self.longest(top)-1e-9)
        todo = [steps/self.parts]*self.parts        # in solver steps. A share of one is fine
        while todo:
            m = todo.pop(0)
            try:
                self.interval(m*dt)
            except Stuck:
                if m > 1:
                    todo[:0] = [m/2]*2
                else:
                    self.gpu.march(1, m*dt)
                    self.time += m*dt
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
        near, loss = H*H*self.l**2, self.damp*H*self.l*30
        level = lambda G, spring, loss: [[G], np.stack([spring.real, spring.imag, loss.real, loss.imag], -1).ravel()]
        self.write("inner", np.concatenate(level(1., near, 0*near)+level(self.most, near*(1+self.spring*(F-1)), 0*near)+level(1., near, loss)))
        self.write("edge", np.concatenate([np.stack([x.real, x.imag], -1).ravel() for x in (H*self.l, (1+loss)/loss)]))
        floor = max(1e-6*math.sqrt(self.gram[new, new]), self.leader.size if self.leader else 0.)
        M, left, changes = np.zeros((self.sweeps,)*2), [], []
        for k in range(self.sweeps):
            self.flow()
            self.correct(k)
            dot, top = self.dots("all", k, range(k+1), 3*s, 0, 3*s, ease=self.ease)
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
        self.run("finish", "p", *self.names("v"), "end")
        self.run("finish", "Pi", *self.names("R"), "end")
        # Put this interval in the place that was free, and free the oldest.
        self.run("keepB", *self.names("B"), "past", new, *self.under())
        self.write("slot", np.array([new], np.int32))
        self.size = math.sqrt(self.dots("past", new, [new], 3*s+6, 0, 3*s, "slot")[0][0])
        self.past = self.past[-(self.keep-1):]+[dict(slot=new, H=H, gone=self.gone.copy(), at=self.time)]
        self.time += H
        self.intervals += 1
        if self.log is not None:
            self.log.append((H, misfit, [x/size if size else 0. for x in left]))


def least(N, y, cut):
    """x with N x = y in the least-squares sense, for a matrix of dot products."""
    d = 1/np.sqrt(np.maximum(np.diag(N), 1e-300))
    e, V = np.linalg.eigh(N*d*d[:, None])
    good = e > cut*e[-1]
    return d*(V[:, good]@((V[:, good].T@(y*d))/e[good]))


def mixed(M, changes):
    """The next change to B as shares of the corrections so far (Anderson). Each earlier change was itself such a mixture."""
    k = len(changes)
    new = np.eye(k+1)[k]
    if k:
        D = np.eye(k, k+1, 1)-np.eye(k, k+1)        # differences between neighbouring corrections
        x = least(D@M[:k+1, :k+1]@D.T, D@M[:k+1, k], 1e-10)
        new = new-x@D
        for a, change in zip(x, changes):
            new[:len(change)] -= a*change
    return new
