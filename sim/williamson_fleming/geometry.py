"""Reference toroidal geometry, ribbon invariants (Lk, Tw, Wr), seed fields, and Rañada (2,1) knot.

All units are dimensionless unless stated otherwise: wavelength = period = eps0 = mu0 = c = 1.
Follows docs/planned-experiments/williamson-fleming-plan.html (Sections 3, 5, R3, S1, S9).
"""
from __future__ import annotations

import math
from dataclasses import dataclass
import numpy as np

PI = math.pi
TAU = 2.0 * PI


@dataclass(frozen=True)
class TorusCurve:
    """Arc-length-parameterised (2*sigma, eta) torus reference curve."""
    beta: float
    sigma: int
    eta: int
    wavelength: float
    major_radius: float
    tube_radius: float
    u: np.ndarray          # (N,) parameter in [0, 2*pi)
    s: np.ndarray          # (N,) cumulative arc length in [0, wavelength)
    X: np.ndarray          # (N, 3) curve coordinates
    tangent: np.ndarray    # (N, 3) unit tangent t_hat
    normal: np.ndarray     # (N, 3) outward torus surface normal n_hat
    binormal: np.ndarray   # (N, 3) m_hat = t_hat x n_hat
    radial: np.ndarray     # (N, 3) cylindrical radial rho_hat


def torus_length_integral(beta: float, n: int = 4096) -> float:
    """Dimensionless length I(beta) = int_0^{2pi} sqrt(4*(1 + beta cos u)^2 + beta^2) du."""
    if not (0.0 <= beta < 1.0):
        raise ValueError(f"beta must lie in [0, 1), got {beta}")
    u = np.linspace(0.0, TAU, n, endpoint=False)
    du = TAU / n
    speed = np.sqrt(4.0 * (1.0 + beta * np.cos(u)) ** 2 + beta * beta)
    return float(speed.sum() * du)


def build_torus_curve(
    beta: float,
    wavelength: float = 1.0,
    sigma: int = 1,
    eta: int = 1,
    n: int = 1200,
    uniform_arclength: bool = False,
) -> TorusCurve:
    """Construct the (2*sigma, eta) torus reference curve scaled to total length `wavelength`."""
    if sigma not in (-1, 1) or eta not in (-1, 1):
        raise ValueError("sigma and eta must be +/-1")
    if not (np.isfinite(wavelength) and wavelength > 0.0):
        raise ValueError(f"wavelength must be finite and positive, got {wavelength}")
    if not (0.0 <= beta < 1.0):
        raise ValueError(f"beta must lie in [0, 1), got {beta}")

    I_beta = torus_length_integral(beta, n=max(4096, 4 * n))
    A = wavelength / I_beta
    b = beta * A

    if uniform_arclength:
        # Invert s(u) on a dense grid to obtain uniform arc-length samples.
        m = max(8192, 8 * n)
        u_dense = np.linspace(0.0, TAU, m + 1)
        speed_dense = np.sqrt(4.0 * (A + b * np.cos(u_dense)) ** 2 + b * b)
        ds_dense = 0.5 * (speed_dense[1:] + speed_dense[:-1]) * (TAU / m)
        s_dense = np.concatenate([[0.0], np.cumsum(ds_dense)])
        s_dense *= wavelength / s_dense[-1]
        s_target = np.linspace(0.0, wavelength, n, endpoint=False)
        u = np.interp(s_target, s_dense, u_dense)
    else:
        u = np.linspace(0.0, TAU, n, endpoint=False)

    phi = 2.0 * sigma * u
    psi = eta * u
    rho = A + b * np.cos(psi)

    cphi, sphi = np.cos(phi), np.sin(phi)
    cpsi, spsi = np.cos(psi), np.sin(psi)

    radial = np.stack([cphi, sphi, np.zeros_like(phi)], axis=1)
    around = np.stack([-sphi, cphi, np.zeros_like(phi)], axis=1)
    up = np.array([0.0, 0.0, 1.0])

    X = rho[:, None] * radial + (b * spsi)[:, None] * up
    # dX/du = (-b*eta*sin(psi)) rho_hat + (2*sigma*rho) phi_hat + (b*eta*cos(psi)) z_hat
    dX = (
        (-b * eta * spsi)[:, None] * radial
        + (2.0 * sigma * rho)[:, None] * around
        + (b * eta * cpsi)[:, None] * up
    )
    speed = np.linalg.norm(dX, axis=1)
    tangent = dX / speed[:, None]
    normal = cpsi[:, None] * radial + spsi[:, None] * up
    binormal = np.cross(tangent, normal)

    if uniform_arclength:
        s = np.linspace(0.0, wavelength, n, endpoint=False)
    else:
        du = TAU / n
        ds = 0.5 * (speed + np.roll(speed, -1)) * du
        s = np.concatenate([[0.0], np.cumsum(ds[:-1])])
        s *= wavelength / float(ds.sum())

    return TorusCurve(
        beta=beta,
        sigma=sigma,
        eta=eta,
        wavelength=wavelength,
        major_radius=A,
        tube_radius=b,
        u=u,
        s=s,
        X=X,
        tangent=tangent,
        normal=normal,
        binormal=binormal,
        radial=radial,
    )


