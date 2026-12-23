"""torque_check.Heavy on an OpenCL graphics card: the same equations, grid and time step, in double precision.

Vectors are stored as [3][n][n][n]. A filter in k is applied to two real fields at once, packed as the real
and imaginary parts of one complex field, which works because every filter here is real and even.
"""
from __future__ import annotations

import math

import numpy as np
import torch

from sim.williamson_fleming import full_aether as fa
from sim.williamson_fleming.gpu_backend import get_gpu_context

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

/* F, G = F^beta and D = (dF/dq)/F at the vertices. over[0] is raised if any pair passes full alignment. */
kernel void align(global const real *p, global real *F, global real *G, global real *D, global int *over) { WHERE VEC(p)
  real q=(p[c]*p[c]+p[im]*p[im]+py[c]*py[c]+py[jm]*py[jm]+pz[c]*pz[c]+pz[km]*pz[km])/2;
  if(!(q<1)) { over[0]=1; q=0; }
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
kernel void gauge(global const real *x, global int *o) {        /* largest |x|, as float bits */
  int c=get_global_id(0); if(c<3*N3) atomic_max(o, as_int((float)fabs(x[c]))); }

LINE
kernel void pack(global const real *v, global double2 *x) { int c=get_global_id(0); if(c>=N3) return;
  x[c]=(double2)(v[c],v[c+N3]); x[c+N3]=(double2)(v[c+2*N3],0); }
kernel void sift(global double2 *x, global const real *K, double mean) { int c=get_global_id(0); if(c>=N3) return;
  int i=c/(N*N), j=(c/N)%N, k=c%N; double q=K[i]+K[j]+K[k];
  double s=c==0?0:1/(q*(1+mean*(q+A2*q*q)/GG))/(double)N3; x[c]*=s; x[c+N3]*=s; }
kernel void unpack(global const double2 *x, global real *B, int fresh) { int c=get_global_id(0); if(c>=N3) return;
  if(fresh) { B[c]=x[c].x; B[c+N3]=x[c].y; B[c+2*N3]=x[c+N3].x; }
  else { B[c]+=x[c].x; B[c+N3]+=x[c].y; B[c+2*N3]+=x[c+N3].x; } }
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


def line_source(n, width):
    """Fourier transform along one axis, unrolled for this n. Work-groups of `width` items share one line."""
    lit = lambda x: f"({float(x)!r})"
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
    return "".join(f"#define SIGN ({sign}.0)\n"+code.replace("NAME", name).replace("#define MUL", "#undef MUL\n#define MUL")
                   .replace("#define TURN90", "#undef TURN90\n#define TURN90")+"#undef SIGN\n"
                   for name, sign in (("F", -1), ("B", 1)))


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
        self.rounds = rounds or (1 if cpu.beta == 0 else 3)
        lit = lambda x: f"({float(x)!r})"
        head = "".join(f"#define {k} {v}\n" for k, v in dict(
            N=n, IH=lit(1/cpu.h), A2=lit(cpu.a**2), GG=lit(cpu.g), BETA=lit(cpu.beta), LAW=self.LAWS[cpu.law], W=WIDTH,
            TURN=int(cpu.beta != 0)).items())
        self.program = ctx.get_program(f"torque {head}", head+SOURCE.replace("LINE\n", line_source(n, WIDTH)), "float64")
        size = 24*self.n3
        self.buffers = {k: ctx.empty(size) for k in ("p", "Pi", "ps", "Pis", "pt", "Pit", "B", "v", "w", "s", "r", "dPi")}
        self.buffers |= {k: ctx.empty(size//3) for k in ("F", "G", "D", "pull")}
        self.buffers["x"] = ctx.empty(32*self.n3)
        sigma = np.zeros((3, n, n, n)) if cpu.sigma is None else np.stack([x.expand(n, n, n).numpy() for x in cpu.sigma])
        self.buffers["sigma"] = ctx.from_numpy(sigma)
        t = np.exp(2j*np.pi*np.arange(n)/n)
        self.buffers["tw"] = ctx.from_numpy(np.stack([t.real, t.imag], -1))
        self.buffers["K"] = ctx.from_numpy((2*np.sin(np.pi*np.arange(n)/n)/cpu.h)**2)
        self.buffers["flag"] = ctx.from_numpy(np.zeros(1, np.int32))
        self.kernels, self.fresh = {}, True

    def run(self, name, *args, items=None, local=64):
        """Each distinct call keeps its own kernel object, so its arguments are bound once."""
        key = (name, args)
        k = self.kernels.get(key)
        if k is None:
            k = self.kernels[key] = self.ctx.kernel(self.program, name)
            for i, a in enumerate(args):
                if isinstance(a, str):
                    k.set_buf(i, self.buffers[a])
                elif isinstance(a, int):
                    k.set_i32(i, a)
                else:
                    k.set_f64(i, a)
            if name.startswith("line"):
                for i in (3, 4):
                    self.ctx.cl.clSetKernelArg(k._kernel, i, 16*self.n, None)
        k.launch_1d(self.queue, items or self.n3, local)

    def solve(self, source, fresh):
        """B = (or +=) the inverse of the average momentum operator on `source`, without its divergence."""
        self.run("curlB", source, "s")
        self.run("curlE", "s", "r")
        self.run("pack", "r", "x")
        for name in ("lineF", "lineB"):
            for stride in (1, self.n, self.n*self.n):
                self.run(name, "x", "tw", stride, items=2*self.n*self.n*WIDTH, local=WIDTH)
            if name == "lineF":
                self.run("sift", "x", "K", self.mean)
        self.run("unpack", "x", "B", int(fresh))

    def rates(self, p, Pi):
        self.run("align", p, "F", "G", "D", "flag")
        if self.fresh:
            self.solve(Pi, True)
            self.fresh = False
        for _ in range(self.rounds if self.cpu.beta else 0):
            self.run("curlB", "B", "v")
            self.run("weigh", "v", "G", "w")
            self.run("turning", "v", "w", "G", "s")
            self.run("residual", Pi, "B", "s", "r")
            self.solve("r", False)
        if not self.cpu.beta:
            self.solve(Pi, True)
        self.run("curlB", "B", "v")
        if self.cpu.beta:
            self.run("curlE", "v", "w")
        self.run("pull", "v", "w", "F", "G", "D", "pull")
        self.run("force", p, "pull", "s")
        self.run("slope", "s", "sigma", "B", "dPi")

    def add(self, x, y, s, out):
        self.run("axpy", x, y, float(s), out, items=3*self.n3)

    def advance(self, p, Pi, steps):
        if steps == 0:
            return p, Pi
        b, q, dt = self.buffers, self.queue, self.dt
        b["p"].write(q, torch.stack(list(p)).numpy())
        b["Pi"].write(q, torch.stack(list(Pi)).numpy())
        G = fa.stiffness(self.cpu.q(p), self.cpu.law)**self.cpu.beta
        self.mean = round(float(G.min()+G.max())/2, 3)
        b["flag"].write(q, np.zeros(1, np.int32))
        for step in range(steps):
            b["p"].copy_to(q, b["pt"])
            b["Pi"].copy_to(q, b["Pit"])
            for i, (share, reach) in enumerate(((1/6, .5), (1/3, .5), (1/3, 1.), (1/6, 0.))):
                self.rates("ps" if i else "p", "Pis" if i else "Pi")
                self.add("pt", "v", share*dt, "pt")
                self.add("Pit", "dPi", share*dt, "Pit")
                if reach:
                    self.add("p", "v", reach*dt, "ps")
                    self.add("Pi", "dPi", reach*dt, "Pis")
            b["pt"].copy_to(q, b["p"])
            b["Pit"].copy_to(q, b["Pi"])
            if step % 20 == 19:
                self.ctx.finish(q)
        over = b["flag"].read(q, np.zeros(1, np.int32))
        out = [b[k].read(q, np.empty((3,)+(self.n,)*3)) for k in ("p", "Pi")]
        if over[0] or not np.isfinite(out[0]).all():
            raise FloatingPointError("The pairs passed full alignment")
        return tuple(list(torch.from_numpy(x.copy())) for x in out)
