"""OpenCL GPU kernels and driver for EnsembleSim (Phase 2d: K pairs per cell)."""
from __future__ import annotations

import math
import numpy as np
import torch

from sim.williamson_fleming.gpu_backend import (
    COMMON_CL_HEADER,
    CLBuffer,
    GPUContext,
    get_gpu_context,
)

ENSEMBLE_CL_SOURCE = COMMON_CL_HEADER + r"""
// Half-step B: B -= hdt * curl_E((D - p)/s)
__kernel void ens_half_b(
    __global const real* Dx, __global const real* Dy, __global const real* Dz,
    __global const real* px, __global const real* py, __global const real* pz,
    __global real* Bx, __global real* By, __global real* Bz,
    const int n, const real hdt, const real inv_h, const real inv_s
) {
    const int n2 = n * n;
    const int n3 = n2 * n;
    const int gid = get_global_id(0);
    if (gid >= n3) return;
    const int i = gid / n2;
    const int rem = gid - i * n2;
    const int j = rem / n;
    const int k = rem - j * n;
    const int ip = wrap_inc(i, n);
    const int jp = wrap_inc(j, n);
    const int kp = wrap_inc(k, n);
    const int id_ip = idx3(ip, j, k, n);
    const int id_jp = idx3(i, jp, k, n);
    const int id_kp = idx3(i, j, kp, n);

    real Ex0 = (Dx[gid] - px[gid]) * inv_s;
    real Ey0 = (Dy[gid] - py[gid]) * inv_s;
    real Ez0 = (Dz[gid] - pz[gid]) * inv_s;
    real Ex_jp = (Dx[id_jp] - px[id_jp]) * inv_s;
    real Ex_kp = (Dx[id_kp] - px[id_kp]) * inv_s;
    real Ey_ip = (Dy[id_ip] - py[id_ip]) * inv_s;
    real Ey_kp = (Dy[id_kp] - py[id_kp]) * inv_s;
    real Ez_ip = (Dz[id_ip] - pz[id_ip]) * inv_s;
    real Ez_jp = (Dz[id_jp] - pz[id_jp]) * inv_s;

    Bx[gid] -= hdt * ((Ez_jp - Ez0) - (Ey_kp - Ey0)) * inv_h;
    By[gid] -= hdt * ((Ex_kp - Ex0) - (Ez_ip - Ez0)) * inv_h;
    Bz[gid] -= hdt * ((Ey_ip - Ey0) - (Ex_jp - Ex0)) * inv_h;
}

// Compute softening factor F[k, i, j, l] over K * n^3 threads.
__kernel void ens_softening_F(
    __global const real* qx, __global const real* qy, __global const real* qz,
    __global real* Fx, __global real* Fy, __global real* Fz,
    const int K, const int n, const real zeta
) {
    const int n2 = n * n;
    const int n3 = n2 * n;
    const int tid = get_global_id(0);
    if (tid >= K * n3) return;
    const int pair = tid / n3;
    const int gid = tid - pair * n3;
    const int base = pair * n3;
    const int i = gid / n2;
    const int rem = gid - i * n2;
    const int j = rem / n;
    const int k = rem - j * n;
    const int ip = wrap_inc(i, n), im = wrap_dec(i, n);
    const int jp = wrap_inc(j, n), jm = wrap_dec(j, n);
    const int kp = wrap_inc(k, n), km = wrap_dec(k, n);

    real px0 = qx[tid], py0 = qy[tid], pz0 = qz[tid];
    real px2 = px0 * px0, py2 = py0 * py0, pz2 = pz0 * pz0;

    real ay1 = qy[base + idx3(ip, j, k, n)], ay2 = qy[base + idx3(i, jm, k, n)], ay3 = qy[base + idx3(ip, jm, k, n)];
    real az1 = qz[base + idx3(ip, j, k, n)], az2 = qz[base + idx3(i, j, km, n)], az3 = qz[base + idx3(ip, j, km, n)];
    real ax1 = qx[base + idx3(im, j, k, n)], ax2 = qx[base + idx3(i, jp, k, n)], ax3 = qx[base + idx3(im, jp, k, n)];
    real az4 = qz[base + idx3(i, jp, k, n)], az5 = qz[base + idx3(i, jp, km, n)];
    real ax4 = qx[base + idx3(i, j, kp, n)], ax5 = qx[base + idx3(im, j, kp, n)];
    real ay4 = qy[base + idx3(i, j, kp, n)], ay5 = qy[base + idx3(i, jm, kp, n)];

    real p2x = px2 + REAL_C(0.25)*(py2 + ay1*ay1 + ay2*ay2 + ay3*ay3) + REAL_C(0.25)*(pz2 + az1*az1 + az2*az2 + az3*az3);
    real p2y = py2 + REAL_C(0.25)*(px2 + ax1*ax1 + ax2*ax2 + ax3*ax3) + REAL_C(0.25)*(pz2 + az4*az4 + az2*az2 + az5*az5);
    real p2z = pz2 + REAL_C(0.25)*(px2 + ax1*ax1 + ax4*ax4 + ax5*ax5) + REAL_C(0.25)*(py2 + ay2*ay2 + ay4*ay4 + ay5*ay5);

    Fx[tid] = softening_F(p2x, zeta, REAL_C(1.0));
    Fy[tid] = softening_F(p2y, zeta, REAL_C(1.0));
    Fz[tid] = softening_F(p2z, zeta, REAL_C(1.0));
}

// Half-step u[k, gid] over K * n^3 threads.
__kernel void ens_half_u(
    __global const real* Dx, __global const real* Dy, __global const real* Dz,
    __global const real* px, __global const real* py, __global const real* pz,
    __global const real* qx, __global const real* qy, __global const real* qz,
    __global const real* Fx, __global const real* Fy, __global const real* Fz,
    __global real* ux, __global real* uy, __global real* uz,
    const int K, const int n, const real hdt, const real inv_s,
    const real g, const real w02, const int use_nl
) {
    const int n2 = n * n;
    const int n3 = n2 * n;
    const int tid = get_global_id(0);
    if (tid >= K * n3) return;
    const int pair = tid / n3;
    const int gid = tid - pair * n3;
    const int base = pair * n3;

    real Ex0 = (Dx[gid] - px[gid]) * inv_s;
    real Ey0 = (Dy[gid] - py[gid]) * inv_s;
    real Ez0 = (Dz[gid] - pz[gid]) * inv_s;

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
        real fy_x = REAL_C(0.25) * (fy0 + Fy[base + idx3(ip, j, k, n)] + Fy[base + idx3(i, jm, k, n)] + Fy[base + idx3(ip, jm, k, n)]);
        real fz_x = REAL_C(0.25) * (fz0 + Fz[base + idx3(ip, j, k, n)] + Fz[base + idx3(i, j, km, n)] + Fz[base + idx3(ip, j, km, n)]);
        real fx_y = REAL_C(0.25) * (fx0 + Fx[base + idx3(im, j, k, n)] + Fx[base + idx3(i, jp, k, n)] + Fx[base + idx3(im, jp, k, n)]);
        real fz_y = REAL_C(0.25) * (fz0 + Fz[base + idx3(i, jp, k, n)] + Fz[base + idx3(i, j, km, n)] + Fz[base + idx3(i, jp, km, n)]);
        real fx_z = REAL_C(0.25) * (fx0 + Fx[base + idx3(im, j, k, n)] + Fx[base + idx3(i, j, kp, n)] + Fx[base + idx3(im, j, kp, n)]);
        real fy_z = REAL_C(0.25) * (fy0 + Fy[base + idx3(i, jm, k, n)] + Fy[base + idx3(i, j, kp, n)] + Fy[base + idx3(i, jm, kp, n)]);
        Fvx = (fx0 + fy_x + fz_x) * (REAL_C(1.0) / REAL_C(3.0));
        Fvy = (fx_y + fy0 + fz_y) * (REAL_C(1.0) / REAL_C(3.0));
        Fvz = (fx_z + fy_z + fz0) * (REAL_C(1.0) / REAL_C(3.0));
    }

    ux[tid] += hdt * (g * Ex0 - w02 * Fvx * qx[tid]);
    uy[tid] += hdt * (g * Ey0 - w02 * Fvy * qy[tid]);
    uz[tid] += hdt * (g * Ez0 - w02 * Fvz * qz[tid]);
}

// Push D += dt * curl_B(B), push q[k] += dt * u[k] (saving before_q if needed), and update p = mean(q).
__kernel void ens_push_dq_sync(
    __global real* Dx, __global real* Dy, __global real* Dz,
    __global const real* Bx, __global const real* By, __global const real* Bz,
    __global real* qx, __global real* qy, __global real* qz,
    __global const real* ux, __global const real* uy, __global const real* uz,
    __global real* bqx, __global real* bqy, __global real* bqz,
    __global real* px, __global real* py, __global real* pz,
    const int K, const int n, const real dt, const real inv_h, const real inv_K, const int save_before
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
    Dx[gid] += dt * ((bz0 - Bz[idx3(i, jm, k, n)]) - (by0 - By[idx3(i, j, km, n)])) * inv_h;
    Dy[gid] += dt * ((bx0 - Bx[idx3(i, j, km, n)]) - (bz0 - Bz[idx3(im, j, k, n)])) * inv_h;
    Dz[gid] += dt * ((by0 - By[idx3(im, j, k, n)]) - (bx0 - Bx[idx3(i, jm, k, n)])) * inv_h;

    real sx = REAL_C(0.0), sy = REAL_C(0.0), sz = REAL_C(0.0);
    for (int pair = 0; pair < K; ++pair) {
        int idx = pair * n3 + gid;
        real q0x = qx[idx], q0y = qy[idx], q0z = qz[idx];
        if (save_before) {
            bqx[idx] = q0x; bqy[idx] = q0y; bqz[idx] = q0z;
        }
        q0x += dt * ux[idx];
        q0y += dt * uy[idx];
        q0z += dt * uz[idx];
        qx[idx] = q0x; qy[idx] = q0y; qz[idx] = q0z;
        sx += q0x; sy += q0y; sz += q0z;
    }
    px[gid] = sx * inv_K;
    py[gid] = sy * inv_K;
    pz[gid] = sz * inv_K;
}

// Absorber damping + sync p = mean(q), v = mean(u)
__kernel void ens_damp_sync(
    __global real* Dx, __global real* Dy, __global real* Dz,
    __global real* Bx, __global real* By, __global real* Bz,
    __global real* qx, __global real* qy, __global real* qz,
    __global real* ux, __global real* uy, __global real* uz,
    __global real* px, __global real* py, __global real* pz,
    __global real* vx, __global real* vy, __global real* vz,
    __global const real* dex, __global const real* dey, __global const real* dez,
    __global const real* dbx, __global const real* dby, __global const real* dbz,
    const int K, const int n3, const real inv_K, const int do_damp
) {
    const int gid = get_global_id(0);
    if (gid >= n3) return;
    real kx = do_damp ? dex[gid] : REAL_C(1.0);
    real ky = do_damp ? dey[gid] : REAL_C(1.0);
    real kz = do_damp ? dez[gid] : REAL_C(1.0);
    if (do_damp) {
        Dx[gid] *= kx; Dy[gid] *= ky; Dz[gid] *= kz;
        Bx[gid] *= dbx[gid]; By[gid] *= dby[gid]; Bz[gid] *= dbz[gid];
    }
    real sqx = REAL_C(0.0), sqy = REAL_C(0.0), sqz = REAL_C(0.0);
    real sux = REAL_C(0.0), suy = REAL_C(0.0), suz = REAL_C(0.0);
    for (int pair = 0; pair < K; ++pair) {
        int idx = pair * n3 + gid;
        real q0x = qx[idx], q0y = qy[idx], q0z = qz[idx];
        real u0x = ux[idx], u0y = uy[idx], u0z = uz[idx];
        if (do_damp) {
            q0x *= kx; q0y *= ky; q0z *= kz;
            u0x *= kx; u0y *= ky; u0z *= kz;
            qx[idx] = q0x; qy[idx] = q0y; qz[idx] = q0z;
            ux[idx] = u0x; uy[idx] = u0y; uz[idx] = u0z;
        }
        sqx += q0x; sqy += q0y; sqz += q0z;
        sux += u0x; suy += u0y; suz += u0z;
    }
    px[gid] = sqx * inv_K; py[gid] = sqy * inv_K; pz[gid] = sqz * inv_K;
    vx[gid] = sux * inv_K; vy[gid] = suy * inv_K; vz[gid] = suz * inv_K;
}

// Scale D, B, q, u and re-sync p, v
__kernel void ens_scale(
    __global real* Dx, __global real* Dy, __global real* Dz,
    __global real* Bx, __global real* By, __global real* Bz,
    __global real* qx, __global real* qy, __global real* qz,
    __global real* ux, __global real* uy, __global real* uz,
    __global real* px, __global real* py, __global real* pz,
    __global real* vx, __global real* vy, __global real* vz,
    const int K, const int n3, const real r, const real inv_K
) {
    const int gid = get_global_id(0);
    if (gid >= n3) return;
    Dx[gid] *= r; Dy[gid] *= r; Dz[gid] *= r;
    Bx[gid] *= r; By[gid] *= r; Bz[gid] *= r;
    real sqx = REAL_C(0.0), sqy = REAL_C(0.0), sqz = REAL_C(0.0);
    real sux = REAL_C(0.0), suy = REAL_C(0.0), suz = REAL_C(0.0);
    for (int pair = 0; pair < K; ++pair) {
        int idx = pair * n3 + gid;
        real q0x = qx[idx] * r, q0y = qy[idx] * r, q0z = qz[idx] * r;
        real u0x = ux[idx] * r, u0y = uy[idx] * r, u0z = uz[idx] * r;
        qx[idx] = q0x; qy[idx] = q0y; qz[idx] = q0z;
        ux[idx] = u0x; uy[idx] = u0y; uz[idx] = u0z;
        sqx += q0x; sqy += q0y; sqz += q0z;
        sux += u0x; suy += u0y; suz += u0z;
    }
    px[gid] = sqx * inv_K; py[gid] = sqy * inv_K; pz[gid] = sqz * inv_K;
    vx[gid] = sux * inv_K; vy[gid] = suy * inv_K; vz[gid] = suz * inv_K;
}

// Sync p = mean(q), v = mean(u)
__kernel void ens_sync_pv(
    __global const real* qx, __global const real* qy, __global const real* qz,
    __global const real* ux, __global const real* uy, __global const real* uz,
    __global real* px, __global real* py, __global real* pz,
    __global real* vx, __global real* vy, __global real* vz,
    const int K, const int n3, const real inv_K
) {
    const int gid = get_global_id(0);
    if (gid >= n3) return;
    real sqx = REAL_C(0.0), sqy = REAL_C(0.0), sqz = REAL_C(0.0);
    real sux = REAL_C(0.0), suy = REAL_C(0.0), suz = REAL_C(0.0);
    for (int pair = 0; pair < K; ++pair) {
        int idx = pair * n3 + gid;
        sqx += qx[idx]; sqy += qy[idx]; sqz += qz[idx];
        sux += ux[idx]; suy += uy[idx]; suz += uz[idx];
    }
    px[gid] = sqx * inv_K; py[gid] = sqy * inv_K; pz[gid] = sqz * inv_K;
    vx[gid] = sux * inv_K; vy[gid] = suy * inv_K; vz[gid] = suz * inv_K;
}

// Compute both EM energy and mechanical energy in one pass -> wg_out[wg*2 + {0:em, 1:mech}]
__kernel void ens_energy(
    __global const real* Dx, __global const real* Dy, __global const real* Dz,
    __global const real* Bx, __global const real* By, __global const real* Bz,
    __global const real* px, __global const real* py, __global const real* pz,
    __global const real* qx, __global const real* qy, __global const real* qz,
    __global const real* ux, __global const real* uy, __global const real* uz,
    __global acc_t* wg_out,
    const int K, const int n, const real s, const real inv_s,
    const real inv_2g, const real w02_over_2g, const real zeta, const real inv_K
) {
    __local acc_t s_em[256], s_mech[256];
    const int lid = get_local_id(0);
    const int gid = get_global_id(0);
    const int n2 = n * n;
    const int n3 = n2 * n;
    acc_t em = 0, mech = 0;

    if (gid < n3) {
        const int i = gid / n2;
        const int rem = gid - i * n2;
        const int j = rem / n;
        const int k = rem - j * n;
        const int ip = wrap_inc(i, n), im = wrap_dec(i, n);
        const int jp = wrap_inc(j, n), jm = wrap_dec(j, n);
        const int kp = wrap_inc(k, n), km = wrap_dec(k, n);

        real ex0 = (Dx[gid] - px[gid]) * inv_s;
        real ey0 = (Dy[gid] - py[gid]) * inv_s;
        real ez0 = (Dz[gid] - pz[gid]) * inv_s;
        real bx0 = Bx[gid], by0 = By[gid], bz0 = Bz[gid];
        em = (acc_t)(REAL_C(0.5) * s) * ((acc_t)ex0*ex0 + (acc_t)ey0*ey0 + (acc_t)ez0*ez0)
           + (acc_t)0.5 * ((acc_t)bx0*bx0 + (acc_t)by0*by0 + (acc_t)bz0*bz0);

        acc_t m_acc = 0;
        for (int pair = 0; pair < K; ++pair) {
            int base = pair * n3;
            int idx = base + gid;
            real ux0 = ux[idx], uy0 = uy[idx], uz0 = uz[idx];
            m_acc += (acc_t)inv_2g * ((acc_t)ux0*ux0 + (acc_t)uy0*uy0 + (acc_t)uz0*uz0);
            real px0 = qx[idx], py0 = qy[idx], pz0 = qz[idx];
            if (zeta == REAL_C(0.0)) {
                m_acc += (acc_t)w02_over_2g * ((acc_t)px0*px0 + (acc_t)py0*py0 + (acc_t)pz0*pz0);
            } else {
                real px2 = px0*px0, py2 = py0*py0, pz2 = pz0*pz0;
                real ay1 = qy[base + idx3(ip, j, k, n)], ay2 = qy[base + idx3(i, jm, k, n)], ay3 = qy[base + idx3(ip, jm, k, n)];
                real az1 = qz[base + idx3(ip, j, k, n)], az2 = qz[base + idx3(i, j, km, n)], az3 = qz[base + idx3(ip, j, km, n)];
                real ax1 = qx[base + idx3(im, j, k, n)], ax2 = qx[base + idx3(i, jp, k, n)], ax3 = qx[base + idx3(im, jp, k, n)];
                real az4 = qz[base + idx3(i, jp, k, n)], az5 = qz[base + idx3(i, jp, km, n)];
                real ax4 = qx[base + idx3(i, j, kp, n)], ax5 = qx[base + idx3(im, j, kp, n)];
                real ay4 = qy[base + idx3(i, j, kp, n)], ay5 = qy[base + idx3(i, jm, kp, n)];
                real p2x = px2 + REAL_C(0.25)*(py2 + ay1*ay1 + ay2*ay2 + ay3*ay3) + REAL_C(0.25)*(pz2 + az1*az1 + az2*az2 + az3*az3);
                real p2y = py2 + REAL_C(0.25)*(px2 + ax1*ax1 + ax2*ax2 + ax3*ax3) + REAL_C(0.25)*(pz2 + az4*az4 + az2*az2 + az5*az5);
                real p2z = pz2 + REAL_C(0.25)*(px2 + ax1*ax1 + ax4*ax4 + ax5*ax5) + REAL_C(0.25)*(py2 + ay2*ay2 + ay4*ay4 + ay5*ay5);
                real vx_p = potential_V(p2x, w02_over_2g, zeta, REAL_C(1.0), REAL_C(1.0));
                real vy_p = potential_V(p2y, w02_over_2g, zeta, REAL_C(1.0), REAL_C(1.0));
                real vz_p = potential_V(p2z, w02_over_2g, zeta, REAL_C(1.0), REAL_C(1.0));
                m_acc += ((acc_t)vx_p + (acc_t)vy_p + (acc_t)vz_p) * ((acc_t)1.0 / (acc_t)3.0);
            }
        }
        mech = m_acc * (acc_t)inv_K;
    }

    s_em[lid] = em;
    s_mech[lid] = mech;
    barrier(CLK_LOCAL_MEM_FENCE);
    for (int off = 128; off > 0; off >>= 1) {
        if (lid < off) {
            s_em[lid] += s_em[lid + off];
            s_mech[lid] += s_mech[lid + off];
        }
        barrier(CLK_LOCAL_MEM_FENCE);
    }
    if (lid == 0) {
        const int g_id = get_group_id(0) * 2;
        wg_out[g_id + 0] = s_em[0];
        wg_out[g_id + 1] = s_mech[0];
    }
}

// Advance age += dt and flag any_due = 1 if any interior cell has age >= tau
__kernel void ens_age_check(
    __global real* agex, __global real* agey, __global real* agez,
    __global const uchar* in_x, __global const uchar* in_y, __global const uchar* in_z,
    __global int* any_due,
    const int K, const int n3, const real dt, const real tau
) {
    const int tid = get_global_id(0);
    if (tid >= K * n3) return;
    const int gid = tid % n3;
    real ax = agex[tid] + dt;
    real ay = agey[tid] + dt;
    real az = agez[tid] + dt;
    agex[tid] = ax; agey[tid] = ay; agez[tid] = az;
    if ((in_x[gid] && ax >= tau) || (in_y[gid] && ay >= tau) || (in_z[gid] && az >= tau)) {
        atomic_or(any_due, 1);
    }
}

// Compute curl_B into scratch buffers once per expire call
__kernel void ens_curl_B(
    __global const real* Bx, __global const real* By, __global const real* Bz,
    __global real* cBx, __global real* cBy, __global real* cBz,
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
    cBx[gid] = ((bz0 - Bz[idx3(i, jm, k, n)]) - (by0 - By[idx3(i, j, km, n)])) * inv_h;
    cBy[gid] = ((bx0 - Bx[idx3(i, j, km, n)]) - (bz0 - Bz[idx3(im, j, k, n)])) * inv_h;
    cBz[gid] = ((by0 - By[idx3(im, j, k, n)]) - (bx0 - Bx[idx3(i, jm, k, n)])) * inv_h;
}

// Process expiration for one pair slice `pair` in 0..K-1.
// Reads q[pair] read-only (race-free p2 stencil!), writes updated q into qk_out[0..2],
// updates u[pair], age[pair], born_mask[pair], and reduces 5 stats per workgroup:
// [deaths, phase_sum, phase_weight, wait_sum, newborn_u2]
// death_mode: 0=gate, 1=closure, 2=vanish
__kernel void ens_expire_pair(
    __global const real* Dx, __global const real* Dy, __global const real* Dz,
    __global const real* px, __global const real* py, __global const real* pz,
    __global const real* cBx, __global const real* cBy, __global const real* cBz,
    __global const real* qx, __global const real* qy, __global const real* qz,
    __global const real* bqx, __global const real* bqy, __global const real* bqz,
    __global real* ux, __global real* uy, __global real* uz,
    __global real* agex, __global real* agey, __global real* agez,
    __global const uchar* in_x, __global const uchar* in_y, __global const uchar* in_z,
    __global real* qkx_out, __global real* qky_out, __global real* qkz_out,
    __global uchar* born_mask,
    __global acc_t* wg_stats,
    const int pair, const int K, const int n, const real s, const real inv_s,
    const real g, const real w02_over_2g, const real zeta, const real tau,
    const real inv_omega, const real death_window, const int death_mode
) {
    __local acc_t s_d[256], s_ps[256], s_pw[256], s_ws[256], s_kin[256];
    const int lid = get_local_id(0);
    const int gid = get_global_id(0);
    const int n2 = n * n;
    const int n3 = n2 * n;

    acc_t deaths = 0, ph_sum = 0, ph_w = 0, wait_s = 0, kin_u2 = 0;

    if (gid < n3) {
        const int base = pair * n3;
        const int idx = base + gid;
        real q0x = qx[idx], q0y = qy[idx], q0z = qz[idx];
        real a0x = agex[idx], a0y = agey[idx], a0z = agez[idx];

        int f0 = in_x[gid] && (a0x >= tau);
        int f1 = in_y[gid] && (a0y >= tau);
        int f2 = in_z[gid] && (a0z >= tau);
        if (death_mode == 1) {
            f0 = f0 && (bqx[idx] * q0x <= REAL_C(0.0));
            f1 = f1 && (bqy[idx] * q0y <= REAL_C(0.0));
            f2 = f2 && (bqz[idx] * q0z <= REAL_C(0.0));
        }

        if (!(f0 || f1 || f2)) {
            qkx_out[gid] = q0x; qky_out[gid] = q0y; qkz_out[gid] = q0z;
            born_mask[idx] = 0;
        } else {
            const int i = gid / n2;
            const int rem = gid - i * n2;
            const int j = rem / n;
            const int k = rem - j * n;
            const int ip = wrap_inc(i, n), im = wrap_dec(i, n);
            const int jp = wrap_inc(j, n), jm = wrap_dec(j, n);
            const int kp = wrap_inc(k, n), km = wrap_dec(k, n);

            real px2 = q0x*q0x, py2 = q0y*q0y, pz2 = q0z*q0z;
            real p2x = REAL_C(0.0), p2y = REAL_C(0.0), p2z = REAL_C(0.0);
            if (death_mode != 2) {
                if (f0) {
                    real ay1 = qy[base + idx3(ip, j, k, n)], ay2 = qy[base + idx3(i, jm, k, n)], ay3 = qy[base + idx3(ip, jm, k, n)];
                    real az1 = qz[base + idx3(ip, j, k, n)], az2 = qz[base + idx3(i, j, km, n)], az3 = qz[base + idx3(ip, j, km, n)];
                    p2x = px2 + REAL_C(0.25)*(py2 + ay1*ay1 + ay2*ay2 + ay3*ay3) + REAL_C(0.25)*(pz2 + az1*az1 + az2*az2 + az3*az3);
                }
                if (f1) {
                    real ax1 = qx[base + idx3(im, j, k, n)], ax2 = qx[base + idx3(i, jp, k, n)], ax3 = qx[base + idx3(im, jp, k, n)];
                    real az2 = qz[base + idx3(i, j, km, n)], az4 = qz[base + idx3(i, jp, k, n)], az5 = qz[base + idx3(i, jp, km, n)];
                    p2y = py2 + REAL_C(0.25)*(px2 + ax1*ax1 + ax2*ax2 + ax3*ax3) + REAL_C(0.25)*(pz2 + az4*az4 + az2*az2 + az5*az5);
                }
                if (f2) {
                    real ax1 = qx[base + idx3(im, j, k, n)], ax4 = qx[base + idx3(i, j, kp, n)], ax5 = qx[base + idx3(im, j, kp, n)];
                    real ay2 = qy[base + idx3(i, jm, k, n)], ay4 = qy[base + idx3(i, j, kp, n)], ay5 = qy[base + idx3(i, jm, kp, n)];
                    p2z = pz2 + REAL_C(0.25)*(px2 + ax1*ax1 + ax4*ax4 + ax5*ax5) + REAL_C(0.25)*(py2 + ay2*ay2 + ay4*ay4 + ay5*ay5);
                }
            }

            real nqx = q0x, nqy = q0y, nqz = q0z;
            real u0x = ux[idx], u0y = uy[idx], u0z = uz[idx];
            uchar bm = 0;

            for (int ax = 0; ax < 3; ++ax) {
                int fire = (ax == 0) ? f0 : ((ax == 1) ? f1 : f2);
                if (!fire) continue;
                real qv = (ax == 0) ? q0x : ((ax == 1) ? q0y : q0z);
                real uv = (ax == 0) ? u0x : ((ax == 1) ? u0y : u0z);
                real av = (ax == 0) ? a0x : ((ax == 1) ? a0y : a0z);

                real denom = sqrt(qv * qv + (uv * inv_omega) * (uv * inv_omega));
                if (denom < REAL_C(1e-30)) denom = REAL_C(1e-30);
                real phase = fabs(qv) / denom;
                if (death_mode == 0 && death_window > REAL_C(0.0) && phase > death_window) {
                    continue;
                }

                real spd = REAL_C(0.0), way = REAL_C(1.0);
                if (death_mode != 2) {
                    real p2 = (ax == 0) ? p2x : ((ax == 1) ? p2y : p2z);
                    real Dv = (ax == 0) ? Dx[gid] : ((ax == 1) ? Dy[gid] : Dz[gid]);
                    real pv = (ax == 0) ? px[gid] : ((ax == 1) ? py[gid] : pz[gid]);
                    real Ev = (Dv - pv) * inv_s;
                    real cb = (ax == 0) ? cBx[gid] : ((ax == 1) ? cBy[gid] : cBz[gid]);

                    real p2_rem = p2 - qv * qv;
                    if (p2_rem < REAL_C(0.0)) p2_rem = REAL_C(0.0);
                    real freed = potential_V(p2, w02_over_2g, zeta, REAL_C(1.0), REAL_C(1.0))
                               - potential_V(p2_rem, w02_over_2g, zeta, REAL_C(1.0), REAL_C(1.0));
                    real e_new = Ev + qv / ((real)K * s);
                    real u2 = uv * uv + REAL_C(2.0) * g * freed + (real)K * g * s * (Ev * Ev - e_new * e_new);
                    if (u2 < REAL_C(0.0)) continue;
                    spd = sqrt(u2);
                    way = (cb > REAL_C(0.0)) ? REAL_C(1.0) : ((cb < REAL_C(0.0)) ? REAL_C(-1.0) : REAL_C(1.0));
                }

                real nu = way * spd;
                acc_t w_u2 = (acc_t)(uv * uv);
                ph_sum += w_u2 * (acc_t)phase;
                ph_w += w_u2;
                wait_s += (acc_t)(av - tau);
                deaths += (acc_t)1.0;
                kin_u2 += (acc_t)(nu * nu);
                bm |= (uchar)(1 << ax);

                if (ax == 0) { nqx = REAL_C(0.0); ux[idx] = nu; agex[idx] = REAL_C(0.0); }
                else if (ax == 1) { nqy = REAL_C(0.0); uy[idx] = nu; agey[idx] = REAL_C(0.0); }
                else { nqz = REAL_C(0.0); uz[idx] = nu; agez[idx] = REAL_C(0.0); }
            }
            qkx_out[gid] = nqx; qky_out[gid] = nqy; qkz_out[gid] = nqz;
            born_mask[idx] = bm;
        }
    }

    s_d[lid] = deaths; s_ps[lid] = ph_sum; s_pw[lid] = ph_w; s_ws[lid] = wait_s; s_kin[lid] = kin_u2;
    barrier(CLK_LOCAL_MEM_FENCE);
    for (int off = 128; off > 0; off >>= 1) {
        if (lid < off) {
            s_d[lid] += s_d[lid + off];
            s_ps[lid] += s_ps[lid + off];
            s_pw[lid] += s_pw[lid + off];
            s_ws[lid] += s_ws[lid + off];
            s_kin[lid] += s_kin[lid + off];
        }
        barrier(CLK_LOCAL_MEM_FENCE);
    }
    if (lid == 0) {
        const int g_id = (pair * get_num_groups(0) + get_group_id(0)) * 5;
        wg_stats[g_id + 0] = s_d[0];
        wg_stats[g_id + 1] = s_ps[0];
        wg_stats[g_id + 2] = s_pw[0];
        wg_stats[g_id + 3] = s_ws[0];
        wg_stats[g_id + 4] = s_kin[0];
    }
}

// Commit qk_out into q[pair] and update p incrementally
__kernel void ens_commit_pair_q(
    __global real* qx, __global real* qy, __global real* qz,
    __global const real* qkx_out, __global const real* qky_out, __global const real* qkz_out,
    __global real* px, __global real* py, __global real* pz,
    const int pair, const int n3, const real inv_K
) {
    const int gid = get_global_id(0);
    if (gid >= n3) return;
    const int idx = pair * n3 + gid;
    real nx = qkx_out[gid], ny = qky_out[gid], nz = qkz_out[gid];
    px[gid] += (nx - qx[idx]) * inv_K;
    py[gid] += (ny - qy[idx]) * inv_K;
    pz[gid] += (nz - qz[idx]) * inv_K;
    qx[idx] = nx; qy[idx] = ny; qz[idx] = nz;
}

// Scale newborn u by r where born_mask bit is set, and re-sync v = mean(u)
__kernel void ens_scale_born(
    __global real* ux, __global real* uy, __global real* uz,
    __global const uchar* born_mask,
    __global real* vx, __global real* vy, __global real* vz,
    const int K, const int n3, const real r, const real inv_K
) {
    const int gid = get_global_id(0);
    if (gid >= n3) return;
    real sux = REAL_C(0.0), suy = REAL_C(0.0), suz = REAL_C(0.0);
    for (int pair = 0; pair < K; ++pair) {
        int idx = pair * n3 + gid;
        uchar bm = born_mask[idx];
        real u0x = ux[idx], u0y = uy[idx], u0z = uz[idx];
        if (bm & 1) { u0x *= r; ux[idx] = u0x; }
        if (bm & 2) { u0y *= r; uy[idx] = u0y; }
        if (bm & 4) { u0z *= r; uz[idx] = u0z; }
        sux += u0x; suy += u0y; suz += u0z;
    }
    vx[gid] = sux * inv_K; vy[gid] = suy * inv_K; vz[gid] = suz * inv_K;
}

// Gather probe points from p (cell means)
__kernel void ens_gather_probes(
    __global const real* px, __global const real* py, __global const real* pz,
    __global const int* probe_idx,
    __global real* probe_out,
    const int n_pts, const int row
) {
    const int tid = get_global_id(0);
    if (tid >= n_pts) return;
    const int g = probe_idx[tid];
    const int base = row * 3 * n_pts;
    probe_out[base + tid] = px[g];
    probe_out[base + n_pts + tid] = py[g];
    probe_out[base + 2 * n_pts + tid] = pz[g];
}
"""


