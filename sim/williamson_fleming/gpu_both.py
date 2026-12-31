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
                   , __global const float4* t, __global float4* r, const float reach, const float strong, __global float4* mean, __global float4* soaked, const float lag, const float rub
#else
                   , const float rub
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
    w[i].xyz-=rub*dt*dot(w[i].xyz,way)*way;
#ifdef SECOND
    r[i]+=dt*pull;
    mean[i]+=dt/lag*(r[i]-mean[i]);                          // near the walls what swings is soaked up, and the field that the two have there anyway stays
    soaked[i]=(float4)((mean[i].xyz-r[i].xyz)*(1-slow),0);
#endif
}

__kernel void move(__global float4* p, __global float4* s, __global float4* u, __global const float4* w, __global const float4* v, __global const float4* e, const int all, const float dt
#ifdef SECOND
                   , __global float4* t, __global float4* r, __global const float4* soaked, const float reach, const int nx, const int ny, const int nz
#endif
                   ) {
    const int i=get_global_id(0); if (i>=all) return;
    p[i]+=dt*w[i]; s[i]+=dt*v[i];
#ifdef SECOND
    const float4 d=soaked[i];                                // what the walls take from the edges changes the places too, or the field would no longer fit to the count
    float gone=d.x+d.y+d.z;
    if (i/(ny*nz)) gone-=soaked[i-ny*nz].x;
    if (i/nz%ny) gone-=soaked[i-nz].y;
    if (i%nz) gone-=soaked[i-1].z;
    r[i]+=(float4)(d.xyz,-gone/(reach*reach));
    t[i]+=dt*r[i];
#endif
    for (int a=0; a<3; a++) {
        const float3 half_=e[3*i+a].xyz*dt/2; const float z=length(half_);
        u[3*i+a]=normalize(times((float4)((z>1e-6f?sin(z)/z:1.f)*half_,cos(z)),u[3*i+a]));
    }
}

// The grid moves by one place along `a` (`Loose.follow` in topple.py), a line of places at a time
__kernel void slide(__global float4* p, __global float4* s, __global float4* u, __global float4* w, __global float4* v, __global float4* e, const int nx, const int ny, const int nz, const int a, const int ahead) {
    const int size[3]={nx, ny, nz}, off[3]={ny*nz, nz, 1}, b=(a+1)%3, c=(a+2)%3, line=get_global_id(0), n=size[a], one=off[a];
    if (line>=size[b]*size[c]) return;
    const int first=line/size[c]*off[b]+line%size[c]*off[c], end=first+(ahead?n-2:0)*one, step=ahead?one:-one;
    const float4 last_u=u[3*end+a], last_e=e[3*end+a];
    int i=ahead?first:first+(n-1)*one;
    for (int k=1; k<n; k++, i+=step) {
        const int j=i+step;
        p[i]=p[j]; s[i]=s[j]; w[i]=w[j]; v[i]=v[j];
        for (int q=0; q<3; q++) { u[3*i+q]=u[3*j+q]; e[3*i+q]=e[3*j+q]; }
    }
    const int beyond=first+(n-1)*one; const float4 still=(float4)(0,0,0,1);       // no edge begins at the last place
    u[3*end+a]=still; e[3*end+a]=ahead?(float4)(turn(undo(last_u),last_e.xyz),0):last_e;
    u[3*beyond+a]=still; e[3*beyond+a]=0;
}
"""


DIAG = r"""
#pragma OPENCL FP_CONTRACT OFF
#define TAU_D 6.283185307179586476925286766559
#define FOUR_PI_D 12.566370614359172953850573533118

static inline double4 times_d(double4 a, double4 b) {
    return (double4)(a.w*b.xyz + b.w*a.xyz + cross(a.xyz, b.xyz), a.w*b.w - dot(a.xyz, b.xyz));
}
static inline double3 turn_d(double4 u, double3 v) {
    double3 t = 2.0 * cross(u.xyz, v);
    return v + u.w * t + cross(u.xyz, t);
}
static inline double count_d(double4 s, double4 v) {
    return s.w*v.z - s.z*v.w - s.x*v.y + s.y*v.x;
}
static inline double sky_d(double3 p, double3 q, double3 r) {
    double a = length(p), b = length(q), c = length(r);
    return 2.0 * atan2(dot(p, cross(q, r)), a*b*c + dot(p, q)*c + dot(q, r)*a + dot(r, p)*b);
}
static inline double4 spinor_d(float4 pf) {
    double3 P = (double3)(pf.x, pf.y, pf.z);
    double3 n = P / fmax(length(P), 1e-9);
    double z = sqrt(0.5 * (1.0 + fabs(n.z)));
    double x = n.x / (2.0 * z), y = n.y / (2.0 * z);
    return (n.z >= 0.0) ? (double4)(z, 0.0, x, y) : (double4)(x, -y, z, 0.0);
}
static inline void reduce_slot(double val, local double *loc, global double *out, int stride, int slot) {
    int j = get_local_id(0);
    loc[j] = val;
    for (int h = 128; h; h >>= 1) {
        barrier(CLK_LOCAL_MEM_FENCE);
        if (j < h) loc[j] += loc[j + h];
    }
    if (!j) out[get_group_id(0) * stride + slot] = loc[0];
    barrier(CLK_LOCAL_MEM_FENCE);
}

__kernel void track_middle(__global const float4* p, __global double* sums, const int nx, const int ny, const int nz) {
    local double loc[256];
    const int i = get_global_id(0), n = nx * ny * nz;
    double qw = 0.0, qx = 0.0, qy = 0.0, qz = 0.0;
    if (i < n) {
        double3 P = (double3)(p[i].x, p[i].y, p[i].z);
        double q0 = fmax(1.0 - dot(P, P), 0.0);
        qw = q0 * q0;
        if (qw <= 1e-3) qw = 0.0;
        else {
            qx = ((double)(i / (ny * nz)) - 0.5 * (double)(nx - 1)) * qw;
            qy = ((double)((i / nz) % ny) - 0.5 * (double)(ny - 1)) * qw;
            qz = ((double)(i % nz) - 0.5 * (double)(nz - 1)) * qw;
        }
    }
    reduce_slot(qw, loc, sums, 4, 0);
    reduce_slot(qx, loc, sums, 4, 1);
    reduce_slot(qy, loc, sums, 4, 2);
    reduce_slot(qz, loc, sums, 4, 3);
}

