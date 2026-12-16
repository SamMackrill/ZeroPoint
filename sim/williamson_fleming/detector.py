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


def _trilinear_shift(field: np.ndarray, shift_cells: np.ndarray) -> np.ndarray:
    """Shift a 3D scalar or vector field by continuous cell offset `shift_cells` (dx, dy, dz).

    Evaluates output[i, j, k] = field(i + sx, j + sy, k + sz) with zero outside bounds.
    """
    nx, ny, nz = field.shape[:3]
    sx, sy, sz = float(shift_cells[0]), float(shift_cells[1]), float(shift_cells[2])
    gx = np.arange(nx, dtype=np.float64) + sx
    gy = np.arange(ny, dtype=np.float64) + sy
    gz = np.arange(nz, dtype=np.float64) + sz

    ix = np.floor(gx).astype(int)
    iy = np.floor(gy).astype(int)
    iz = np.floor(gz).astype(int)
    fx = gx - ix
    fy = gy - iy
    fz = gz - iz

    out = np.zeros_like(field, dtype=np.float64)
    for ox in (0, 1):
        wx = (1.0 - fx) if ox == 0 else fx
        x_idx = ix + ox
        mx = (x_idx >= 0) & (x_idx < nx)
        x_safe = np.clip(x_idx, 0, nx - 1)
        wx_m = wx * mx
        for oy in (0, 1):
            wy = (1.0 - fy) if oy == 0 else fy
            y_idx = iy + oy
            my = (y_idx >= 0) & (y_idx < ny)
            y_safe = np.clip(y_idx, 0, ny - 1)
            wy_m = wy * my
            for oz in (0, 1):
                wz = (1.0 - fz) if oz == 0 else fz
                z_idx = iz + oz
                mz = (z_idx >= 0) & (z_idx < nz)
                z_safe = np.clip(z_idx, 0, nz - 1)
                wz_m = wz * mz
                w = wx_m[:, None, None] * wy_m[None, :, None] * wz_m[None, None, :]
                if field.ndim == 4:
                    w = w[..., None]
                out += w * field[np.ix_(x_safe, y_safe, z_safe)]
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


