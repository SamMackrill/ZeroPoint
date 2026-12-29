"""The steps of both.py on a graphics card, for things that go a long way (along.py). It works with half as many digits. Without a card, along.py takes the same steps with torch."""
from __future__ import annotations

import math

import numpy as np
import torch

from .gpu_backend import get_gpu_context

SOURCE = r"""
#ifdef SECOND
#define TWIST(q) (float4)(0,0,sin(q),cos(q))
#endif
// A turn is (x, y, z; w), and so is each of the four-number waves. A vector has w = 0.
static inline float4 times(float4 a, float4 b) { return (float4)(a.w*b.xyz+b.w*a.xyz+cross(a.xyz,b.xyz), a.w*b.w-dot(a.xyz,b.xyz)); }
static inline float4 undo(float4 a) { return (float4)(-a.xyz, a.w); }
static inline float3 turn(float4 u, float3 v) { float3 t=2*cross(u.xyz,v); return v+u.w*t+cross(u.xyz,t); }

// What pushes everything at each place, and on the three edges that begin there
__kernel void push(__global const float4* p, __global const float4* s, __global const float4* u, __global float4* w, __global float4* v, __global float4* e,
                   __global const float* rim, __global const float4* wall, __global const float4* wind, const int nx, const int ny, const int nz, const float m, const float h, const float hold, const float dt
#ifdef SECOND                                                // the field of the second charge (apart.py): along each edge, and in the fourth place that of the place itself
                   , __global const float4* t, __global float4* r, const float reach, const float strong
#endif
                   ) {
    const int i=get_global_id(0); if (i>=nx*ny*nz) return;
    const int at[3]={i/(ny*nz), i/nz%ny, i%nz}, off[3]={ny*nz, nz, 1}, last[3]={nx-1, ny-1, nz-1};
    const float m2=m*m;
    const float3 P=p[i].xyz; const float4 S=s[i];
    float3 g=(m2*h*h/2*(dot(P,P)-1)+hold*hold*dot(S,S))*P;
    float4 k=hold*hold*dot(P,P)*S;
    const float slow=1/(1+.5f*dt*rim[i]), q=.5f*dt*rim[i];
    const float3 way=P/max(length(P),1e-9f);
#ifdef SECOND
    float4 pull=0; const __global const float* t0=(__global const float*)(t+i);
#endif
    for (int a=0; a<3; a++) {
        if (at[a]) {                                         // the edge that ends here
            const float4 U=undo(u[3*(i-off[a])+a]);
            g+=m2*(P-turn(U,p[i-off[a]].xyz));
#ifdef SECOND
            const __global const float* t1=(__global const float*)(t+i-off[a]);
            k+=S-times(times(U,s[i-off[a]]),TWIST(-t1[a])); pull.w-=t0[3]-t1[3]+t1[a];
#else
            k+=S-times(U,s[i-off[a]]);
#endif
        }
        if (at[a]==last[a]) continue;
        const int j=i+off[a];
#ifdef SECOND
        const __global const float* t1=(__global const float*)(t+j);
        const float4 U=u[3*i+a], T=times(times(U,s[j]),TWIST(t0[a]));
        const float gap=t1[3]-t0[3]+t0[a]; float bend=strong*times(undo(T),S).z-reach*reach*gap; pull.w+=gap;
        for (int o=1; o<3; o++) {
            const int b=(a+o)%3;
            if (at[b]<last[b]) bend-=t0[a]+t1[b]-((__global const float*)(t+i+off[b]))[a]-t0[b];
            if (at[b]) { const __global const float* l=(__global const float*)(t+i-off[b]); bend+=l[a]+((__global const float*)(t+j-off[b]))[b]-t0[a]-l[b]; }
        }
        if (a==0) pull.x=bend; else if (a==1) pull.y=bend; else pull.z=bend;
#else
        const float4 U=u[3*i+a], T=times(U,s[j]);
#endif
        const float3 Q=turn(U,p[j].xyz);
        g+=m2*(P-Q); k+=S-T;
        float3 f=m2*cross(Q,P)+.5f*times(S,undo(T)).xyz;
        for (int o=1; o<3; o++) {                            // the squares beside it, on both sides
            const int b=(a+o)%3;
            if (at[b]<last[b]) f-=2*times(times(U,u[3*j+b]),undo(times(u[3*i+b],u[3*(i+off[b])+a]))).xyz;
            if (at[b]) {
                const int l=i-off[b]; const float4 B=u[3*l+b];
                f+=2*turn(undo(B),times(times(u[3*l+a],u[3*(l+off[a])+b]),undo(times(B,U))).xyz);
            }
        }
        const float out=((__global const float*)(wall+i))[a], blow=((__global const float*)(wind+i))[a];
        e[3*i+a]=(float4)((e[3*i+a].xyz+dt*(f+out*way)+q*blow*way)/(1+q),0);
    }
    w[i]=(float4)((w[i].xyz-dt*g/m2)*slow,0);
    v[i]=(v[i]-dt*k)*slow;
#ifdef SECOND
    r[i]+=dt*pull;
#endif
}

__kernel void move(__global float4* p, __global float4* s, __global float4* u, __global const float4* w, __global const float4* v, __global const float4* e, const int all, const float dt
#ifdef SECOND
                   , __global float4* t, __global const float4* r
#endif
                   ) {
    const int i=get_global_id(0); if (i>=all) return;
    p[i]+=dt*w[i]; s[i]+=dt*v[i];
#ifdef SECOND
    t[i]+=dt*r[i];
#endif
    for (int a=0; a<3; a++) {
        const float3 half_=e[3*i+a].xyz*dt/2; const float z=length(half_);
        u[3*i+a]=normalize(times((float4)((z>1e-6f?sin(z)/z:1.f)*half_,cos(z)),u[3*i+a]));
    }
}
"""