__kernel void measure_pass1(__global const float4* p, __global const float4* s, __global const float4* u,
                            __global const float4* w, __global const float4* v, __global const float4* e,
                            __global double* sums, const int nx, const int ny, const int nz,
                            const double m, const double h, const double hold
#ifdef SECOND
                            , __global const float4* t, __global const float4* r, const double inv_reach
#endif
                            ) {
    local double loc[256];
    const int i = get_global_id(0), n = nx * ny * nz;
    double vals[9] = {0, 0, 0, 0, 0, 0, 0, 0, 0};
    if (i < n) {
        const int at[3] = {i / (ny * nz), (i / nz) % ny, i % nz};
        const int off[3] = {ny * nz, nz, 1}, last[3] = {nx - 1, ny - 1, nz - 1};
        const double x0 = (double)at[0] - 0.5 * (double)(nx - 1);
        const double y0 = (double)at[1] - 0.5 * (double)(ny - 1);
        const double z0 = (double)at[2] - 0.5 * (double)(nz - 1);
        const double3 P = (double3)(p[i].x, p[i].y, p[i].z);
        const double4 S = (double4)(s[i].x, s[i].y, s[i].z, s[i].w);
        const double3 W = (double3)(w[i].x, w[i].y, w[i].z);
        const double4 V = (double4)(v[i].x, v[i].y, v[i].z, v[i].w);
        const double pp = dot(P, P), ss = dot(S, S), m2 = m * m;
        double eb = m2 * h * h * 0.125 * (pp - 1.0) * (pp - 1.0) + 0.5 * hold * hold * pp * ss
                    + 0.5 * m2 * dot(W, W) + 0.5 * dot(V, V);
        double es = 0.0;
#ifdef SECOND
        const double4 ti = (double4)(t[i].x, t[i].y, t[i].z, t[i].w);
        const double4 ri = (double4)(r[i].x, r[i].y, r[i].z, r[i].w);
        const double inv_r2 = inv_reach * inv_reach;
        es += ri.w * ri.w * inv_r2;
#endif
        for (int a = 0; a < 3; a++) {
            if (at[a] >= last[a]) continue;
            const int j = i + off[a];
            const float4 uf = u[3 * i + a], ef = e[3 * i + a];
            const double4 U = (double4)(uf.x, uf.y, uf.z, uf.w);
            const double3 E = (double3)(ef.x, ef.y, ef.z);
            const double3 Pj = (double3)(p[j].x, p[j].y, p[j].z);
            const double4 Sj = (double4)(s[j].x, s[j].y, s[j].z, s[j].w);
            const double3 dp = P - turn_d(U, Pj);
            double4 T = times_d(U, Sj);
#ifdef SECOND
            const double ta = (a == 0) ? ti.x : (a == 1 ? ti.y : ti.z);
            const double ra = (a == 0) ? ri.x : (a == 1 ? ri.y : ri.z);
            T = times_d(T, (double4)(0.0, 0.0, sin(ta), cos(ta)));
            const double gap = (double)t[j].w - ti.w + ta;
            es += ra * ra + gap * gap * inv_r2;
#endif
            const double4 ds = S - T;
            eb += 0.5 * m2 * dot(dp, dp) + 0.5 * dot(ds, ds) + 0.5 * dot(E, E);
            const int b = (a + 1) % 3;
            if (at[b] < last[b]) {
                const float4 u_jb = u[3 * j + b], u_ib = u[3 * i + b], u_ka = u[3 * (i + off[b]) + a];
                const double4 one = times_d(U, (double4)(u_jb.x, u_jb.y, u_jb.z, u_jb.w));
                const double4 two = times_d((double4)(u_ib.x, u_ib.y, u_ib.z, u_ib.w),
                                            (double4)(u_ka.x, u_ka.y, u_ka.z, u_ka.w));
                eb += 4.0 * (1.0 - dot(one, two));
#ifdef SECOND
                const float4 tj = t[j], tk = t[i + off[b]];
                const double tb_j = (b == 0) ? tj.x : (b == 1 ? tj.y : tj.z);
                const double ta_k = (a == 0) ? tk.x : (a == 1 ? tk.y : tk.z);
                const double tb_i = (b == 0) ? ti.x : (b == 1 ? ti.y : ti.z);
                const double sq = ta + tb_j - ta_k - tb_i;
                es += sq * sq;
#endif
            }
        }
        double q0 = fmax(1.0 - pp, 0.0);
        double qw = q0 * q0;
        if (qw <= 1e-3) qw = 0.0;
        vals[0] = eb;
        vals[1] = es;
        vals[2] = count_d(S, V);
        vals[3] = ss;
        vals[4] = (fabs(x0) * m < 1.0) ? ss : 0.0;
        vals[5] = qw;
        vals[6] = x0 * qw;
        vals[7] = y0 * qw;
        vals[8] = z0 * qw;
    }
    for (int k = 0; k < 9; k++) reduce_slot(vals[k], loc, sums, 9, k);
}

__kernel void sides_stats(__global const float4* p, __global const float4* s, __global const float4* v,
                          __global double* sums, const int nx, const int ny, const int nz,
                          const double mid_x, const int need_sv) {
    local double loc[256];
    const int i = get_global_id(0), n = nx * ny * nz;
    double vals[12] = {0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0};
    if (i < n) {
        const double x0 = (double)(i / (ny * nz)) - 0.5 * (double)(nx - 1);
        const double y0 = (double)((i / nz) % ny) - 0.5 * (double)(ny - 1);
        const double z0 = (double)(i % nz) - 0.5 * (double)(nz - 1);
        const int base = (x0 >= mid_x) ? 6 : 0;
        const double3 P = (double3)(p[i].x, p[i].y, p[i].z);
        double q0 = fmax(1.0 - dot(P, P), 0.0);
        double qw = q0 * q0;
        if (qw > 1e-3) {
            vals[base + 0] = qw;
            vals[base + 1] = x0 * qw;
            vals[base + 2] = y0 * qw;
            vals[base + 3] = z0 * qw;
        }
        if (need_sv) {
            const double4 S = (double4)(s[i].x, s[i].y, s[i].z, s[i].w);
            const double4 V = (double4)(v[i].x, v[i].y, v[i].z, v[i].w);
            vals[base + 4] = dot(S, S);
            vals[base + 5] = count_d(S, V);
        }
    }
    for (int k = 0; k < 12; k++) {
        if (!need_sv && (k == 4 || k == 5 || k == 10 || k == 11)) {
            if (!get_local_id(0)) sums[get_group_id(0) * 12 + k] = 0.0;
            continue;
        }
        reduce_slot(vals[k], loc, sums, 12, k);
    }
}

__kernel void charge_angles(__global const float4* p, __global const float4* u, __global double* angle,
                            const int nx, const int ny, const int nz) {
    const int i = get_global_id(0), n = nx * ny * nz;
    if (i >= n) return;
    const int at[3] = {i / (ny * nz), (i / nz) % ny, i % nz};
    const int off[3] = {ny * nz, nz, 1}, last[3] = {nx - 1, ny - 1, nz - 1};
    const double4 sp0 = spinor_d(p[i]);
    const double a0 = sp0.x, b0 = sp0.y, c0 = sp0.z, d0 = sp0.w;
    for (int a = 0; a < 3; a++) {
        if (at[a] >= last[a]) continue;
        const float4 uf = u[3 * i + a];
        const double U = uf.w, A = -uf.x, B = -uf.y, C = -uf.z;
        const double4 sp1 = spinor_d(p[i + off[a]]);
        const double p_ = sp1.x, q_ = sp1.y, r_ = sp1.z, s_ = sp1.w;
        const double xr = U*p_ - C*q_ + B*r_ - A*s_;
        const double xi = U*q_ + C*p_ + A*r_ + B*s_;
        const double yr = U*r_ - B*p_ - A*q_ + C*s_;
        const double yi = U*s_ + A*p_ - B*q_ - C*r_;
        angle[3 * i + a] = atan2(a0*xi - b0*xr + c0*yi - d0*yr, a0*xr + b0*xi + c0*yr + d0*yi);
    }
}

