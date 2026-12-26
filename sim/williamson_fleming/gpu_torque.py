"""torque_check.Heavy on an OpenCL graphics card: the same equations, grid and time step, in double precision.

Long intervals are solved at once by gpu_stages.Stages. march() has the plain Runge-Kutta steps, for when that will not do and to
check it against. There the inner solve measures what is left in double precision and corrects it in single, which halves the
work of the transforms without costing accuracy. It starts from B extrapolated along the last steps.

Vectors are stored as [3][n][n][n]. A filter in k is applied to two real fields at once, packed as the real
and imaginary parts of one complex field, which works because every filter here is real and even.
"""
from __future__ import annotations

import math

import numpy as np
import torch

from sim.williamson_fleming import full_aether as fa
from sim.williamson_fleming.gpu_backend import get_gpu_context
from sim.williamson_fleming.gpu_stages import Stages

SOURCE = r"""
#define N3 (N*N*N)
#define ID(i,j,k) (((i)*N+(j))*N+(k))
#define UP(a) ((a)+1==N?0:(a)+1)
#define DN(a) ((a)==0?N-1:(a)-1)
#define WHERE int c=get_global_id(0); if(c>=N3) return; int i=c/(N*N), j=(c/N)%N, k=c%N; \
  int ip=ID(UP(i),j,k), im=ID(DN(i),j,k), jp=ID(i,UP(j),k), jm=ID(i,DN(j),k), kp=ID(i,j,UP(k)), km=ID(i,j,DN(k));
#define VEC(name) global const real *name##y=name+N3, *name##z=name+2*N3;

static inline void curl_e(global const real *v, int c, int ip, int jp, int kp, real *o) {
  VEC(v)
  o[0]=(vz[jp]-vz[c]-vy[kp]+vy[c])*IH; o[1]=(v[kp]-v[c]-vz[ip]+vz[c])*IH; o[2]=(vy[ip]-vy[c]-v[jp]+v[c])*IH; }
static inline void curl_b(global const real *v, int c, int im, int jm, int km, real *o) {
  VEC(v)
  o[0]=(vz[c]-vz[jm]-vy[c]+vy[km])*IH; o[1]=(v[c]-v[km]-vz[c]+vz[im])*IH; o[2]=(vy[c]-vy[im]-v[c]+v[jm])*IH; }

kernel void curlE(global const real *v, global real *o) { WHERE real t[3]; curl_e(v,c,ip,jp,kp,t); for(int d=0;d<3;d++) o[c+d*N3]=t[d]; }
kernel void curlB(global const real *v, global real *o) { WHERE real t[3]; curl_b(v,c,im,jm,km,t); for(int d=0;d<3;d++) o[c+d*N3]=t[d]; }

static inline void face(global const real *G, int i, int j, int k, real *f) {
  int I=UP(i), J=UP(j), K=UP(k); real a=G[ID(i,j,k)], x=G[ID(I,j,k)], y=G[ID(i,J,k)], z=G[ID(i,j,K)];
  f[0]=(a+y+z+G[ID(i,J,K)])/4; f[1]=(a+x+z+G[ID(I,j,K)])/4; f[2]=(a+x+y+G[ID(I,J,k)])/4; }

/* F, G = F^beta and D = (dF/dq)/F at the vertices. over[0] collects the largest q, as float bits. */
kernel void align(global const real *p, global real *F, global real *G, global real *D, global int *over) { WHERE VEC(p)
  real q=(p[c]*p[c]+p[im]*p[im]+py[c]*py[c]+py[jm]*py[jm]+pz[c]*pz[c]+pz[km]*pz[km])/2;
  atomic_max(over, q<1 ? as_int((float)q) : as_int(2.0f)); if(!(q<1)) q=0;
#if LAW==0
  real f=1/(1-q), d=f;
#elif LAW==1
  real s=sqrt(q); real f=q<1e-8?1+q/3:atanh(s)/s, d=q<1e-4?1.0/3+q*(2.0/5-1.0/9):(1/(1-q)-f)/(2*q*f);
#else
  real f=1, d=0;
#endif
  F[c]=f; D[c]=d; G[c]=BETA==0?1:pow(f,(real)BETA); }

kernel void weigh(global const real *v, global const real *G, global real *o) { WHERE
  real t[3], f[3]; curl_e(v,c,ip,jp,kp,t); face(G,i,j,k,f); for(int d=0;d<3;d++) o[c+d*N3]=t[d]*f[d]; }
/* [G v + a^2 curl(weighted curl v)]/g */
kernel void turning(global const real *v, global const real *w, global const real *G, global real *o) { WHERE
  real t[3]; curl_b(w,c,im,jm,km,t); int up[3]={ip,jp,kp};
  for(int d=0;d<3;d++) o[c+d*N3]=((G[c]+G[up[d]])/2*v[c+d*N3]+A2*t[d])/GG; }
kernel void momentum(global const real *B, global const real *s, global real *Pi) { WHERE
  real t[3]; curl_e(s,c,ip,jp,kp,t); for(int d=0;d<3;d++) Pi[c+d*N3]=B[c+d*N3]+t[d]; }
kernel void residual(global const real *Pi, global const real *B, global const real *s, global real *o) { WHERE
  real t[3]; curl_e(s,c,ip,jp,kp,t); for(int d=0;d<3;d++) o[c+d*N3]=Pi[c+d*N3]-B[c+d*N3]-t[d]; }

/* pull at the vertices = F - beta (G D)(energy of turning per unit G)/g */
kernel void pull(global const real *v, global const real *w, global const real *F, global const real *G, global const real *D, global real *o) { WHERE
#if TURN
  VEC(v) VEC(w)
#define SQ(x) ((x)*(x))
  real T=(SQ(v[c])+SQ(v[im])+SQ(vy[c])+SQ(vy[jm])+SQ(vz[c])+SQ(vz[km]))/2;
  int a=DN(i), b=DN(j), e=DN(k);
  T+=A2*(SQ(w[c])+SQ(w[jm])+SQ(w[km])+SQ(w[ID(i,b,e)])+SQ(wy[c])+SQ(wy[im])+SQ(wy[km])+SQ(wy[ID(a,j,e)])
        +SQ(wz[c])+SQ(wz[im])+SQ(wz[jm])+SQ(wz[ID(a,b,k)]))/4;
  o[c]=F[c]-(real)BETA*G[c]*D[c]*T/GG;
#else
  o[c]=F[c];
#endif
}
kernel void force(global const real *p, global const real *s, global real *o) { WHERE int up[3]={ip,jp,kp};
  for(int d=0;d<3;d++) o[c+d*N3]=(s[c]+s[up[d]])/2*p[c+d*N3]; }
kernel void slope(global const real *f, global const real *sig, global const real *B, global real *o) { WHERE
  real t[3]; curl_e(f,c,ip,jp,kp,t); for(int d=0;d<3;d++) o[c+d*N3]=-t[d]-sig[c+d*N3]*B[c+d*N3]; }
kernel void axpy(global const real *x, global const real *y, real s, global real *o) {
  int c=get_global_id(0); if(c<3*N3) o[c]=x[c]+s*y[c]; }

LINE
kernel void pack(global const real *v, global double2 *x) { int c=get_global_id(0); if(c>=N3) return;
  x[c]=(double2)(v[c],v[c+N3]); x[c+N3]=(double2)(v[c+2*N3],0); }
kernel void sift(global double2 *x, global const real *K, double mean) { int c=get_global_id(0); if(c>=N3) return;
  int i=c/(N*N), j=(c/N)%N, k=c%N; double q=K[i]+K[j]+K[k];
  double s=c==0?0:1/(q*(1+mean*(q+A2*q*q)/GG))/(double)N3; x[c]*=s; x[c+N3]*=s; }
kernel void unpack(global const double2 *x, global real *B) { int c=get_global_id(0); if(c>=N3) return;
  B[c]=x[c].x; B[c+N3]=x[c].y; B[c+2*N3]=x[c+N3].x; }
/* The same in single precision, for corrections. */
kernel void packS(global const real *v, global float2 *x) { int c=get_global_id(0); if(c>=N3) return;
  x[c]=(float2)((float)v[c],(float)v[c+N3]); x[c+N3]=(float2)((float)v[c+2*N3],0); }
kernel void siftS(global float2 *x, global const real *K, double mean) { int c=get_global_id(0); if(c>=N3) return;
  int i=c/(N*N), j=(c/N)%N, k=c%N; double q=K[i]+K[j]+K[k];
  float s=c==0?0:(float)(1/(q*(1+mean*(q+A2*q*q)/GG))/(double)N3); x[c]*=s; x[c+N3]*=s; }
/* One Chebyshev step: d = keep d + gain x, then B += d. */
kernel void improve(global const float2 *x, global float *d, global real *B, double keep, double gain) {
  int c=get_global_id(0); if(c>=N3) return; float t[3]={x[c].x,x[c].y,x[c+N3].x};
  for(int a=0;a<3;a++) { int i=c+a*N3; d[i]=(keep==0?0:(float)keep*d[i])+(float)gain*t[a]; B[i]+=d[i]; } }
/* Carry B half a step on, along the parabola through its last three half steps. The full parabola would
   let rounding errors in the divergence of B, which no correction can reach, grow. advance() also clears them. */
kernel void leap(global real *B, global const real *half1, global real *half2) {
  int c=get_global_id(0); if(c>=3*N3) return; real b=B[c]; B[c]=b+0.98*(2*b-3*half1[c]+half2[c]); half2[c]=b; }
"""


