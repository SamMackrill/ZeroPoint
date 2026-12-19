"""OpenCL GPU kernels and driver for TrapSim (Phases 2b and 2c)."""
from __future__ import annotations

import math
import numpy as np
import torch

from sim.williamson_fleming.gpu_bonds import BOND_CL
from sim.williamson_fleming.neighbour_bonds import CELL_LAWS, NATIVE
from sim.williamson_fleming.gpu_backend import (
    COMMON_CL_HEADER,
    CLBuffer,
    GPUContext,
    get_gpu_context,
)

TRAP_CL_SOURCE = COMMON_CL_HEADER + BOND_CL + r"""
// Compute softening factors Fx, Fy, Fz from px, py, pz via isotropic _edge_p2_components.
__kernel void trap_softening_F(
    __global const real* px, __global const real* py, __global const real* pz,
    __global real* Fx, __global real* Fy, __global real* Fz,
    const int n, const real zeta, const int native, __global bond_site *weights
) {
    const int n2 = n * n;
    const int n3 = n2 * n;
    const int gid = get_global_id(0);
    if (gid >= n3) return;
    const int i = gid / n2;
    const int rem = gid - i * n2;
    const int j = rem / n;
    const int k = rem - j * n;
    const int ip = wrap_inc(i, n), im = wrap_dec(i, n);
    const int jp = wrap_inc(j, n), jm = wrap_dec(j, n);
    const int kp = wrap_inc(k, n), km = wrap_dec(k, n);

    real px0 = px[gid], py0 = py[gid], pz0 = pz[gid];
    real px2 = px0 * px0, py2 = py0 * py0, pz2 = pz0 * pz0;

    // ay_on_x: ay[i,j,k], ay[ip,j,k], ay[i,jm,k], ay[ip,jm,k]
    real ay1 = py[idx3(ip, j, k, n)];
    real ay2 = py[idx3(i, jm, k, n)];
    real ay3 = py[idx3(ip, jm, k, n)];
    real py2_on_x = REAL_C(0.25) * (py2 + ay1*ay1 + ay2*ay2 + ay3*ay3);

    // az_on_x: az[i,j,k], az[ip,j,k], az[i,j,km], az[ip,j,km]
    real az1 = pz[idx3(ip, j, k, n)];
    real az2 = pz[idx3(i, j, km, n)];
    real az3 = pz[idx3(ip, j, km, n)];
    real pz2_on_x = REAL_C(0.25) * (pz2 + az1*az1 + az2*az2 + az3*az3);

    // ax_on_y: ax[i,j,k], ax[im,j,k], ax[i,jp,k], ax[im,jp,k]
    real ax1 = px[idx3(im, j, k, n)];
    real ax2 = px[idx3(i, jp, k, n)];
    real ax3 = px[idx3(im, jp, k, n)];
    real px2_on_y = REAL_C(0.25) * (px2 + ax1*ax1 + ax2*ax2 + ax3*ax3);

    // az_on_y: az[i,j,k], az[i,jp,k], az[i,j,km], az[i,jp,km]
    real az4 = pz[idx3(i, jp, k, n)];
    real az5 = pz[idx3(i, jp, km, n)];
    real pz2_on_y = REAL_C(0.25) * (pz2 + az4*az4 + az2*az2 + az5*az5);

    // ax_on_z: ax[i,j,k], ax[im,j,k], ax[i,j,kp], ax[im,j,kp]
    real ax4 = px[idx3(i, j, kp, n)];
    real ax5 = px[idx3(im, j, kp, n)];
    real px2_on_z = REAL_C(0.25) * (px2 + ax1*ax1 + ax4*ax4 + ax5*ax5);

    // ay_on_z: ay[i,j,k], ay[i,jm,k], ay[i,j,kp], ay[i,jm,kp]
    real ay4 = py[idx3(i, j, kp, n)];
    real ay5 = py[idx3(i, jm, kp, n)];
    real py2_on_z = REAL_C(0.25) * (py2 + ay2*ay2 + ay4*ay4 + ay5*ay5);

    Fx[gid] = softening_F(px2 + py2_on_x + pz2_on_x, zeta, REAL_C(1.0));
    Fy[gid] = softening_F(px2_on_y + py2 + pz2_on_y, zeta, REAL_C(1.0));
    Fz[gid] = softening_F(px2_on_z + py2_on_z + pz2, zeta, REAL_C(1.0));
    if (native) {
        bond_vec m = (bond_vec)(px2 + py2_on_x + pz2_on_x, px2_on_y + py2 + pz2_on_y, px2_on_z + py2_on_z + pz2);
        weights[gid] = (bond_site)(m / (REAL_C(1.0)+m), REAL_C(0.0));
    }
}

// Half-step B and v: B -= hdt * curl_E(E), v += hdt * (g*E - w0^2 * F_eff * p + c2 * lap(p)), optional friction.
__kernel void trap_half_bv(
    __global const real* Dx, __global const real* Dy, __global const real* Dz,
    __global const real* px, __global const real* py, __global const real* pz,
    __global const real* Fx, __global const real* Fy, __global const real* Fz,
    __global real* Bx, __global real* By, __global real* Bz,
    __global real* vx, __global real* vy, __global real* vz,
    const int n, const real hdt, const real inv_h, const real inv_s,
    const real g, const real w02, const real c2_inv_h2, const real fric_k,
    const int use_nl, const int use_lap, const int use_fric
) {
    const int n2 = n * n;
    const int n3 = n2 * n;
    const int gid = get_global_id(0);
    if (gid >= n3) return;
    const int i = gid / n2;
    const int rem = gid - i * n2;
    const int j = rem / n;
    const int k = rem - j * n;
    const int ip = wrap_inc(i, n), im = wrap_dec(i, n);
    const int jp = wrap_inc(j, n), jm = wrap_dec(j, n);
    const int kp = wrap_inc(k, n), km = wrap_dec(k, n);

    const int id_ip = idx3(ip, j, k, n);
    const int id_jp = idx3(i, jp, k, n);
    const int id_kp = idx3(i, j, kp, n);

    real px0 = px[gid], py0 = py[gid], pz0 = pz[gid];
    real Ex0 = (Dx[gid] - px0) * inv_s;
    real Ey0 = (Dy[gid] - py0) * inv_s;
    real Ez0 = (Dz[gid] - pz0) * inv_s;

    real Ex_jp = (Dx[id_jp] - px[id_jp]) * inv_s;
    real Ex_kp = (Dx[id_kp] - px[id_kp]) * inv_s;
    real Ey_ip = (Dy[id_ip] - py[id_ip]) * inv_s;
    real Ey_kp = (Dy[id_kp] - py[id_kp]) * inv_s;
    real Ez_ip = (Dz[id_ip] - pz[id_ip]) * inv_s;
    real Ez_jp = (Dz[id_jp] - pz[id_jp]) * inv_s;

    real cEx = ((Ez_jp - Ez0) - (Ey_kp - Ey0)) * inv_h;
    real cEy = ((Ex_kp - Ex0) - (Ez_ip - Ez0)) * inv_h;
    real cEz = ((Ey_ip - Ey0) - (Ex_jp - Ex0)) * inv_h;

    Bx[gid] -= hdt * cEx;
    By[gid] -= hdt * cEy;
    Bz[gid] -= hdt * cEz;

    real Fvx = REAL_C(1.0), Fvy = REAL_C(1.0), Fvz = REAL_C(1.0);
    if (use_nl) {
        real fx0 = Fx[gid], fy0 = Fy[gid], fz0 = Fz[gid];
        real fy_x = REAL_C(0.25) * (fy0 + Fy[id_ip] + Fy[idx3(i, jm, k, n)] + Fy[idx3(ip, jm, k, n)]);
        real fz_x = REAL_C(0.25) * (fz0 + Fz[id_ip] + Fz[idx3(i, j, km, n)] + Fz[idx3(ip, j, km, n)]);
        real fx_y = REAL_C(0.25) * (fx0 + Fx[idx3(im, j, k, n)] + Fx[id_jp] + Fx[idx3(im, jp, k, n)]);
        real fz_y = REAL_C(0.25) * (fz0 + Fz[id_jp] + Fz[idx3(i, j, km, n)] + Fz[idx3(i, jp, km, n)]);
        real fx_z = REAL_C(0.25) * (fx0 + Fx[idx3(im, j, k, n)] + Fx[id_kp] + Fx[idx3(im, j, kp, n)]);
        real fy_z = REAL_C(0.25) * (fy0 + Fy[idx3(i, jm, k, n)] + Fy[id_kp] + Fy[idx3(i, jm, kp, n)]);
        Fvx = (fx0 + fy_x + fz_x) * (REAL_C(1.0) / REAL_C(3.0));
        Fvy = (fx_y + fy0 + fz_y) * (REAL_C(1.0) / REAL_C(3.0));
        Fvz = (fx_z + fy_z + fz0) * (REAL_C(1.0) / REAL_C(3.0));
    }

    real ax = g * Ex0 - w02 * Fvx * px0;
    real ay = g * Ey0 - w02 * Fvy * py0;
    real az = g * Ez0 - w02 * Fvz * pz0;

    if (use_lap) {
        const int id_im = idx3(im, j, k, n);
        const int id_jm = idx3(i, jm, k, n);
        const int id_km = idx3(i, j, km, n);
        ax += c2_inv_h2 * (px[id_im] + px[id_ip] + px[id_jm] + px[id_jp] + px[id_km] + px[id_kp] - REAL_C(6.0) * px0);
        ay += c2_inv_h2 * (py[id_im] + py[id_ip] + py[id_jm] + py[id_jp] + py[id_km] + py[id_kp] - REAL_C(6.0) * py0);
        az += c2_inv_h2 * (pz[id_im] + pz[id_ip] + pz[id_jm] + pz[id_jp] + pz[id_km] + pz[id_kp] - REAL_C(6.0) * pz0);
    }

    real vxn = vx[gid] + hdt * ax;
    real vyn = vy[gid] + hdt * ay;
    real vzn = vz[gid] + hdt * az;
    if (use_fric) {
        vxn *= fric_k;
        vyn *= fric_k;
        vzn *= fric_k;
    }
    vx[gid] = vxn;
    vy[gid] = vyn;
    vz[gid] = vzn;
}

// Full-step D and p: D += dt * curl_B(B), optional save before_p = p, p += dt * v.
__kernel void trap_push_dp(
    __global real* Dx, __global real* Dy, __global real* Dz,
    __global real* px, __global real* py, __global real* pz,
    __global const real* Bx, __global const real* By, __global const real* Bz,
    __global const real* vx, __global const real* vy, __global const real* vz,
    __global real* bpx, __global real* bpy, __global real* bpz,
    const int n, const real dt, const real inv_h, const int save_before
) {
    const int n2 = n * n;
    const int n3 = n2 * n;
    const int gid = get_global_id(0);
    if (gid >= n3) return;
    const int i = gid / n2;
    const int rem = gid - i * n2;
    const int j = rem / n;
    const int k = rem - j * n;
    const int im = wrap_dec(i, n);
    const int jm = wrap_dec(j, n);
    const int km = wrap_dec(k, n);

    real bx0 = Bx[gid], by0 = By[gid], bz0 = Bz[gid];
    real cBx = ((bz0 - Bz[idx3(i, jm, k, n)]) - (by0 - By[idx3(i, j, km, n)])) * inv_h;
    real cBy = ((bx0 - Bx[idx3(i, j, km, n)]) - (bz0 - Bz[idx3(im, j, k, n)])) * inv_h;
    real cBz = ((by0 - By[idx3(im, j, k, n)]) - (bx0 - Bx[idx3(i, jm, k, n)])) * inv_h;

    Dx[gid] += dt * cBx;
    Dy[gid] += dt * cBy;
    Dz[gid] += dt * cBz;

    real px0 = px[gid], py0 = py[gid], pz0 = pz[gid];
    if (save_before) {
        bpx[gid] = px0;
        bpy[gid] = py0;
        bpz[gid] = pz0;
    }
    px[gid] = px0 + dt * vx[gid];
    py[gid] = py0 + dt * vy[gid];
    pz[gid] = pz0 + dt * vz[gid];
}

// Absorber damping (no equilibrium state)
__kernel void trap_damp(
    __global real* Dx, __global real* Dy, __global real* Dz,
    __global real* px, __global real* py, __global real* pz,
    __global real* vx, __global real* vy, __global real* vz,
    __global real* Bx, __global real* By, __global real* Bz,
    __global const real* dex, __global const real* dey, __global const real* dez,
    __global const real* dbx, __global const real* dby, __global const real* dbz,
    const int n3
) {
    const int gid = get_global_id(0);
    if (gid >= n3) return;
    real kx = dex[gid], ky = dey[gid], kz = dez[gid];
    Dx[gid] *= kx; Dy[gid] *= ky; Dz[gid] *= kz;
    px[gid] *= kx; py[gid] *= ky; pz[gid] *= kz;
    vx[gid] *= kx; vy[gid] *= ky; vz[gid] *= kz;
    Bx[gid] *= dbx[gid]; By[gid] *= dby[gid]; Bz[gid] *= dbz[gid];
}

// Absorber damping around equilibrium state (central charge)
__kernel void trap_damp_eq(
    __global real* Dx, __global real* Dy, __global real* Dz,
    __global real* px, __global real* py, __global real* pz,
    __global real* vx, __global real* vy, __global real* vz,
    __global real* Bx, __global real* By, __global real* Bz,
    __global const real* Deqx, __global const real* Deqy, __global const real* Deqz,
    __global const real* peqx, __global const real* peqy, __global const real* peqz,
    __global const real* dex, __global const real* dey, __global const real* dez,
    __global const real* dbx, __global const real* dby, __global const real* dbz,
    const int n3
) {
    const int gid = get_global_id(0);
    if (gid >= n3) return;
    real kx = dex[gid], ky = dey[gid], kz = dez[gid];
    real d0x = Deqx[gid], d0y = Deqy[gid], d0z = Deqz[gid];
    real p0x = peqx[gid], p0y = peqy[gid], p0z = peqz[gid];
    Dx[gid] = d0x + (Dx[gid] - d0x) * kx;
    Dy[gid] = d0y + (Dy[gid] - d0y) * ky;
    Dz[gid] = d0z + (Dz[gid] - d0z) * kz;
    px[gid] = p0x + (px[gid] - p0x) * kx;
    py[gid] = p0y + (py[gid] - p0y) * ky;
    pz[gid] = p0z + (pz[gid] - p0z) * kz;
    vx[gid] *= kx; vy[gid] *= ky; vz[gid] *= kz;
    Bx[gid] *= dbx[gid]; By[gid] *= dby[gid]; Bz[gid] *= dbz[gid];
}

// Scale departure from equilibrium (or full state when has_eq == 0)
__kernel void trap_scale(
    __global real* Dx, __global real* Dy, __global real* Dz,
    __global real* px, __global real* py, __global real* pz,
    __global real* vx, __global real* vy, __global real* vz,
    __global real* Bx, __global real* By, __global real* Bz,
    __global const real* Deqx, __global const real* Deqy, __global const real* Deqz,
    __global const real* peqx, __global const real* peqy, __global const real* peqz,
    const int n3, const real r, const int has_eq
) {
    const int gid = get_global_id(0);
    if (gid >= n3) return;
    if (has_eq) {
        Dx[gid] = Deqx[gid] + r * (Dx[gid] - Deqx[gid]);
        Dy[gid] = Deqy[gid] + r * (Dy[gid] - Deqy[gid]);
        Dz[gid] = Deqz[gid] + r * (Dz[gid] - Deqz[gid]);
        px[gid] = peqx[gid] + r * (px[gid] - peqx[gid]);
        py[gid] = peqy[gid] + r * (py[gid] - peqy[gid]);
        pz[gid] = peqz[gid] + r * (pz[gid] - peqz[gid]);
    } else {
        Dx[gid] *= r; Dy[gid] *= r; Dz[gid] *= r;
        px[gid] *= r; py[gid] *= r; pz[gid] *= r;
    }
    vx[gid] *= r; vy[gid] *= r; vz[gid] *= r;
    Bx[gid] *= r; By[gid] *= r; Bz[gid] *= r;
}

// Gather probe points from px, py, pz into flat probe_out[row * 3*n_pts + ...]
__kernel void trap_gather_probes(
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

// Energy reduction kernel -> writes 1 acc_t per workgroup into partial[wg_id]
__kernel void trap_energy(
    __global const real* Dx, __global const real* Dy, __global const real* Dz,
    __global const real* Bx, __global const real* By, __global const real* Bz,
    __global const real* px, __global const real* py, __global const real* pz,
    __global const real* vx, __global const real* vy, __global const real* vz,
    __global const real* Eeqx, __global const real* Eeqy, __global const real* Eeqz,
    __global const real* Deqx, __global const real* Deqy, __global const real* Deqz,
    __global acc_t* partial,
    const int n, const real s, const real inv_s, const real inv_2g,
    const real w02_over_2g, const real zeta, const real c2_over_2g_h2,
    const int use_grad2, const int sub_eq, const int law, __global const bond_site *sites, const real penalty
) {
    __local acc_t sdata[256];
    const int lid = get_local_id(0);
    const int gid = get_global_id(0);
    const int n2 = n * n;
    const int n3 = n2 * n;
    acc_t val = (acc_t)0.0;

    if (gid < n3) {
        const int i = gid / n2;
        const int rem = gid - i * n2;
        const int j = rem / n;
        const int k = rem - j * n;
        const int ip = wrap_inc(i, n), im = wrap_dec(i, n);
        const int jp = wrap_inc(j, n), jm = wrap_dec(j, n);
        const int kp = wrap_inc(k, n), km = wrap_dec(k, n);

        real px0 = px[gid], py0 = py[gid], pz0 = pz[gid];
        real dx0 = Dx[gid], dy0 = Dy[gid], dz0 = Dz[gid];
        real ex0 = (dx0 - px0) * inv_s;
        real ey0 = (dy0 - py0) * inv_s;
        real ez0 = (dz0 - pz0) * inv_s;
        real bx0 = Bx[gid], by0 = By[gid], bz0 = Bz[gid];
        real vx0 = vx[gid], vy0 = vy[gid], vz0 = vz[gid];

        val += (acc_t)(REAL_C(0.5) * s) * ((acc_t)ex0*ex0 + (acc_t)ey0*ey0 + (acc_t)ez0*ez0);
        val += (acc_t)0.5 * ((acc_t)bx0*bx0 + (acc_t)by0*by0 + (acc_t)bz0*bz0);
        val += (acc_t)inv_2g * ((acc_t)vx0*vx0 + (acc_t)vy0*vy0 + (acc_t)vz0*vz0);

        if (zeta == REAL_C(0.0)) {
            val += (acc_t)w02_over_2g * ((acc_t)px0*px0 + (acc_t)py0*py0 + (acc_t)pz0*pz0);
        } else {
            real px2 = px0 * px0, py2 = py0 * py0, pz2 = pz0 * pz0;
            real ay1 = py[idx3(ip, j, k, n)], ay2 = py[idx3(i, jm, k, n)], ay3 = py[idx3(ip, jm, k, n)];
            real az1 = pz[idx3(ip, j, k, n)], az2 = pz[idx3(i, j, km, n)], az3 = pz[idx3(ip, j, km, n)];
            real ax1 = px[idx3(im, j, k, n)], ax2 = px[idx3(i, jp, k, n)], ax3 = px[idx3(im, jp, k, n)];
            real az4 = pz[idx3(i, jp, k, n)], az5 = pz[idx3(i, jp, km, n)];
            real ax4 = px[idx3(i, j, kp, n)], ax5 = px[idx3(im, j, kp, n)];
            real ay4 = py[idx3(i, j, kp, n)], ay5 = py[idx3(i, jm, kp, n)];
            real p2x = px2 + REAL_C(0.25)*(py2 + ay1*ay1 + ay2*ay2 + ay3*ay3) + REAL_C(0.25)*(pz2 + az1*az1 + az2*az2 + az3*az3);
            real p2y = py2 + REAL_C(0.25)*(px2 + ax1*ax1 + ax2*ax2 + ax3*ax3) + REAL_C(0.25)*(pz2 + az4*az4 + az2*az2 + az5*az5);
            real p2z = pz2 + REAL_C(0.25)*(px2 + ax1*ax1 + ax4*ax4 + ax5*ax5) + REAL_C(0.25)*(py2 + ay2*ay2 + ay4*ay4 + ay5*ay5);
            real vx_p = potential_V(p2x, w02_over_2g, zeta, REAL_C(1.0), REAL_C(1.0));
            real vy_p = potential_V(p2y, w02_over_2g, zeta, REAL_C(1.0), REAL_C(1.0));
            real vz_p = potential_V(p2z, w02_over_2g, zeta, REAL_C(1.0), REAL_C(1.0));
            val += ((acc_t)vx_p + (acc_t)vy_p + (acc_t)vz_p) * ((acc_t)1.0 / (acc_t)3.0);
        }

        if (law == 4) {
            bond_vec a = (bond_vec)(px0,py0,pz0), w = sites[gid].xyz;
            int x = idx3(ip,j,k,n), y = idx3(i,jp,k,n), z = idx3(i,j,kp,n);
            val += (acc_t)c2_over_2g_h2 * (
                native_link(a,(bond_vec)(px[x],py[x],pz[x]),w,sites[x].xyz) +
                native_link(a,(bond_vec)(px[y],py[y],pz[y]),w,sites[y].xyz) +
                native_link(a,(bond_vec)(px[z],py[z],pz[z]),w,sites[z].xyz));
        } else if (law) {
            bond_site a = sites[gid];
            val += (acc_t)c2_over_2g_h2 * (
                bond_cost(a, sites[idx3(ip,j,k,n)], law, penalty) +
                bond_cost(a, sites[idx3(i,jp,k,n)], law, penalty) +
                bond_cost(a, sites[idx3(i,j,kp,n)], law, penalty));
        }
        if (use_grad2) {
            const int id_ip = idx3(ip, j, k, n);
            const int id_jp = idx3(i, jp, k, n);
            const int id_kp = idx3(i, j, kp, n);
            real d1 = px[id_ip] - px0, d2 = px[id_jp] - px0, d3 = px[id_kp] - px0;
            real d4 = py[id_ip] - py0, d5 = py[id_jp] - py0, d6 = py[id_kp] - py0;
            real d7 = pz[id_ip] - pz0, d8 = pz[id_jp] - pz0, d9 = pz[id_kp] - pz0;
            val += (acc_t)c2_over_2g_h2 * (law ? penalty : REAL_C(1.0)) * (
                (acc_t)d1*d1 + (acc_t)d2*d2 + (acc_t)d3*d3 +
                (acc_t)d4*d4 + (acc_t)d5*d5 + (acc_t)d6*d6 +
                (acc_t)d7*d7 + (acc_t)d8*d8 + (acc_t)d9*d9
            );
        }

        if (sub_eq) {
            val -= (acc_t)Eeqx[gid] * (acc_t)(dx0 - Deqx[gid])
                 + (acc_t)Eeqy[gid] * (acc_t)(dy0 - Deqy[gid])
                 + (acc_t)Eeqz[gid] * (acc_t)(dz0 - Deqz[gid]);
        }
    }

    sdata[lid] = val;
    barrier(CLK_LOCAL_MEM_FENCE);
    for (int off = 128; off > 0; off >>= 1) {
        if (lid < off) sdata[lid] += sdata[lid + off];
        barrier(CLK_LOCAL_MEM_FENCE);
    }
    if (lid == 0) partial[get_group_id(0)] = sdata[0];
}

// Phase 2b renewal detection & appointment booking
__kernel void trap_renew_detect(
    __global const real* bpx, __global const real* bpy, __global const real* bpz,
    __global const real* px, __global const real* py, __global const real* pz,
    __global const uchar* in_x, __global const uchar* in_y, __global const uchar* in_z,
    __global real* due_x, __global real* due_y, __global real* due_z,
    __global uchar* fire_mask, __global int* any_fire,
    const int n3, const real t_now, const real delay_scale, const int has_timing_err,
    const ulong rng_seed, const ulong rng_step
) {
    const int gid = get_global_id(0);
    if (gid >= n3) return;
    uchar m = 0;

    // Axis 0
    int c0 = in_x[gid] && (bpx[gid] * px[gid] < REAL_C(0.0));
    if (has_timing_err) {
        real d = due_x[gid];
        if (c0 && isinf(d)) {
            d = t_now + rand_u01(rng_seed, rng_step + (ulong)gid * 3UL + 0UL) * delay_scale;
            due_x[gid] = d;
        }
        if (d <= t_now) m |= 1;
    } else if (c0) {
        m |= 1;
    }

    // Axis 1
    int c1 = in_y[gid] && (bpy[gid] * py[gid] < REAL_C(0.0));
    if (has_timing_err) {
        real d = due_y[gid];
        if (c1 && isinf(d)) {
            d = t_now + rand_u01(rng_seed, rng_step + (ulong)gid * 3UL + 1UL) * delay_scale;
            due_y[gid] = d;
        }
        if (d <= t_now) m |= 2;
    } else if (c1) {
        m |= 2;
    }

    // Axis 2
    int c2 = in_z[gid] && (bpz[gid] * pz[gid] < REAL_C(0.0));
    if (has_timing_err) {
        real d = due_z[gid];
        if (c2 && isinf(d)) {
            d = t_now + rand_u01(rng_seed, rng_step + (ulong)gid * 3UL + 2UL) * delay_scale;
            due_z[gid] = d;
        }
        if (d <= t_now) m |= 4;
    } else if (c2) {
        m |= 4;
    }

    fire_mask[gid] = m;
    if (m != 0) atomic_or(any_fire, 1);
}

// Phase 2b renewal apply kernel: updates new_p, new_v, due, fire_mask and reduces 6 stats per workgroup.
// dir_mode: 1=carry, 2=induced, 3=random, 4=counter
// stats layout per workgroup (6 doubles): [events, attempts, refused, renewed_energy, kept_direction, kinetic_v2]
__kernel void trap_renew_apply(
    __global const real* Dx, __global const real* Dy, __global const real* Dz,
    __global const real* Bx, __global const real* By, __global const real* Bz,
    __global const real* px, __global const real* py, __global const real* pz,
    __global const real* vx, __global const real* vy, __global const real* vz,
    __global real* new_px, __global real* new_py, __global real* new_pz,
    __global real* new_vx, __global real* new_vy, __global real* new_vz,
    __global real* due_x, __global real* due_y, __global real* due_z,
    __global uchar* fire_mask,
    __global acc_t* wg_stats,
    const int n, const real inv_h, const real s, const real inv_s, const real g,
    const real w02_over_2g, const real zeta, const real t_now, const real dt,
    const int dir_mode, const int has_timing_err, const int write_state,
    const ulong rng_seed, const ulong rng_step
) {
    __local acc_t s_ev[256], s_att[256], s_ref[256], s_ren[256], s_kept[256], s_kin[256];
    const int lid = get_local_id(0);
    const int gid = get_global_id(0);
    const int n2 = n * n;
    const int n3 = n2 * n;

    acc_t ev = 0, att = 0, ref = 0, ren = 0, kept = 0, kin = 0;

    if (gid < n3) {
        uchar m = fire_mask[gid];
        real px0 = px[gid], py0 = py[gid], pz0 = pz[gid];
        real vx0 = vx[gid], vy0 = vy[gid], vz0 = vz[gid];
        if (m == 0) {
            if (write_state) {
                new_px[gid] = px0; new_py[gid] = py0; new_pz[gid] = pz0;
                new_vx[gid] = vx0; new_vy[gid] = vy0; new_vz[gid] = vz0;
            }
        } else {
            const int i = gid / n2;
            const int rem = gid - i * n2;
            const int j = rem / n;
            const int k = rem - j * n;
            const int ip = wrap_inc(i, n), im = wrap_dec(i, n);
            const int jp = wrap_inc(j, n), jm = wrap_dec(j, n);
            const int kp = wrap_inc(k, n), km = wrap_dec(k, n);

            real px2 = px0*px0, py2 = py0*py0, pz2 = pz0*pz0;
            real p2x = REAL_C(0.0), p2y = REAL_C(0.0), p2z = REAL_C(0.0);
            if (m & 1) {
                real ay1 = py[idx3(ip, j, k, n)], ay2 = py[idx3(i, jm, k, n)], ay3 = py[idx3(ip, jm, k, n)];
                real az1 = pz[idx3(ip, j, k, n)], az2 = pz[idx3(i, j, km, n)], az3 = pz[idx3(ip, j, km, n)];
                p2x = px2 + REAL_C(0.25)*(py2 + ay1*ay1 + ay2*ay2 + ay3*ay3) + REAL_C(0.25)*(pz2 + az1*az1 + az2*az2 + az3*az3);
            }
            if (m & 2) {
                real ax1 = px[idx3(im, j, k, n)], ax2 = px[idx3(i, jp, k, n)], ax3 = px[idx3(im, jp, k, n)];
                real az2 = pz[idx3(i, j, km, n)], az4 = pz[idx3(i, jp, k, n)], az5 = pz[idx3(i, jp, km, n)];
                p2y = py2 + REAL_C(0.25)*(px2 + ax1*ax1 + ax2*ax2 + ax3*ax3) + REAL_C(0.25)*(pz2 + az4*az4 + az2*az2 + az5*az5);
            }
            if (m & 4) {
                real ax1 = px[idx3(im, j, k, n)], ax4 = px[idx3(i, j, kp, n)], ax5 = px[idx3(im, j, kp, n)];
                real ay2 = py[idx3(i, jm, k, n)], ay4 = py[idx3(i, j, kp, n)], ay5 = py[idx3(i, jm, kp, n)];
                p2z = pz2 + REAL_C(0.25)*(px2 + ax1*ax1 + ax4*ax4 + ax5*ax5) + REAL_C(0.25)*(py2 + ay2*ay2 + ay4*ay4 + ay5*ay5);
            }

            real cBx = REAL_C(0.0), cBy = REAL_C(0.0), cBz = REAL_C(0.0);
            if (dir_mode == 2) {
                real bx0 = Bx[gid], by0 = By[gid], bz0 = Bz[gid];
                if (m & 1) cBx = ((bz0 - Bz[idx3(i, jm, k, n)]) - (by0 - By[idx3(i, j, km, n)])) * inv_h;
                if (m & 2) cBy = ((bx0 - Bx[idx3(i, j, km, n)]) - (bz0 - Bz[idx3(im, j, k, n)])) * inv_h;
                if (m & 4) cBz = ((by0 - By[idx3(im, j, k, n)]) - (bx0 - Bx[idx3(i, jm, k, n)])) * inv_h;
            }

            uchar new_m = 0;
            real npx = px0, npy = py0, npz = pz0;
            real nvx = vx0, nvy = vy0, nvz = vz0;

            // Process each axis via macro-free inline loop over 3 axes
            for (int ax = 0; ax < 3; ++ax) {
                if (!(m & (1 << ax))) continue;
                real p = (ax == 0) ? px0 : ((ax == 1) ? py0 : pz0);
                real v = (ax == 0) ? vx0 : ((ax == 1) ? vy0 : vz0);
                real D = (ax == 0) ? Dx[gid] : ((ax == 1) ? Dy[gid] : Dz[gid]);
                real p2 = (ax == 0) ? p2x : ((ax == 1) ? p2y : p2z);
                real cb = (ax == 0) ? cBx : ((ax == 1) ? cBy : cBz);
                real E = (D - p) * inv_s;

                real sv = (v > REAL_C(0.0)) ? REAL_C(1.0) : ((v < REAL_C(0.0)) ? REAL_C(-1.0) : REAL_C(0.0));
                real way;
                if (dir_mode == 1) {
                    way = sv;
                } else if (dir_mode == 4) {
                    way = -sv;
                } else if (dir_mode == 2) {
                    way = (cb > REAL_C(0.0)) ? REAL_C(1.0) : ((cb < REAL_C(0.0)) ? REAL_C(-1.0) : REAL_C(0.0));
                } else {
                    real rv = rand_u01(rng_seed, rng_step + (ulong)gid * 3UL + (ulong)ax) - REAL_C(0.5);
                    way = (rv > REAL_C(0.0)) ? REAL_C(1.0) : ((rv < REAL_C(0.0)) ? REAL_C(-1.0) : REAL_C(0.0));
                }
                if (way == REAL_C(0.0)) way = REAL_C(1.0);

                real p2_rem = p2 - p * p;
                if (p2_rem < REAL_C(0.0)) p2_rem = REAL_C(0.0);
                real freed = potential_V(p2, w02_over_2g, zeta, REAL_C(1.0), REAL_C(1.0))
                           - potential_V(p2_rem, w02_over_2g, zeta, REAL_C(1.0), REAL_C(1.0));
                real e_new = E + p * inv_s;
                real v2 = v * v + REAL_C(2.0) * g * (freed + REAL_C(0.5) * s * (E * E - e_new * e_new));

                int fired = 1;
                if (has_timing_err) {
                    real d_val = (ax == 0) ? due_x[gid] : ((ax == 1) ? due_y[gid] : due_z[gid]);
                    int first_try = (d_val > t_now - dt);
                    if (first_try) {
                        att += (acc_t)1.0;
                        if (v2 < REAL_C(0.0)) ref += (acc_t)1.0;
                    }
                    if (v2 < REAL_C(0.0)) {
                        fired = 0;
                    } else {
                        if (ax == 0) due_x[gid] = (real)INFINITY;
                        else if (ax == 1) due_y[gid] = (real)INFINITY;
                        else due_z[gid] = (real)INFINITY;
                    }
                }
                if (fired) {
                    new_m |= (uchar)(1 << ax);
                    real v2c = (v2 > REAL_C(0.0)) ? v2 : REAL_C(0.0);
                    real spd = sqrt(v2c);
                    real nv = way * spd;
                    if (ax == 0) { npx = REAL_C(0.0); nvx = nv; }
                    else if (ax == 1) { npy = REAL_C(0.0); nvy = nv; }
                    else { npz = REAL_C(0.0); nvz = nv; }
                    ev += (acc_t)1.0;
                    acc_t h_e = (acc_t)(spd * spd);
                    ren += h_e;
                    if (way == sv) kept += h_e;
                    kin += (acc_t)(nv * nv);
                }
            }
            fire_mask[gid] = new_m;
            if (write_state) {
                new_px[gid] = npx; new_py[gid] = npy; new_pz[gid] = npz;
                new_vx[gid] = nvx; new_vy[gid] = nvy; new_vz[gid] = nvz;
            }
        }
    }

    s_ev[lid] = ev; s_att[lid] = att; s_ref[lid] = ref;
    s_ren[lid] = ren; s_kept[lid] = kept; s_kin[lid] = kin;
    barrier(CLK_LOCAL_MEM_FENCE);
    for (int off = 128; off > 0; off >>= 1) {
        if (lid < off) {
            s_ev[lid] += s_ev[lid + off];
            s_att[lid] += s_att[lid + off];
            s_ref[lid] += s_ref[lid + off];
            s_ren[lid] += s_ren[lid + off];
            s_kept[lid] += s_kept[lid + off];
            s_kin[lid] += s_kin[lid + off];
        }
        barrier(CLK_LOCAL_MEM_FENCE);
    }
    if (lid == 0) {
        const int base = get_group_id(0) * 6;
        wg_stats[base + 0] = s_ev[0];
        wg_stats[base + 1] = s_att[0];
        wg_stats[base + 2] = s_ref[0];
        wg_stats[base + 3] = s_ren[0];
        wg_stats[base + 4] = s_kept[0];
        wg_stats[base + 5] = s_kin[0];
    }
}

__kernel void trap_renew_scale_v(
    __global real* vx, __global real* vy, __global real* vz,
    __global const uchar* fire_mask,
    const int n3, const real r
) {
    const int gid = get_global_id(0);
    if (gid >= n3) return;
    uchar m = fire_mask[gid];
    if (m & 1) vx[gid] *= r;
    if (m & 2) vy[gid] *= r;
    if (m & 4) vz[gid] *= r;
}
"""