def bishop_frame(curve: TorusCurve) -> tuple[np.ndarray, np.ndarray, float]:
    """Minimal-rotation (parallel-transport) frame along the closed curve.

    Returns (e1, e2, seam_twist_turns), where seam_twist_turns is the angle in
    turns by which e1(L) is rotated relative to e1(0) around t_hat(0).
    """
    t = curve.tangent
    n = len(t)
    e1 = np.zeros_like(t)
    e1[0] = curve.normal[0]
    for i in range(1, n):
        v = e1[i - 1] - t[i] * float(np.dot(e1[i - 1], t[i]))
        e1[i] = v / np.linalg.norm(v)
    e2 = np.cross(t, e1)

    # Transport one final step from n-1 back to 0 to measure the holonomy seam angle.
    v_end = e1[-1] - t[0] * float(np.dot(e1[-1], t[0]))
    v_end /= np.linalg.norm(v_end)
    seam_rad = math.atan2(float(np.dot(v_end, e2[0])), float(np.dot(v_end, e1[0])))
    return e1, e2, seam_rad / TAU


def seed_frame_fields(
    curve: TorusCurve,
    k: int,
    chi0: float = 0.0,
    E0: float = 1.0,
    c: float = 1.0,
) -> tuple[np.ndarray, np.ndarray]:
    """Seed electric and magnetic unit-scaled fields along the reference curve.

    Uses S1/R3 general integer phase chi = 2*pi*k*s/lambda + chi0:
    - k = +1 matches plan H = +1 (ribbon Lk = -1 for sigma=eta=+1, B16 Fig. 1b)
    - k =  0 matches R3 first seed (local Tw ~ -1, ribbon Lk = -2)
    - k = +2 matches R3 second seed (local Tw ~ +1, ribbon Lk = 0)
    - k = -1 matches plan H = -1 (local Tw ~ -2, ribbon Lk = -3)
    """
    chi = TAU * k * (curve.s / curve.wavelength) + chi0
    e_hat = curve.normal * np.cos(chi)[:, None] + curve.binormal * np.sin(chi)[:, None]
    E_seed = E0 * e_hat
    B_seed = np.cross(curve.tangent, E_seed) / c
    return E_seed, B_seed


def gauss_linking_number(X: np.ndarray, V: np.ndarray, eps: float) -> float:
    """Compute Gauss linking number Lk(X, X + eps*V) for a closed ribbon."""
    Y = X + eps * V
    dX = np.roll(X, -1, axis=0) - X
    dY = np.roll(Y, -1, axis=0) - Y
    Xm = 0.5 * (X + np.roll(X, -1, axis=0))
    Ym = 0.5 * (Y + np.roll(Y, -1, axis=0))
    total = 0.0
    for i in range(len(X)):
        r = Xm[i] - Ym
        dist = np.linalg.norm(r, axis=1)
        total += float(np.sum((np.cross(dX[i], dY) * r).sum(axis=1) / (dist**3)))
    return total / (4.0 * PI)


def _closest_approach(X: np.ndarray, min_arc: float) -> float:
    """Smallest distance between two points of the closed curve that are more than `min_arc` apart along it."""
    n = len(X)
    seg = np.linalg.norm(np.roll(X, -1, axis=0) - X, axis=1)
    s = np.concatenate([[0.0], np.cumsum(seg)[:-1]])
    total = float(seg.sum())
    best = np.inf
    for i in range(n):
        arc = np.abs(s - s[i])
        arc = np.minimum(arc, total - arc)
        far = arc > min_arc
        if far.any():
            best = min(best, float(np.linalg.norm(X[far] - X[i], axis=1).min()))
    return best