WIDTH = 32


def factors(n):
    out = []
    for r in (8, 4, 5, 3, 2):
        while n % r == 0:
            out.append(r)
            n //= r
    if n > 1:
        raise ValueError("The grid must be a product of 2, 3 and 5")
    return out


def line_source(n, width, single=False):
    """Fourier transform along one axis, unrolled for this n. Work-groups of `width` items share one line."""
    f = "f" if single else ""
    lit = lambda x: f"({float(x)!r}{f})"
    code = """
#define MUL(a,b) ((double2)((a).x*(b).x-(a).y*(b).y,(a).x*(b).y+(a).y*(b).x))
#define TURN90(a) ((double2)(-(a).y,(a).x)*SIGN)
kernel void lineNAME(global double2 *x, constant double2 *tw, int stride, local double2 *A, local double2 *C) {
  int g=get_group_id(0), me=get_local_id(0), row=g%(N*N), top=g/(N*N);
  int base = stride==1 ? row*N : stride==N ? (row/N)*N*N+row%N : row;
  global double2 *z=x+top*N3+base;
  for(int a=me;a<N;a+=W) A[a]=z[a*stride];
  barrier(CLK_LOCAL_MEM_FENCE);
"""
    source, target, m = "A", "C", 1
    for r in factors(n):
        span = n//r
        code += f"  for(int b=me;b<{span};b+=W) {{ int low=b%{m}, o=(b/{m})*{m*r}+low; double2 t;\n"
        for a in range(r):
            code += f"    double2 u{a}={source}[b+{a*span}];\n"
            if a and m > 1:
                code += f"    t=tw[low*{a*(n//(m*r))}]; t.y*=SIGN; u{a}=MUL(u{a},t);\n"
        if r in (2, 4, 8):      # radix-2 passes, results in bit-reversed order
            half, blocks = r//2, 1
            while half:
                for q in range(blocks):
                    for a in range(half):
                        i, j = q*2*half+a, q*2*half+a+half
                        code += f"    t=u{i}-u{j}; u{i}+=u{j}; u{j}="
                        k = a*(4//half) if half < 8 else a      # eighths of a turn
                        root = math.sqrt(.5)
                        code += ("t" if k == 0 else "TURN90(t)" if k == 2 else
                                 f"MUL(t,(double2)({lit(root if k == 1 else -root)},{lit(root)}*SIGN))")+";\n"
                half, blocks = half//2, blocks*2
            bits = r.bit_length()-1
            for d in range(r):
                code += f"    {target}[o+{d*m}]=u{int(format(d, f'0{bits}b')[::-1], 2)};\n"
        else:
            for d in range(r):
                terms = [f"MUL(u{a},(double2)({lit(math.cos(math.tau*(a*d % r)/r))},{lit(math.sin(math.tau*(a*d % r)/r))}*SIGN))"
                         for a in range(1, r)]
                code += f"    {target}[o+{d*m}]=u0+{'+'.join(terms)};\n"
        code += "  }\n  barrier(CLK_LOCAL_MEM_FENCE);\n"
        source, target, m = target, source, m*r
    code += f"  for(int a=me;a<N;a+=W) z[a*stride]={source}[a];\n}}\n"
    if single:
        code = code.replace("double2", "float2")
    return "".join(f"#define SIGN ({sign}.0{f})\n"+code.replace("NAME", name).replace("#define MUL", "#undef MUL\n#define MUL")
                   .replace("#define TURN90", "#undef TURN90\n#define TURN90")+"#undef SIGN\n"
                   for name, sign in ((("FS", -1), ("BS", 1)) if single else (("F", -1), ("B", 1))))


class HeavyGPU:
    """Carries the state of a Heavy on. Everything else (energy, starting state) stays with the CPU class."""

    LAWS = {"barrier": 0, "share": 1, "plain": 2}

    def __init__(self, cpu, rounds=None):
        """With `rounds` given, every step is by Runge-Kutta with that many rounds in each inner solve."""
        ctx = get_gpu_context("float64")
        if ctx is None:
            raise RuntimeError("No graphics card with double precision")
        n = cpu.n
        self.cpu, self.ctx, self.n, self.n3, self.dt = cpu, ctx, n, n**3, cpu.dt
        self.queue = ctx.queue()
        self.fixed, self.change, self.top = rounds, None, None
        lit = lambda x: f"({float(x)!r})"
        head = "".join(f"#define {k} {v}\n" for k, v in dict(
            N=n, IH=lit(1/cpu.h), A2=lit(cpu.a**2), GG=lit(cpu.g), BETA=lit(cpu.beta), LAW=self.LAWS[cpu.law], W=WIDTH,
            TURN=int(cpu.beta != 0)).items())
        self.head, self.width = head, WIDTH
        self.source = SOURCE.replace("LINE\n", line_source(n, WIDTH)+line_source(n, WIDTH, True))
        self.program = ctx.get_program(f"torque {head}", head+self.source, "float64")
        size = 24*self.n3
        self.buffers = {k: ctx.empty(size) for k in ("p", "Pi", "ps", "Pis", "pt", "Pit", "B", "v", "w", "s", "r", "dPi", "half", "whole", "change")}
        self.buffers |= {k: ctx.empty(size//3) for k in ("F", "G", "D", "pull")}
        self.buffers |= {"x": ctx.empty(32*self.n3), "xS": ctx.empty(16*self.n3), "d": ctx.empty(size//2)}
        sigma = np.zeros((3, n, n, n)) if cpu.sigma is None else np.stack([x.expand(n, n, n).numpy() for x in cpu.sigma])
        self.buffers["sigma"] = ctx.from_numpy(sigma)
        t = np.exp(2j*np.pi*np.arange(n)/n)
        self.buffers["tw"] = ctx.from_numpy(np.stack([t.real, t.imag], -1))
        self.buffers["twS"] = ctx.from_numpy(np.stack([t.real, t.imag], -1).astype(np.float32))
        self.buffers["K"] = ctx.from_numpy((2*np.sin(np.pi*np.arange(n)/n)/cpu.h)**2)
        self.buffers["flag"] = ctx.from_numpy(np.zeros(1, np.int32))
        self.kernels, self.fresh, self.steps, self.stages = {}, True, 0, None

    def run(self, name, *args, items=None, local=64, program=None):
        """Each distinct call keeps its own kernel object, so its arguments are bound once."""
        key = (name, args)
        k = self.kernels.get(key)
        if k is None:
            k = self.kernels[key] = self.ctx.kernel(program or self.program, name)
            for i, a in enumerate(args):
                if isinstance(a, str):
                    k.set_buf(i, self.buffers[a])
                elif isinstance(a, int):
                    k.set_i32(i, a)
                else:
                    k.set_f64(i, a)
            if name.startswith("line"):
                for i in (3, 4):
                    self.ctx.cl.clSetKernelArg(k._kernel, i, (8 if name.endswith("S") else 16)*self.n, None)
        k.launch_1d(self.queue, items or self.n3, local)

    def solve(self, source, step=None):
        """Apply the inverse of the average momentum operator to `source`, without its divergence. The answer
        becomes B, or with step = (keep, gain) one Chebyshev correction to it."""
        self.run("curlB", source, "s")
        self.run("curlE", "s", "r")
        if step:
            self.run("packS", "r", "xS")
            self.filter("S")
            self.run("improve", "xS", "d", "B", *step)
        else:
            self.run("pack", "r", "x")
            self.filter("")
            self.run("unpack", "x", "B")

    def filter(self, s):
        for name in ("lineF", "lineB"):
            for stride in (1, self.n, self.n*self.n):
                self.run(name+s, "x"+s, "tw"+s, stride, items=2*self.n*self.n*WIDTH, local=WIDTH)
            if name == "lineF":
                self.run("sift"+s, "x"+s, "K", self.mean)

    def guess(self, stage):
        """A first guess at B for this stage. The stages fall at 0, 1/2, 1/2 and 1 of the step, so only the second
        and last move on in time. `whole` and `half` hold B at the start and middle of the latest step."""
        if stage in (1, 3):
            late, early = ("half", "whole") if stage == 1 else ("whole", "half")
            if self.steps:
                self.run("leap", "B", late, early, items=3*self.n3)
            else:
                self.buffers["B"].copy_to(self.queue, self.buffers[early])
        self.steps += stage == 3

    def rates(self, p, Pi, stage):
        self.run("align", p, "F", "G", "D", "flag")
        if self.fresh:
            self.solve(Pi)
            self.fresh, self.steps = False, 0
        elif self.cpu.beta:
            self.guess(stage)
        for step in self.plan[:self.rounds[stage > 0 if self.steps else 2]] if self.cpu.beta else ():
            self.run("curlB", "B", "v")
            self.run("weigh", "v", "G", "w")
            self.run("turning", "v", "w", "G", "s")
            self.run("residual", Pi, "B", "s", "r")
            self.solve("r", step)
        if not self.cpu.beta:
            self.solve(Pi)
        self.run("curlB", "B", "v")
        if self.cpu.beta:
            self.run("curlE", "v", "w")
        self.run("pull", "v", "w", "F", "G", "D", "pull")
        self.run("force", p, "pull", "s")
        self.run("slope", "s", "sigma", "B", "dPi")

    def add(self, x, y, s, out):
        self.run("axpy", x, y, float(s), out, items=3*self.n3)

    def tune(self, top, close=5e-7):
        """Plan the inner solve. After the average operator is inverted what is left lies within 1 -/+ s for the
        largest G, so Chebyshev steps shrink the error by about c a round."""
        self.buffers["flag"].write(self.queue, np.zeros(1, np.int32))
        G = float(fa.stiffness(torch.tensor([min(1.1*top, .999)], dtype=torch.float64), self.cpu.law)[0])**self.cpu.beta
        self.mean = math.ceil(50+50*G)/100
        s = max((self.mean-1)/self.mean, 1e-3)
        c = (1-math.sqrt(1-s*s))/s
        # The first guess is good to about 1e-3 at the start of a step and 1e-2 within it, or 1e-1 with no history.
        self.rounds = [self.fixed or max(2, math.ceil(math.log(x)/math.log(c))) for x in (5e-5, 5e-6, close)]
        self.plan, rho = [(0., 1.)], s
        for _ in range(max(self.rounds)-1):
            new = 1/(2/s-rho)
            self.plan.append((new*rho, 2*new/s))
            rho = new

    def advance(self, p, Pi, steps):
        if steps == 0:
            return p, Pi
        self.load(p, Pi)
        self.go(steps)
        return self.state()

    def load(self, p, Pi):
        for k, x in (("p", p), ("Pi", Pi)):
            self.buffers[k].write(self.queue, torch.stack(list(x)).numpy())
        self.top = None

    def state(self):
        p, Pi = (self.buffers[k].read(self.queue, np.empty((3,)+(self.n,)*3)) for k in ("p", "Pi"))
        if not np.isfinite(p).all():
            raise FloatingPointError("The pairs passed full alignment")
        return tuple(list(torch.from_numpy(x)) for x in (p, Pi))

    def highest(self):
        """The largest q now."""
        if self.top is None:
            self.buffers["flag"].write(self.queue, np.zeros(1, np.int32))
            self.run("align", "p", "F", "G", "D", "flag")
            self.top = float(self.buffers["flag"].read(self.queue, np.zeros(1, np.int32)).view(np.float32)[0])
        return self.top

    def solved(self):
        """B now."""
        self.tune(self.highest(), 1e-8)
        self.fresh = True
        self.rates("p", "Pi", 0)
        self.fresh = True
        return list(torch.from_numpy(self.buffers["B"].read(self.queue, np.empty((3,)+(self.n,)*3))))

    def hand(self, change, share):
        """Add a share of a change {axis: field} to p. Returns the largest q after it."""
        if change is not self.change:
            self.change = change
            x = np.zeros((3,)+(self.n,)*3)
            for i, y in change.items():
                x[i] = y.numpy()
            self.buffers["change"].write(self.queue, x)
        self.add("p", "change", share, "p")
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

    def go(self, steps):
        self.stages = self.stages or (None if self.fixed else Stages(self))
        if self.stages:
            self.stages.go(steps)
        else:
            self.march(steps, self.dt)
        self.top = None

    def march(self, steps, dt):
        """Runge-Kutta steps."""
        b, q = self.buffers, self.queue
        self.tune(self.highest())
        self.fresh = True       # solve once from scratch, which drops any divergence that rounding has left in B
        for step in range(steps):
            b["p"].copy_to(q, b["pt"])
            b["Pi"].copy_to(q, b["Pit"])
            for i, (share, reach) in enumerate(((1/6, .5), (1/3, .5), (1/3, 1.), (1/6, 0.))):
                self.rates("ps" if i else "p", "Pis" if i else "Pi", i)
                self.add("pt", "v", share*dt, "pt")
                self.add("Pit", "dPi", share*dt, "Pit")
                if reach:
                    self.add("p", "v", reach*dt, "ps")
                    self.add("Pi", "dPi", reach*dt, "Pis")
            b["pt"].copy_to(q, b["p"])
            b["Pit"].copy_to(q, b["Pi"])
            top = float(b["flag"].read(q, np.zeros(1, np.int32)).view(np.float32)[0])
            if top >= 1:
                raise FloatingPointError("The pairs passed full alignment")
            self.tune(top)
