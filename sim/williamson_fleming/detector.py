"""Blind closure and conservation detector for Williamson-Fleming field histories.

Implements Section 6, R4, R13, and S10 of docs/planned-experiments/williamson-fleming-plan.html:
- Dark-mode separation (u_prop = u_total - u_dark)
- Core centroid X_c(t), rms radius, early-window circulation axis (frozen, never re-optimised)
- Sub-cell trilinear co-moving sampling for drifting cores
- Fundamental period T_hat from signed E autocorrelation
- Azimuthal energy-flux winding N_phi^flux and standing-wave ratio
- First-return metrics D(Delta), C_E(Delta) rejecting one-turn repeats and standing waves
"""
from __future__ import annotations

from dataclasses import dataclass
import math
import numpy as np

PI = math.pi
TAU = 2.0 * PI


@dataclass(frozen=True)
class FieldSnapshot:
    """One saved time slice on a uniform 3D Cartesian grid."""
    t: float
    E: np.ndarray        # (Nx, Ny, Nz, 3)
    B: np.ndarray        # (Nx, Ny, Nz, 3)
    u_em: np.ndarray     # (Nx, Ny, Nz)
    u_total: np.ndarray  # (Nx, Ny, Nz)
    u_dark: np.ndarray   # (Nx, Ny, Nz)
    S: np.ndarray        # (Nx, Ny, Nz, 3)
    P: np.ndarray | None = None
    V: np.ndarray | None = None


@dataclass(frozen=True)
class DetectionThresholds:
    """Provisional decision thresholds (Section 6, S10)."""
    min_retention: float = 0.50
    max_radius_drift: float = 0.10
    min_turns: float = 1.90
    max_turns: float = 2.10
    min_d_half: float = 0.25
    max_d_full: float = 0.10
    min_ce_full: float = 0.95
    min_travelling_ratio: float = 0.20
    max_dark_fraction: float = 0.25


def _shift_1d(arr: np.ndarray, s: float, axis: int) -> np.ndarray:
    """1D linear shift along `axis`: out[..., i, ...] = arr[..., i + s, ...] with zero outside bounds."""
    if abs(s) <= 1e-12:
        return arr.astype(np.float64, copy=False)
    n = arr.shape[axis]
    i0 = math.floor(s)
    f = s - i0
    w0 = 1.0 - f
    w1 = f
    out = np.zeros(arr.shape, dtype=np.float64)
    for shift, w in ((i0, w0), (i0 + 1, w1)):
        if w == 0.0:
            continue
        d_lo = max(0, -shift)
        d_hi = min(n, n - shift)
        if d_lo >= d_hi:
            continue
        s_lo = d_lo + shift
        s_hi = d_hi + shift
        if axis == 0:
            out[d_lo:d_hi] += w * arr[s_lo:s_hi]
        elif axis == 1:
            out[:, d_lo:d_hi] += w * arr[:, s_lo:s_hi]
        else:
            out[:, :, d_lo:d_hi] += w * arr[:, :, s_lo:s_hi]
    return out


def _trilinear_shift(field: np.ndarray, shift_cells: np.ndarray) -> np.ndarray:
    """Shift a 3D scalar or vector field by continuous cell offset `shift_cells` (dx, dy, dz).

    Evaluates output[i, j, k] = field(i + sx, j + sy, k + sz) with zero outside bounds.
    Uses separable 1D linear passes (algebraically identical to 8-corner trilinear interpolation).
    """
    sx, sy, sz = float(shift_cells[0]), float(shift_cells[1]), float(shift_cells[2])
    out = _shift_1d(field, sx, 0)
    out = _shift_1d(out, sy, 1)
    out = _shift_1d(out, sz, 2)
    return out