def _core_centre(
    u: np.ndarray, Rgrid: np.ndarray, radius: float, start: np.ndarray | None = None, iterations: int = 12
) -> np.ndarray:
    """Mean-shift the energy centroid inside a sphere, starting from the energy peak."""
    if start is None:
        start = Rgrid[np.unravel_index(int(np.argmax(u)), u.shape)]
    centre = np.asarray(start, dtype=np.float64).copy()
    for _ in range(iterations):
        w = u * (((Rgrid - centre) ** 2).sum(axis=-1) <= radius * radius)
        total = float(w.sum())
        if total <= 1e-30:
            break
        new = (Rgrid * w[..., None]).sum(axis=(0, 1, 2)) / total
        moved = float(np.linalg.norm(new - centre))
        centre = new
        if moved < 1e-4 * radius:
            break
    return centre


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
    X, Y, Z = np.meshgrid(xs, ys, zs, indexing="ij")
    Rgrid = np.stack([X, Y, Z], axis=-1)

    times = np.array([s.t for s in snapshots], dtype=np.float64)
    dt_snap = float(np.median(np.diff(times)))

    # 1. Core energy, dark-mode separation, centroid, rms radius, and early circulation axis.
    u0_prop = np.maximum(snapshots[0].u_total - snapshots[0].u_dark, 0.0)
    U_init_total = float(snapshots[0].u_total.sum() * dV) if U0 is None else float(U0)
    U_init_prop = float(u0_prop.sum() * dV)
    if U_init_total <= 1e-30:
        return {"classification": "dispersed", "reason": "zero initial energy"}

    # Initial centroid and rms radius from propagating energy (fall back to u_total if all energy is dark)
    u0_loc = u0_prop if U_init_prop > 1e-12 * U_init_total else np.maximum(snapshots[0].u_total, 0.0)
    U0_loc_sum = float(u0_loc.sum() * dV)
    if U0_loc_sum > 1e-30:
        Xc0 = (Rgrid * u0_loc[..., None]).sum(axis=(0, 1, 2)) * dV / U0_loc_sum
        r_rms0 = math.sqrt(float((((Rgrid - Xc0) ** 2).sum(-1) * u0_loc).sum() * dV / U0_loc_sum))
    else:
        Xc0 = np.array([xs.mean(), ys.mean(), zs.mean()])
        r_rms0 = max(dx, dy, dz)

    score_radius = max(2.0 * r_rms0, 2.0 * max(dx, dy, dz))
    if core_radius is not None:
        score_radius = float(core_radius)
        Xc0 = _core_centre(u0_loc, Rgrid, score_radius, core_centre)
        in_core = ((Rgrid - Xc0) ** 2).sum(axis=-1) <= score_radius * score_radius
        if U0 is None:
            U_init_total = float(snapshots[0].u_total[in_core].sum() * dV)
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
    for snap in snapshots:
        u_prop = np.maximum(snap.u_total - snap.u_dark, 0.0)
        # Re-centre on translating sphere around previous centroid
        dist2 = ((Rgrid - prev_c) ** 2).sum(axis=-1)
        mask = dist2 <= score_radius * score_radius
        up_m = u_prop * mask
        U_p = float(up_m.sum() * dV)
        U_d = float((snap.u_dark * mask).sum() * dV)
        U_e = float((snap.u_em * mask).sum() * dV)
        if U_p > 1e-30:
            xc = (Rgrid * up_m[..., None]).sum(axis=(0, 1, 2)) * dV / U_p
            # Re-evaluate mask on updated centre once
            mask = ((Rgrid - xc) ** 2).sum(axis=-1) <= score_radius * score_radius
            up_m = u_prop * mask
            U_p = float(up_m.sum() * dV)
            U_d = float((snap.u_dark * mask).sum() * dV)
            U_e = float((snap.u_em * mask).sum() * dV)
            xc = (Rgrid * up_m[..., None]).sum(axis=(0, 1, 2)) * dV / max(U_p, 1e-30)
            r_rms = math.sqrt(float((((Rgrid - xc) ** 2).sum(-1) * up_m).sum() * dV / max(U_p, 1e-30)))
            circ = np.cross(Rgrid - xc, snap.S * mask[..., None]).sum(axis=(0, 1, 2)) * dV
            prev_c = xc
        else:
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
    mask0 = ((Rgrid - Xc0) ** 2).sum(axis=-1) <= score_radius * score_radius
    cell_step = np.array([dx, dy, dz])
    E_comov = []
    B_comov = []
    S_comov = []
    u_prop_comov = []
    u_em_comov = []
    for i, snap in enumerate(snapshots):
        shift_cells = (centroids[i] - Xc0) / cell_step
        if float(np.linalg.norm(shift_cells)) > 1e-9:
            Ec = _trilinear_shift(snap.E, shift_cells)
            Bc = _trilinear_shift(snap.B, shift_cells)
            Sc = _trilinear_shift(snap.S, shift_cells)
            upc = np.maximum(_trilinear_shift(snap.u_total - snap.u_dark, shift_cells), 0.0)
            uec = np.maximum(_trilinear_shift(snap.u_em, shift_cells), 0.0)
        else:
            Ec, Bc, Sc = snap.E, snap.B, snap.S
            upc = np.maximum(snap.u_total - snap.u_dark, 0.0)
            uec = np.maximum(snap.u_em, 0.0)
        E_comov.append(Ec)
        B_comov.append(Bc)
        S_comov.append(Sc)
        u_prop_comov.append(upc)
        u_em_comov.append(uec)

    # 3. Compute signed E autocorrelation C_E(lag) and normalised state distance D(lag)
    # Normalise channels over whole window (excluding dipole identity labels)
    E_rms = math.sqrt(float(np.mean([(E[mask0] ** 2).mean() for E in E_comov]))) + 1e-30
    B_rms = math.sqrt(float(np.mean([(B[mask0] ** 2).mean() for B in B_comov]))) + 1e-30
    S_rms = math.sqrt(float(np.mean([(S[mask0] ** 2).mean() for S in S_comov]))) + 1e-30
    u_rms = math.sqrt(float(np.mean([(u[mask0] ** 2).mean() for u in u_prop_comov]))) + 1e-30

    def pack_Y(idx: int) -> np.ndarray:
        return np.concatenate([
            (E_comov[idx][mask0] / E_rms).ravel(),
            (B_comov[idx][mask0] / B_rms).ravel(),
            (S_comov[idx][mask0] / S_rms).ravel(),
            (u_prop_comov[idx][mask0] / u_rms).ravel(),
        ])

    Y0 = pack_Y(0)
    Y0_norm = float(np.linalg.norm(Y0)) + 1e-30
    E0_vec = E_comov[0][mask0].ravel()
    E0_norm = float(np.linalg.norm(E0_vec)) + 1e-30

    n_snaps = len(snapshots)
    D_curve = np.zeros(n_snaps)
    CE_curve = np.zeros(n_snaps)
    for lag in range(n_snaps):
        Yl = pack_Y(lag)
        D_curve[lag] = float(np.linalg.norm(Yl - Y0) / Y0_norm)
        El = E_comov[lag][mask0].ravel()
        CE_curve[lag] = float(np.dot(E0_vec, El) / (E0_norm * (float(np.linalg.norm(El)) + 1e-30)))

    # Detect stationary (non-cycling) field vs cycling field (R4)
    # A truly stationary field never decorrelates (min CE > 0.90 and max D < 0.15)
    decorrelated = bool(np.min(CE_curve) < 0.70 or np.max(D_curve) > 0.25)

    # D and C_E at any lag, linearly interpolating Y and E in time between saved frames.
    def eval_at_lag(lag_time: float) -> tuple[float, float]:
        t_target = times[0] + lag_time
        idx = int(np.searchsorted(times, t_target) - 1)
        idx = max(0, min(idx, n_snaps - 2))
        alpha = float(np.clip((t_target - times[idx]) / max(times[idx + 1] - times[idx], 1e-30), 0.0, 1.0))
        Y_interp = (1.0 - alpha) * pack_Y(idx) + alpha * pack_Y(idx + 1)
        E_interp = ((1.0 - alpha) * E_comov[idx][mask0] + alpha * E_comov[idx + 1][mask0]).ravel()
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
    # Compute local cylindrical azimuthal unit vector phi_hat around frozen axis z_hat
    rel = Rgrid - Xc0
    x_loc = rel @ e1
    y_loc = rel @ e2
    rho_loc = np.hypot(x_loc, y_loc)
    safe_rho = np.where(rho_loc > 1e-12, rho_loc, 1.0)
    phi_hat = ((-y_loc / safe_rho)[..., None] * e1 + (x_loc / safe_rho)[..., None] * e2)

    # Window for cycle averages: [0, period_idx] if resolved, else full window
    end_idx = period_idx if (period_idx is not None and period_idx >= 2) else (n_snaps - 1)
    # Flux relative to the moving core (S10): S - u_prop dXc/dt, so that carrying the core along is not counted
    # as circulation. With a fixed centroid the velocity is exactly zero and S is unchanged.
    vel = np.gradient(centroids, times, axis=0) if n_snaps > 1 else np.zeros((1, 3))
    S_rel = [S_comov[i] - u_prop_comov[i][..., None] * vel[i] for i in range(end_idx + 1)]
    S_mean = np.mean(S_rel, axis=0)
    u_em_mean = np.mean(u_em_comov[: end_idx + 1], axis=0)
    u_prop_mean = np.mean(u_prop_comov[: end_idx + 1], axis=0)

    S_mean_mag = float(np.linalg.norm(S_mean[mask0], axis=-1).sum() * dV)
    u_em_int = float(u_em_mean[mask0].sum() * dV) + 1e-30
    travelling_ratio = S_mean_mag / u_em_int

    # Exact azimuthal flux integral averaged over all azimuthal angles:
    # By Fubini's theorem, average over phi_0 in [0, 2*pi) of int_{phi=phi_0} (S . phi_hat) drho dz
    # equals (1 / (2*pi)) * int_C (S . phi_hat / rho) dV !!
    # (No slice interpolation bias, exact 3D volume integral over mask0 excluding r < 0.5*dx!)
    valid_rho = mask0 & (rho_loc > 0.5 * max(dx, dy, dz))
    S_phi_mean = (S_mean * phi_hat).sum(axis=-1)
    mean_flux_per_time = float((S_phi_mean[valid_rho] / rho_loc[valid_rho]).sum() * dV / TAU)
    U_c_mean = float(u_prop_mean[mask0].sum() * dV) + 1e-30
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

    Rgrid = np.stack(np.meshgrid(xs, ys, zs, indexing="ij"), axis=-1)
    counts: dict[str, int] = {}
    best: dict[str, object] | None = None
    best_key: tuple[float, float] | None = None
    n_empty = 0
    for radius in core_radii:
        for i0, i1 in spans:
            first = snapshots[i0]
            u_prop = np.maximum(first.u_total - first.u_dark, 0.0)
            centre = _core_centre(u_prop if float(u_prop.sum()) > 0.0 else first.u_total, Rgrid, radius)
            mask = ((Rgrid - centre) ** 2).sum(axis=-1) <= radius * radius
            core_fraction = float(first.u_total[mask].sum() * dV) / max(release, 1e-30)
            if core_fraction < min_core_fraction:
                n_empty += 1
                continue
            # Only the core and room for it to move is needed. Follow the core through every snapshot of the
            # window (mean-shift from where it was last seen) so that one which translates stays inside the
            # crop. If the sphere ever comes up empty, the track is lost: score on the whole grid instead.
            track, lost = [centre], False
            for s in snapshots[i0 + 1:i1]:
                up = np.maximum(s.u_total - s.u_dark, 0.0)
                u = up if float(up.sum()) > 0.0 else s.u_total
                c = _core_centre(u, Rgrid, radius, start=track[-1])
                if float(u[((Rgrid - c) ** 2).sum(axis=-1) <= radius * radius].sum()) <= 1e-30:
                    lost = True
                    break
                track.append(c)
            lo, hi = np.min(track, axis=0), np.max(track, axis=0)
            reach = 2.0 * radius
            box = tuple(
                slice(None) if lost else slice(int(np.searchsorted(a, l - reach)), int(np.searchsorted(a, h + reach)))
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