def card():
    """The graphics card, or None"""
    return get_gpu_context("float32")


class Steps:
    """`load` takes everything from a Space, `save` puts it back. `size` is how many places the grid has along x, y and z."""
    second = False

    def __init__(self, context, size):
        self.context, self.queue, self.size, self.items = context, context.queue(), size, math.prod(size)
        program = context.get_program("second" if self.second else "both", "#define SECOND\n"*self.second+SOURCE, "float32")
        self.buffers = {k: context.empty(self.items*(16 if k not in "ue" else 48)) for k in "pswvue"}
        self.buffers |= {"wall": context.empty(self.items*16), "wind": context.empty(self.items*16), "rim": context.empty(self.items*4)}
        self.push, self.move = context.kernel(program, "push"), context.kernel(program, "move")
        for kernel, names in ((self.push, ("p", "s", "u", "w", "v", "e", "rim", "wall", "wind")), (self.move, ("p", "s", "u", "w", "v", "e"))):
            for i, k in enumerate(names):
                kernel.set_buf(i, self.buffers[k])
        for i, n in enumerate(size, 9):
            self.push.set_i32(i, n)
        self.move.set_i32(6, self.items)

    def write(self, name, f):
        self.buffers[name].write(self.queue, f)

    def load(self, space):
        def four(f):                                         # (c, nx, ny, nz) to (nx ny nz, 4). A turn's first number goes last.
            f = f.numpy().reshape(len(f), -1)
            return np.stack([*f[1:], f[0]] if len(f) == 4 else [*f, 0*f[0]], -1).astype(np.float32)

        def edges(fs):
            out = []
            for a, f in enumerate(fs):
                f = torch.nn.functional.pad(f, [0, 0]*(2-a)+[0, 1])
                if len(f) == 4:
                    f.select(a+1, self.size[a]-1)[0] = 1
                out.append(four(f))
            return np.stack(out, 1)
        for k in "pswv":
            self.write(k, four(getattr(space, k)))
        for k in "ue":
            self.write(k, edges(getattr(space, k)))
        self.write("rim", space.rim.numpy().astype(np.float32).reshape(-1))
        for i, x in enumerate((space.m, space.h, space.hold), 12):
            self.push.set_f32(i, x)

    def read(self, name, four=False):
        f = np.empty((self.items*(3 if name in "ue" else 1), 4), np.float32)
        self.buffers[name].read(self.queue, f)
        f = torch.from_numpy(f.astype(np.float64)).reshape(*self.size, -1, 4)
        if four:
            return f[..., 0, :]
        f = f[..., [3, 0, 1, 2]] if name in "usv" else f[..., :3]
        if name in "ue":
            return [f[..., a, :].permute(3, 0, 1, 2).narrow(a+1, 0, self.size[a]-1).contiguous() for a in range(3)]
        return f[..., 0, :].permute(3, 0, 1, 2).contiguous()

    def save(self, space):
        for k in "pswvue":
            setattr(space, k, self.read(k))

    def walls(self, space):
        """What comes in from outside"""
        out, wind = np.zeros((*self.size, 4), np.float32), np.zeros((self.items, 4), np.float32)
        for a, f in enumerate(space.push):
            cut = [slice(None)]*3
            cut[a] = slice(0, self.size[a]-1)
            out[(*cut, a)] = f.numpy()
        for a, f in enumerate(space.wind):
            wind[space.edge.numpy(), a] = f.numpy()
        self.write("wall", out)
        self.write("wind", wind)

    def go(self, steps, dt):
        self.push.set_f32(15, dt)
        self.move.set_f32(7, dt)
        for _ in range(steps):
            self.push.launch_1d(self.queue, self.items)
            self.move.launch_1d(self.queue, self.items)
        self.context.finish(self.queue)


