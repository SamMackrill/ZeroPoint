"""OpenCL GPU kernels and driver for Phase 2 3D Yee-Lorentz + renewal + B17 solver."""
from __future__ import annotations

import math
import numpy as np
import torch

from sim.williamson_fleming.gpu_backend import (
    COMMON_CL_HEADER,
    GPUContext,
    get_gpu_context,
)

SOLVER3D_CL_SOURCE = COMMON_CL_HEADER + r"""
// Inline scalar edge energy root solver matching solver_3d._solve_edge_energy_root
static inline void solve_edge_energy_root(
    real E0, real p_tpl, real v_tpl, real held_u,
    real share, real w, real omega0, real g, real zeta, real Ps,
    real* out_alpha, real* out_beta
) {
    real p2 = p_tpl * p_tpl;
    real v2 = v_tpl * v_tpl;
    real ep = E0 * p_tpl;
    real e02 = E0 * E0;
    real w02_over_2g = (omega0 * omega0) / (REAL_C(2.0) * g);

    if (zeta == REAL_C(0.0)) {
        real Ap = (w * w / (REAL_C(2.0) * share) + w * w02_over_2g) * p2;
        real Av = (w / (REAL_C(2.0) * g)) * v2;
        real B = w * ep;
        real C = REAL_C(0.5) * share * e02 - held_u;
        real disc_full = B * B - REAL_C(4.0) * (Ap + Av) * C;
        real beta2 = REAL_C(1.0);
        if (disc_full < REAL_C(0.0) && Av > REAL_C(1e-30) && C > REAL_C(1e-30)) {
            beta2 = (B * B / (REAL_C(4.0) * C) - Ap) / Av;
            if (beta2 < REAL_C(0.0)) beta2 = REAL_C(0.0);
            if (beta2 > REAL_C(1.0)) beta2 = REAL_C(1.0);
        }
        real A = Ap + beta2 * Av;
        real alpha = REAL_C(0.0);
        if (A > REAL_C(1e-30)) {
            real disc = B * B - REAL_C(4.0) * A * C;
            if (disc < REAL_C(0.0)) disc = REAL_C(0.0);
            alpha = (B + sqrt(disc)) / (REAL_C(2.0) * A);
            if (alpha < REAL_C(0.0)) alpha = REAL_C(0.0);
        }
        *out_alpha = alpha;
        *out_beta = sqrt(beta2);
        return;
    }

    real ps2 = Ps * Ps;
    real inv_ps2 = REAL_C(1.0) / ps2;
    real c_e = w * w / share;
    real c_v = w / g;
    real c_o = (w * omega0 * omega0) / g;

    // Helper lambda-equivalent via two evaluations for beta2=1 and optional beta2=0
    real beta2 = REAL_C(1.0);
    real a_lo, u_lo;
    {
        real Amin = REAL_C(0.5) * c_e * p2 + REAL_C(0.5) * c_v * beta2 * v2 + REAL_C(0.5) * c_o * (REAL_C(1.0) - zeta) * p2;
        if (Amin > REAL_C(1e-30)) {
            real lo_m = REAL_C(0.0);
            real tmp = w * ep / (REAL_C(2.0) * Amin);
            if (tmp < REAL_C(0.0)) tmp = REAL_C(0.0);
            real hi_m = tmp * REAL_C(1.5) + REAL_C(1e-6);
            real a = REAL_C(0.5) * hi_m;
            for (int it = 0; it < 8; ++it) {
                real y2 = a * a * p2;
                real inv_q = REAL_C(1.0) / (REAL_C(1.0) + y2 * inv_ps2);
                real Fval = (REAL_C(1.0) - zeta) + zeta * inv_q;
                real du = -w * ep + a * (c_e * p2 + c_v * beta2 * v2 + c_o * Fval * p2);
                if (du > REAL_C(0.0)) hi_m = a; else lo_m = a;
                real d2u = c_e * p2 + c_v * beta2 * v2 + c_o * p2 * ((REAL_C(1.0) - zeta) + zeta * (REAL_C(1.0) - y2 * inv_ps2) * inv_q * inv_q);
                if (d2u < REAL_C(1e-30)) d2u = REAL_C(1e-30);
                real cand = a - du / d2u;
                a = (cand >= lo_m && cand <= hi_m) ? cand : REAL_C(0.5) * (lo_m + hi_m);
            }
            a_lo = a;
        } else {
            a_lo = REAL_C(0.0);
        }
        real e_lo = E0 - (w / share) * a_lo * p_tpl;
        u_lo = REAL_C(0.5) * share * e_lo * e_lo + REAL_C(0.5) * c_v * a_lo * a_lo * beta2 * v2
             + w * potential_V(a_lo * a_lo * p2, w02_over_2g, zeta, ps2, inv_ps2);
    }

    if (u_lo > held_u && v2 > REAL_C(1e-30)) {
        real a_lo0;
        real Amin0 = REAL_C(0.5) * c_e * p2 + REAL_C(0.5) * c_o * (REAL_C(1.0) - zeta) * p2;
        if (Amin0 > REAL_C(1e-30)) {
            real lo_m = REAL_C(0.0);
            real tmp = w * ep / (REAL_C(2.0) * Amin0);
            if (tmp < REAL_C(0.0)) tmp = REAL_C(0.0);
            real hi_m = tmp * REAL_C(1.5) + REAL_C(1e-6);
            real a = REAL_C(0.5) * hi_m;
            for (int it = 0; it < 8; ++it) {
                real y2 = a * a * p2;
                real inv_q = REAL_C(1.0) / (REAL_C(1.0) + y2 * inv_ps2);
                real Fval = (REAL_C(1.0) - zeta) + zeta * inv_q;
                real du = -w * ep + a * (c_e * p2 + c_o * Fval * p2);
                if (du > REAL_C(0.0)) hi_m = a; else lo_m = a;
                real d2u = c_e * p2 + c_o * p2 * ((REAL_C(1.0) - zeta) + zeta * (REAL_C(1.0) - y2 * inv_ps2) * inv_q * inv_q);
                if (d2u < REAL_C(1e-30)) d2u = REAL_C(1e-30);
                real cand = a - du / d2u;
                a = (cand >= lo_m && cand <= hi_m) ? cand : REAL_C(0.5) * (lo_m + hi_m);
            }
            a_lo0 = a;
        } else {
            a_lo0 = REAL_C(0.0);
        }
        real e_lo0 = E0 - (w / share) * a_lo0 * p_tpl;
        real u_lo0 = REAL_C(0.5) * share * e_lo0 * e_lo0
                   + w * potential_V(a_lo0 * a_lo0 * p2, w02_over_2g, zeta, ps2, inv_ps2);
        real denom = REAL_C(0.5) * c_v * a_lo0 * a_lo0 * v2;
        if (held_u > u_lo0 && denom > REAL_C(1e-30)) {
            beta2 = (held_u - u_lo0) / denom;
            if (beta2 < REAL_C(0.0)) beta2 = REAL_C(0.0);
            if (beta2 > REAL_C(1.0)) beta2 = REAL_C(1.0);
        } else {
            beta2 = REAL_C(0.0);
        }
        a_lo = a_lo0;
        u_lo = u_lo0 + beta2 * denom;
    }

    real alpha = a_lo;
    real Amin_s = REAL_C(0.5) * c_e * p2 + REAL_C(0.5) * c_v * beta2 * v2 + REAL_C(0.5) * c_o * (REAL_C(1.0) - zeta) * p2;
    if (held_u > u_lo + REAL_C(1e-14) && Amin_s > REAL_C(1e-30)) {
        real gap = held_u - u_lo;
        if (gap < REAL_C(0.0)) gap = REAL_C(0.0);
        real hi_s = a_lo + sqrt(gap / Amin_s) * REAL_C(1.25) + REAL_C(1e-3);
        for (int it = 0; it < 6; ++it) {
            real e_t = E0 - (w / share) * hi_s * p_tpl;
            real y2 = hi_s * hi_s * p2;
            real u_hi = REAL_C(0.5) * share * e_t * e_t + REAL_C(0.5) * c_v * hi_s * hi_s * beta2 * v2
                      + w * potential_V(y2, w02_over_2g, zeta, ps2, inv_ps2);
            if (u_hi >= held_u) break;
            hi_s = a_lo + REAL_C(2.0) * (hi_s - a_lo) + REAL_C(1e-3);
        }
        real lo_s = a_lo;
        real a = REAL_C(0.5) * (lo_s + hi_s);
        for (int it = 0; it < 10; ++it) {
            real e_t = E0 - (w / share) * a * p_tpl;
            real y2 = a * a * p2;
            real u_v = REAL_C(0.5) * share * e_t * e_t + REAL_C(0.5) * c_v * a * a * beta2 * v2
                     + w * potential_V(y2, w02_over_2g, zeta, ps2, inv_ps2);
            real Fval = (REAL_C(1.0) - zeta) + zeta / (REAL_C(1.0) + y2 * inv_ps2);
            real du_v = -w * ep + a * (c_e * p2 + c_v * beta2 * v2 + c_o * Fval * p2);
            real diff = u_v - held_u;
            if (diff >= REAL_C(0.0)) hi_s = a; else lo_s = a;
            if (du_v < REAL_C(1e-30)) du_v = REAL_C(1e-30);
            real cand = a - diff / du_v;
            a = (cand >= lo_s && cand <= hi_s) ? cand : REAL_C(0.5) * (lo_s + hi_s);
        }
        alpha = a;
    }

    *out_alpha = alpha;
    *out_beta = sqrt(beta2);
}

// Compute Pbar = w * sum_j p[j]
__kernel void s3d_sync_pbar(
    __global const real* px, __global const real* py, __global const real* pz,
    __global real* Pbx, __global real* Pby, __global real* Pbz,
    const int m, const int n3, const real w
) {
    const int gid = get_global_id(0);
    if (gid >= n3) return;
    real sx = REAL_C(0.0), sy = REAL_C(0.0), sz = REAL_C(0.0);
    for (int g_j = 0; g_j < m; ++g_j) {
        int idx = g_j * n3 + gid;
        sx += px[idx]; sy += py[idx]; sz += pz[idx];
    }
    Pbx[gid] = w * sx; Pby[gid] = w * sy; Pbz[gid] = w * sz;
}

// Half-step B (and Pi if b17_pivot)
__kernel void s3d_half_b_pi(
    __global const real* Dx, __global const real* Dy, __global const real* Dz,
    __global const real* Pbx, __global const real* Pby, __global const real* Pbz,
    __global real* Bx, __global real* By, __global real* Bz,
    __global real* Pi,
    const int n, const real hdt, const real inv_h, const real inv_s,
    const int has_dipoles, const int b17_pivot
) {
    const int n2 = n * n;
    const int n3 = n2 * n;
    const int gid = get_global_id(0);
    if (gid >= n3) return;
    const int i = gid / n2;
    const int rem = gid - i * n2;
    const int j = rem / n;
    const int k = rem - j * n;
    const int ip = wrap_inc(i, n), jp = wrap_inc(j, n), kp = wrap_inc(k, n);
    const int id_ip = idx3(ip, j, k, n);
    const int id_jp = idx3(i, jp, k, n);
    const int id_kp = idx3(i, j, kp, n);

    real Ex0 = (has_dipoles ? (Dx[gid] - Pbx[gid]) : Dx[gid]) * inv_s;
    real Ey0 = (has_dipoles ? (Dy[gid] - Pby[gid]) : Dy[gid]) * inv_s;
    real Ez0 = (has_dipoles ? (Dz[gid] - Pbz[gid]) : Dz[gid]) * inv_s;
    real Ex_jp = (has_dipoles ? (Dx[id_jp] - Pbx[id_jp]) : Dx[id_jp]) * inv_s;
    real Ex_kp = (has_dipoles ? (Dx[id_kp] - Pbx[id_kp]) : Dx[id_kp]) * inv_s;
    real Ey_ip = (has_dipoles ? (Dy[id_ip] - Pby[id_ip]) : Dy[id_ip]) * inv_s;
    real Ey_kp = (has_dipoles ? (Dy[id_kp] - Pby[id_kp]) : Dy[id_kp]) * inv_s;
    real Ez_ip = (has_dipoles ? (Dz[id_ip] - Pbz[id_ip]) : Dz[id_ip]) * inv_s;
    real Ez_jp = (has_dipoles ? (Dz[id_jp] - Pbz[id_jp]) : Dz[id_jp]) * inv_s;

    Bx[gid] -= hdt * ((Ez_jp - Ez0) - (Ey_kp - Ey0)) * inv_h;
    By[gid] -= hdt * ((Ex_kp - Ex0) - (Ez_ip - Ez0)) * inv_h;
    Bz[gid] -= hdt * ((Ey_ip - Ey0) - (Ex_jp - Ex0)) * inv_h;

    if (b17_pivot) {
        const int im = wrap_dec(i, n), jm = wrap_dec(j, n), km = wrap_dec(k, n);
        real Ex_im = (has_dipoles ? (Dx[idx3(im, j, k, n)] - Pbx[idx3(im, j, k, n)]) : Dx[idx3(im, j, k, n)]) * inv_s;
        real Ey_jm = (has_dipoles ? (Dy[idx3(i, jm, k, n)] - Pby[idx3(i, jm, k, n)]) : Dy[idx3(i, jm, k, n)]) * inv_s;
        real Ez_km = (has_dipoles ? (Dz[idx3(i, j, km, n)] - Pbz[idx3(i, j, km, n)]) : Dz[idx3(i, j, km, n)]) * inv_s;
        Pi[gid] -= hdt * ((Ex0 - Ex_im) + (Ey0 - Ey_jm) + (Ez0 - Ez_km)) * inv_h;
    }
}

// Softening F for all m groups with interior mask (1.0 in outer absorber)
__kernel void s3d_softening_F(
    __global const real* px, __global const real* py, __global const real* pz,
    __global const uchar* in_ex, __global const uchar* in_ey, __global const uchar* in_ez,
    __global real* Fx, __global real* Fy, __global real* Fz,
    const int m, const int n, const real zeta, const real inv_ps2
) {
    const int n2 = n * n;
    const int n3 = n2 * n;
    const int tid = get_global_id(0);
    if (tid >= m * n3) return;
    const int grp = tid / n3;
    const int gid = tid - grp * n3;
    const int base = grp * n3;
    const int i = gid / n2;
    const int rem = gid - i * n2;
    const int j = rem / n;
    const int k = rem - j * n;
    const int ip = wrap_inc(i, n), im = wrap_dec(i, n);
    const int jp = wrap_inc(j, n), jm = wrap_dec(j, n);
    const int kp = wrap_inc(k, n), km = wrap_dec(k, n);

    real px0 = px[tid], py0 = py[tid], pz0 = pz[tid];
    real px2 = px0 * px0, py2 = py0 * py0, pz2 = pz0 * pz0;

    if (in_ex[gid]) {
        real ay1 = py[base + idx3(ip, j, k, n)], ay2 = py[base + idx3(i, jm, k, n)], ay3 = py[base + idx3(ip, jm, k, n)];
        real az1 = pz[base + idx3(ip, j, k, n)], az2 = pz[base + idx3(i, j, km, n)], az3 = pz[base + idx3(ip, j, km, n)];
        real p2x = px2 + REAL_C(0.25)*(py2 + ay1*ay1 + ay2*ay2 + ay3*ay3) + REAL_C(0.25)*(pz2 + az1*az1 + az2*az2 + az3*az3);
        Fx[tid] = softening_F(p2x, zeta, inv_ps2);
    } else {
        Fx[tid] = REAL_C(1.0);
    }

    if (in_ey[gid]) {
        real ax1 = px[base + idx3(im, j, k, n)], ax2 = px[base + idx3(i, jp, k, n)], ax3 = px[base + idx3(im, jp, k, n)];
        real az2 = pz[base + idx3(i, j, km, n)], az4 = pz[base + idx3(i, jp, k, n)], az5 = pz[base + idx3(i, jp, km, n)];
        real p2y = py2 + REAL_C(0.25)*(px2 + ax1*ax1 + ax2*ax2 + ax3*ax3) + REAL_C(0.25)*(pz2 + az4*az4 + az2*az2 + az5*az5);
        Fy[tid] = softening_F(p2y, zeta, inv_ps2);
    } else {
        Fy[tid] = REAL_C(1.0);
    }

    if (in_ez[gid]) {
        real ax1 = px[base + idx3(im, j, k, n)], ax4 = px[base + idx3(i, j, kp, n)], ax5 = px[base + idx3(im, j, kp, n)];
        real ay2 = py[base + idx3(i, jm, k, n)], ay4 = py[base + idx3(i, j, kp, n)], ay5 = py[base + idx3(i, jm, kp, n)];
        real p2z = pz2 + REAL_C(0.25)*(px2 + ax1*ax1 + ax4*ax4 + ax5*ax5) + REAL_C(0.25)*(py2 + ay2*ay2 + ay4*ay4 + ay5*ay5);
        Fz[tid] = softening_F(p2z, zeta, inv_ps2);
    } else {
        Fz[tid] = REAL_C(1.0);
    }
}

// Half-step v for all m groups (+ optional gamma Q_loss accumulation)
__kernel void s3d_half_v(
    __global const real* Dx, __global const real* Dy, __global const real* Dz,
    __global const real* Pbx, __global const real* Pby, __global const real* Pbz,
    __global const real* px, __global const real* py, __global const real* pz,
    __global const real* Fx, __global const real* Fy, __global const real* Fz,
    __global real* vx, __global real* vy, __global real* vz,
    __global acc_t* wg_qloss_acc,
    const int m, const int n, const real hdt, const real inv_s,
    const real g, const real gamma, const real w02, const int use_nl, const int track_qloss
) {
    __local acc_t s_q[256];
    const int lid = get_local_id(0);
    const int n2 = n * n;
    const int n3 = n2 * n;
    const int tid = get_global_id(0);
    acc_t q_val = 0;

    if (tid < m * n3) {
        const int grp = tid / n3;
        const int gid = tid - grp * n3;
        const int base = grp * n3;

        real vx0 = vx[tid], vy0 = vy[tid], vz0 = vz[tid];
        if (track_qloss) {
            q_val = (acc_t)vx0*vx0 + (acc_t)vy0*vy0 + (acc_t)vz0*vz0;
        }
        real Ex0 = (Dx[gid] - Pbx[gid]) * inv_s;
        real Ey0 = (Dy[gid] - Pby[gid]) * inv_s;
        real Ez0 = (Dz[gid] - Pbz[gid]) * inv_s;

        real Fvx = REAL_C(1.0), Fvy = REAL_C(1.0), Fvz = REAL_C(1.0);
        if (use_nl) {
            const int i = gid / n2;
            const int rem = gid - i * n2;
            const int j = rem / n;
            const int k = rem - j * n;
            const int ip = wrap_inc(i, n), im = wrap_dec(i, n);
            const int jp = wrap_inc(j, n), jm = wrap_dec(j, n);
            const int kp = wrap_inc(k, n), km = wrap_dec(k, n);
            real fx0 = Fx[tid], fy0 = Fy[tid], fz0 = Fz[tid];
            real fy_x = REAL_C(0.25)*(fy0 + Fy[base + idx3(ip, j, k, n)] + Fy[base + idx3(i, jm, k, n)] + Fy[base + idx3(ip, jm, k, n)]);
            real fz_x = REAL_C(0.25)*(fz0 + Fz[base + idx3(ip, j, k, n)] + Fz[base + idx3(i, j, km, n)] + Fz[base + idx3(ip, j, km, n)]);
            real fx_y = REAL_C(0.25)*(fx0 + Fx[base + idx3(im, j, k, n)] + Fx[base + idx3(i, jp, k, n)] + Fx[base + idx3(im, jp, k, n)]);
            real fz_y = REAL_C(0.25)*(fz0 + Fz[base + idx3(i, jp, k, n)] + Fz[base + idx3(i, j, km, n)] + Fz[base + idx3(i, jp, km, n)]);
            real fx_z = REAL_C(0.25)*(fx0 + Fx[base + idx3(im, j, k, n)] + Fx[base + idx3(i, j, kp, n)] + Fx[base + idx3(im, j, kp, n)]);
            real fy_z = REAL_C(0.25)*(fy0 + Fy[base + idx3(i, jm, k, n)] + Fy[base + idx3(i, j, kp, n)] + Fy[base + idx3(i, jm, kp, n)]);
            Fvx = (fx0 + fy_x + fz_x) * (REAL_C(1.0) / REAL_C(3.0));
            Fvy = (fx_y + fy0 + fz_y) * (REAL_C(1.0) / REAL_C(3.0));
            Fvz = (fx_z + fy_z + fz0) * (REAL_C(1.0) / REAL_C(3.0));
        }

        vx[tid] = vx0 + hdt * (g * Ex0 - gamma * vx0 - w02 * Fvx * px[tid]);
        vy[tid] = vy0 + hdt * (g * Ey0 - gamma * vy0 - w02 * Fvy * py[tid]);
        vz[tid] = vz0 + hdt * (g * Ez0 - gamma * vz0 - w02 * Fvz * pz[tid]);
    }

    if (track_qloss) {
        s_q[lid] = q_val;
        barrier(CLK_LOCAL_MEM_FENCE);
        for (int off = 128; off > 0; off >>= 1) {
            if (lid < off) s_q[lid] += s_q[lid + off];
            barrier(CLK_LOCAL_MEM_FENCE);
        }
        if (lid == 0) wg_qloss_acc[get_group_id(0)] += s_q[0];
    }
}

// Full-step D (+ optional -grad(Pi)) and p (+ update Pbar)
__kernel void s3d_push_dp(
    __global real* Dx, __global real* Dy, __global real* Dz,
    __global const real* Bx, __global const real* By, __global const real* Bz,
    __global const real* Pi,
    __global real* px, __global real* py, __global real* pz,
    __global const real* vx, __global const real* vy, __global const real* vz,
    __global real* Pbx, __global real* Pby, __global real* Pbz,
    const int m, const int n, const real dt, const real inv_h, const real w,
    const int has_dipoles, const int b17_pivot
) {
    const int n2 = n * n;
    const int n3 = n2 * n;
    const int gid = get_global_id(0);
    if (gid >= n3) return;
    const int i = gid / n2;
    const int rem = gid - i * n2;
    const int j = rem / n;
    const int k = rem - j * n;
    const int im = wrap_dec(i, n), jm = wrap_dec(j, n), km = wrap_dec(k, n);

    real bx0 = Bx[gid], by0 = By[gid], bz0 = Bz[gid];
    real cBx = ((bz0 - Bz[idx3(i, jm, k, n)]) - (by0 - By[idx3(i, j, km, n)])) * inv_h;
    real cBy = ((bx0 - Bx[idx3(i, j, km, n)]) - (bz0 - Bz[idx3(im, j, k, n)])) * inv_h;
    real cBz = ((by0 - By[idx3(im, j, k, n)]) - (bx0 - Bx[idx3(i, jm, k, n)])) * inv_h;

    if (b17_pivot) {
        real pi0 = Pi[gid];
        int ip = wrap_inc(i, n), jp = wrap_inc(j, n), kp = wrap_inc(k, n);
        cBx -= (Pi[idx3(ip, j, k, n)] - pi0) * inv_h;
        cBy -= (Pi[idx3(i, jp, k, n)] - pi0) * inv_h;
        cBz -= (Pi[idx3(i, j, kp, n)] - pi0) * inv_h;
    }

    Dx[gid] += dt * cBx;
    Dy[gid] += dt * cBy;
    Dz[gid] += dt * cBz;

    if (has_dipoles) {
        real sx = REAL_C(0.0), sy = REAL_C(0.0), sz = REAL_C(0.0);
        for (int grp = 0; grp < m; ++grp) {
            int idx = grp * n3 + gid;
            real p0x = px[idx] + dt * vx[idx];
            real p0y = py[idx] + dt * vy[idx];
            real p0z = pz[idx] + dt * vz[idx];
            px[idx] = p0x; py[idx] = p0y; pz[idx] = p0z;
            sx += p0x; sy += p0y; sz += p0z;
        }
        Pbx[gid] = w * sx; Pby[gid] = w * sy; Pbz[gid] = w * sz;
    }
}

// Absorber damping + exact absorbed energy accumulation into wg_abs_acc (ZERO per-step sync!)
__kernel void s3d_absorber(
    __global real* Dx, __global real* Dy, __global real* Dz,
    __global real* Bx, __global real* By, __global real* Bz,
    __global real* Pi,
    __global real* px, __global real* py, __global real* pz,
    __global real* vx, __global real* vy, __global real* vz,
    __global real* Pbx, __global real* Pby, __global real* Pbz,
    __global const real* dex, __global const real* dey, __global const real* dez,
    __global const real* dbx, __global const real* dby, __global const real* dbz,
    __global const real* dv,
    __global acc_t* wg_abs_acc,
    const int m, const int n3, const real s, const real inv_s,
    const real w_over_2g, const real w02, const real w,
    const int has_dipoles, const int b17_pivot
) {
    __local acc_t s_abs[256];
    const int lid = get_local_id(0);
    const int gid = get_global_id(0);
    acc_t d_abs = 0;

    if (gid < n3) {
        real kex = dex[gid], key = dey[gid], kez = dez[gid];
        real kbx = dbx[gid], kby = dby[gid], kbz = dbz[gid];
        real om_ex = REAL_C(1.0) - kex * kex;
        real om_ey = REAL_C(1.0) - key * key;
        real om_ez = REAL_C(1.0) - kez * kez;
        real om_bx = REAL_C(1.0) - kbx * kbx;
        real om_by = REAL_C(1.0) - kby * kby;
        real om_bz = REAL_C(1.0) - kbz * kbz;

        real dx0 = Dx[gid], dy0 = Dy[gid], dz0 = Dz[gid];
        real bx0 = Bx[gid], by0 = By[gid], bz0 = Bz[gid];
        real ex0 = (has_dipoles ? (dx0 - Pbx[gid]) : dx0) * inv_s;
        real ey0 = (has_dipoles ? (dy0 - Pby[gid]) : dy0) * inv_s;
        real ez0 = (has_dipoles ? (dz0 - Pbz[gid]) : dz0) * inv_s;

        d_abs += (acc_t)(REAL_C(0.5) * s) * ((acc_t)om_ex*ex0*ex0 + (acc_t)om_ey*ey0*ey0 + (acc_t)om_ez*ez0*ez0);
        d_abs += (acc_t)0.5 * ((acc_t)om_bx*bx0*bx0 + (acc_t)om_by*by0*by0 + (acc_t)om_bz*bz0*bz0);

        Dx[gid] = dx0 * kex; Dy[gid] = dy0 * key; Dz[gid] = dz0 * kez;
        Bx[gid] = bx0 * kbx; By[gid] = by0 * kby; Bz[gid] = bz0 * kbz;

        if (b17_pivot) {
            real kv = dv[gid];
            real pi0 = Pi[gid];
            d_abs += (acc_t)0.5 * (acc_t)(REAL_C(1.0) - kv * kv) * (acc_t)pi0 * pi0;
            Pi[gid] = pi0 * kv;
        }

        if (has_dipoles) {
            acc_t dip_a = 0;
            real sx = REAL_C(0.0), sy = REAL_C(0.0), sz = REAL_C(0.0);
            for (int grp = 0; grp < m; ++grp) {
                int idx = grp * n3 + gid;
                real p0x = px[idx], p0y = py[idx], p0z = pz[idx];
                real v0x = vx[idx], v0y = vy[idx], v0z = vz[idx];
                dip_a += (acc_t)om_ex * ((acc_t)v0x*v0x + (acc_t)w02*p0x*p0x)
                       + (acc_t)om_ey * ((acc_t)v0y*v0y + (acc_t)w02*p0y*p0y)
                       + (acc_t)om_ez * ((acc_t)v0z*v0z + (acc_t)w02*p0z*p0z);
                p0x *= kex; p0y *= key; p0z *= kez;
                v0x *= kex; v0y *= key; v0z *= kez;
                px[idx] = p0x; py[idx] = p0y; pz[idx] = p0z;
                vx[idx] = v0x; vy[idx] = v0y; vz[idx] = v0z;
                sx += p0x; sy += p0y; sz += p0z;
            }
            d_abs += (acc_t)w_over_2g * dip_a;
            Pbx[gid] = w * sx; Pby[gid] = w * sy; Pbz[gid] = w * sz;
        }
    }

    s_abs[lid] = d_abs;
    barrier(CLK_LOCAL_MEM_FENCE);
    for (int off = 128; off > 0; off >>= 1) {
        if (lid < off) s_abs[lid] += s_abs[lid + off];
        barrier(CLK_LOCAL_MEM_FENCE);
    }
    if (lid == 0) wg_abs_acc[get_group_id(0)] += s_abs[0];
}

// Advance ages += dt, and optionally check expired & flag any_exp
__kernel void s3d_ages_step(
    __global real* ages, __global const real* lifetimes,
    __global real* ages_z, __global const real* lifetimes_z,
    __global int* any_exp,
    const int mn3, const real dt, const int check_now
) {
    const int tid = get_global_id(0);
    if (tid >= mn3) return;
    real a = ages[tid] + dt;
    real az = ages_z[tid] + dt;
    ages[tid] = a;
    ages_z[tid] = az;
    if (check_now && (a >= lifetimes[tid] || az >= lifetimes_z[tid])) {
        atomic_or(any_exp, 1);
    }
}

// Compute electric + dipole energy (U_e + U_dip) on GPU (matches _ed_energy() in solver_3d.py)
__kernel void s3d_ed_energy(
    __global const real* Dx, __global const real* Dy, __global const real* Dz,
    __global const real* Pbx, __global const real* Pby, __global const real* Pbz,
    __global const real* px, __global const real* py, __global const real* pz,
    __global const real* vx, __global const real* vy, __global const real* vz,
    __global const uchar* in_ex, __global const uchar* in_ey, __global const uchar* in_ez,
    __global acc_t* wg_out,
    const int m, const int n, const real s, const real inv_s,
    const real w, const real inv_2g, const real w02_over_2g,
    const real zeta, const real ps2, const real inv_ps2
) {
    __local acc_t sdata[256];
    const int lid = get_local_id(0);
    const int gid = get_global_id(0);
    const int n2 = n * n;
    const int n3 = n2 * n;
    acc_t val = 0;

    if (gid < n3) {
        const int i = gid / n2;
        const int rem = gid - i * n2;
        const int j = rem / n;
        const int k = rem - j * n;
        const int ip = wrap_inc(i, n), im = wrap_dec(i, n);
        const int jp = wrap_inc(j, n), jm = wrap_dec(j, n);
        const int kp = wrap_inc(k, n), km = wrap_dec(k, n);

        real ex0 = (Dx[gid] - Pbx[gid]) * inv_s;
        real ey0 = (Dy[gid] - Pby[gid]) * inv_s;
        real ez0 = (Dz[gid] - Pbz[gid]) * inv_s;
        val += (acc_t)(REAL_C(0.5) * s) * ((acc_t)ex0*ex0 + (acc_t)ey0*ey0 + (acc_t)ez0*ez0);

        uchar iex = in_ex[gid], iey = in_ey[gid], iez = in_ez[gid];
        acc_t dip = 0;
        for (int grp = 0; grp < m; ++grp) {
            int base = grp * n3;
            int idx = base + gid;
            real v0x = vx[idx], v0y = vy[idx], v0z = vz[idx];
            dip += (acc_t)(w * inv_2g) * ((acc_t)v0x*v0x + (acc_t)v0y*v0y + (acc_t)v0z*v0z);
            real p0x = px[idx], p0y = py[idx], p0z = pz[idx];
            if (zeta == REAL_C(0.0)) {
                dip += (acc_t)(w * w02_over_2g) * ((acc_t)p0x*p0x + (acc_t)p0y*p0y + (acc_t)p0z*p0z);
            } else {
                real px2 = p0x*p0x, py2 = p0y*p0y, pz2 = p0z*p0z;
                real ay1 = py[base + idx3(ip, j, k, n)], ay2 = py[base + idx3(i, jm, k, n)], ay3 = py[base + idx3(ip, jm, k, n)];
                real az1 = pz[base + idx3(ip, j, k, n)], az2 = pz[base + idx3(i, j, km, n)], az3 = pz[base + idx3(ip, j, km, n)];
                real ax1 = px[base + idx3(im, j, k, n)], ax2 = px[base + idx3(i, jp, k, n)], ax3 = px[base + idx3(im, jp, k, n)];
                real az4 = pz[base + idx3(i, jp, k, n)], az5 = pz[base + idx3(i, jp, km, n)];
                real ax4 = px[base + idx3(i, j, kp, n)], ax5 = px[base + idx3(im, j, kp, n)];
                real ay4 = py[base + idx3(i, j, kp, n)], ay5 = py[base + idx3(i, jm, kp, n)];
                real p2x = px2 + REAL_C(0.25)*(py2 + ay1*ay1 + ay2*ay2 + ay3*ay3) + REAL_C(0.25)*(pz2 + az1*az1 + az2*az2 + az3*az3);
                real p2y = py2 + REAL_C(0.25)*(px2 + ax1*ax1 + ax2*ax2 + ax3*ax3) + REAL_C(0.25)*(pz2 + az4*az4 + az2*az2 + az5*az5);
                real p2z = pz2 + REAL_C(0.25)*(px2 + ax1*ax1 + ax4*ax4 + ax5*ax5) + REAL_C(0.25)*(py2 + ay2*ay2 + ay4*ay4 + ay5*ay5);
                real vxp = iex ? potential_V(p2x, w02_over_2g, zeta, ps2, inv_ps2) : (w02_over_2g * p2x);
                real vyp = iey ? potential_V(p2y, w02_over_2g, zeta, ps2, inv_ps2) : (w02_over_2g * p2y);
                real vzp = iez ? potential_V(p2z, w02_over_2g, zeta, ps2, inv_ps2) : (w02_over_2g * p2z);
                dip += (acc_t)(w / REAL_C(3.0)) * ((acc_t)vxp + (acc_t)vyp + (acc_t)vzp);
            }
        }
        val += dip;
    }

    sdata[lid] = val;
    barrier(CLK_LOCAL_MEM_FENCE);
    for (int off = 128; off > 0; off >>= 1) {
        if (lid < off) sdata[lid] += sdata[lid + off];
        barrier(CLK_LOCAL_MEM_FENCE);
    }
    if (lid == 0) wg_out[get_group_id(0)] = sdata[0];
}

// Compute curl_B once for em_induced renewal
__kernel void s3d_curl_B(
    __global const real* Bx, __global const real* By, __global const real* Bz,
    __global real* Jdx, __global real* Jdy, __global real* Jdz,
    const int n, const real inv_h
) {
    const int n2 = n * n;
    const int n3 = n2 * n;
    const int gid = get_global_id(0);
    if (gid >= n3) return;
    const int i = gid / n2;
    const int rem = gid - i * n2;
    const int j = rem / n;
    const int k = rem - j * n;
    const int im = wrap_dec(i, n), jm = wrap_dec(j, n), km = wrap_dec(k, n);
    real bx0 = Bx[gid], by0 = By[gid], bz0 = Bz[gid];
    Jdx[gid] = ((bz0 - Bz[idx3(i, jm, k, n)]) - (by0 - By[idx3(i, j, km, n)])) * inv_h;
    Jdy[gid] = ((bx0 - Bx[idx3(i, j, km, n)]) - (bz0 - Bz[idx3(im, j, k, n)])) * inv_h;
    Jdz[gid] = ((by0 - By[idx3(im, j, k, n)]) - (bx0 - Bx[idx3(i, jm, k, n)])) * inv_h;
}

// Per-group renewal for kappa, r2_conserve, or em_induced (rule_id: 1=kappa, 2=r2_conserve, 3=em_induced).
// Updates p[grp], v[grp], Pbar, and wraps ages[grp], ages_z[grp] in-place!
__kernel void s3d_renew_group(
    __global const real* Dx, __global const real* Dy, __global const real* Dz,
    __global const real* Jdx, __global const real* Jdy, __global const real* Jdz,
    __global real* px, __global real* py, __global real* pz,
    __global real* vx, __global real* vy, __global real* vz,
    __global real* Pbx, __global real* Pby, __global real* Pbz,
    __global real* ages, __global const real* lifetimes,
    __global real* ages_z, __global const real* lifetimes_z,
    __global const uchar* in_ex, __global const uchar* in_ey, __global const uchar* in_ez,
    const int grp, const int n3, const int rule_id,
    const real s, const real w, const real omega0, const real g,
    const real zeta, const real Ps, const real kappa, const real p_sc, const real v_sc
) {
    const int gid = get_global_id(0);
    if (gid >= n3) return;
    const int idx = grp * n3 + gid;

    real a = ages[idx], lt = lifetimes[idx];
    real az = ages_z[idx], ltz = lifetimes_z[idx];
    int exp_xy = (a >= lt);
    int exp_z = (az >= ltz);
    if (exp_xy) ages[idx] = a - lt;
    if (exp_z) ages_z[idx] = az - ltz;
    if (!exp_xy && !exp_z) return;

    int mx = exp_xy && in_ex[gid];
    int my = exp_xy && in_ey[gid];
    int mz = exp_z && in_ez[gid];
    if (!mx && !my && !mz) return;

    real w02_over_2g = (omega0 * omega0) / (REAL_C(2.0) * g);
    real ps2 = Ps * Ps;
    real inv_ps2 = REAL_C(1.0) / ps2;
    real inv_s = REAL_C(1.0) / s;

    for (int ax = 0; ax < 3; ++ax) {
        int msk = (ax == 0) ? mx : ((ax == 1) ? my : mz);
        if (!msk) continue;
        real p_old = (ax == 0) ? px[idx] : ((ax == 1) ? py[idx] : pz[idx]);
        real v_old = (ax == 0) ? vx[idx] : ((ax == 1) ? vy[idx] : vz[idx]);
        real p_new, v_new;

        if (rule_id == 1) {
            p_new = p_old * kappa;
            v_new = v_old * kappa;
        } else {
            real D_c = (ax == 0) ? Dx[gid] : ((ax == 1) ? Dy[gid] : Dz[gid]);
            real P_sum = (ax == 0) ? Pbx[gid] : ((ax == 1) ? Pby[gid] : Pbz[gid]);
            real E0 = (D_c - (P_sum - w * p_old)) * inv_s;
            real E_old = E0 - (w * inv_s) * p_old;
            real held = REAL_C(0.5) * s * E_old * E_old
                      + (w / (REAL_C(2.0) * g)) * v_old * v_old
                      + w * potential_V(p_old * p_old, w02_over_2g, zeta, ps2, inv_ps2);
            real pt, vt;
            if (rule_id == 2) {
                pt = (E0 >= REAL_C(0.0)) ? REAL_C(1.0) : REAL_C(-1.0);
                vt = REAL_C(0.0);
            } else {
                real J_c = (ax == 0) ? Jdx[gid] : ((ax == 1) ? Jdy[gid] : Jdz[gid]);
                pt = p_sc * E0;
                vt = v_sc * J_c;
            }
            real al, bv;
            solve_edge_energy_root(E0, pt, vt, held, s, w, omega0, g, zeta, Ps, &al, &bv);
            p_new = al * pt;
            v_new = (rule_id == 3) ? (al * bv * vt) : REAL_C(0.0);
        }

        if (ax == 0) { px[idx] = p_new; vx[idx] = v_new; Pbx[gid] += w * (p_new - p_old); }
        else if (ax == 1) { py[idx] = p_new; vy[idx] = v_new; Pby[gid] += w * (p_new - p_old); }
        else { pz[idx] = p_new; vz[idx] = v_new; Pbz[gid] += w * (p_new - p_old); }
    }
}
"""