__kernel void charge_left(__global const double* angle, __global const float* rim, __global double* sums,
                          const int nx, const int ny, const int nz, const double mid_x) {
    local double loc[256];
    const int i = get_global_id(0), n = nx * ny * nz;
    double ch = 0.0;
    if (i < n) {
        const int at[3] = {i / (ny * nz), (i / nz) % ny, i % nz};
        if (at[0] < nx - 1 && at[1] < ny - 1 && at[2] < nz - 1 && rim[i] < 0.1f) {
            const double x0 = (double)at[0] - 0.5 * (double)(nx - 1);
            if (x0 + 0.5 < mid_x) {
                const int off[3] = {ny * nz, nz, 1};
                double total = 0.0;
                for (int c = 0; c < 3; c++) {
                    const int a = (c + 1) % 3, b = (c + 2) % 3;
                    const int i0 = i, i1 = i + off[c];
                    double v0 = angle[3*i0 + a] + angle[3*(i0 + off[a]) + b]
                              - angle[3*(i0 + off[b]) + a] - angle[3*i0 + b];
                    v0 -= TAU_D * rint(v0 / TAU_D);
                    double v1 = angle[3*i1 + a] + angle[3*(i1 + off[a]) + b]
                              - angle[3*(i1 + off[b]) + a] - angle[3*i1 + b];
                    v1 -= TAU_D * rint(v1 / TAU_D);
                    total += v1 - v0;
                }
                ch = rint(total / TAU_D);
            }
        }
    }
    reduce_slot(ch, loc, sums, 1, 0);
}

__kernel void walls_two(__global const float* rim, __global float4* wall, __global float4* wind,
                        __global const double* src, const int nsrc, const int nx, const int ny, const int nz) {
    const int i = get_global_id(0), n = nx * ny * nz;
    if (i >= n) return;
    const int at[3] = {i / (ny * nz), (i / nz) % ny, i % nz};
    const int last[3] = {nx - 1, ny - 1, nz - 1};
    const double3 X = (double3)((double)at[0] - 0.5 * (double)(nx - 1),
                                (double)at[1] - 0.5 * (double)(ny - 1),
                                (double)at[2] - 0.5 * (double)(nz - 1));
    if (nsrc > 0 && (at[0] == 0 || at[0] == last[0] || at[1] == 0 || at[1] == last[1] || at[2] == 0 || at[2] == last[2])) {
        double wo[3] = {0.0, 0.0, 0.0};
        for (int a = 0; a < 3; a++) {
            if (at[a] >= last[a]) continue;
            const double3 along = (a == 0) ? (double3)(1, 0, 0) : (a == 1 ? (double3)(0, 1, 0) : (double3)(0, 0, 1));
            for (int b = 0; b < 3; b++) {
                if (b == a) continue;
                const double3 over = (b == 0) ? (double3)(1, 0, 0) : (b == 1 ? (double3)(0, 1, 0) : (double3)(0, 0, 1));
                for (int side = 0; side < 2; side++) {
                    if ((side == 0 && at[b] != 0) || (side == 1 && at[b] != last[b])) continue;
                    double f = 0.0;
                    for (int k = 0; k < nsrc; k++) {
                        const double much = src[k * 13];
                        const double3 from_ = (double3)(src[k * 13 + 4], src[k * 13 + 5], src[k * 13 + 6]);
                        const double3 p0 = X - from_ - (side ? (double3)(0.0) : over);
                        f += much * (sky_d(p0, p0 + along, p0 + along + over) + sky_d(p0, p0 + along + over, p0 + over));
                    }
                    wo[a] += side ? f : -f;
                }
            }
        }
        wall[i] = (float4)((float)wo[0], (float)wo[1], (float)wo[2], 0.0f);
    } else {
        wall[i] = (float4)(0.0f);
    }
    if (nsrc > 0 && rim[i] > 0.0f) {
        double wv[3] = {0.0, 0.0, 0.0};
        for (int k = 0; k < nsrc; k++) {
            const double much = src[k * 13];
            const double3 xk = (double3)(src[k * 13 + 1], src[k * 13 + 2], src[k * 13 + 3]);
            const double3 fk = (double3)(src[k * 13 + 4], src[k * 13 + 5], src[k * 13 + 6]);
            const double3 vk = (double3)(src[k * 13 + 7], src[k * 13 + 8], src[k * 13 + 9]);
            const double3 mag = (double3)(src[k * 13 + 10], src[k * 13 + 11], src[k * 13 + 12]);
            for (int a = 0; a < 3; a++) {
                double3 q = X - xk, d = X - fk;
                if (a == 0) { q.x += 0.5; d.x += 0.5; }
                else if (a == 1) { q.y += 0.5; d.y += 0.5; }
                else { q.z += 0.5; d.z += 0.5; }
                const double near2 = dot(q, q) + 0.25, near = sqrt(near2);
                const double far2 = dot(d, d) + 0.25, far = sqrt(far2);
                const double3 cvd = cross(vk, d);
                const double cvda = (a == 0) ? cvd.x : (a == 1 ? cvd.y : cvd.z);
                const double qa = (a == 0) ? q.x : (a == 1 ? q.y : q.z);
                const double maga = (a == 0) ? mag.x : (a == 1 ? mag.y : mag.z);
                wv[a] += -much * cvda / (far2 * far) - (3.0 * dot(mag, q) * qa / near2 - maga) / (near2 * near * FOUR_PI_D);
            }
        }
        wind[i] = (float4)((float)wv[0], (float)wv[1], (float)wv[2], 0.0f);
    } else {
        wind[i] = (float4)(0.0f);
    }
}

// For one that may turn any way (topple.py): the middle of its charge, and the field at places far out. `where` says for each place which site (times 6), which way (times 2), and whether we want the electric field through the square there or the magnetic one along the edge.
__kernel void track_one(__global const float4* p, __global double* sums, const int nx, const int ny, const int nz) {
    local double loc[256];
    const int i = get_global_id(0);
    double4 q = (double4)(0.0);
    if (i < nx * ny * nz) {
        const double3 P = (double3)(p[i].x, p[i].y, p[i].z);
        const double less = fmax(1.0 - dot(P, P), 0.0), much = less * less > 1e-4 ? less * less : 0.0;
        q = much * (double4)(1.0, i / (ny * nz) - 0.5 * (nx - 1), (i / nz) % ny - 0.5 * (ny - 1), i % nz - 0.5 * (nz - 1));
    }
    reduce_slot(q.x, loc, sums, 4, 0);
    reduce_slot(q.y, loc, sums, 4, 1);
    reduce_slot(q.z, loc, sums, 4, 2);
    reduce_slot(q.w, loc, sums, 4, 3);
}