_DIR_MAP = {"none": 0, "carry": 1, "induced": 2, "random": 3, "counter": 4}


class TrapGPU:
    """OpenCL GPU state and kernels for one TrapSim instance."""

    def __init__(self, sim) -> None:
        dtype_str = sim.cfg.dtype
        ctx = get_gpu_context(dtype_str)
        if ctx is None:
            raise RuntimeError("No GPU context available")
        self.ctx: GPUContext = ctx
        self.q = ctx.queue()
        self.is_f64 = dtype_str == "float64"
        self.np_dtype = np.float64 if self.is_f64 else np.float32
        self.acc_dtype = np.float64 if ctx.has_fp64 else np.float32
        self.n = sim.cfg.n
        self.n3 = self.n ** 3
        self.n_wg = (self.n3 + 255) // 256

        prog = ctx.get_program("trap_sim", TRAP_CL_SOURCE, dtype_str)
        self.k_soft = ctx.kernel(prog, "trap_softening_F")
        self.k_bv = ctx.kernel(prog, "trap_half_bv")
        self.k_dp = ctx.kernel(prog, "trap_push_dp")
        self.k_damp = ctx.kernel(prog, "trap_damp")
        self.k_damp_eq = ctx.kernel(prog, "trap_damp_eq")
        self.k_scale = ctx.kernel(prog, "trap_scale")
        self.k_probe = ctx.kernel(prog, "trap_gather_probes")
        self.k_energy = ctx.kernel(prog, "trap_energy")
        self.k_r_det = ctx.kernel(prog, "trap_renew_detect")
        self.k_r_app = ctx.kernel(prog, "trap_renew_apply")
        self.k_r_sc = ctx.kernel(prog, "trap_renew_scale_v")

        elem_bytes = 8 if self.is_f64 else 4
        arr_bytes = self.n3 * elem_bytes

        def make3(tensors):
            return [ctx.from_numpy(t.detach().cpu().numpy().astype(self.np_dtype, copy=False)) for t in tensors]

        self.D = make3(sim._D)
        self.B = make3(sim._B)
        self.p = make3(sim._p)
        self.v = make3(sim._v)
        self.F = [ctx.empty(arr_bytes) for _ in range(3)]
        self.law = {**CELL_LAWS, "native": NATIVE}.get(sim.cfg.bond, 0) if sim.c2 else 0
        if self.law:
            self.sites = ctx.empty(4 * arr_bytes)
        if self.law == NATIVE:
            self.k_native = ctx.kernel(prog, "native_bond_kick")
            for i, buf in enumerate(self.p+self.v+self.F):
                self.k_native.set_buf(i, buf)
            self.k_native.set_buf(9, self.sites)
            self.k_native.set_i32(10, self.n)
            self.k_native.set_real(11, 3*sim.c2*sim.ih**2/sim.w0**2, self.is_f64)
        elif self.law:
            self.gradient = ctx.empty(4 * arr_bytes)
            self.k_centres = ctx.kernel(prog, "bond_centres")
            self.k_gradient = ctx.kernel(prog, "bond_gradient")
            self.k_kick = ctx.kernel(prog, "bond_kick")
            for i in range(3):
                self.k_centres.set_buf(i, self.p[i])
                self.k_kick.set_buf(i, self.v[i])
            self.k_centres.set_buf(3, self.sites)
            self.k_centres.set_i32(4, self.n)
            self.k_gradient.set_buf(0, self.sites)
            self.k_gradient.set_buf(1, self.gradient)
            self.k_gradient.set_i32(2, self.n)
            self.k_gradient.set_i32(3, self.law)
            self.k_gradient.set_real(4, sim.cfg.variance_penalty, self.is_f64)
            self.k_kick.set_buf(3, self.gradient)
            self.k_kick.set_i32(4, self.n)
        self.damp_e = make3(sim.damp_e)
        self.damp_b = make3(sim.damp_b)
        self.has_absorber = sim.cfg.absorber > 0.0
        self.has_eq = sim.D_eq is not None
        if self.has_eq:
            self.D_eq = make3(sim.D_eq)
            self.p_eq = make3(sim.p_eq)
            self.E_eq = make3(sim.E_eq) if sim.E_eq is not None else [ctx.empty(4) for _ in range(3)]
        else:
            dummy = ctx.empty(4)
            self.D_eq = [dummy, dummy, dummy]
            self.p_eq = [dummy, dummy, dummy]
            self.E_eq = [dummy, dummy, dummy]

        self.has_renew = sim.cfg.direction != "none"
        if self.has_renew:
            self.before_p = [ctx.empty(arr_bytes) for _ in range(3)]
            self.new_p = [ctx.empty(arr_bytes) for _ in range(3)]
            self.new_v = [ctx.empty(arr_bytes) for _ in range(3)]
            self.due = make3(sim._due)
            self.saved_due = [ctx.empty(arr_bytes) for _ in range(3)]
            self.inside = [ctx.from_numpy(m.detach().cpu().numpy().astype(np.uint8, copy=False)) for m in sim.inside]
            self.fire_mask = ctx.empty(self.n3)
            self.any_fire = ctx.empty(4)
            self.wg_stats = ctx.empty(self.n_wg * 6 * np.dtype(self.acc_dtype).itemsize)
            self._stats_host = np.empty((self.n_wg, 6), dtype=self.acc_dtype)
            self._zero_i32 = np.zeros(1, dtype=np.int32)
            self._one_i32 = np.empty(1, dtype=np.int32)
        else:
            dummy = ctx.empty(4)
            self.before_p = [dummy, dummy, dummy]

        self.partial = ctx.empty(self.n_wg * np.dtype(self.acc_dtype).itemsize)
        self._partial_host = np.empty(self.n_wg, dtype=self.acc_dtype)
        self._rng_counter = 0
        self._rng_seed = (int(sim.cfg.rng) * 0x9E3779B97F4A7C15 + 0xBF58476D1CE4E5B9) & 0xFFFFFFFFFFFFFFFF

        # Probe indices buffer (created lazily if run_trap uses GPU probe gathering)
        self.probe_idx_buf: CLBuffer | None = None
        self.probe_out_buf: CLBuffer | None = None
        self.n_probe_pts = 0
        self._bind_static_args(sim)

    def _bind_static_args(self, sim) -> None:
        # Bind buffer args that never change (p/v pointers may swap on renewal, so we re-bind when needed).
        self.k_soft.set_buf(3, self.F[0]); self.k_soft.set_buf(4, self.F[1]); self.k_soft.set_buf(5, self.F[2])
        self.k_soft.set_i32(6, self.n)
        self.k_soft.set_real(7, sim.cfg.zeta, self.is_f64)
        self.k_soft.set_i32(8, int(self.law == NATIVE))
        self.k_soft.set_buf(9, self.sites if self.law else self.F[0])

        self.k_bv.set_buf(0, self.D[0]); self.k_bv.set_buf(1, self.D[1]); self.k_bv.set_buf(2, self.D[2])
        self.k_bv.set_buf(6, self.F[0]); self.k_bv.set_buf(7, self.F[1]); self.k_bv.set_buf(8, self.F[2])
        self.k_bv.set_buf(9, self.B[0]); self.k_bv.set_buf(10, self.B[1]); self.k_bv.set_buf(11, self.B[2])
        self.k_bv.set_i32(15, self.n)
        self.k_bv.set_real(17, sim.ih, self.is_f64)
        self.k_bv.set_real(18, 1.0 / sim.s, self.is_f64)
        self.k_bv.set_real(19, sim.g, self.is_f64)
        self.k_bv.set_real(20, sim.w0 * sim.w0, self.is_f64)
        self.k_bv.set_real(21, sim.edge_c2 * sim.ih * sim.ih, self.is_f64)
        self.k_bv.set_i32(23, int(sim.cfg.zeta != 0.0 or self.law == NATIVE))
        self.k_bv.set_i32(24, int(sim.edge_c2 > 0.0))

        self.k_dp.set_buf(0, self.D[0]); self.k_dp.set_buf(1, self.D[1]); self.k_dp.set_buf(2, self.D[2])
        self.k_dp.set_buf(6, self.B[0]); self.k_dp.set_buf(7, self.B[1]); self.k_dp.set_buf(8, self.B[2])
        self.k_dp.set_buf(12, self.before_p[0]); self.k_dp.set_buf(13, self.before_p[1]); self.k_dp.set_buf(14, self.before_p[2])
        self.k_dp.set_i32(15, self.n)
        self.k_dp.set_real(16, sim.dt, self.is_f64)
        self.k_dp.set_real(17, sim.ih, self.is_f64)
        self.k_dp.set_i32(18, 1 if self.has_renew else 0)

        self._bind_pv_args()

    def _bind_pv_args(self) -> None:
        for idx, buf in enumerate(self.p):
            self.k_soft.set_buf(idx, buf)
            self.k_bv.set_buf(3 + idx, buf)
            self.k_dp.set_buf(3 + idx, buf)
            self.k_damp.set_buf(3 + idx, buf)
            self.k_damp_eq.set_buf(3 + idx, buf)
            self.k_scale.set_buf(3 + idx, buf)
            self.k_energy.set_buf(6 + idx, buf)
        for idx, buf in enumerate(self.v):
            self.k_bv.set_buf(12 + idx, buf)
            self.k_dp.set_buf(9 + idx, buf)
            self.k_damp.set_buf(6 + idx, buf)
            self.k_damp_eq.set_buf(6 + idx, buf)
            self.k_scale.set_buf(6 + idx, buf)
            self.k_energy.set_buf(9 + idx, buf)

    def upload_eq(self, sim) -> None:
        self.has_eq = sim.D_eq is not None
        if self.has_eq:
            self.D_eq = [self.ctx.from_numpy(t.detach().cpu().numpy().astype(self.np_dtype, copy=False)) for t in sim.D_eq]
            self.p_eq = [self.ctx.from_numpy(t.detach().cpu().numpy().astype(self.np_dtype, copy=False)) for t in sim.p_eq]
            if sim.E_eq is not None:
                self.E_eq = [self.ctx.from_numpy(t.detach().cpu().numpy().astype(self.np_dtype, copy=False)) for t in sim.E_eq]

    def upload_state(self, sim) -> None:
        for b, t in zip(self.D, sim._D):
            b.write(self.q, t.detach().cpu().numpy().astype(self.np_dtype, copy=False))
        for b, t in zip(self.B, sim._B):
            b.write(self.q, t.detach().cpu().numpy().astype(self.np_dtype, copy=False))
        for b, t in zip(self.p, sim._p):
            b.write(self.q, t.detach().cpu().numpy().astype(self.np_dtype, copy=False))
        for b, t in zip(self.v, sim._v):
            b.write(self.q, t.detach().cpu().numpy().astype(self.np_dtype, copy=False))
        if self.has_renew:
            for b, t in zip(self.due, sim._due):
                b.write(self.q, t.detach().cpu().numpy().astype(self.np_dtype, copy=False))

    def download_state(self, sim) -> None:
        shape = (self.n, self.n, self.n)
        for lst, bufs in ((sim._D, self.D), (sim._B, self.B), (sim._p, self.p), (sim._v, self.v)):
            for i in range(3):
                arr = np.empty(shape, dtype=self.np_dtype)
                bufs[i].read(self.q, arr, blocking=True)
                lst[i] = torch.from_numpy(arr)
        if self.has_renew:
            for i in range(3):
                arr = np.empty(shape, dtype=self.np_dtype)
                self.due[i].read(self.q, arr, blocking=True)
                sim._due[i] = torch.from_numpy(arr)

    def _enqueue_half_bv(self, sim, hdt: float) -> None:
        if sim.cfg.zeta != 0.0 or self.law == NATIVE:
            self.k_soft.launch_1d(self.q, self.n3)
        if self.law == NATIVE:
            self.k_native.set_real(12, hdt*sim.c2*sim.ih**2, self.is_f64)
            self.k_native.launch_1d(self.q, self.n3)
        use_fric = 1 if sim.friction > 0.0 else 0
        fric_k = math.exp(-sim.friction * hdt) if use_fric else 1.0
        self.k_bv.set_real(16, hdt, self.is_f64)
        self.k_bv.set_real(22, fric_k, self.is_f64)
        self.k_bv.set_i32(25, use_fric)
        self.k_bv.launch_1d(self.q, self.n3)
        if self.law and self.law != NATIVE:
            self.k_centres.launch_1d(self.q, self.n3)
            self.k_gradient.launch_1d(self.q, self.n3)
            self.k_kick.set_real(5, -0.25 * hdt * sim.c2 * sim.ih**2 * fric_k, self.is_f64)
            self.k_kick.launch_1d(self.q, self.n3)

    def step_physics(self, sim) -> None:
        """Enqueue one Velocity-Verlet + absorber step on GPU (no sync)."""
        hdt = 0.5 * sim.dt
        self._enqueue_half_bv(sim, hdt)
        self.k_dp.launch_1d(self.q, self.n3)
        self._enqueue_half_bv(sim, hdt)
        if self.has_absorber:
            if self.has_eq:
                k = self.k_damp_eq
                for i in range(3):
                    k.set_buf(i, self.D[i])
                    k.set_buf(9 + i, self.B[i])
                    k.set_buf(12 + i, self.D_eq[i])
                    k.set_buf(15 + i, self.p_eq[i])
                    k.set_buf(18 + i, self.damp_e[i])
                    k.set_buf(21 + i, self.damp_b[i])
                k.set_i32(24, self.n3)
                k.launch_1d(self.q, self.n3)
            else:
                k = self.k_damp
                for i in range(3):
                    k.set_buf(i, self.D[i])
                    k.set_buf(9 + i, self.B[i])
                    k.set_buf(12 + i, self.damp_e[i])
                    k.set_buf(15 + i, self.damp_b[i])
                k.set_i32(18, self.n3)
                k.launch_1d(self.q, self.n3)

    def scale(self, r: float) -> None:
        k = self.k_scale
        for i in range(3):
            k.set_buf(i, self.D[i])
            k.set_buf(9 + i, self.B[i])
            k.set_buf(12 + i, self.D_eq[i])
            k.set_buf(15 + i, self.p_eq[i])
        k.set_i32(18, self.n3)
        k.set_real(19, r, self.is_f64)
        k.set_i32(20, 1 if self.has_eq else 0)
        k.launch_1d(self.q, self.n3)

    def energy(self, sim, raw: bool = False) -> float:
        sub_eq = (not raw) and (sim.E_eq is not None)
        k = self.k_energy
        for i in range(3):
            k.set_buf(i, self.D[i])
            k.set_buf(3 + i, self.B[i])
            k.set_buf(12 + i, self.E_eq[i])
            k.set_buf(15 + i, self.D_eq[i])
        k.set_buf(18, self.partial)
        k.set_i32(19, self.n)
        k.set_real(20, sim.s, self.is_f64)
        k.set_real(21, 1.0 / sim.s, self.is_f64)
        k.set_real(22, 1.0 / (2.0 * sim.g), self.is_f64)
        k.set_real(23, (sim.w0 * sim.w0) / (2.0 * sim.g), self.is_f64)
        k.set_real(24, sim.cfg.zeta, self.is_f64)
        k.set_real(25, (sim.c2 / (2.0 * sim.g)) * (sim.ih * sim.ih), self.is_f64)
        k.set_i32(26, int(sim.edge_c2 > 0.0))
        k.set_i32(27, 1 if sub_eq else 0)
        k.set_i32(28, self.law)
        k.set_buf(29, self.sites if self.law else self.p[0])
        k.set_real(30, sim.cfg.variance_penalty, self.is_f64)
        if self.law == NATIVE:
            self.k_soft.launch_1d(self.q, self.n3)
        elif self.law:
            self.k_centres.launch_1d(self.q, self.n3)
        k.launch_1d(self.q, self.n3)
        self.partial.read(self.q, self._partial_host, blocking=True)
        u = float(self._partial_host.sum()) * (sim.h ** 3)
        if sub_eq:
            u -= sim.U_eq
        return u

    def init_probes(self, probe_mask: torch.Tensor, max_rows: int) -> None:
        flat_idx = np.flatnonzero(probe_mask.detach().cpu().numpy().ravel()).astype(np.int32)
        self.n_probe_pts = int(len(flat_idx))
        if self.n_probe_pts == 0:
            self.probe_idx_buf = None
            self.probe_out_buf = None
            return
        elem_bytes = 8 if self.is_f64 else 4
        self.probe_idx_buf = self.ctx.from_numpy(flat_idx)
        self.probe_out_buf = self.ctx.empty(max(1, max_rows * 3 * self.n_probe_pts) * elem_bytes)

    def gather_probe(self, row: int) -> None:
        if self.n_probe_pts == 0:
            return
        k = self.k_probe
        k.set_buf(0, self.p[0]); k.set_buf(1, self.p[1]); k.set_buf(2, self.p[2])
        k.set_buf(3, self.probe_idx_buf)
        k.set_buf(4, self.probe_out_buf)
        k.set_i32(5, self.n_probe_pts)
        k.set_i32(6, row)
        k.launch_1d(self.q, self.n_probe_pts, local_size=64)

    def read_probes(self, n_rows: int) -> np.ndarray:
        if n_rows == 0 or self.n_probe_pts == 0:
            return np.zeros((n_rows, 3 * self.n_probe_pts), dtype=np.float64)
        out = np.empty((n_rows, 3 * self.n_probe_pts), dtype=self.np_dtype)
        self.probe_out_buf.read(self.q, out, nbytes=out.nbytes, blocking=True)
        return out.astype(np.float64, copy=False)

    def renew(self, sim, before_tensors: list[torch.Tensor] | None = None) -> None:
        """Execute Phase 2b phase-locked renewal on GPU (matching TrapSim._renew semantics)."""
        cfg = sim.cfg
        if before_tensors is not None:
            for b, t in zip(self.before_p, before_tensors):
                b.write(self.q, t.detach().cpu().numpy().astype(self.np_dtype, copy=False))

        has_err = 1 if cfg.timing_error > 0.0 else 0
        self.any_fire.write(self.q, self._zero_i32, blocking=False)
        kd = self.k_r_det
        for i in range(3):
            kd.set_buf(i, self.before_p[i])
            kd.set_buf(3 + i, self.p[i])
            kd.set_buf(6 + i, self.inside[i])
            kd.set_buf(9 + i, self.due[i])
        kd.set_buf(12, self.fire_mask)
        kd.set_buf(13, self.any_fire)
        kd.set_i32(14, self.n3)
        kd.set_real(15, sim.t, self.is_f64)
        kd.set_real(16, cfg.timing_error * cfg.half_cycle, self.is_f64)
        kd.set_i32(17, has_err)
        kd.set_u64(18, self._rng_seed)
        self._rng_counter += 1
        kd.set_u64(19, self._rng_counter * 0x100000003)
        kd.launch_1d(self.q, self.n3)
        self.any_fire.read(self.q, self._one_i32, blocking=True)
        if self._one_i32[0] == 0:
            return

        # Save appointments & counters AFTER new crossings were booked (matches TrapSim._renew!)
        if has_err:
            sim._host_valid = False
            for s_b, d_b in zip(self.saved_due, self.due):
                d_b.copy_to(self.q, s_b)
        saved_counts = (sim.events, sim.attempts, sim.refused, sim.renewed_energy, sim.kept_direction)

        custom_energy = type(sim).energy is not sim._base_energy_fn()
        u_before = sim.energy() if custom_energy else self.energy(sim)
        if custom_energy:
            sim._ensure_gpu()

        carry_noop = (cfg.direction == "carry" and cfg.timing_error == 0.0)
        ka = self.k_r_app
        for i in range(3):
            ka.set_buf(i, self.D[i])
            ka.set_buf(3 + i, self.B[i])
            ka.set_buf(6 + i, self.p[i])
            ka.set_buf(9 + i, self.v[i])
            ka.set_buf(12 + i, self.new_p[i])
            ka.set_buf(15 + i, self.new_v[i])
            ka.set_buf(18 + i, self.due[i])
        ka.set_buf(21, self.fire_mask)
        ka.set_buf(22, self.wg_stats)
        ka.set_i32(23, self.n)
        ka.set_real(24, sim.ih, self.is_f64)
        ka.set_real(25, sim.s, self.is_f64)
        ka.set_real(26, 1.0 / sim.s, self.is_f64)
        ka.set_real(27, sim.g, self.is_f64)
        ka.set_real(28, (sim.w0 * sim.w0) / (2.0 * sim.g), self.is_f64)
        ka.set_real(29, cfg.zeta, self.is_f64)
        ka.set_real(30, sim.t, self.is_f64)
        ka.set_real(31, sim.dt, self.is_f64)
        ka.set_i32(32, _DIR_MAP[cfg.direction])
        ka.set_i32(33, has_err)
        ka.set_i32(34, 0 if carry_noop else 1)
        ka.set_u64(35, self._rng_seed)
        self._rng_counter += 1
        ka.set_u64(36, self._rng_counter * 0x100000003)
        ka.launch_1d(self.q, self.n3)
        self.wg_stats.read(self.q, self._stats_host, blocking=True)

        totals = self._stats_host.sum(axis=0)
        sim.events += int(round(float(totals[0])))
        sim.attempts += int(round(float(totals[1])))
        sim.refused += int(round(float(totals[2])))
        sim.renewed_energy += float(totals[3])
        sim.kept_direction += float(totals[4])
        kinetic = float(totals[5]) / (2.0 * sim.g) * (sim.h ** 3)

        if carry_noop:
            return

        # Swap p/v <-> new_p/new_v (so old_p, old_v stay in new_p, new_v for zero-copy rollback!)
        self.p, self.new_p = self.new_p, self.p
        self.v, self.new_v = self.new_v, self.v
        self._bind_pv_args()
        sim._host_valid = False
        sim._gpu_valid = True

        u_after = sim.energy() if custom_energy else self.energy(sim)
        excess = u_after - u_before
        tol = 1e-12 * abs(u_before)
        if excess > kinetic + tol or (kinetic <= 0.0 and excess < -tol):
            # Rollback: swap back!
            self.p, self.new_p = self.new_p, self.p
            self.v, self.new_v = self.new_v, self.v
            self._bind_pv_args()
            if has_err:
                for s_b, d_b in zip(self.saved_due, self.due):
                    s_b.copy_to(self.q, d_b)
            sim._host_valid = False
            sim._gpu_valid = True
            sim.events, sim.attempts, sim.refused, sim.renewed_energy, sim.kept_direction = saved_counts
            sim.rolled_back += 1
            return

        if kinetic > 0.0:
            if custom_energy:
                sim._ensure_gpu()
            r = math.sqrt(max(0.0, 1.0 - excess / kinetic))
            ks = self.k_r_sc
            ks.set_buf(0, self.v[0]); ks.set_buf(1, self.v[1]); ks.set_buf(2, self.v[2])
            ks.set_buf(3, self.fire_mask)
            ks.set_i32(4, self.n3)
            ks.set_real(5, r, self.is_f64)
            ks.launch_1d(self.q, self.n3)
            sim._host_valid = False
            sim._gpu_valid = True
            sim.correction += abs(excess)
            u_final = sim.energy() if custom_energy else self.energy(sim)
        else:
            u_final = u_after
        sim.renewal_work += u_final - u_before