def ribbon_invariants(curve: TorusCurve, e_hat: np.ndarray) -> dict[str, float]:
    """Compute exact Călugăreanu-White-Fuller invariants (Lk, Tw, Wr) and alignment metrics."""
    t = curve.tangent
    # Periodic central finite difference for Twist = (1/2pi) int (t x e) . de
    de = 0.5 * (np.roll(e_hat, -1, axis=0) - np.roll(e_hat, 1, axis=0))
    Tw = float(np.sum((np.cross(t, e_hat) * de).sum(axis=1)) / TAU)

    # The offset must stay well inside the gap to the curve's other turn, or the ribbon edge crosses it,
    # and well above the segment length, or the discrete Gauss integral is not resolved.
    ds_mean = curve.wavelength / len(curve.X)
    gap = _closest_approach(curve.X, curve.wavelength / 8.0)
    eps = min(max(0.05 * curve.tube_radius, 4.0 * ds_mean), 0.25 * gap)
    if eps < 2.0 * ds_mean:
        raise ValueError(
            f"sampling too coarse for the ribbon: the turns are {gap:.3g} apart but segments are {ds_mean:.3g}; raise n"
        )
    Lk = gauss_linking_number(curve.X, e_hat, eps)
    Wr = Lk - Tw

    B_hat = np.cross(t, e_hat)
    return {
        "Lk": Lk,
        "Lk_int": float(round(Lk)) if abs(Lk - round(Lk)) < 0.1 else None,  # None: not resolved to an integer
        "Tw": Tw,
        "Wr": Wr,
        "mean_E_radial": float((e_hat * curve.radial).sum(axis=1).mean()),
        "mean_Bz": float(B_hat[:, 2].mean()),
        "std_Bz": float(B_hat[:, 2].std()),
    }