__kernel void field_at(__global const float4* p, __global const float4* u, __global const float4* e, __global const int* where, __global double* out,
                       const int many, const int ny, const int nz) {
    const int n = get_global_id(0);
    if (n >= many) return;
    const int i = where[n] / 6, a = where[n] / 2 % 3, off[3] = {ny * nz, nz, 1};
    if (where[n] % 2) {
        const double3 there = turn_d(convert_double4(u[3 * i + a]), convert_double3(p[i + off[a]].xyz));
        out[n] = 0.5 * dot(convert_double3(e[3 * i + a].xyz), convert_double3(p[i].xyz) + there);
        return;
    }
    const int b = (a + 1) % 3, c = (a + 2) % 3, j = i + off[b], k = i + off[c];
    const double4 B = convert_double4(u[3 * i + b]), C = convert_double4(u[3 * i + c]);
    const double4 one = times_d(B, convert_double4(u[3 * j + c])), two = times_d(C, convert_double4(u[3 * k + b]));
    const double4 turned = times_d(one, (double4)(-two.xyz, two.w));
    const double3 pairs = convert_double3(p[i].xyz) + turn_d(B, convert_double3(p[j].xyz)) + turn_d(C, convert_double3(p[k].xyz)) + turn_d(one, convert_double3(p[j + off[c]].xyz));
    out[n] = -0.5 * sign(turned.w) * dot(turned.xyz, pairs);
}

static inline double4 unit_d(float4 a) { const double4 q = convert_double4(a); return q / length(q); }
static inline double4 undo_d(double4 a) { return (double4)(-a.xyz, a.w); }

// Which way the energy runs at a place, as `Space.flow` has it in both.py, and in the fourth number how much energy there is (`Loose.thick` in topple.py)
static inline double4 runs_d(__global const float4* p, __global const float4* s, __global const float4* u, __global const float4* w, __global const float4* v, __global const float4* e,
                             const int i, const int nx, const int ny, const int nz, const double m, const double h, const double hold) {
    const int at[3] = {i / (ny * nz), (i / nz) % ny, i % nz}, off[3] = {ny * nz, nz, 1}, last[3] = {nx - 1, ny - 1, nz - 1};
    const double3 P = convert_double3(p[i].xyz), W = convert_double3(w[i].xyz);
    const double4 S = convert_double4(s[i]), V = convert_double4(v[i]);
    const double m2 = m * m, pp = dot(P, P);
    double much = 0.5 * m2 * dot(W, W) + 0.5 * dot(V, V) + m2 * h * h / 8 * (pp - 1) * (pp - 1) + 0.5 * hold * hold * pp * dot(S, S);
    double3 dp[3], field[3], swirl[3];
    double4 ds[3];
    for (int a = 0; a < 3; a++) {
        dp[a] = field[a] = 0; ds[a] = 0;
        for (int back = 0; back < 2; back++) {               // the edge that begins here, and the one that ends here
            if (back ? !at[a] : at[a] == last[a]) continue;
            const int k = back ? i - off[a] : i, j = back ? k : i + off[a];
            const double4 there = unit_d(u[3 * k + a]), U = back ? undo_d(there) : there;
            const double3 E = convert_double3(e[3 * k + a].xyz), step = turn_d(U, convert_double3(p[j].xyz)) - P;
            const double4 more = times_d(U, convert_double4(s[j])) - S;
            const double way = back ? -0.5 : 0.5;
            dp[a] += way * step; ds[a] += way * more; field[a] += 0.5 * (back ? turn_d(U, E) : E);
            much += 0.25 * (m2 * dot(step, step) + dot(more, more) + dot(E, E));
        }
    }
    for (int c = 0; c < 3; c++) {                            // the squares round here, brought to this corner
        const int a = (c + 1) % 3, b = (c + 2) % 3;
        double3 all = 0;
        int over = 0;
        for (int q = 0; q < 4; q++) {
            const int x = q / 2, y = q % 2;
            if (at[a] < x || at[a] - x >= last[a] || at[b] < y || at[b] - y >= last[b]) continue;
            const int k = i - x * off[a] - y * off[b];
            const double4 A = unit_d(u[3 * k + a]), B = unit_d(u[3 * k + b]), C = unit_d(u[3 * (k + off[a]) + b]), D = unit_d(u[3 * (k + off[b]) + a]);
            const double4 one = times_d(A, C), two = times_d(B, D);
            double3 f = 2 * times_d(one, undo_d(two)).xyz;
            if (x) f = turn_d(undo_d(A), f);
            if (y) f = turn_d(undo_d(x ? C : B), f);
            all += f; over++; much += 1 - dot(one, two);
        }
        swirl[c] = all / max(over, 1);
    }
    double run[3];
    for (int a = 0; a < 3; a++) {
        const int b = (a + 1) % 3, c = (a + 2) % 3;
        run[a] = -dot(V, ds[a]) - m2 * dot(W, dp[a]) - dot(field[b], swirl[c]) + dot(field[c], swirl[b]);
    }
    return (double4)(run[0], run[1], run[2], much);
}

// All that `Loose.row` wants to know: energy, count, how much wave, its middle and its shape, how much goes along and how much round
__kernel void measure_one(__global const float4* p, __global const float4* s, __global const float4* u, __global const float4* w, __global const float4* v, __global const float4* e,
                          __global double* sums, const int nx, const int ny, const int nz, const double m, const double h, const double hold) {
    local double loc[256];
    const int i = get_global_id(0);
    double all[18] = {0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0};
    if (i < nx * ny * nz) {
        const double4 run = runs_d(p, s, u, w, v, e, i, nx, ny, nz, m, h, hold), S = convert_double4(s[i]);
        const double3 x = (double3)(i / (ny * nz) - 0.5 * (nx - 1), (i / nz) % ny - 0.5 * (ny - 1), i % nz - 0.5 * (nz - 1)), round = cross(x, run.xyz);
        const double q = dot(S, S);
        all[0] = run.w; all[1] = count_d(S, convert_double4(v[i])); all[2] = q;
        all[3] = q * x.x; all[4] = q * x.y; all[5] = q * x.z;
        all[6] = q * x.x * x.x; all[7] = q * x.y * x.y; all[8] = q * x.z * x.z; all[9] = q * x.x * x.y; all[10] = q * x.y * x.z; all[11] = q * x.z * x.x;
        all[12] = run.x; all[13] = run.y; all[14] = run.z; all[15] = round.x; all[16] = round.y; all[17] = round.z;
    }
    for (int k = 0; k < 18; k++) reduce_slot(all[k], loc, sums, 18, k);
}

// The picture that `shot` in topple.py takes, at places between those of the grid
__kernel void shot_one(__global const float4* p, __global const float4* s, __global const float4* u, __global const float4* w, __global const float4* v, __global const float4* e,
                       __global const double* where, __global float4* out, const int many, const int nx, const int ny, const int nz, const double m, const double h, const double hold, const double full, const double least) {
    const int n = get_global_id(0);
    if (n >= many) return;
    const double3 x = vload3(n, where);
    const int a = (int)floor(x.x), b = (int)floor(x.y), c = (int)floor(x.z);
    if (a < 0 || b < 0 || c < 0 || a > nx - 2 || b > ny - 2 || c > nz - 2) { out[n] = (float4)(0.5f, 0.5f, 0.5f, 0); return; }
    double4 all = 0;
    for (int k = 0; k < 8; k++) {
        const int q = k / 4, r = k / 2 % 2, t = k % 2, i = ((a + q) * ny + b + r) * nz + c + t;
        const double4 run = runs_d(p, s, u, w, v, e, i, nx, ny, nz, m, h, hold), S = convert_double4(s[i]);
        all += (q ? x.x - a : 1 - x.x + a) * (r ? x.y - b : 1 - x.y + b) * (t ? x.z - c : 1 - x.z + c) * (double4)(run.xyz / (run.w + least), sqrt(dot(S, S) / full));
    }
    out[n] = convert_float4(all);
}