_RULE_MAP = {"none": 0, "kappa": 1, "r2_conserve": 2, "em_induced": 3}


class Solver3DGPU:
    """OpenCL GPU engine for run_3d_simulation in solver_3d.py."""

    def __init__(
        self,
        cfg,
        dt: float,
        h: float,
        s: float,
        g: float,
        has_dipoles: bool,
        has_pivot: bool,
        Dx: torch.Tensor, Dy: torch.Tensor, Dz: torch.Tensor,
        Bx: torch.Tensor, By: torch.Tensor, Bz: torch.Tensor,
        Pi: torch.Tensor,
        px: torch.Tensor, py: torch.Tensor, pz: torch.Tensor,
        vx: torch.Tensor, vy: torch.Tensor, vz: torch.Tensor,
        damp_ex: torch.Tensor, damp_ey: torch.Tensor, damp_ez: torch.Tensor,
        damp_bx: torch.Tensor, damp_by: torch.Tensor, damp_bz: torch.Tensor,
        damp_v: torch.Tensor,
        in_ex: torch.Tensor, in_ey: torch.Tensor, in_ez: torch.Tensor,
        ages: torch.Tensor, lifetimes: torch.Tensor,
        ages_z: torch.Tensor, lifetimes_z: torch.Tensor,
    ) -> None:
        ctx = get_gpu_context(cfg.dtype)
        if ctx is None:
            raise RuntimeError("No GPU context available")
        self.ctx: GPUContext = ctx
        self.q = ctx.queue()
        self.cfg = cfg
        self.is_f64 = cfg.dtype == "float64"
        self.np_dtype = np.float64 if self.is_f64 else np.float32
        self.acc_dtype = np.float64 if ctx.has_fp64 else np.float32
        self.n = cfg.n
        self.n3 = self.n ** 3
        self.m = cfg.groups
        self.mn3 = self.m * self.n3
        self.w = 1.0 / self.m
        self.dt = dt
        self.h = h
        self.inv_h = 1.0 / h
        self.dV = h ** 3
        self.s = s
        self.g = g
        self.has_dipoles = has_dipoles
        self.has_pivot = has_pivot
        self.has_absorber = cfg.absorber_width > 0.0
        self.rule_id = _RULE_MAP[cfg.rule] if has_dipoles else 0

        self.n_wg = (self.n3 + 255) // 256
        self.n_wg_m = (self.mn3 + 255) // 256

        prog = ctx.get_program("solver_3d", SOLVER3D_CL_SOURCE, cfg.dtype)
        self.k_pbar = ctx.kernel(prog, "s3d_sync_pbar")
        self.k_half_b = ctx.kernel(prog, "s3d_half_b_pi")
        self.k_soft = ctx.kernel(prog, "s3d_softening_F")
        self.k_half_v = ctx.kernel(prog, "s3d_half_v")
        self.k_push = ctx.kernel(prog, "s3d_push_dp")
        self.k_abs = ctx.kernel(prog, "s3d_absorber")
        self.k_ages = ctx.kernel(prog, "s3d_ages_step")
        self.k_ed_e = ctx.kernel(prog, "s3d_ed_energy")
        self.k_curl_b = ctx.kernel(prog, "s3d_curl_B")
        self.k_renew = ctx.kernel(prog, "s3d_renew_group")

        elem_bytes = 8 if self.is_f64 else 4
        n3_b = self.n3 * elem_bytes
        mn3_b = self.mn3 * elem_bytes
        dummy = ctx.empty(4)

        def up(t: torch.Tensor):
            return ctx.from_numpy(t.detach().cpu().numpy().astype(self.np_dtype, copy=False))

        self.Dx, self.Dy, self.Dz = up(Dx), up(Dy), up(Dz)
        self.Bx, self.By, self.Bz = up(Bx), up(By), up(Bz)
        self.Pi = up(Pi) if self.has_pivot else dummy

        if has_dipoles:
            self.px, self.py, self.pz = up(px), up(py), up(pz)
            self.vx, self.vy, self.vz = up(vx), up(vy), up(vz)
            self.Pbx, self.Pby, self.Pbz = ctx.empty(n3_b), ctx.empty(n3_b), ctx.empty(n3_b)
            self.Fx = ctx.empty(mn3_b) if cfg.zeta != 0.0 else dummy
            self.Fy = ctx.empty(mn3_b) if cfg.zeta != 0.0 else dummy
            self.Fz = ctx.empty(mn3_b) if cfg.zeta != 0.0 else dummy
        else:
            self.px = self.py = self.pz = dummy
            self.vx = self.vy = self.vz = dummy
            self.Pbx = self.Pby = self.Pbz = dummy
            self.Fx = self.Fy = self.Fz = dummy

        self.in_ex = ctx.from_numpy(in_ex.detach().cpu().numpy().astype(np.uint8, copy=False))
        self.in_ey = ctx.from_numpy(in_ey.detach().cpu().numpy().astype(np.uint8, copy=False))
        self.in_ez = ctx.from_numpy(in_ez.detach().cpu().numpy().astype(np.uint8, copy=False))

        if self.has_absorber:
            self.dex, self.dey, self.dez = up(damp_ex), up(damp_ey), up(damp_ez)
            self.dbx, self.dby, self.dbz = up(damp_bx), up(damp_by), up(damp_bz)
            self.dv = up(damp_v) if self.has_pivot else dummy
            self._abs_host = np.zeros(self.n_wg, dtype=self.acc_dtype)
            self.wg_abs = ctx.from_numpy(self._abs_host)
        else:
            self.dex = self.dey = self.dez = dummy
            self.dbx = self.dby = self.dbz = dummy
            self.dv = dummy
            self.wg_abs = dummy

        if has_dipoles and cfg.gamma > 0.0:
            self._qloss_host = np.zeros(self.n_wg_m, dtype=self.acc_dtype)
            self.wg_qloss = ctx.from_numpy(self._qloss_host)
        else:
            self._qloss_host = None
            self.wg_qloss = dummy

        if self.rule_id != 0:
            self.ages = up(ages)
            self.lifetimes = up(lifetimes)
            self.ages_z = up(ages_z)
            self.lifetimes_z = up(lifetimes_z)
            self.any_exp = ctx.empty(4)
            self._zero_i32 = np.zeros(1, dtype=np.int32)
            self._one_i32 = np.empty(1, dtype=np.int32)
            self.Jdx = ctx.empty(n3_b) if self.rule_id == 3 else dummy
            self.Jdy = ctx.empty(n3_b) if self.rule_id == 3 else dummy
            self.Jdz = ctx.empty(n3_b) if self.rule_id == 3 else dummy
            self._ed_host = np.empty(self.n_wg, dtype=self.acc_dtype)
            self.wg_ed = ctx.empty(self._ed_host.nbytes)
            chi0 = g / (cfg.omega0 ** 2)
            self.p_sc = chi0 / (1.0 + self.w * chi0 / s) if self.rule_id == 3 else 0.0
            self.v_sc = chi0 / (s + chi0) if self.rule_id == 3 else 0.0
        else:
            self.ages = self.lifetimes = self.ages_z = self.lifetimes_z = dummy

        self._bind_static()
        if has_dipoles:
            self.k_pbar.launch_1d(self.q, self.n3)

    def _bind_static(self) -> None:
        cfg = self.cfg
        inv_s = 1.0 / self.s
        hdt = 0.5 * self.dt
        w02 = cfg.omega0 * cfg.omega0
        inv_ps2 = 1.0 / (cfg.Ps * cfg.Ps)

        k = self.k_pbar
        k.set_buf(0, self.px); k.set_buf(1, self.py); k.set_buf(2, self.pz)
        k.set_buf(3, self.Pbx); k.set_buf(4, self.Pby); k.set_buf(5, self.Pbz)
        k.set_i32(6, self.m); k.set_i32(7, self.n3); k.set_real(8, self.w, self.is_f64)

        k = self.k_half_b
        k.set_buf(0, self.Dx); k.set_buf(1, self.Dy); k.set_buf(2, self.Dz)
        k.set_buf(3, self.Pbx); k.set_buf(4, self.Pby); k.set_buf(5, self.Pbz)
        k.set_buf(6, self.Bx); k.set_buf(7, self.By); k.set_buf(8, self.Bz)
        k.set_buf(9, self.Pi)
        k.set_i32(10, self.n); k.set_real(11, hdt, self.is_f64)
        k.set_real(12, self.inv_h, self.is_f64); k.set_real(13, inv_s, self.is_f64)
        k.set_i32(14, 1 if self.has_dipoles else 0)
        k.set_i32(15, 1 if self.has_pivot else 0)

        if self.has_dipoles:
            if cfg.zeta != 0.0:
                k = self.k_soft
                k.set_buf(0, self.px); k.set_buf(1, self.py); k.set_buf(2, self.pz)
                k.set_buf(3, self.in_ex); k.set_buf(4, self.in_ey); k.set_buf(5, self.in_ez)
                k.set_buf(6, self.Fx); k.set_buf(7, self.Fy); k.set_buf(8, self.Fz)
                k.set_i32(9, self.m); k.set_i32(10, self.n)
                k.set_real(11, cfg.zeta, self.is_f64); k.set_real(12, inv_ps2, self.is_f64)

            k = self.k_half_v
            k.set_buf(0, self.Dx); k.set_buf(1, self.Dy); k.set_buf(2, self.Dz)
            k.set_buf(3, self.Pbx); k.set_buf(4, self.Pby); k.set_buf(5, self.Pbz)
            k.set_buf(6, self.px); k.set_buf(7, self.py); k.set_buf(8, self.pz)
            k.set_buf(9, self.Fx); k.set_buf(10, self.Fy); k.set_buf(11, self.Fz)
            k.set_buf(12, self.vx); k.set_buf(13, self.vy); k.set_buf(14, self.vz)
            k.set_buf(15, self.wg_qloss)
            k.set_i32(16, self.m); k.set_i32(17, self.n); k.set_real(18, hdt, self.is_f64)
            k.set_real(19, inv_s, self.is_f64); k.set_real(20, self.g, self.is_f64)
            k.set_real(21, cfg.gamma, self.is_f64); k.set_real(22, w02, self.is_f64)
            k.set_i32(23, 1 if cfg.zeta != 0.0 else 0)
            k.set_i32(24, 1 if cfg.gamma > 0.0 else 0)

        k = self.k_push
        k.set_buf(0, self.Dx); k.set_buf(1, self.Dy); k.set_buf(2, self.Dz)
        k.set_buf(3, self.Bx); k.set_buf(4, self.By); k.set_buf(5, self.Bz)
        k.set_buf(6, self.Pi)
        k.set_buf(7, self.px); k.set_buf(8, self.py); k.set_buf(9, self.pz)
        k.set_buf(10, self.vx); k.set_buf(11, self.vy); k.set_buf(12, self.vz)
        k.set_buf(13, self.Pbx); k.set_buf(14, self.Pby); k.set_buf(15, self.Pbz)
        k.set_i32(16, self.m); k.set_i32(17, self.n); k.set_real(18, self.dt, self.is_f64)
        k.set_real(19, self.inv_h, self.is_f64); k.set_real(20, self.w, self.is_f64)
        k.set_i32(21, 1 if self.has_dipoles else 0)
        k.set_i32(22, 1 if self.has_pivot else 0)

        if self.has_absorber:
            k = self.k_abs
            k.set_buf(0, self.Dx); k.set_buf(1, self.Dy); k.set_buf(2, self.Dz)
            k.set_buf(3, self.Bx); k.set_buf(4, self.By); k.set_buf(5, self.Bz)
            k.set_buf(6, self.Pi)
            k.set_buf(7, self.px); k.set_buf(8, self.py); k.set_buf(9, self.pz)
            k.set_buf(10, self.vx); k.set_buf(11, self.vy); k.set_buf(12, self.vz)
            k.set_buf(13, self.Pbx); k.set_buf(14, self.Pby); k.set_buf(15, self.Pbz)
            k.set_buf(16, self.dex); k.set_buf(17, self.dey); k.set_buf(18, self.dez)
            k.set_buf(19, self.dbx); k.set_buf(20, self.dby); k.set_buf(21, self.dbz)
            k.set_buf(22, self.dv); k.set_buf(23, self.wg_abs)
            k.set_i32(24, self.m); k.set_i32(25, self.n3)
            k.set_real(26, self.s, self.is_f64); k.set_real(27, inv_s, self.is_f64)
            w_over_2g = (self.w / (2.0 * self.g)) if self.has_dipoles else 0.0
            k.set_real(28, w_over_2g, self.is_f64); k.set_real(29, w02, self.is_f64)
            k.set_real(30, self.w, self.is_f64)
            k.set_i32(31, 1 if self.has_dipoles else 0)
            k.set_i32(32, 1 if self.has_pivot else 0)

        if self.rule_id != 0:
            k = self.k_ages
            k.set_buf(0, self.ages); k.set_buf(1, self.lifetimes)
            k.set_buf(2, self.ages_z); k.set_buf(3, self.lifetimes_z)
            k.set_buf(4, self.any_exp); k.set_i32(5, self.mn3)
            k.set_real(6, self.dt, self.is_f64)

            k = self.k_ed_e
            k.set_buf(0, self.Dx); k.set_buf(1, self.Dy); k.set_buf(2, self.Dz)
            k.set_buf(3, self.Pbx); k.set_buf(4, self.Pby); k.set_buf(5, self.Pbz)
            k.set_buf(6, self.px); k.set_buf(7, self.py); k.set_buf(8, self.pz)
            k.set_buf(9, self.vx); k.set_buf(10, self.vy); k.set_buf(11, self.vz)
            k.set_buf(12, self.in_ex); k.set_buf(13, self.in_ey); k.set_buf(14, self.in_ez)
            k.set_buf(15, self.wg_ed)
            k.set_i32(16, self.m); k.set_i32(17, self.n)
            k.set_real(18, self.s, self.is_f64); k.set_real(19, inv_s, self.is_f64)
            k.set_real(20, self.w, self.is_f64); k.set_real(21, 1.0 / (2.0 * self.g), self.is_f64)
            k.set_real(22, w02 / (2.0 * self.g), self.is_f64); k.set_real(23, cfg.zeta, self.is_f64)
            k.set_real(24, cfg.Ps * cfg.Ps, self.is_f64); k.set_real(25, inv_ps2, self.is_f64)

            if self.rule_id == 3:
                k = self.k_curl_b
                k.set_buf(0, self.Bx); k.set_buf(1, self.By); k.set_buf(2, self.Bz)
                k.set_buf(3, self.Jdx); k.set_buf(4, self.Jdy); k.set_buf(5, self.Jdz)
                k.set_i32(6, self.n); k.set_real(7, self.inv_h, self.is_f64)

            k = self.k_renew
            k.set_buf(0, self.Dx); k.set_buf(1, self.Dy); k.set_buf(2, self.Dz)
            k.set_buf(3, self.Jdx); k.set_buf(4, self.Jdy); k.set_buf(5, self.Jdz)
            k.set_buf(6, self.px); k.set_buf(7, self.py); k.set_buf(8, self.pz)
            k.set_buf(9, self.vx); k.set_buf(10, self.vy); k.set_buf(11, self.vz)
            k.set_buf(12, self.Pbx); k.set_buf(13, self.Pby); k.set_buf(14, self.Pbz)
            k.set_buf(15, self.ages); k.set_buf(16, self.lifetimes)
            k.set_buf(17, self.ages_z); k.set_buf(18, self.lifetimes_z)
            k.set_buf(19, self.in_ex); k.set_buf(20, self.in_ey); k.set_buf(21, self.in_ez)
            k.set_i32(23, self.n3); k.set_i32(24, self.rule_id)
            k.set_real(25, self.s, self.is_f64); k.set_real(26, self.w, self.is_f64)
            k.set_real(27, cfg.omega0, self.is_f64); k.set_real(28, self.g, self.is_f64)
            k.set_real(29, cfg.zeta, self.is_f64); k.set_real(30, cfg.Ps, self.is_f64)
            k.set_real(31, cfg.kappa, self.is_f64); k.set_real(32, self.p_sc, self.is_f64)
            k.set_real(33, self.v_sc, self.is_f64)

    def step_physics(self) -> None:
        """Enqueue one Velocity-Verlet + absorber step on GPU (without renewal)."""
        use_nl = self.has_dipoles and self.cfg.zeta != 0.0
        # 1. Half-step B (Pi) and v
        self.k_half_b.launch_1d(self.q, self.n3)
        if self.has_dipoles:
            if use_nl:
                self.k_soft.launch_1d(self.q, self.mn3)
            self.k_half_v.launch_1d(self.q, self.mn3)
        # 2. Full-step D and p (+ Pbar)
        self.k_push.launch_1d(self.q, self.n3)
        # 3. Second half-step B (Pi) and v
        self.k_half_b.launch_1d(self.q, self.n3)
        if self.has_dipoles:
            if use_nl:
                self.k_soft.launch_1d(self.q, self.mn3)
            self.k_half_v.launch_1d(self.q, self.mn3)
        # 4. Absorber
        if self.has_absorber:
            self.k_abs.launch_1d(self.q, self.n3)

    def step_renew(self, check_renew: bool) -> float:
        """Advance dipole ages and execute optional renewal on GPU.

        Returns renewal work dU for this step (0.0 if no renewal fired).
        """
        if self.rule_id == 0:
            return 0.0
        if check_renew:
            self.any_exp.write(self.q, self._zero_i32, blocking=False)
        self.k_ages.set_i32(7, 1 if check_renew else 0)
        self.k_ages.launch_1d(self.q, self.mn3)
        if not check_renew:
            return 0.0
        self.any_exp.read(self.q, self._one_i32, blocking=True)
        if self._one_i32[0] == 0:
            return 0.0
        # Renewal triggered!
        U_before = self._ed_energy()
        if self.rule_id == 3:
            self.k_curl_b.launch_1d(self.q, self.n3)
        for grp in range(self.m):
            self.k_renew.set_i32(22, grp)
            self.k_renew.launch_1d(self.q, self.n3)
        return self._ed_energy() - U_before

    def step(self, check_renew: bool) -> float:
        """Run one Velocity-Verlet + absorber + optional renewal step on GPU."""
        self.step_physics()
        return self.step_renew(check_renew=check_renew)

    def _ed_energy(self) -> float:
        self.k_ed_e.launch_1d(self.q, self.n3)
        self.wg_ed.read(self.q, self._ed_host, blocking=True)
        return float(self._ed_host.sum()) * self.dV

    def upload_B(self, Bx: torch.Tensor, By: torch.Tensor, Bz: torch.Tensor) -> None:
        self.Bx.write(self.q, Bx.detach().cpu().numpy().astype(self.np_dtype, copy=False))
        self.By.write(self.q, By.detach().cpu().numpy().astype(self.np_dtype, copy=False))
        self.Bz.write(self.q, Bz.detach().cpu().numpy().astype(self.np_dtype, copy=False))

    def read_totals(self) -> tuple[float, float]:
        """Return (U_absorbed, Q_loss) accumulated on GPU so far."""
        u_abs = 0.0
        if self.has_absorber:
            self.wg_abs.read(self.q, self._abs_host, blocking=True)
            u_abs = float(self._abs_host.sum()) * self.dV
        q_loss = 0.0
        if self._qloss_host is not None:
            self.wg_qloss.read(self.q, self._qloss_host, blocking=True)
            q_loss = 0.5 * self.dt * (self.w * self.cfg.gamma / self.g) * float(self._qloss_host.sum()) * self.dV
        return u_abs, q_loss

    def download_state(self) -> dict[str, torch.Tensor]:
        s3 = (self.n, self.n, self.n)
        s4 = (self.m, self.n, self.n, self.n)

        def rd(buf, shp):
            arr = np.empty(shp, dtype=self.np_dtype)
            buf.read(self.q, arr, blocking=True)
            return torch.from_numpy(arr)

        out = {
            "Dx": rd(self.Dx, s3), "Dy": rd(self.Dy, s3), "Dz": rd(self.Dz, s3),
            "Bx": rd(self.Bx, s3), "By": rd(self.By, s3), "Bz": rd(self.Bz, s3),
        }
        if self.has_pivot:
            out["Pi"] = rd(self.Pi, s3)
        if self.has_dipoles:
            out["px"] = rd(self.px, s4); out["py"] = rd(self.py, s4); out["pz"] = rd(self.pz, s4)
            out["vx"] = rd(self.vx, s4); out["vy"] = rd(self.vy, s4); out["vz"] = rd(self.vz, s4)
        return out