def _orthonormal_frame(axis: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Build right-handed orthonormal frame (e1, e2, z_hat) from an axial vector."""
    norm = float(np.linalg.norm(axis))
    if norm < 1e-12:
        z_hat = np.array([0.0, 0.0, 1.0])
    else:
        z_hat = axis / norm
    ref = np.array([1.0, 0.0, 0.0]) if abs(z_hat[0]) < 0.8 else np.array([0.0, 1.0, 0.0])
    e1 = np.cross(z_hat, ref)
    e1 /= np.linalg.norm(e1)
    e2 = np.cross(z_hat, e1)
    return e1, e2, z_hat


def _sphere_slices(
    xs: np.ndarray, ys: np.ndarray, zs: np.ndarray, centre: np.ndarray, radius: float
) -> tuple[slice, slice, slice]:
    """Tight bounding-box slices covering all grid points within `radius` of `centre`."""
    cx, cy, cz = float(centre[0]), float(centre[1]), float(centre[2])
    x0 = int(np.searchsorted(xs, cx - radius, side="left"))
    x1 = int(np.searchsorted(xs, cx + radius, side="right"))
    y0 = int(np.searchsorted(ys, cy - radius, side="left"))
    y1 = int(np.searchsorted(ys, cy + radius, side="right"))
    z0 = int(np.searchsorted(zs, cz - radius, side="left"))
    z1 = int(np.searchsorted(zs, cz + radius, side="right"))
    return slice(x0, x1), slice(y0, y1), slice(z0, z1)


def _core_centre_xyz(
    u: np.ndarray,
    xs: np.ndarray,
    ys: np.ndarray,
    zs: np.ndarray,
    radius: float,
    start: np.ndarray | None = None,
    iterations: int = 12,
) -> np.ndarray:
    """Mean-shift the energy centroid inside a sphere, using tight bounding-box slices."""
    if start is None:
        ix, iy, iz = np.unravel_index(int(np.argmax(u)), u.shape)
        centre = np.array([xs[ix], ys[iy], zs[iz]], dtype=np.float64)
    else:
        centre = np.asarray(start, dtype=np.float64).copy()
    r2 = radius * radius
    tol = 1e-4 * radius
    for _ in range(iterations):
        sx, sy, sz = _sphere_slices(xs, ys, zs, centre, radius)
        if sx.start >= sx.stop or sy.start >= sy.stop or sz.start >= sz.stop:
            break
        xs_s, ys_s, zs_s = xs[sx], ys[sy], zs[sz]
        u_s = u[sx, sy, sz]
        dist2 = (
            (xs_s - centre[0]) ** 2
        )[:, None, None] + (
            (ys_s - centre[1]) ** 2
        )[None, :, None] + (
            (zs_s - centre[2]) ** 2
        )[None, None, :]
        w = np.where(dist2 <= r2, u_s, 0.0)
        wx = w.sum(axis=(1, 2))
        total = float(wx.sum())
        if total <= 1e-30:
            break
        new = np.array([
            float(wx @ xs_s) / total,
            float(w.sum(axis=(0, 2)) @ ys_s) / total,
            float(w.sum(axis=(0, 1)) @ zs_s) / total,
        ], dtype=np.float64)
        moved = float(np.linalg.norm(new - centre))
        centre = new
        if moved < tol:
            break
    return centre


def _core_centre(
    u: np.ndarray, Rgrid: np.ndarray, radius: float, start: np.ndarray | None = None, iterations: int = 12
) -> np.ndarray:
    """Mean-shift the energy centroid inside a sphere, starting from the energy peak."""
    return _core_centre_xyz(u, Rgrid[:, 0, 0, 0], Rgrid[0, :, 0, 1], Rgrid[0, 0, :, 2], radius, start, iterations)


def analyse_field_history(
    snapshots: list[FieldSnapshot],
    coords: tuple[np.ndarray, np.ndarray, np.ndarray],
    U0: float | None = None,
    thresholds: DetectionThresholds = DetectionThresholds(),
    core_radius: float | None = None,
    core_centre: np.ndarray | None = None,
) -> dict[str, object]:
    """Run the blind Section 6 + S10 closure detector on saved 3D snapshots.

    Every metric is measured against the first snapshot supplied. A loop that forms part-way
    through a run can therefore only be recognised by `scan_field_history`, which scores windows.

    With `core_radius` the scoring sphere is fixed at that radius around `core_centre`, and
    retention is measured against the energy inside it at the first snapshot. Without it the
    sphere is sized from the rms radius of the whole domain, which shed radiation inflates.
    """
    if len(snapshots) < 5:
        raise ValueError("Need at least 5 snapshots for closure detection")

    xs, ys, zs = [np.asarray(a, dtype=np.float64) for a in coords]
    dx, dy, dz = float(xs[1] - xs[0]), float(ys[1] - ys[0]), float(zs[1] - zs[0])
    dV = dx * dy * dz

    times = np.array([s.t for s in snapshots], dtype=np.float64)
    dt_snap = float(np.median(np.diff(times)))

    def _sphere_mask_sub(centre: np.ndarray, r: float):
        sx, sy, sz = _sphere_slices(xs, ys, zs, centre, r)
        xs_s, ys_s, zs_s = xs[sx], ys[sy], zs[sz]
        d2 = (
            (xs_s - centre[0]) ** 2
        )[:, None, None] + (
            (ys_s - centre[1]) ** 2
        )[None, :, None] + (
            (zs_s - centre[2]) ** 2
        )[None, None, :]
        return sx, sy, sz, xs_s, ys_s, zs_s, d2, d2 <= r * r

    # 1. Core energy, dark-mode separation, centroid, rms radius, and early circulation axis.
    u0_prop = np.maximum(snapshots[0].u_total - snapshots[0].u_dark, 0.0)
    U_init_total = float(snapshots[0].u_total.sum() * dV) if U0 is None else float(U0)
    U_init_prop = float(u0_prop.sum() * dV)
    if U_init_total <= 1e-30:
        return {"classification": "dispersed", "reason": "zero initial energy"}

    # Initial centroid and rms radius from propagating energy (fall back to u_total if all energy is dark)
    u0_loc = u0_prop if U_init_prop > 1e-12 * U_init_total else np.maximum(snapshots[0].u_total, 0.0)
    w0x = u0_loc.sum(axis=(1, 2))
    U0_loc_raw = float(w0x.sum())
    U0_loc_sum = U0_loc_raw * dV
    if U0_loc_sum > 1e-30:
        w0y = u0_loc.sum(axis=(0, 2))
        w0z = u0_loc.sum(axis=(0, 1))
        Xc0 = np.array([float(w0x @ xs), float(w0y @ ys), float(w0z @ zs)], dtype=np.float64) / U0_loc_raw
        r2_sum = float(w0x @ ((xs - Xc0[0]) ** 2) + w0y @ ((ys - Xc0[1]) ** 2) + w0z @ ((zs - Xc0[2]) ** 2))
        r_rms0 = math.sqrt(max(r2_sum / U0_loc_raw, 0.0))
    else:
        Xc0 = np.array([xs.mean(), ys.mean(), zs.mean()])
        r_rms0 = max(dx, dy, dz)

    score_radius = max(2.0 * r_rms0, 2.0 * max(dx, dy, dz))
    if core_radius is not None:
        score_radius = float(core_radius)
        Xc0 = _core_centre_xyz(u0_loc, xs, ys, zs, score_radius, core_centre)
        sx, sy, sz, _, _, _, _, m_sub = _sphere_mask_sub(Xc0, score_radius)
        if U0 is None:
            U_init_total = float(snapshots[0].u_total[sx, sy, sz][m_sub].sum() * dV)
        if U_init_total <= 1e-30:
            return {"classification": "dispersed", "reason": "empty core"}

    # Track per-frame core metrics inside translating scoring sphere C of radius `score_radius`
    centroids = []
    U_prop_series = []
    U_dark_series = []
    U_em_series = []
    r_rms_series = []
    circ_vecs = []

    prev_c = Xc0.copy()
    u_props = [np.maximum(snap.u_total - snap.u_dark, 0.0) for snap in snapshots]
    for snap, u_prop in zip(snapshots, u_props):
        sx, sy, sz, xs_s, ys_s, zs_s, _, m_sub = _sphere_mask_sub(prev_c, score_radius)
        up_m = np.where(m_sub, u_prop[sx, sy, sz], 0.0)
        wx = up_m.sum(axis=(1, 2))
        U_p_raw = float(wx.sum())
        U_p = U_p_raw * dV
        if U_p > 1e-30:
            xc = np.array([
                float(wx @ xs_s),
                float(up_m.sum(axis=(0, 2)) @ ys_s),
                float(up_m.sum(axis=(0, 1)) @ zs_s),
            ], dtype=np.float64) / U_p_raw
            # Re-evaluate mask on updated centre once
            sx, sy, sz, xs_s, ys_s, zs_s, _, m_sub = _sphere_mask_sub(xc, score_radius)
            up_m = np.where(m_sub, u_prop[sx, sy, sz], 0.0)
            wx = up_m.sum(axis=(1, 2))
            U_p_raw = float(wx.sum())
            U_p = U_p_raw * dV
            U_d = float(snap.u_dark[sx, sy, sz][m_sub].sum() * dV)
            U_e = float(snap.u_em[sx, sy, sz][m_sub].sum() * dV)
            if U_p > 1e-30:
                wy = up_m.sum(axis=(0, 2))
                wz = up_m.sum(axis=(0, 1))
                xc = np.array([float(wx @ xs_s), float(wy @ ys_s), float(wz @ zs_s)], dtype=np.float64) / U_p_raw
                r2_sum = float(wx @ ((xs_s - xc[0]) ** 2) + wy @ ((ys_s - xc[1]) ** 2) + wz @ ((zs_s - xc[2]) ** 2))
                r_rms = math.sqrt(max(r2_sum / U_p_raw, 0.0))
            else:
                xc = np.zeros(3, dtype=np.float64)
                r_rms = 0.0
            S_sub = snap.S[sx, sy, sz]
            Sm = np.where(m_sub[..., None], S_sub, 0.0)
            rx = xs_s - xc[0]
            ry = ys_s - xc[1]
            rz = zs_s - xc[2]
            # sum(r x S) = (sum(ry*Sz - rz*Sy), sum(rz*Sx - rx*Sz), sum(rx*Sy - ry*Sx))
            Sx_yz = Sm[..., 0].sum(axis=0)  # (ny, nz)
            Sy_xz = Sm[..., 1].sum(axis=1)  # (nx, nz)
            Sz_xy = Sm[..., 2].sum(axis=2)  # (nx, ny)
            circ = np.array([
                float(Sz_xy.sum(axis=0) @ ry - Sy_xz.sum(axis=0) @ rz),
                float(Sx_yz.sum(axis=0) @ rz - Sz_xy.sum(axis=1) @ rx),
                float(Sy_xz.sum(axis=1) @ rx - Sx_yz.sum(axis=1) @ ry),
            ], dtype=np.float64) * dV
            prev_c = xc
        else:
            U_d = float(snap.u_dark[sx, sy, sz][m_sub].sum() * dV)
            U_e = float(snap.u_em[sx, sy, sz][m_sub].sum() * dV)
            xc = prev_c.copy()
            r_rms = r_rms0
            circ = np.zeros(3)
        centroids.append(xc)
        U_prop_series.append(U_p)
        U_dark_series.append(U_d)
        U_em_series.append(U_e)
        r_rms_series.append(r_rms)
        circ_vecs.append(circ)

    centroids = np.array(centroids)
    U_prop_arr = np.array(U_prop_series)
    U_dark_arr = np.array(U_dark_series)
    U_em_arr = np.array(U_em_series)
    r_rms_arr = np.array(r_rms_series)

    # Freeze axis from early window (first 25% of snapshots) — never re-optimised per frame
    early_n = max(2, len(snapshots) // 4)
    axis_raw = np.mean(circ_vecs[:early_n], axis=0)
    e1, e2, z_hat = _orthonormal_frame(axis_raw)

    f_keep_min = float(U_prop_arr.min() / U_init_total)
    dark_frac_max = float(U_dark_arr.max() / U_init_total)
    radius_drift = float(np.max(np.abs(r_rms_arr - r_rms_arr[0])) / max(r_rms_arr[0], 1e-30))

    # 2. Build co-moving shifted fields in the fixed early frame (sub-cell interpolation, S10)
    sx0, sy0, sz0, xs0, ys0, zs0, _, mask0_sub = _sphere_mask_sub(Xc0, score_radius)
    m0_flat = mask0_sub
    cell_step = np.array([dx, dy, dz])
    E_m_list = []
    B_m_list = []
    S_m_list = []
    up_m_list = []
    ue_m_list = []
    for i, (snap, u_prop) in enumerate(zip(snapshots, u_props)):
        shift_cells = (centroids[i] - Xc0) / cell_step
        if float(np.linalg.norm(shift_cells)) > 1e-9:
            Ec = _trilinear_shift(snap.E, shift_cells)[sx0, sy0, sz0][m0_flat]
            Bc = _trilinear_shift(snap.B, shift_cells)[sx0, sy0, sz0][m0_flat]
            Sc = _trilinear_shift(snap.S, shift_cells)[sx0, sy0, sz0][m0_flat]
            upc = np.maximum(_trilinear_shift(snap.u_total - snap.u_dark, shift_cells)[sx0, sy0, sz0][m0_flat], 0.0)
            uec = np.maximum(_trilinear_shift(snap.u_em, shift_cells)[sx0, sy0, sz0][m0_flat], 0.0)
        else:
            Ec = np.asarray(snap.E[sx0, sy0, sz0][m0_flat], dtype=np.float64)
            Bc = np.asarray(snap.B[sx0, sy0, sz0][m0_flat], dtype=np.float64)
            Sc = np.asarray(snap.S[sx0, sy0, sz0][m0_flat], dtype=np.float64)
            upc = np.asarray(u_prop[sx0, sy0, sz0][m0_flat], dtype=np.float64)
            uec = np.maximum(np.asarray(snap.u_em[sx0, sy0, sz0][m0_flat], dtype=np.float64), 0.0)
        E_m_list.append(Ec)
        B_m_list.append(Bc)
        S_m_list.append(Sc)
        up_m_list.append(upc)
        ue_m_list.append(uec)

    E_arr = np.stack(E_m_list, axis=0)   # (n_snaps, n_mask, 3)
    B_arr = np.stack(B_m_list, axis=0)
    S_arr = np.stack(S_m_list, axis=0)
    up_arr = np.stack(up_m_list, axis=0) # (n_snaps, n_mask)
    ue_arr = np.stack(ue_m_list, axis=0)

    # 3. Compute signed E autocorrelation C_E(lag) and normalised state distance D(lag)
    # Normalise channels over whole window (excluding dipole identity labels)
    E_rms = math.sqrt(float((E_arr * E_arr).mean())) + 1e-30 if E_arr.size else 1e-30
    B_rms = math.sqrt(float((B_arr * B_arr).mean())) + 1e-30 if B_arr.size else 1e-30
    S_rms = math.sqrt(float((S_arr * S_arr).mean())) + 1e-30 if S_arr.size else 1e-30
    u_rms = math.sqrt(float((up_arr * up_arr).mean())) + 1e-30 if up_arr.size else 1e-30

    n_snaps = len(snapshots)
    Y_all = np.concatenate([
        (E_arr / E_rms).reshape(n_snaps, -1),
        (B_arr / B_rms).reshape(n_snaps, -1),
        (S_arr / S_rms).reshape(n_snaps, -1),
        (up_arr / u_rms).reshape(n_snaps, -1),
    ], axis=1)

    Y0 = Y_all[0]
    Y0_norm = float(np.linalg.norm(Y0)) + 1e-30
    E_flat = E_arr.reshape(n_snaps, -1)
    E0_vec = E_flat[0]
    E0_norm = float(np.linalg.norm(E0_vec)) + 1e-30

    D_curve = np.linalg.norm(Y_all - Y0, axis=1) / Y0_norm
    E_norms = np.linalg.norm(E_flat, axis=1) + 1e-30
    CE_curve = (E_flat @ E0_vec) / (E0_norm * E_norms)

    # Detect stationary (non-cycling) field vs cycling field (R4)
    # A truly stationary field never decorrelates (min CE > 0.90 and max D < 0.15)
    decorrelated = bool(np.min(CE_curve) < 0.70 or np.max(D_curve) > 0.25)

    # D and C_E at any lag, linearly interpolating Y and E in time between saved frames.
    def eval_at_lag(lag_time: float) -> tuple[float, float]:
        t_target = times[0] + lag_time
        idx = int(np.searchsorted(times, t_target) - 1)
        idx = max(0, min(idx, n_snaps - 2))
        alpha = float(np.clip((t_target - times[idx]) / max(times[idx + 1] - times[idx], 1e-30), 0.0, 1.0))
        Y_interp = (1.0 - alpha) * Y_all[idx] + alpha * Y_all[idx + 1]
        E_interp = (1.0 - alpha) * E_flat[idx] + alpha * E_flat[idx + 1]
        d_val = float(np.linalg.norm(Y_interp - Y0) / Y0_norm)
        ce_val = float(np.dot(E0_vec, E_interp) / (E0_norm * (float(np.linalg.norm(E_interp)) + 1e-30)))
        return d_val, ce_val

    def refined_lag(i: int) -> float:
        """The lag of C_E peak i, refined between samples by a parabola through its neighbours."""
        if 0 < i < n_snaps - 1:
            y_m, y_0, y_p = CE_curve[i - 1], CE_curve[i], CE_curve[i + 1]
            denom_p = y_m - 2.0 * y_0 + y_p
            delta = 0.5 * (y_m - y_p) / denom_p if abs(denom_p) > 1e-12 else 0.0
            return float(times[i] - times[0] + float(np.clip(delta, -0.5, 0.5)) * dt_snap)
        return float(times[i] - times[0])

    # Find first non-trivial return period T_hat after initial decorrelation
    T_hat = None
    period_idx = None
    if decorrelated:
        # Locate first lag where CE drops below 0.5 (or D rises above 0.25), then find subsequent peak of CE
        decor_idx = next((i for i in range(1, n_snaps) if CE_curve[i] < 0.5 or D_curve[i] > 0.25), None)
        if decor_idx is not None and decor_idx + 2 < n_snaps:
            # Local maxima of CE_curve after decor_idx. A peak in E alone can come from a partial echo; take the
            # first one where the whole state (E, B, S and u) also returns, and fall back to the first E peak.
            peaks = [
                i for i in range(decor_idx + 1, n_snaps)
                if CE_curve[i] > 0.5 and CE_curve[i] >= CE_curve[i - 1]
                and CE_curve[i] >= (CE_curve[i + 1] if i + 1 < n_snaps else -2.0)
            ]
            # Each candidate is judged at its refined lag, the one the period would actually use.
            best_lag = None
            for i in peaks:
                d_i, ce_i = eval_at_lag(refined_lag(i))
                if d_i < thresholds.max_d_full and ce_i > thresholds.min_ce_full:
                    best_lag = i
                    break
            if best_lag is None:
                # Fallback: the first E peak, else the global max after decor_idx
                best_lag = peaks[0] if peaks else decor_idx + 1 + int(np.argmax(CE_curve[decor_idx + 1 :]))
            period_idx = best_lag
            T_hat = refined_lag(best_lag)

    # 4. Standing-wave ratio and azimuthal energy-flux winding N_phi^flux (S10)
    # Compute local cylindrical azimuthal unit vector phi_hat around frozen axis z_hat (only at mask0 points!)
    X0, Y0g, Z0g = np.meshgrid(xs0, ys0, zs0, indexing="ij")
    rel_m = np.stack([X0[m0_flat] - Xc0[0], Y0g[m0_flat] - Xc0[1], Z0g[m0_flat] - Xc0[2]], axis=-1)
    x_loc = rel_m @ e1
    y_loc = rel_m @ e2
    rho_loc = np.hypot(x_loc, y_loc)
    safe_rho = np.where(rho_loc > 1e-12, rho_loc, 1.0)
    phi_hat = ((-y_loc / safe_rho)[:, None] * e1 + (x_loc / safe_rho)[:, None] * e2)

    # Window for cycle averages: [0, period_idx] if resolved, else full window
    end_idx = period_idx if (period_idx is not None and period_idx >= 2) else (n_snaps - 1)
    # Flux relative to the moving core (S10): S - u_prop dXc/dt, so that carrying the core along is not counted
    # as circulation. With a fixed centroid the velocity is exactly zero and S is unchanged.
    vel = np.gradient(centroids, times, axis=0) if n_snaps > 1 else np.zeros((1, 3))
    S_rel = S_arr[: end_idx + 1] - up_arr[: end_idx + 1, :, None] * vel[: end_idx + 1, None, :]
    S_mean = S_rel.mean(axis=0)
    u_em_mean = ue_arr[: end_idx + 1].mean(axis=0)
    u_prop_mean = up_arr[: end_idx + 1].mean(axis=0)

    S_mean_mag = float(np.linalg.norm(S_mean, axis=-1).sum() * dV)
    u_em_int = float(u_em_mean.sum() * dV) + 1e-30
    travelling_ratio = S_mean_mag / u_em_int

    # Exact azimuthal flux integral averaged over all azimuthal angles:
    # By Fubini's theorem, average over phi_0 in [0, 2*pi) of int_{phi=phi_0} (S . phi_hat) drho dz
    # equals (1 / (2*pi)) * int_C (S . phi_hat / rho) dV !!
    # (No slice interpolation bias, exact 3D volume integral over mask0 excluding r < 0.5*dx!)
    valid_rho = rho_loc > 0.5 * max(dx, dy, dz)
    S_phi_mean = (S_mean * phi_hat).sum(axis=-1)
    mean_flux_per_time = float((S_phi_mean[valid_rho] / rho_loc[valid_rho]).sum() * dV / TAU)
    U_c_mean = float(u_prop_mean.sum() * dV) + 1e-30
    turns_per_time = mean_flux_per_time / U_c_mean
    N_phi_flux = turns_per_time * (T_hat if T_hat is not None else float(times[-1] - times[0]))

    if period_idx is not None and T_hat is not None:
        D_half, CE_half = eval_at_lag(0.5 * T_hat)
        D_full, CE_full = eval_at_lag(T_hat)
    else:
        D_half = CE_half = D_full = CE_full = float("nan")

    # 5. Blind classification (Section 6 + R4 + R13 + S10)
    if dark_frac_max > thresholds.max_dark_fraction and f_keep_min < thresholds.min_retention:
        cls = "dark_ringing"
    elif f_keep_min < thresholds.min_retention or radius_drift > thresholds.max_radius_drift:
        cls = "dispersed"
    elif not decorrelated:
        cls = "stationary"
    elif travelling_ratio < thresholds.min_travelling_ratio:
        cls = "standing_wave"
    elif period_idx is None:
        cls = "inconclusive"
    elif (
        thresholds.min_turns <= abs(N_phi_flux) <= thresholds.max_turns
        and D_half > thresholds.min_d_half
        and D_full < thresholds.max_d_full
        and CE_full > thresholds.min_ce_full
    ):
        cls = "double_loop"
    elif 0.8 <= abs(N_phi_flux) <= 1.2 and D_full < thresholds.max_d_full and CE_full > thresholds.min_ce_full:
        cls = "one_turn_ring"
    else:
        cls = "inconclusive"

    return {
        "classification": cls,
        "f_keep_min": f_keep_min,
        "dark_frac_max": dark_frac_max,
        "radius_drift": radius_drift,
        "axis": z_hat.tolist(),
        "T_hat": T_hat,
        "N_phi_flux": float(N_phi_flux),
        "turns_per_time": float(turns_per_time),
        "travelling_ratio": float(travelling_ratio),
        "D_half": D_half,
        "CE_half": CE_half,
        "D_full": D_full,
        "CE_full": CE_full,
        "decorrelated": decorrelated,
    }


# Most to least interesting. Used only to pick which window to report; every window is counted.
_CLASS_RANK = (
    "double_loop", "one_turn_ring", "inconclusive", "stationary", "standing_wave", "dark_ringing", "dispersed",
)


def _crop(snap: FieldSnapshot, box: tuple[slice, slice, slice]) -> FieldSnapshot:
    return FieldSnapshot(
        t=snap.t, E=snap.E[box], B=snap.B[box], u_em=snap.u_em[box], u_total=snap.u_total[box],
        u_dark=snap.u_dark[box], S=snap.S[box],
    )


def scan_field_history(
    snapshots: list[FieldSnapshot],
    coords: tuple[np.ndarray, np.ndarray, np.ndarray],
    U0: float | None = None,
    thresholds: DetectionThresholds = DetectionThresholds(),
    core_radii: tuple[float, ...] = (0.20, 0.32, 0.45),
    window_fractions: tuple[float, ...] = (1.0, 0.6, 0.35),
    min_window_snapshots: int = 9,
    starts_per_window: int = 4,
    min_core_fraction: float = 0.05,
) -> dict[str, object]:
    """Score sliding windows, so that a loop which forms after release can be recognised.

    Each window is judged from its own first snapshot with a fixed core sphere. A window counts
    only if its core still holds `min_core_fraction` of the release energy, so that a faint
    remnant cannot be reported as a loop. Among windows of the best class the longest wins.
    """
    xs, ys, zs = [np.asarray(a, dtype=np.float64) for a in coords]
    dV = float((xs[1] - xs[0]) * (ys[1] - ys[0]) * (zs[1] - zs[0]))
    release = float(snapshots[0].u_total.sum() * dV) if U0 is None else float(U0)
    n = len(snapshots)
    spans: list[tuple[int, int]] = []
    for frac in window_fractions:
        length = max(min_window_snapshots, int(round(frac * n)))
        if length > n:
            continue
        step = max(1, length // starts_per_window)
        for i0 in list(range(0, n - length, step)) + [n - length]:
            if (i0, i0 + length) not in spans:
                spans.append((i0, i0 + length))

    u_loc_list = []
    for s in snapshots:
        up = np.maximum(s.u_total - s.u_dark, 0.0)
        u_loc_list.append(up if float(up.sum()) > 0.0 else s.u_total)

    counts: dict[str, int] = {}
    best: dict[str, object] | None = None
    best_key: tuple[float, float] | None = None
    n_empty = 0

    # Group spans by start index i0 so the core track from i0 is computed once up to max_i1.
    max_end_by_start: dict[int, int] = {}
    for i0, i1 in spans:
        if i1 > max_end_by_start.get(i0, 0):
            max_end_by_start[i0] = i1

    for radius in core_radii:
        r2 = radius * radius
        track_cache: dict[int, tuple[np.ndarray, float, list[np.ndarray], int | None]] = {}
        for i0, max_i1 in max_end_by_start.items():
            first = snapshots[i0]
            centre = _core_centre_xyz(u_loc_list[i0], xs, ys, zs, radius)
            sx, sy, sz = _sphere_slices(xs, ys, zs, centre, radius)
            d2 = (
                (xs[sx] - centre[0]) ** 2
            )[:, None, None] + (
                (ys[sy] - centre[1]) ** 2
            )[None, :, None] + (
                (zs[sz] - centre[2]) ** 2
            )[None, None, :]
            core_fraction = float(first.u_total[sx, sy, sz][d2 <= r2].sum() * dV) / max(release, 1e-30)
            if core_fraction < min_core_fraction:
                track_cache[i0] = (centre, core_fraction, [], 0)
                continue
            track = [centre]
            lost_at: int | None = None
            for k_idx in range(i0 + 1, max_i1):
                u = u_loc_list[k_idx]
                c = _core_centre_xyz(u, xs, ys, zs, radius, start=track[-1])
                sx, sy, sz = _sphere_slices(xs, ys, zs, c, radius)
                if sx.start >= sx.stop or sy.start >= sy.stop or sz.start >= sz.stop:
                    lost_at = k_idx
                    break
                d2 = (
                    (xs[sx] - c[0]) ** 2
                )[:, None, None] + (
                    (ys[sy] - c[1]) ** 2
                )[None, :, None] + (
                    (zs[sz] - c[2]) ** 2
                )[None, None, :]
                if float(u[sx, sy, sz][d2 <= r2].sum()) <= 1e-30:
                    lost_at = k_idx
                    break
                track.append(c)
            track_cache[i0] = (centre, core_fraction, track, lost_at)

        for i0, i1 in spans:
            first = snapshots[i0]
            centre, core_fraction, full_track, lost_at = track_cache[i0]
            if core_fraction < min_core_fraction:
                n_empty += 1
                continue
            lost = lost_at is not None and lost_at < i1
            if lost:
                box = (slice(None), slice(None), slice(None))
            else:
                sub_track = full_track[: i1 - i0]
                lo, hi = np.min(sub_track, axis=0), np.max(sub_track, axis=0)
                reach = 2.0 * radius
                box = tuple(
                    slice(int(np.searchsorted(a, l - reach)), int(np.searchsorted(a, h + reach)))
                    for a, l, h in zip((xs, ys, zs), lo, hi)
                )
            res = analyse_field_history(
                [_crop(s, box) for s in snapshots[i0:i1]], (xs[box[0]], ys[box[1]], zs[box[2]]),
                thresholds=thresholds, core_radius=radius, core_centre=centre,
            )
            cls = str(res["classification"])
            counts[cls] = counts.get(cls, 0) + 1
            duration = snapshots[i1 - 1].t - first.t
            key = (-_CLASS_RANK.index(cls), duration + 1e-3 * float(res.get("f_keep_min", 0.0)))
            if best_key is None or key > best_key:
                best_key = key
                best = {
                    **res, "t_start": float(first.t), "t_end": float(snapshots[i1 - 1].t), "core_radius": radius,
                    "core_fraction_of_release": core_fraction,
                }
    if best is None:
        best = {"classification": "dispersed", "reason": "no window holds enough energy in its core"}
    return {**best, "windows_scored": sum(counts.values()), "windows_empty": n_empty, "window_counts": counts}