__kernel void press_two(__global float4* s, __global float4* v, const int nx, const int ny, const int nz,
                        const double mid_x, const double center_x, const double c0, const double c1) {
    const int i = get_global_id(0), n = nx * ny * nz;
    if (i >= n) return;
    const double x0 = (double)(i / (ny * nz)) - 0.5 * (double)(nx - 1);
    const double angle = ((x0 < mid_x) ? c0 : c1) * (x0 - center_x);
    const double4 q = (double4)(0.0, 0.0, sin(angle), cos(angle));
    const double4 S = (double4)(s[i].x, s[i].y, s[i].z, s[i].w);
    const double4 V = (double4)(v[i].x, v[i].y, v[i].z, v[i].w);
    const double4 ns = times_d(S, q), nv = times_d(V, q);
    s[i] = (float4)((float)ns.x, (float)ns.y, (float)ns.z, (float)ns.w);
    v[i] = (float4)((float)nv.x, (float)nv.y, (float)nv.z, (float)nv.w);
}

__kernel void shot_slice(__global const float4* p, __global const float4* s, __global const float4* v,
                         __global const float4* aux, __global double* out,
                         const int ny, const int nz, const int ax, const int by, const int kz, const int sx, const int sy) {
    const int idx = get_global_id(0), npix = sx * sy;
    if (idx >= npix) return;
    const int px = idx / sy, py = idx % sy;
    const int i = ((ax + px) * ny + (by + py)) * nz + kz;
    const double4 S = (double4)(s[i].x, s[i].y, s[i].z, s[i].w);
    const double4 V = (double4)(v[i].x, v[i].y, v[i].z, v[i].w);
    out[idx] = dot(S, S);
    out[npix + idx] = count_d(S, V);
#ifdef SECOND
    out[2 * npix + idx] = (double)aux[i].w;
#else
    const double3 P = (double3)(p[i].x, p[i].y, p[i].z);
    const float4 e0 = aux[3 * i + 2], e1 = aux[3 * (i - 1) + 2];
    const double3 E = 0.5 * ((double3)(e0.x, e0.y, e0.z) + (double3)(e1.x, e1.y, e1.z));
    out[2 * npix + idx] = dot(E, P) / fmax(length(P), 0.05);
#endif
}
"""


def card():
    """The graphics card, or None"""
    return get_gpu_context("float32")

# An aether that gives and takes (alike.py). `feed` changes the wave. The fields then don't quite fit to it any more. What is missing has to come in from round about: `flow` says how much, and `fit` lets it in.
FEED = SOURCE[:SOURCE.index("// What pushes everything")]+r"""
__kernel void feed(__global const float4* s, __global float4* v, const int all, const float m, const float rate, const float least, const float enough, const float dt) {
    const int i=get_global_id(0); if (i>=all) return;
    const float4 round=times(s[i],(float4)(0,0,1,0));
    const float much=dot(s[i],s[i])/(m*m), way=dot(round,v[i])<0?-1.f:1.f;
    v[i]+=dt*m*m*rate*(much-least)*(enough-much)*way*round;
}

__kernel void flow(__global const float4* p, __global const float4* s, __global const float4* u, __global const float4* w, __global const float4* v, __global const float4* e, __global const float* rim,
                   __global float4* less, const int nx, const int ny, const int nz, const float m, const int waves, const float dt2) {
    const int i=get_global_id(0); if (i>=nx*ny*nz) return;
    const int at[3]={i/(ny*nz), i/nz%ny, i%nz}, off[3]={ny*nz, nz, 1}, last[3]={nx-1, ny-1, nz-1};
    float3 f=m*m*cross(p[i].xyz,w[i].xyz)+.5f*times(v[i],undo(s[i])).xyz;
    for (int a=0; a<3; a++) {
        const int j=i-off[a];
        if (at[a]<last[a]) f+=e[3*i+a].xyz;
        if (at[a]) f-=turn(undo(u[3*j+a]),e[3*j+a].xyz);
    }
    int d=nx; for (int a=0; a<3; a++) d=min(d,min(at[a],last[a]-at[a]));
    const float far=clamp((16-d)/9.f,0.f,1.f);
    if (rim[i]) less[i]=0;
    else if (waves) less[i].xyz=(1-.3f*far*far)*less[i].xyz+dt2*f;    // it runs in at the speed of light, and gets out at the walls
    else less[i].xyz=.6f*f/(.7f*m*m*dot(p[i].xyz,p[i].xyz)+.25f*dot(s[i],s[i])+6);        // it seeps in
}

__kernel void fit(__global const float4* p, __global const float4* s, __global const float4* u, __global float4* w, __global float4* v, __global float4* e, __global const float4* less, const int nx, const int ny, const int nz) {
    const int i=get_global_id(0); if (i>=nx*ny*nz) return;
    const int at[3]={i/(ny*nz), i/nz%ny, i%nz}, off[3]={ny*nz, nz, 1}, last[3]={nx-1, ny-1, nz-1};
    const float3 x=less[i].xyz;
    for (int a=0; a<3; a++) if (at[a]<last[a]) e[3*i+a].xyz-=x-turn(u[3*i+a],less[i+off[a]].xyz);
    w[i].xyz-=cross(x,p[i].xyz);
    v[i]-=.5f*times((float4)(x,0),s[i]);
}

__kernel void slide_flow(__global float4* less, const int nx, const int ny, const int nz, const int a, const int ahead) {
    const int size[3]={nx, ny, nz}, off[3]={ny*nz, nz, 1}, b=(a+1)%3, c=(a+2)%3, line=get_global_id(0), n=size[a], one=off[a];
    if (line>=size[b]*size[c]) return;
    const int first=line/size[c]*off[b]+line%size[c]*off[c], step=ahead?one:-one;
    int i=ahead?first:first+(n-1)*one;
    for (int k=1; k<n; k++, i+=step) less[i]=less[i+step];
    less[i]=0;
}