# The constraint solve precedes the float32 steps. Keep its fields and reductions in double.
MEND = r"""
#pragma OPENCL FP_CONTRACT OFF
static double3 rotate_field(double4 u, double3 v) {
    double3 t = 2*cross(u.xyz, v);
    return v + u.w*t + cross(u.xyz, t);
}

static void partial(double value, local double *s, global double *sums) {
    int j = get_local_id(0);
    s[j] = value;
    for (int h = 128; h; h /= 2) {
        barrier(CLK_LOCAL_MEM_FENCE);
        if (j < h) s[j] += s[j+h];
    }
    if (!j) sums[get_group_id(0)] = s[0];
}

kernel void direction(global double4 *d, global const double4 *left,
                      global const double *size, int n, double beta) {
    int i = get_global_id(0);
    if (i < n) d[i] = left[i]/size[i] + beta*d[i];
}

// Gather both incidences of each link, including the inverse turn at its far end.
kernel void rule(global const double4 *d, global double4 *q, global const double4 *p,
                 global const double4 *u, global double *sums, int nx, int ny, int nz, double m2) {
    local double s[256];
    int i = get_global_id(0), n = nx*ny*nz;
    double value = 0;
    if (i < n) {
        double3 v = d[i].xyz, b = p[i].xyz;
        double3 out = p[i].w*v - m2*dot(b,v)*b;
        int stride = ny*nz;
        for (int a = 0; a < 3; ++a) {
            int length = a == 0 ? nx : a == 1 ? ny : nz;
            int x = (i/stride)%length;
            if (x+1 < length)
                out += v - rotate_field(u[a*n+i], d[i+stride].xyz);
            if (x) {
                double4 t = u[a*n+i-stride];
                double3 diff = d[i-stride].xyz - rotate_field(t, v);
                out -= rotate_field((double4)(-t.xyz,t.w), diff);
            }
            stride = a == 0 ? nz : 1;
        }
        q[i] = (double4)(out,0);
        value = dot(v,out);
    }
    partial(value,s,sums);
}

kernel void advance(global double4 *x, global double4 *left, global const double4 *d,
                    global const double4 *q, global const double *size, global double *sums,
                    int n, double k) {
    local double s[256];
    int i = get_global_id(0);
    double value = 0;
    if (i < n) {
        x[i] += k*d[i];
        double4 r = left[i] - k*q[i];
        left[i] = r;
        value = dot(r,r/size[i]);
    }
    partial(value,s,sums);
}
"""


def mend(context, space, mass, size, left, tol):
    """Same preconditioned conjugate gradients as Two.mend, one thread per site."""
    shape, n = size.shape, size.numel()
    queue = context.queue()
    prog = context.get_program("two_mend", MEND, "float64")

    def vector(f, last=0.):
        out = np.empty((*shape, 4), np.float64)
        out[..., :3], out[..., 3] = f.movedim(0, -1).numpy(), last
        return context.from_numpy(out)

    links = np.zeros((3, *shape, 4), np.float64)
    for a, u in enumerate(space.u):
        edge = torch.from_numpy(links[a]).narrow(a, 0, shape[a]-1)
        edge[..., :3], edge[..., 3] = u[1:].movedim(0, -1), u[0]
    turns = context.from_numpy(links)
    del links
    p, r, scale = vector(space.p, mass.numpy()), vector(left), context.from_numpy(size.numpy())
    out = np.zeros((*shape, 4), np.float64)
    x, d, q = context.from_numpy(out), context.from_numpy(out), context.empty(out.nbytes)
    parts = np.empty((n+255)//256, np.float64)
    sums = context.empty(parts.nbytes)

    def kernel(name, buffers, dims):
        k = context.kernel(prog, name)
        for i, buf in enumerate(buffers):
            k.set_buf(i, buf)
        for i, dim in enumerate(dims, len(buffers)):
            k.set_i32(i, dim)
        return k

    direction = kernel("direction", [d, r, scale], [n])
    rule = kernel("rule", [d, q, p, turns, sums], shape)
    rule.set_f64(8, space.m**2)
    advance = kernel("advance", [x, r, d, q, scale, sums], [n])
    old = float((left*(left/size)).sum())
    goal, beta = tol*old, 0.
    for _ in range(1000):
        if old <= goal:
            break
        direction.set_f64(4, beta)
        direction.launch_1d(queue, n)
        rule.launch_1d(queue, n)
        advance.set_f64(7, old/sums.read(queue, parts).sum())
        advance.launch_1d(queue, n)
        new = sums.read(queue, parts).sum()
        beta, old = new/old, new
    return torch.from_numpy(x.read(queue, out)[..., :3]).movedim(-1, 0).contiguous()
