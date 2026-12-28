"""slow_pairs.Slowed on the graphics card: gpu_stages.Stages where the magnetic constant M rises as the pairs line up.

B is still a field without ends, and it is still what is solved for. What moves the pairs is H = B/M, so v = curl H. The pull on
the pairs gains -(dM/dq) |H|^2, with q = |p|^2.

M at a stage depends on how the pairs lie there, which depends on H and so on M. That is settled by going round a few times
before each sweep. It takes no solving, only products. In the rounds that correct B, v = curl(b/M) with M as it is midway.
"""
from __future__ import annotations

import math

import numpy as np
import torch

from sim.williamson_fleming import full_aether as fa
from sim.williamson_fleming.collocation import Stuck
from sim.williamson_fleming.gpu_stages import Stages, source
from sim.williamson_fleming.gpu_torque import OCTAVES, SOURCE, HeavyGPU

KERNELS = r"""
#define LOOK(p) real x=1-(SQ(p[c])+SQ(p[c+im])+SQ(p[c+N3])+SQ(p[c+N3+jm])+SQ(p[c+2*N3])+SQ(p[c+2*N3+km]))/2; if(!(x>0)) x=1; \
  int at=min(as_int((float)x), 0x3f7fffff)>>18, row=at-ROW0; real t=(x-as_float((at<<18)|(1<<17)))*as_float((260-(at>>5))<<23);
/* M and dM/dq at the vertices */
kernel void magnet(global const real *p, global const real *m, global const float *dm, global real *M, global float *dM) { WHERE LOOK(p)
  m+=8*row; dm+=8*row; M[c]=POLY(real,m,t); dM[c]=POLY(float,dm,t); }
/* M midway between two states */
kernel void between(global const real *p, global const real *o, global const real *m, global real *M) { WHERE real q=0;
  for(int d=0;d<3;d++) { int e=c+d*N3, b=d==0?im:d==1?jm:km; q+=(SQ(p[e]+o[e])+SQ(p[e+b]+o[e+b]))/8; }
  real x=q<1?1-q:1; int at=min(as_int((float)x), 0x3f7fffff)>>18, row=at-ROW0; real t=(x-as_float((at<<18)|(1<<17)))*as_float((260-(at>>5))<<23);
  m+=8*row; M[c]=POLY(real,m,t); }
#define FACES real f[3]={(M[c]+M[c+jp]+M[c+kp]+M[c+jp+kp])/4,(M[c]+M[c+kp]+M[c+ip]+M[c+ip+kp])/4,(M[c]+M[c+ip]+M[c+jp]+M[c+ip+jp])/4};
/* H = B/M */
kernel void thin(global const real *B, global const real *M, global real *o) { WHERE FACES for(int d=0;d<3;d++) o[c+d*N3]=B[c+d*N3]/f[d]; }
/* 1/M on the faces: [n][3][n][ROW] */
kernel void ease(global const real *M, global float *I) { WHERE FACES for(int d=0;d<3;d++) I[((i*3+d)*N+j)*ROW+k]=1/f[d]; }
/* Take (dM/dq) |H|^2 off the pull */
kernel void lighten(global const real *h, global const float *dM, global real *pull) { WHERE
  global const real *x=h+c, *y=x+N3, *z=y+N3;
  pull[c]-=dM[c]/4*(SQ(x[0])+SQ(x[jm])+SQ(x[km])+SQ(x[jm+km])+SQ(y[0])+SQ(y[km])+SQ(y[im])+SQ(y[km+im])+SQ(z[0])+SQ(z[im])+SQ(z[jm])+SQ(z[im+jm])); }
/* v = curl(b/M) for one complex field */
kernel void swirl(global const float2 *b, global const float *I, global float2 *v) { CUBE FIELD(b) v+=WAVE(0,i,j,k); I+=WAVE(0,i,j,k);
  global const float *f=I, *g=I+SHEET, *h=g+SHEET;
  v[0]=(z[0]*h[0]-z[jm]*h[jm]-y[0]*g[0]+y[km]*g[km])*(float)IH; v[SHEET]=(x[0]*f[0]-x[km]*f[km]-z[0]*h[0]+z[im]*h[im])*(float)IH;
  v[2*SHEET]=(y[0]*g[0]-y[im]*g[im]-x[0]*f[0]+x[jm]*f[jm])*(float)IH; }
"""


def pieces(y):
    """A function of q as polynomials in 1-q, laid out as those of gpu_torque.law_table()."""
    low = np.ldexp(1+np.arange(32)/32, np.arange(-OCTAVES, 0)[:, None]).reshape(-1, 1)
    half = np.ldexp(1/64, np.arange(-OCTAVES, 0)).repeat(32)[:, None]
    x = low+half*(1+np.cos(np.pi*(np.arange(8)+.5)/8))
    powers = ((x-low)/half-1)[..., None]**np.arange(8)
    return np.linalg.solve(powers, y(1-x)[..., None])[..., 0]