// One push on the hole in the pairs, along x, y and z
__kernel void jostle(__global const float4* p, __global float4* w, const int nx, const int ny, const int nz, const float fx, const float fy, const float fz) {
    const int i=get_global_id(0); if (i>=nx*ny*nz) return;
    const int at[3]={i/(ny*nz), i/nz%ny, i%nz}, off[3]={ny*nz, nz, 1}, last[3]={nx-1, ny-1, nz-1};
    const float f[3]={fx,fy,fz}; float more=0;
    for (int a=0; a<3; a++) if (at[a] && at[a]<last[a]) more+=f[a]*.5f*(length(p[i+off[a]].xyz)-length(p[i-off[a]].xyz));
    w[i].xyz+=more*p[i].xyz/max(length(p[i].xyz),1e-9f);
}
"""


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
        self.program, self._slide, self._diag, self.first, self.shove = program, None, None, [], None

    def _init_diag(self):
        if self._diag is not None:
            return self._diag
        ctx, size = self.context, self.size
        prog = ctx.get_program("second_diag" if self.second else "both_diag", "#define SECOND\n"*self.second+DIAG, "float64")
        groups = (self.items + 255) // 256
        sums = ctx.empty(groups * 12 * 8)
        src_buf = ctx.empty(26 * 8)
        k_mid = ctx.kernel(prog, "track_middle")
        k_mid.set_buf(0, self.buffers["p"]); k_mid.set_buf(1, sums)
        for i, n in enumerate(size, 2): k_mid.set_i32(i, n)
        k_meas = ctx.kernel(prog, "measure_pass1")
        for i, name in enumerate(("p", "s", "u", "w", "v", "e")): k_meas.set_buf(i, self.buffers[name])
        k_meas.set_buf(6, sums)
        for i, n in enumerate(size, 7): k_meas.set_i32(i, n)
        if self.second:
            k_meas.set_buf(13, self.buffers["t"]); k_meas.set_buf(14, self.buffers["r"])
        k_sides = ctx.kernel(prog, "sides_stats")
        for i, name in enumerate(("p", "s", "v")): k_sides.set_buf(i, self.buffers[name])
        k_sides.set_buf(3, sums)
        for i, n in enumerate(size, 4): k_sides.set_i32(i, n)
        k_walls = ctx.kernel(prog, "walls_two")
        k_walls.set_buf(0, self.buffers["rim"]); k_walls.set_buf(1, self.buffers["wall"])
        k_walls.set_buf(2, self.buffers["wind"]); k_walls.set_buf(3, src_buf)
        for i, n in enumerate(size, 5): k_walls.set_i32(i, n)
        k_press = ctx.kernel(prog, "press_two")
        k_press.set_buf(0, self.buffers["s"]); k_press.set_buf(1, self.buffers["v"])
        for i, n in enumerate(size, 2): k_press.set_i32(i, n)
        k_shot = ctx.kernel(prog, "shot_slice")
        for i, name in enumerate(("p", "s", "v")): k_shot.set_buf(i, self.buffers[name])
        k_shot.set_buf(3, self.buffers["r" if self.second else "e"])
        k_shot.set_i32(5, size[1]); k_shot.set_i32(6, size[2])
        self._diag = dict(prog=prog, groups=groups, sums=sums, src=src_buf,
                          parts4=np.empty((groups, 4), np.float64),
                          parts9=np.empty((groups, 9), np.float64),
                          parts12=np.empty((groups, 12), np.float64),
                          parts1=np.empty(groups, np.float64),
                          mid=k_mid, meas=k_meas, sides=k_sides, walls=k_walls, press=k_press, shot=k_shot,
                          ang_buf=None, k_ang=None, k_chg=None, shot_buf=None, shot_out=None)
        return self._diag

    def write(self, name, f):
        self.buffers[name].write(self.queue, f)

    def load(self, space):
        def four(f):                                         # (c, nx, ny, nz) to (*size, 4). A turn's first number goes last.
            a = f.numpy().astype(np.float32, copy=False)
            out = np.zeros((*self.size, 4), np.float32)
            if len(a) == 4:
                out[..., :3] = np.moveaxis(a[1:], 0, -1)
                out[..., 3] = a[0]
            else:
                out[..., :3] = np.moveaxis(a, 0, -1)
            return out

        def edges(fs):
            out = np.zeros((*self.size, 3, 4), np.float32)
            for a, f in enumerate(fs):
                a_np = f.numpy().astype(np.float32, copy=False)
                sl = [slice(None)]*3
                sl[a] = slice(0, self.size[a]-1)
                view = out[tuple(sl)]
                if len(a_np) == 4:
                    view[..., a, :3] = np.moveaxis(a_np[1:], 0, -1)
                    view[..., a, 3] = a_np[0]
                    sl[a] = self.size[a]-1
                    out[tuple(sl)][..., a, 3] = 1.
                else:
                    view[..., a, :3] = np.moveaxis(a_np, 0, -1)
            return out
        for k in "pswv":
            self.write(k, four(getattr(space, k)))
        for k in "ue":
            self.write(k, edges(getattr(space, k)))
        self.write("rim", space.rim.numpy().astype(np.float32).reshape(-1))
        for i, x in enumerate((space.m, space.h, space.hold), 12):
            self.push.set_f32(i, x)
        if not self.second:
            self.push.set_f32(16, getattr(space, "rub", 0.))
        if self.context.has_fp64:
            d = self._init_diag()
            d["meas"].set_f64(10, float(space.m))
            d["meas"].set_f64(11, float(space.h))
            d["meas"].set_f64(12, float(space.hold))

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
        if not hasattr(self, "_wall_host"):
            self._wall_host = np.zeros((*self.size, 4), np.float32)
            self._wind_host = np.zeros((self.items, 4), np.float32)
        out, wind = self._wall_host, self._wind_host
        out.fill(0)
        wind.fill(0)
        for a, f in enumerate(space.push):
            cut = [slice(None)]*3
            cut[a] = slice(0, self.size[a]-1)
            out[(*cut, a)] = f.numpy()
        edge = getattr(space, "_edge_np", None)
        if edge is None:
            edge = space._edge_np = space.edge.numpy()
        for a, f in enumerate(space.wind):
            wind[edge, a] = f.numpy()
        self.write("wall", out)
        self.write("wind", wind)

    def walls_two(self, space):
        """Compute Two.beyond() wall and wind fields directly on the card in double precision."""
        up = float(space.magnet)
        self.walls_of([(float(much), one["x"], from_, one["v"], torch.tensor([0., 0., much*(-up if one["over"] else up)])) for one, (much, from_) in zip(space.ones, space.sources())])

    def walls_of(self, sources):
        """The same for up to two sources: how much charge, where it is, where its field seems to come from, how fast it goes, and its magnet"""
        d = self._init_diag()
        nsrc, data = len(sources), np.zeros(26, np.float64)
        for k, (much, *vectors) in enumerate(sources):
            data[13*k], data[13*k+1:13*k+13] = much, torch.cat(vectors).numpy()
        if nsrc:
            d["src"].write(self.queue, data, blocking=True)
        d["walls"].set_i32(4, nsrc)
        d["walls"].launch_1d(self.queue, self.items)

    def track_middle(self):
        """Return (q_sum, mid_x, middle_vec) from apart_weight on the card."""
        d = self._init_diag()
        d["mid"].launch_1d(self.queue, self.items)
        d["sums"].read(self.queue, d["parts4"], d["parts4"].nbytes)
        q, qx, qy, qz = d["parts4"].sum(axis=0)
        mid_x = float(qx / max(q, 1e-12))
        middle = torch.tensor([qx/q, qy/q, qz/q], dtype=torch.float64) if q > 1. else torch.zeros(3, dtype=torch.float64)
        return float(q), mid_x, middle

    def middle(self):
        """The middle of one charge, as `Space.middle` has it"""
        d = self._init_diag()
        if "one" not in d:
            d["one"] = self.context.kernel(d["prog"], "track_one")
            d["one"].set_buf(0, self.buffers["p"]); d["one"].set_buf(1, d["sums"])
            for i, n in enumerate(self.size, 2): d["one"].set_i32(i, n)
        d["one"].launch_1d(self.queue, self.items)
        d["sums"].read(self.queue, d["parts4"], d["parts4"].nbytes)
        q, *x = d["parts4"].sum(axis=0)
        return torch.tensor(x, dtype=torch.float64)/q

    def measure_one(self, space):
        """The sums that the kernel of this name takes"""
        d = self._init_diag()
        if "whole" not in d:
            kernel, out = self.context.kernel(d["prog"], "measure_one"), self.context.empty(d["groups"]*18*8)
            for i, k in enumerate("psuwve"): kernel.set_buf(i, self.buffers[k])
            kernel.set_buf(6, out)
            for i, n in enumerate(self.size, 7): kernel.set_i32(i, n)
            d["whole"] = kernel, out
        kernel, out = d["whole"]
        for i, x in enumerate((space.m, space.h, space.hold), 10): kernel.set_f64(i, float(x))
        kernel.launch_1d(self.queue, self.items)
        return out.read(self.queue, np.empty((d["groups"], 18), np.float64)).sum(0)

    def shot_one(self, space, where, full, least):
        """How fast the energy runs along x, y and z, and how much wave there is, at places given in steps of the grid from its corner"""
        d, many = self._init_diag(), len(where)
        kernel, spots, out = self.context.kernel(d["prog"], "shot_one"), self.context.from_numpy(np.ascontiguousarray(where, np.float64)), self.context.empty(many*16)
        for i, b in enumerate((*(self.buffers[k] for k in "psuwve"), spots, out)): kernel.set_buf(i, b)
        for i, n in enumerate((many, *self.size), 8): kernel.set_i32(i, n)
        for i, x in enumerate((space.m, space.h, space.hold, full, least), 12): kernel.set_f64(i, float(x))
        kernel.launch_1d(self.queue, many)
        return out.read(self.queue, np.empty((many, 4), np.float32))

    def feeds(self, m, rate, least, enough, waves=False):
        """From now on the aether gives and takes before each step. What it gives seeps in from round about, or comes in `waves`."""
        program, less = self.context.get_program("feed", FEED, "float32"), self.context.empty(self.items*16)
        less.write(self.queue, np.zeros((self.items, 4), np.float32))
        self.first = feed, flow, fit = [self.context.kernel(program, k) for k in ("feed", "flow", "fit")]
        for kernel, names in ((feed, "sv"), (flow, "psuwve"), (fit, "psuwve")):
            for i, k in enumerate(names): kernel.set_buf(i, self.buffers[k])
        feed.set_i32(2, self.items)
        for i, x in enumerate((m, rate, least, enough), 3): feed.set_f32(i, x)
        slide = self.context.kernel(program, "slide_flow")
        flow.set_buf(6, self.buffers["rim"]); flow.set_buf(7, less); fit.set_buf(6, less); slide.set_buf(0, less)
        for i, n in enumerate(self.size):
            flow.set_i32(8+i, n); fit.set_i32(7+i, n); slide.set_i32(1+i, n)
        flow.set_f32(11, m); flow.set_i32(12, int(waves))
        self._fed = program, less, slide                     # the card needs them for as long as the kernels run

    def jostles(self, next):
        """From now on the hole gets a push before each step: what `next` says, given how long the step is"""
        program = self.context.get_program("feed", FEED, "float32")
        kernel = self.context.kernel(program, "jostle")
        for i, k in enumerate("pw"): kernel.set_buf(i, self.buffers[k])
        for i, n in enumerate(self.size, 2): kernel.set_i32(i, n)
        self.shove, self._fed = (kernel, next), program

    def slide(self, a, ahead):
        """Move the grid by one place along `a`, ahead or back"""
        if self._slide is None:
            self._slide = self.context.kernel(self.program, "slide")
            for i, k in enumerate("psuwve"): self._slide.set_buf(i, self.buffers[k])
            for i, n in enumerate(self.size, 6): self._slide.set_i32(i, n)
        self._slide.set_i32(9, a); self._slide.set_i32(10, int(ahead))
        self._slide.launch_1d(self.queue, self.items//self.size[a])
        if self.first:
            self.slide_flow(a, ahead)

    def slide_flow(self, a, ahead):
        """The waves that come in go along with the grid"""
        slide = self._fed[2]
        slide.set_i32(4, a); slide.set_i32(5, int(ahead))
        slide.launch_1d(self.queue, self.items//self.size[a])

    def field_at(self, where):
        """The electric or magnetic field at places far out, given as in the kernel"""
        d = self._init_diag()
        if "field" not in d or d["field"][1] is not where:
            kernel, spots, out = self.context.kernel(d["prog"], "field_at"), self.context.from_numpy(where), self.context.empty(len(where)*8)
            for i, b in enumerate((self.buffers["p"], self.buffers["u"], self.buffers["e"], spots, out)): kernel.set_buf(i, b)
            for i, n in enumerate((len(where), *self.size[1:]), 5): kernel.set_i32(i, n)
            d["field"] = kernel, where, out, spots
        kernel, _, out, _ = d["field"]
        kernel.launch_1d(self.queue, len(where))
        return torch.from_numpy(out.read(self.queue, np.empty(len(where), np.float64)))

    def sides_stats(self, space, mid_x, need_sv=True):
        """Return (places, waves, ways) for left/right of mid_x on the card."""
        d = self._init_diag()
        d["sides"].set_f64(7, float(mid_x))
        d["sides"].set_i32(8, 1 if need_sv else 0)
        d["sides"].launch_1d(self.queue, self.items)
        d["sums"].read(self.queue, d["parts12"], d["parts12"].nbytes)
        s = d["parts12"].sum(axis=0)
        places, waves, ways = [], [], []
        for k, one in enumerate(space.ones):
            b = k * 6
            qk = float(s[b])
            places.append(torch.tensor([s[b+1]/qk, s[b+2]/qk, s[b+3]/qk], dtype=torch.float64) if qk >= 1. else one["x"])
            waves.append(float(s[b+4]))
            ways.append(float(s[b+5]))
        return places, waves, ways

    def measure_row(self, space):
        """Single-pass fp64 energy/count/between/middle + sides stats on the card."""
        d = self._init_diag()
        d["meas"].launch_1d(self.queue, self.items)
        d["sums"].read(self.queue, d["parts9"], d["parts9"].nbytes)
        eb, es, cnt, ss_sum, ss_mid, q, qx, qy, qz = d["parts9"].sum(axis=0)
        mid_x = float(qx / max(q, 1e-12))
        places, waves, _ = self.sides_stats(space, mid_x, need_sv=True)
        sec = float(es * 0.5 / space.strong) if self.second else 0.
        btw = float(ss_mid / ss_sum) if ss_sum else 0.
        return float(eb + sec), float(cnt), places, waves, sec, btw

    def charges_left(self, mid_x):
        """Sum of integer cube charges strictly left of mid_x on the card."""
        d = self._init_diag()
        if d["ang_buf"] is None:
            ctx, size = self.context, self.size
            d["ang_buf"] = ctx.empty(self.items * 3 * 8)
            k_ang = ctx.kernel(d["prog"], "charge_angles")
            k_ang.set_buf(0, self.buffers["p"]); k_ang.set_buf(1, self.buffers["u"]); k_ang.set_buf(2, d["ang_buf"])
            for i, n in enumerate(size, 3): k_ang.set_i32(i, n)
            k_chg = ctx.kernel(d["prog"], "charge_left")
            k_chg.set_buf(0, d["ang_buf"]); k_chg.set_buf(1, self.buffers["rim"]); k_chg.set_buf(2, d["sums"])
            for i, n in enumerate(size, 3): k_chg.set_i32(i, n)
            d["k_ang"], d["k_chg"] = k_ang, k_chg
        d["k_ang"].launch_1d(self.queue, self.items)
        d["k_chg"].set_f64(6, float(mid_x))
        d["k_chg"].launch_1d(self.queue, self.items)
        d["sums"].read(self.queue, d["parts1"], d["parts1"].nbytes)
        return float(d["parts1"].sum())

    def press_two(self, space, much):
        """Apply Apart.press(much) directly on the card in double precision."""
        _, mid_x, middle = self.track_middle()
        _, _, ways = self.sides_stats(space, mid_x, need_sv=True)
        mass = float(space.weighs * space.m)
        d = self._init_diag()
        d["press"].set_f64(5, float(mid_x))
        d["press"].set_f64(6, float(middle[0]))
        d["press"].set_f64(7, -float(much) * mass / ways[0])
        d["press"].set_f64(8, float(much) * mass / ways[1])
        d["press"].launch_1d(self.queue, self.items)

    def can_shot(self, seen_sz):
        sx, sy = seen_sz
        nx, ny, nz = self.size
        return sx > 0 and sy > 0 and sx <= nx and sy <= ny and nz >= 2

    def shot_slice(self, seen_sz):
        """Read the 2D mid-plane (much, count, field_or_r_) slice in float64."""
        if not self.can_shot(seen_sz):
            raise ValueError(f"shot slice {seen_sz} does not fit in grid {self.size}")
        d = self._init_diag()
        sx, sy = seen_sz
        ax, by, kz = (self.size[0] - sx) // 2, (self.size[1] - sy) // 2, self.size[2] // 2
        npix = sx * sy
        if d["shot_out"] is None or d["shot_out"].shape != (3, sx, sy):
            d["shot_out"] = np.empty((3, sx, sy), np.float64)
            d["shot_buf"] = self.context.empty(d["shot_out"].nbytes)
        k = d["shot"]
        k.set_buf(4, d["shot_buf"])
        k.set_i32(7, ax); k.set_i32(8, by); k.set_i32(9, kz); k.set_i32(10, sx); k.set_i32(11, sy)
        k.launch_1d(self.queue, npix)
        d["shot_buf"].read(self.queue, d["shot_out"])
        return torch.from_numpy(d["shot_out"].copy())

    def go(self, steps, dt, finish=True):
        self.push.set_f32(15, dt)
        self.move.set_f32(7, dt)
        if self.first:
            self.first[0].set_f32(7, dt); self.first[1].set_f32(13, dt*dt)
        for _ in range(steps):
            if self.shove:
                kernel, next = self.shove
                for i, f in enumerate(next(dt), 5): kernel.set_f32(i, f)
                kernel.launch_1d(self.queue, self.items)
            for kernel in (*self.first, self.push, self.move):
                kernel.launch_1d(self.queue, self.items)
        if finish:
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

#ifdef SCALAR
typedef double field;
#else
typedef double4 field;
#endif

kernel void direction(global field *d, global const field *left,
                      global const double *size, int n, double beta) {
    int i = get_global_id(0);
    if (i < n) d[i] = left[i]/size[i] + beta*d[i];
}

// Weighted Laplacian for smooth, or screened Laplacian with exterior faces for fits.
kernel void scalar_rule(global const double *d, global double *q, global const double *wall,
                        global const double *edge, global double *sums, int nx, int ny, int nz, double reach2) {
    local double s[256];
    int i = get_global_id(0), n = nx*ny*nz;
    double value = 0;
    if (i < n) {
        double v = d[i], out = reach2 != 0 ? v/reach2 + wall[i]*v : 0;
        int stride = ny*nz;
        for (int a = 0; a < 3; ++a) {
            int length = a == 0 ? nx : a == 1 ? ny : nz;
            int x = (i/stride)%length;
            if (x+1 < length) out += (reach2 != 0 ? 1 : edge[a*n+i])*(v-d[i+stride]);
            if (x) out -= (reach2 != 0 ? 1 : edge[a*n+i-stride])*(d[i-stride]-v);
            stride = a == 0 ? nz : 1;
        }
        q[i] = out;
        value = v*out;
    }
    partial(value,s,sums);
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

kernel void advance(global field *x, global field *left, global const field *d,
                    global const field *q, global const double *size, global double *sums,
                    int n, double k) {
    local double s[256];
    int i = get_global_id(0);
    double value = 0;
    if (i < n) {
        x[i] += k*d[i];
        field r = left[i] - k*q[i];
        left[i] = r;
        value = dot(r,r/size[i]);
    }
    partial(value,s,sums);
}
"""