def ranada_torus_knot_field(
    x: np.ndarray,
    y: np.ndarray,
    z: np.ndarray,
    t: float = 0.0,
    p: int = 2,
    q: int = 1,
    scale: float = 1.0,
) -> tuple[np.ndarray, np.ndarray]:
    """Exact divergence-free knotted null electromagnetic field (Kedia et al. 2013 / Rañada).

    Uses Bateman's null complex Riemann-Silberstein construction F = E + i B = grad(alpha) x grad(beta)
    where alpha = u^p, beta = v^q with stereographic Hopf coordinates (u, v) on S^3 evolving
    exactly under the free-space Maxwell equations (c = 1).

    For (p, q) = (2, 1), field lines trace linked (2, 1) torus curves at t = 0 and satisfy
    div(E) = div(B) = 0, E . B = 0, |E| = |B|, and Maxwell's curl equations analytically.
    """
    xs = np.asarray(x, dtype=np.float64) / scale
    ys = np.asarray(y, dtype=np.float64) / scale
    zs = np.asarray(z, dtype=np.float64) / scale
    ts = float(t) / scale

    r2 = xs * xs + ys * ys + zs * zs
    denom = r2 - (ts - 1j) ** 2  # A = x^2 + y^2 + z^2 - (t - i)^2

    # Bateman coordinates (u, v) satisfying d_t u = ... with |grad u|^2 = 0? No:
    # Standard Kedia et al. (PRL 111, 150404, 2013) Eqs. (5)-(6):
    # u = (x^2 + y^2 + z^2 - t^2 + 1 + 2 i z) / (x^2 + y^2 + z^2 - (t - i)^2)
    # v = 2 (x + i y) / (x^2 + y^2 + z^2 - (t - i)^2)  ? Wait: verify!
    # Check at t = 0: denom = r^2 + 1, u = (r^2 - 1 + 2iz)/(r^2 + 1) ? Wait:
    # Let's check exact Bateman null condition: (d_t u)^2 = (grad u)^2, (d_t v)^2 = (grad v)^2,
    # d_t u * d_t v = grad u . grad v!
    # Specifically (Kedia et al. 2013 Eq. 5):
    #   alpha_0 = (r^2 - t^2 - 1 + 2 i z) / (r^2 - (t - i)^2)  -- wait: check numerator sign!
    # Let D = r^2 - (t - i)^2 = r^2 - t^2 + 1 + 2 i t.
    # Let u = (r^2 - t^2 - 1 + 2 i z) / D = 1 - 2 (1 + i(t - z)) / D  -- let's verify!
    #   Let w = 1 + i(t - z) => grad w = (0, 0, -i), d_t w = i => (d_t w)^2 - (grad w)^2 = -1 - (-1) = 0!
    #   Let D = r^2 - (t - i)^2 => d_t D = -2(t - i), grad D = 2 r_vec
    #   => (d_t D)^2 - (grad D)^2 = 4(t - i)^2 - 4 r^2 = -4 D!
    #   And 2(d_t w d_t D - grad w . grad D) = 2(i(-2(t-i)) - (-i)(2z)) = 2(-2it - 2 + 2iz) = -4(1 + i(t-z)) = -4 w!
    #   Therefore u_tilde = w / D satisfies:
    #     (d_t u_tilde)^2 - (grad u_tilde)^2 = [D^2(0) - 2 D w (-2 w) + w^2 (-4 D)] / D^4 = 0 IDENTICALLY!!
    #   Same for v = (x + i y) / D:
    #     grad(x+iy) = (1, i, 0), d_t(x+iy) = 0 => (d_t)^2 - (grad)^2 = 0,
    #     and d_t(x+iy) d_t D - grad(x+iy) . grad D = -2(x+iy), so (d_t v)^2 - (grad v)^2 = 0 IDENTICALLY!
    #   And check cross term (d_t u_tilde)(d_t v) - grad u_tilde . grad v:
    #     Numerator = D^2(0) - D [w (-2(x+iy)) + (x+iy)(-2 w)] + w (x+iy)(-4 D) = 0 IDENTICALLY!!
    #   AND check F = grad(u^p) x grad(v^q) = p q u^(p-1) v^(q-1) (grad u x grad v):
    #   Since d_t(u^p) = p u^(p-1) d_t u, Bateman's theorem guarantees curl(F) = i d_t F and div(F) = 0 EXACTLY!
    w_num = 1.0 + 1j * (ts - zs)
    u_val = 1.0 - 2.0 * w_num / denom
    v_val = 2.0 * (xs + 1j * ys) / denom

    # Analytic gradients of u = 1 - 2*w_num/D and v = 2*(x+iy)/D:
    # grad(D) = (2x, 2y, 2z)
    # grad(u) = -2 * [grad(w_num) * D - w_num * grad(D)] / D^2
    inv_d2 = 1.0 / (denom * denom)
    du_dx = 4.0 * w_num * xs * inv_d2
    du_dy = 4.0 * w_num * ys * inv_d2
    du_dz = (-2.0 * (-1j) * denom + 4.0 * w_num * zs) * inv_d2

    # grad(v) = 2 * [grad(x+iy) * D - (x+iy) * grad(D)] / D^2
    xy = xs + 1j * ys
    dv_dx = 2.0 * (denom - 2.0 * xy * xs) * inv_d2
    dv_dy = 2.0 * (1j * denom - 2.0 * xy * ys) * inv_d2
    dv_dz = -4.0 * xy * zs * inv_d2

    # F = grad(u^p) x grad(v^q) / scale^2 = p*q * u^(p-1) * v^(q-1) * (grad u x grad v) / scale^2
    pref = (p * q) * (u_val ** (p - 1)) * (v_val ** (q - 1)) / (scale * scale)
    Fx = pref * (du_dy * dv_dz - du_dz * dv_dy)
    Fy = pref * (du_dz * dv_dx - du_dx * dv_dz)
    Fz = pref * (du_dx * dv_dy - du_dy * dv_dx)

    # Bateman's F = grad(u^p) x grad(v^q) satisfies curl(F) = -i d_t F, so its conjugate
    # F* = E + i B satisfies curl(F*) = +i d_t F* <=> d_t E = curl B, d_t B = -curl E.
    E = np.stack([Fx.real, Fy.real, Fz.real], axis=-1)
    B = np.stack([-Fx.imag, -Fy.imag, -Fz.imag], axis=-1)
    return E, B