_DEATH_MAP = {"gate": 0, "closure": 1, "vanish": 2}


class EnsembleGPU:
    """OpenCL GPU state and kernels for one EnsembleSim (Phase 2d) instance."""

    def __init__(self, sim) -> None:
        dtype_str = sim.cfg.dtype
        ctx = get_gpu_context(dtype_str)
        if ctx is None:
            raise RuntimeError("No GPU context available")
        self.ctx: GPUContext = ctx
        self.q_cmd = ctx.queue()
        self.is_f64 = dtype_str == "float64"
        self.np_dtype = np.float64 if self.is_f64 else np.float32
        self.acc_dtype = np.float64 if ctx.has_fp64 else np.float32
        self.n = sim.cfg.n
        self.n3 = self.n ** 3
        self.K = sim.K
        self.kn3 = self.K * self.n3
        self.n_wg = (self.n3 + 255) // 256

        prog = ctx.get_program("ensemble_sim", ENSEMBLE_CL_SOURCE, dtype_str)
        self.k_half_b = ctx.kernel(prog, "ens_half_b")
        self.k_soft = ctx.kernel(prog, "ens_softening_F")
        self.k_half_u = ctx.kernel(prog, "ens_half_u")
        self.k_push = ctx.kernel(prog, "ens_push_dq_sync")
        self.k_damp = ctx.kernel(prog, "ens_damp_sync")
        self.k_scale = ctx.kernel(prog, "ens_scale")
        self.k_sync = ctx.kernel(prog, "ens_sync_pv")
        self.k_energy = ctx.kernel(prog, "ens_energy")
        self.k_age_chk = ctx.kernel(prog, "ens_age_check")
        self.k_curl_b = ctx.kernel(prog, "ens_curl_B")
        self.k_exp_pair = ctx.kernel(prog, "ens_expire_pair")
        self.k_commit_q = ctx.kernel(prog, "ens_commit_pair_q")
        self.k_scale_born = ctx.kernel(prog, "ens_scale_born")
        self.k_probe = ctx.kernel(prog, "ens_gather_probes")

        self.elem_bytes = 8 if self.is_f64 else 4
        self.n3_bytes = self.n3 * self.elem_bytes
        self.kn3_bytes = self.kn3 * self.elem_bytes

        def make3(tensors):
            return [ctx.from_numpy(t.detach().cpu().numpy().astype(self.np_dtype, copy=False)) for t in tensors]

        self.D = make3(sim._D)
        self.B = make3(sim._B)
        self.p = make3(sim._p)
        self.v = make3(sim._v)
        self.q_buf = make3(sim._q)
        self.u_buf = make3(sim._u)
        self.F = [ctx.empty(self.kn3_bytes) for _ in range(3)]
        self.damp_e = make3(sim.damp_e)
        self.damp_b = make3(sim.damp_b)
        self.has_absorber = sim.cfg.absorber > 0.0

        self.has_age_buffers = False
        dummy = ctx.empty(4)
        self.before_q = [dummy, dummy, dummy]
        if sim._age is not None:
            self.ensure_age_buffers(sim)

        self.wg_energy = ctx.empty(self.n_wg * 2 * np.dtype(self.acc_dtype).itemsize)
        self._energy_host = np.empty((self.n_wg, 2), dtype=self.acc_dtype)

        self.probe_idx_buf: CLBuffer | None = None
        self.probe_out_buf: CLBuffer | None = None
        self.n_probe_pts = 0
        self._bind_static(sim)

    def ensure_age_buffers(self, sim) -> None:
        if self.has_age_buffers:
            return
        ctx = self.ctx
        self.age = [ctx.from_numpy(t.detach().cpu().numpy().astype(self.np_dtype, copy=False)) for t in sim._age]
        self.before_q = [ctx.empty(self.kn3_bytes) for _ in range(3)]
        self.saved_q = [ctx.empty(self.kn3_bytes) for _ in range(3)]
        self.saved_u = [ctx.empty(self.kn3_bytes) for _ in range(3)]
        self.saved_age = [ctx.empty(self.kn3_bytes) for _ in range(3)]
        self.curl_b = [ctx.empty(self.n3_bytes) for _ in range(3)]
        self.qk_out = [ctx.empty(self.n3_bytes) for _ in range(3)]
        self.inside = [ctx.from_numpy(m.detach().cpu().numpy().astype(np.uint8, copy=False)) for m in sim.inside]
        self.born_mask = ctx.empty(self.kn3)
        self.any_due = ctx.empty(4)
        self.wg_stats = ctx.empty(self.K * self.n_wg * 5 * np.dtype(self.acc_dtype).itemsize)
        self._stats_host = np.empty((self.K * self.n_wg, 5), dtype=self.acc_dtype)
        self._zero_i32 = np.zeros(1, dtype=np.int32)
        self._one_i32 = np.empty(1, dtype=np.int32)
        self.has_age_buffers = True
        for i in range(3):
            self.k_push.set_buf(12 + i, self.before_q[i])

    def _bind_static(self, sim) -> None:
        inv_s = 1.0 / sim.s
        inv_K = 1.0 / self.K
        hdt = 0.5 * sim.dt
        use_nl = 1 if sim.cfg.zeta != 0.0 else 0

        k = self.k_half_b
        for i in range(3):
            k.set_buf(i, self.D[i]); k.set_buf(3 + i, self.p[i]); k.set_buf(6 + i, self.B[i])
        k.set_i32(9, self.n); k.set_real(10, hdt, self.is_f64)
        k.set_real(11, sim.ih, self.is_f64); k.set_real(12, inv_s, self.is_f64)

        k = self.k_soft
        for i in range(3):
            k.set_buf(i, self.q_buf[i]); k.set_buf(3 + i, self.F[i])
        k.set_i32(6, self.K); k.set_i32(7, self.n); k.set_real(8, sim.cfg.zeta, self.is_f64)

        k = self.k_half_u
        for i in range(3):
            k.set_buf(i, self.D[i]); k.set_buf(3 + i, self.p[i])
            k.set_buf(6 + i, self.q_buf[i]); k.set_buf(9 + i, self.F[i]); k.set_buf(12 + i, self.u_buf[i])
        k.set_i32(15, self.K); k.set_i32(16, self.n); k.set_real(17, hdt, self.is_f64)
        k.set_real(18, inv_s, self.is_f64); k.set_real(19, sim.g, self.is_f64)
        k.set_real(20, sim.w0 * sim.w0, self.is_f64); k.set_i32(21, use_nl)

        k = self.k_push
        for i in range(3):
            k.set_buf(i, self.D[i]); k.set_buf(3 + i, self.B[i])
            k.set_buf(6 + i, self.q_buf[i]); k.set_buf(9 + i, self.u_buf[i])
            k.set_buf(12 + i, self.before_q[i]); k.set_buf(15 + i, self.p[i])
        k.set_i32(18, self.K); k.set_i32(19, self.n); k.set_real(20, sim.dt, self.is_f64)
        k.set_real(21, sim.ih, self.is_f64); k.set_real(22, inv_K, self.is_f64)
        k.set_i32(23, 1 if (self.has_age_buffers and sim._age is not None) else 0)

        k = self.k_damp
        for i in range(3):
            k.set_buf(i, self.D[i]); k.set_buf(3 + i, self.B[i])
            k.set_buf(6 + i, self.q_buf[i]); k.set_buf(9 + i, self.u_buf[i])
            k.set_buf(12 + i, self.p[i]); k.set_buf(15 + i, self.v[i])
            k.set_buf(18 + i, self.damp_e[i]); k.set_buf(21 + i, self.damp_b[i])
        k.set_i32(24, self.K); k.set_i32(25, self.n3); k.set_real(26, inv_K, self.is_f64)
        k.set_i32(27, 1 if self.has_absorber else 0)

        k = self.k_sync
        for i in range(3):
            k.set_buf(i, self.q_buf[i]); k.set_buf(3 + i, self.u_buf[i])
            k.set_buf(6 + i, self.p[i]); k.set_buf(9 + i, self.v[i])
        k.set_i32(12, self.K); k.set_i32(13, self.n3); k.set_real(14, inv_K, self.is_f64)

        k = self.k_energy
        for i in range(3):
            k.set_buf(i, self.D[i]); k.set_buf(3 + i, self.B[i]); k.set_buf(6 + i, self.p[i])
            k.set_buf(9 + i, self.q_buf[i]); k.set_buf(12 + i, self.u_buf[i])
        k.set_buf(15, self.wg_energy)
        k.set_i32(16, self.K); k.set_i32(17, self.n); k.set_real(18, sim.s, self.is_f64)
        k.set_real(19, inv_s, self.is_f64); k.set_real(20, 1.0 / (2.0 * sim.g), self.is_f64)
        k.set_real(21, (sim.w0 * sim.w0) / (2.0 * sim.g), self.is_f64)
        k.set_real(22, sim.cfg.zeta, self.is_f64); k.set_real(23, inv_K, self.is_f64)

    def upload_state(self, sim) -> None:
        for b, t in zip(self.D, sim._D):
            b.write(self.q_cmd, t.detach().cpu().numpy().astype(self.np_dtype, copy=False))
        for b, t in zip(self.B, sim._B):
            b.write(self.q_cmd, t.detach().cpu().numpy().astype(self.np_dtype, copy=False))
        for b, t in zip(self.q_buf, sim._q):
            b.write(self.q_cmd, t.detach().cpu().numpy().astype(self.np_dtype, copy=False))
        for b, t in zip(self.u_buf, sim._u):
            b.write(self.q_cmd, t.detach().cpu().numpy().astype(self.np_dtype, copy=False))
        if self.has_age_buffers and sim._age is not None:
            for b, t in zip(self.age, sim._age):
                b.write(self.q_cmd, t.detach().cpu().numpy().astype(self.np_dtype, copy=False))
        self.k_sync.launch_1d(self.q_cmd, self.n3)

    def download_state(self, sim) -> None:
        s3 = (self.n, self.n, self.n)
        s4 = (self.K, self.n, self.n, self.n)
        for lst, bufs, shp in (
            (sim._D, self.D, s3), (sim._B, self.B, s3),
            (sim._p, self.p, s3), (sim._v, self.v, s3),
            (sim._q, self.q_buf, s4), (sim._u, self.u_buf, s4),
        ):
            for i in range(3):
                arr = np.empty(shp, dtype=self.np_dtype)
                bufs[i].read(self.q_cmd, arr, blocking=True)
                lst[i] = torch.from_numpy(arr)
        if self.has_age_buffers and sim._age is not None:
            for i in range(3):
                arr = np.empty(s4, dtype=self.np_dtype)
                self.age[i].read(self.q_cmd, arr, blocking=True)
                sim._age[i] = torch.from_numpy(arr)

    def step_physics(self, sim) -> None:
        use_nl = sim.cfg.zeta != 0.0
        self.k_push.set_i32(23, 1 if (self.has_age_buffers and sim._age is not None) else 0)
        self.k_half_b.launch_1d(self.q_cmd, self.n3)
        if use_nl:
            self.k_soft.launch_1d(self.q_cmd, self.kn3)
        self.k_half_u.launch_1d(self.q_cmd, self.kn3)
        self.k_push.launch_1d(self.q_cmd, self.n3)
        self.k_half_b.launch_1d(self.q_cmd, self.n3)
        if use_nl:
            self.k_soft.launch_1d(self.q_cmd, self.kn3)
        self.k_half_u.launch_1d(self.q_cmd, self.kn3)
        self.k_damp.launch_1d(self.q_cmd, self.n3)

    def scale(self, r: float) -> None:
        k = self.k_scale
        for i in range(3):
            k.set_buf(i, self.D[i]); k.set_buf(3 + i, self.B[i])
            k.set_buf(6 + i, self.q_buf[i]); k.set_buf(9 + i, self.u_buf[i])
            k.set_buf(12 + i, self.p[i]); k.set_buf(15 + i, self.v[i])
        k.set_i32(18, self.K); k.set_i32(19, self.n3)
        k.set_real(20, r, self.is_f64); k.set_real(21, 1.0 / self.K, self.is_f64)
        k.launch_1d(self.q_cmd, self.n3)

    def energy_parts(self, sim) -> tuple[float, float]:
        self.k_energy.launch_1d(self.q_cmd, self.n3)
        self.wg_energy.read(self.q_cmd, self._energy_host, blocking=True)
        dV = sim.h ** 3
        sums = self._energy_host.sum(axis=0)
        return float(sums[0]) * dV, float(sums[1]) * dV

    def energy(self, sim, raw: bool = False) -> float:
        u_em, mech = self.energy_parts(sim)
        return u_em + mech

    def mechanical(self, sim) -> float:
        _, mech = self.energy_parts(sim)
        return mech

    def init_probes(self, probe_mask: torch.Tensor, max_rows: int) -> None:
        flat_idx = np.flatnonzero(probe_mask.detach().cpu().numpy().ravel()).astype(np.int32)
        self.n_probe_pts = int(len(flat_idx))
        if self.n_probe_pts == 0:
            self.probe_idx_buf = None
            self.probe_out_buf = None
            return
        self.probe_idx_buf = self.ctx.from_numpy(flat_idx)
        self.probe_out_buf = self.ctx.empty(max(1, max_rows * 3 * self.n_probe_pts) * self.elem_bytes)

    def gather_probe(self, row: int) -> None:
        if self.n_probe_pts == 0:
            return
        k = self.k_probe
        k.set_buf(0, self.p[0]); k.set_buf(1, self.p[1]); k.set_buf(2, self.p[2])
        k.set_buf(3, self.probe_idx_buf); k.set_buf(4, self.probe_out_buf)
        k.set_i32(5, self.n_probe_pts); k.set_i32(6, row)
        k.launch_1d(self.q_cmd, self.n_probe_pts, local_size=64)

    def read_probes(self, n_rows: int) -> np.ndarray:
        if n_rows == 0 or self.n_probe_pts == 0:
            return np.zeros((n_rows, 3 * self.n_probe_pts), dtype=np.float64)
        out = np.empty((n_rows, 3 * self.n_probe_pts), dtype=self.np_dtype)
        self.probe_out_buf.read(self.q_cmd, out, nbytes=out.nbytes, blocking=True)
        return out.astype(np.float64, copy=False)

    def expire(self, sim, before_tensors: list[torch.Tensor] | None = None) -> None:
        cfg, K = sim.cfg, self.K
        self.ensure_age_buffers(sim)
        if before_tensors is not None:
            for b, t in zip(self.before_q, before_tensors):
                b.write(self.q_cmd, t.detach().cpu().numpy().astype(self.np_dtype, copy=False))

        self.any_due.write(self.q_cmd, self._zero_i32, blocking=False)
        ka = self.k_age_chk
        for i in range(3):
            ka.set_buf(i, self.age[i]); ka.set_buf(3 + i, self.inside[i])
        ka.set_buf(6, self.any_due)
        ka.set_i32(7, K); ka.set_i32(8, self.n3)
        ka.set_real(9, sim.dt, self.is_f64); ka.set_real(10, sim.tau, self.is_f64)
        ka.launch_1d(self.q_cmd, self.kn3)
        self.any_due.read(self.q_cmd, self._one_i32, blocking=True)
        sim._host_valid = False
        if self._one_i32[0] == 0:
            return

        custom_energy = type(sim).energy is not sim._base_energy_fn()
        if custom_energy:
            u_before = sim.energy()
            sim._ensure_gpu()
            mech_before = self.mechanical(sim) if cfg.death == "vanish" else 0.0
        else:
            u_em0, mech_before = self.energy_parts(sim)
            u_before = u_em0 + mech_before

        death_mode = _DEATH_MAP[cfg.death]
        if death_mode != 2:
            for i in range(3):
                self.q_buf[i].copy_to(self.q_cmd, self.saved_q[i])
                self.u_buf[i].copy_to(self.q_cmd, self.saved_u[i])
                self.age[i].copy_to(self.q_cmd, self.saved_age[i])
            saved_counts = (sim.deaths, sim.phase_sum, sim.phase_weight, sim.wait_sum)
            kc = self.k_curl_b
            for i in range(3):
                kc.set_buf(i, self.B[i]); kc.set_buf(3 + i, self.curl_b[i])
            kc.set_i32(6, self.n); kc.set_real(7, sim.ih, self.is_f64)
            kc.launch_1d(self.q_cmd, self.n3)

        inv_K = 1.0 / K
        inv_s = 1.0 / sim.s
        w02_over_2g = (sim.w0 * sim.w0) / (2.0 * sim.g)
        inv_omega = 1.0 / sim.omega

        ke = self.k_exp_pair
        for i in range(3):
            ke.set_buf(i, self.D[i]); ke.set_buf(3 + i, self.p[i]); ke.set_buf(6 + i, self.curl_b[i])
            ke.set_buf(9 + i, self.q_buf[i]); ke.set_buf(12 + i, self.before_q[i])
            ke.set_buf(15 + i, self.u_buf[i]); ke.set_buf(18 + i, self.age[i])
            ke.set_buf(21 + i, self.inside[i]); ke.set_buf(24 + i, self.qk_out[i])
        ke.set_buf(27, self.born_mask); ke.set_buf(28, self.wg_stats)
        ke.set_i32(30, K); ke.set_i32(31, self.n)
        ke.set_real(32, sim.s, self.is_f64); ke.set_real(33, inv_s, self.is_f64)
        ke.set_real(34, sim.g, self.is_f64); ke.set_real(35, w02_over_2g, self.is_f64)
        ke.set_real(36, cfg.zeta, self.is_f64); ke.set_real(37, sim.tau, self.is_f64)
        ke.set_real(38, inv_omega, self.is_f64); ke.set_real(39, cfg.death_window, self.is_f64)
        ke.set_i32(40, death_mode)

        kcom = self.k_commit_q
        for i in range(3):
            kcom.set_buf(i, self.q_buf[i]); kcom.set_buf(3 + i, self.qk_out[i]); kcom.set_buf(6 + i, self.p[i])
        kcom.set_i32(10, self.n3); kcom.set_real(11, inv_K, self.is_f64)

        for pair in range(K):
            ke.set_i32(29, pair)
            ke.launch_1d(self.q_cmd, self.n3)
            kcom.set_i32(9, pair)
            kcom.launch_1d(self.q_cmd, self.n3)

        self.k_sync.launch_1d(self.q_cmd, self.n3)
        sim._host_valid = False
        sim._gpu_valid = True
        self.wg_stats.read(self.q_cmd, self._stats_host, blocking=True)
        sums = self._stats_host.sum(axis=0)
        total_deaths = int(round(float(sums[0])))
        total_kin_u2 = float(sums[4])
        if total_deaths > 0:
            sim.deaths += total_deaths
            sim.phase_sum += float(sums[1])
            sim.phase_weight += float(sums[2])
            sim.wait_sum += float(sums[3])

        if death_mode == 2:
            if custom_energy:
                u_after = sim.energy()
                sim._ensure_gpu()
                mech_after = self.mechanical(sim)
                sim.lost += mech_before - mech_after
                sim.renewal_work += u_after - u_before
            else:
                u_em_after, mech_after = self.energy_parts(sim)
                sim.lost += mech_before - mech_after
                sim.renewal_work += (u_em_after + mech_after) - u_before
            return

        if total_deaths > 0:
            kinetic = total_kin_u2 / (2.0 * sim.g * K) * (sim.h ** 3)
            u_after = sim.energy() if custom_energy else self.energy(sim)
            excess = u_after - u_before
            if excess > kinetic + 1e-12 * abs(u_before):
                if custom_energy:
                    sim._ensure_gpu()
                for i in range(3):
                    self.saved_q[i].copy_to(self.q_cmd, self.q_buf[i])
                    self.saved_u[i].copy_to(self.q_cmd, self.u_buf[i])
                    self.saved_age[i].copy_to(self.q_cmd, self.age[i])
                self.k_sync.launch_1d(self.q_cmd, self.n3)
                sim._host_valid = False
                sim._gpu_valid = True
                sim.deaths, sim.phase_sum, sim.phase_weight, sim.wait_sum = saved_counts
                sim.rolled_back += 1
                u_final = sim.energy() if custom_energy else self.energy(sim)
                sim.renewal_work += u_final - u_before
                return
            if kinetic > 0.0:
                if custom_energy:
                    sim._ensure_gpu()
                r = math.sqrt(max(0.0, 1.0 - excess / kinetic))
                ks = self.k_scale_born
                for i in range(3):
                    ks.set_buf(i, self.u_buf[i]); ks.set_buf(4 + i, self.v[i])
                ks.set_buf(3, self.born_mask)
                ks.set_i32(7, K); ks.set_i32(8, self.n3)
                ks.set_real(9, r, self.is_f64); ks.set_real(10, inv_K, self.is_f64)
                ks.launch_1d(self.q_cmd, self.n3)
                sim._host_valid = False
                sim._gpu_valid = True
                sim.correction += abs(excess)
                u_final = sim.energy() if custom_energy else self.energy(sim)
            else:
                u_final = u_after
            sim.renewal_work += u_final - u_before