def mend(context, space, mass, size, left, tol):
    """Same preconditioned conjugate gradients as Two.mend, one thread per site."""
    shape = size.shape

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
    p, r = vector(space.p, mass.numpy()), vector(left)
    old = float((left*(left/size)).sum())
    x = gradients(context, "rule", r, size, p, turns, space.m**2, old, tol*old, 1000)
    return x[..., :3].movedim(-1, 0).contiguous()


def laplace(context, left, size, goal, steps, edge=None, wall=None, reach2=0.):
    if edge is not None:
        links = torch.zeros((3, *left.shape), dtype=left.dtype)
        for a, f in enumerate(edge):
            links[a].narrow(a, 0, f.shape[a]).copy_(f)
        data = context.from_numpy(links.numpy())
    else:
        data = context.from_numpy(wall.numpy())
    old = float((left*(left/size)).sum())
    # Only one of wall and edge is used by the scalar kernel.
    return gradients(context, "scalar_rule", context.from_numpy(left.numpy()), size,
                     data, data, reach2, old, goal, steps)


def gradients(context, name, r, size, p, turns, coefficient, old, goal, steps):
    shape, n = size.shape, size.numel()
    queue = context.queue()
    scalar = name == "scalar_rule"
    prog = context.get_program("two_"+name, MEND, "float64", "-DSCALAR" if scalar else "")
    scale = context.from_numpy(size.numpy())
    out = np.zeros(shape if scalar else (*shape, 4), np.float64)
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
    rule = kernel(name, [d, q, p, turns, sums], shape)
    rule.set_f64(8, coefficient)
    advance = kernel("advance", [x, r, d, q, scale, sums], [n])
    beta = 0.
    for _ in range(steps):
        if old <= goal:
            break
        direction.set_f64(4, beta)
        direction.launch_1d(queue, n)
        rule.launch_1d(queue, n)
        advance.set_f64(7, old/sums.read(queue, parts).sum())
        advance.launch_1d(queue, n)
        new = sums.read(queue, parts).sum()
        beta, old = new/old, new
    return torch.from_numpy(x.read(queue, out))