class SlowStages(Stages):
    settling = 2        # times round the loop from M to H to the pairs and back, in each sweep

    def __init__(self, gpu, **more):
        super().__init__(gpu, **more)
        cpu, n3, ctx, s = gpu.cpu, gpu.n3, gpu.ctx, self.s
        turns = np.zeros((len(self.l), s))      # nothing here depends on how the stages are mixed
        text = source(s, turns+0j, turns.T+0j, gpu.n, self.keep+1, True)
        self.own = ctx.get_program(f"slow {s} {self.keep} {gpu.head}", gpu.head+SOURCE+text+KERNELS, "float64")
        gpu.buffers |= {f"H{i}": ctx.empty(24*n3) for i in range(s)}
        gpu.buffers |= dict(Mq=ctx.empty(8*n3), dM=ctx.empty(4*n3), ease=ctx.empty(12*gpu.n**2*(gpu.n+2)),
                            m=ctx.from_numpy(pieces(lambda q: cpu.magnetic(q)[0])),
                            dm=ctx.from_numpy(pieces(lambda q: cpu.magnetic(q)[1]).astype(np.float32)))

    def mine(self, name, *args):
        self.gpu.run(name, *args, program=self.own, sizes={})

    def interval(self, H):
        self.fresh = True
        super().interval(H)

    def flow(self, last=False):
        """As Stages.flow(), with H = B/M driving the pairs."""
        g, stages = self.gpu, range(self.s)
        drive = [x for i in stages for x in (f"H{i}", f"P{i}", f"V{i}")]
        if self.fresh:          # M is not known at the stages yet, so begin from how the pairs lie at the start
            self.mine("magnet", "p", "m", "dm", "Mq", "dM")
            for i in stages:
                self.mine("thin", f"B{i}", "Mq", f"H{i}")
        for _ in range(self.settling):
            self.run("spread", "p", *drive, "A")
            for i in stages:
                self.mine("magnet", f"P{i}", "m", "dm", "Mq", "dM")
                self.mine("thin", f"B{i}", "Mq", f"H{i}")
        self.fresh = False
        self.run("spread", "p", *drive, "A")
        for i in stages:
            g.run("align", f"P{i}", "f", "g", "y", "F", "G", f"V{i}", "Y", "top")
            g.run("pull", f"V{i}", "F", "Y", "pull")
            self.mine("magnet", f"P{i}", "m", "dm", "Mq", "dM")
            self.mine("lighten", f"H{i}", "dM", "pull")
            self.run("rate", f"P{i}", "pull", f"B{i}", "sigma", f"R{i}")
            if not last:
                g.run("curl", f"H{i}", "v")
                g.run("turn2", "v", "G", f"S{i}")
        self.evaluations += self.s

    def correct(self, first):
        if first:
            a, b = f"P{self.s//2-1}", f"P{self.s//2}"
            self.mine("between", a, b, "m", "Mq")
            self.mine("ease", "Mq", "ease")
        return super().correct(first)

    def run(self, name, *args, **more):
        """The two kernels of Stages that take a curl of B itself get what this rule needs in its place."""
        if name == "whirl":
            return self.mine("swirl", args[0], "ease", args[1])
        if name == "finish":
            args = [x.replace("B", "H") for x in args]
        super().run(name, *args, **more)

    def tune(self, H):
        """After the average operator is inverted, what is left lies between the least and the most of G/M."""
        q = np.linspace(0, min(1.02*self.top, .999), 400)
        cpu = self.gpu.cpu
        ratio = fa.stiffness(q, cpu.law)**cpu.beta/cpu.magnetic(q)[0]
        low, high = min(1., float(ratio.min())), max(1., float(ratio.max()))
        super().tune(H)
        self.mean = (low+high)/2
        s = max((high-low)/(high+low), .3)
        c = (1-math.sqrt(1-s*s))/s
        self.plan, rho = [(0., 1.)], s
        for _ in range(min(self.most, math.ceil(math.log(.001)/math.log(c)))-1):
            new = 1/(2/s-rho)
            self.plan.append((new*rho, 2*new/s))
            rho = new

    def march(self, H):
        """A single solver step that still sticks. Where M changes a lot over a few cells the sweeps gain less each time,
        however short the step, so give them longer. A sweep that went astray may have left `top` far too high, which slows them all, so
        measure it again. A guess from the past can lead them astray too, so then try without one."""
        usual = self.sweeps, self.give_up
        self.sweeps, self.give_up = 60, .95
        try:
            for _ in range(2):
                self.gpu.top = None
                self.top = self.gpu.highest()
                try:
                    return self.interval(H)
                except Stuck:
                    self.past = []
        finally:
            self.sweeps, self.give_up = usual
        self.creep(H)

    def creep(self, H, parts=10):
        """The same on the processor, by short Runge-Kutta steps, whose field can always be found. That is very slow, but where even
        this step sticks some pairs are close to full alignment. If they pass it, this says so."""
        g = self.gpu
        p, Pi = g.cpu.march(*g.state(), parts, H/parts)
        g.cpu.stiff(p)              # the march looks at every place but the last
        g.load(p, Pi, fresh=False)
        self.time += H
        self.short += 1

    def now(self, close=1e-9):
        """B from p and Pi as they are: an interval of no length."""
        g = self.gpu
        for x in self.names("B"):
            g.run("zero", x, items=3*g.n3)
        self.write("A", 0*self.A)
        self.top, self.fresh, last = g.highest(), True, math.inf
        self.tune(0.)
        for k in range(30):
            self.flow()
            change = self.correct(k == 0)
            size = math.sqrt(self.total("speed", *self.names("V"))[0])
            if change <= close*size or k > 3 and change > .5*last:
                break
            last = change
        self.highest()
        if k and not change <= 1e-6*size:       # some pairs are close to full alignment
            p, Pi = g.state()
            return g.cpu.field(Pi, *g.cpu.stiff(p)[1:3], close)
        return list(torch.from_numpy(g.buffers["B0"].read(g.queue, np.empty((3,)+(g.n,)*3))))


class SlowGPU(HeavyGPU):
    """HeavyGPU for a slow_pairs.Slowed. One that runs `alone`, with no twin, can keep more of its past on the card."""
    alone = False

    def ready(self):
        self.stages = self.stages or SlowStages(self, copies=1 if self.alone else 2)
        return self.stages

    def go(self, steps):
        self.ready().go(steps)
        self.top = None

    def solved(self):
        return self.ready().now()

    def follow(self, twin):
        self.ready().follow(twin.ready())
