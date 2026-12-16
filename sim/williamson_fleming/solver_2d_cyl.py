"""2D axisymmetric cylindrical (r, z) Yee-Lorentz FDTD solver by cylindrical mode m,
plus the linear 2015 Williamson (B17) electro-pivot-magnetic vacuum comparison.

Every field carries azimuthal dependence exp(i * m * phi) in cylindrical components
(F_r, F_phi, F_z), so m is the exact eigenvalue of total axial angular momentum
J_z = L_z + S_z (R5, R12, S11).

Grid staggering (Nr radial cells, Nz axial cells, r in [0, R_max], z in [-Z_max, Z_max]):
  D_r, E_r, B_z  : (Nr,     Nz) at (r_{i+1/2}, z_k)
  D_phi, E_phi, Pi: (Nr + 1, Nz) at (r_i,       z_k)
  D_z, E_z, B_r  : (Nr + 1, Nz) at (r_i,       z_{k+1/2})
  B_phi          : (Nr,     Nz) at (r_{i+1/2}, z_{k+1/2})

Dipole polarisations p_{j,alpha} are collocated directly on the D_alpha Yee edges (S12).
Units: lambda_0 = T_0 = eps0 = mu0 = c = 1.
"""
from __future__ import annotations

from dataclasses import dataclass
import math
import numpy as np

PI = math.pi
TAU = 2.0 * PI


@dataclass(frozen=True)
class Sim2DCylConfig:
    """Configuration for a 2D cylindrical mode-m run (Maxwell-Lorentz or linear B17)."""
    m: int = 1                    # cylindrical azimuthal mode number (total J_z = L_z + S_z)
    share: float = 1.0            # bare electric share s in (0, 1]
    omega0: float = 12.0 * PI     # dipole restoring frequency
    coupling: float = 0.0         # omega_p / omega_0 (used when share == 1.0; 0 => vacuum)
    gamma: float = 0.0            # dipole damping
    b17_pivot: bool = False       # True => linear 2015 Williamson D4(F6 + Pi) = 0 vacuum mode (S8)
    r_max: float = 2.0            # radial domain extent
    z_half: float = 2.0           # axial half-extent (z in [-z_half, z_half])
    nr: int = 80                  # radial cells
    nz: int = 160                 # axial cells
    absorber_width: float = 0.5   # outer matched conductive buffer width (0 => PEC walls)
    absorber_sigma: float = 18.0  # peak conductivity in outer absorber
    periods: float = 2.0          # simulation duration in T_0
    seed_type: str = "torus_ring" # torus_ring | b17_pivot_pulse | cavity_eigen | dipole_pulse
    seed_radius: float = 0.35     # torus / ring radius
    seed_width: float = 0.18      # Gaussian cross-section width


def run_2d_cylindrical(cfg: Sim2DCylConfig) -> dict[str, object]:
    """Run a linear 2D cylindrical mode-m simulation (Maxwell-Lorentz or B17 vacuum)."""
    if cfg.share <= 0.0:
        raise ValueError("2D cylindrical explicit Yee solver requires share > 0")
    nr, nz = cfg.nr, cfg.nz
    dr = cfg.r_max / nr
    dz = (2.0 * cfg.z_half) / nz
    m = cfg.m
    s = 1.0 if cfg.b17_pivot else cfg.share
    g = 0.0 if cfg.b17_pivot else (cfg.omega0**2 * (1.0 - s) if s < 1.0 else (cfg.coupling * cfg.omega0) ** 2)
    has_dipoles = (g > 0.0) and (not cfg.b17_pivot)

    r_node = np.arange(nr + 1, dtype=np.float64) * dr             # (Nr+1,)
    r_half = (np.arange(nr, dtype=np.float64) + 0.5) * dr         # (Nr,)
    z_node = -cfg.z_half + (np.arange(nz, dtype=np.float64) + 0.5) * dz  # (Nz,)
    z_half = z_node + 0.5 * dz                                    # (Nz,)

    # CFL respecting both radial/axial grid, azimuthal m / (r_min), and plasma frequency omega_0/sqrt(s) (S12)
    v_max = 1.0 / math.sqrt(s)
    k_az_max = abs(m) / (0.5 * dr)
    k_max = math.sqrt((1.0 / dr) ** 2 + (1.0 / dz) ** 2 + (0.5 * k_az_max) ** 2)
    dt_cfl = 0.5 / (v_max * k_max)
    if has_dipoles:
        omega_L = math.sqrt(cfg.omega0**2 + g / s)
        dt = min(dt_cfl, 0.08 / omega_L)
    else:
        dt = dt_cfl

    # Matched polynomial absorber conductivity profile sigma(r, z) in outer buffer (S12)
    def make_sigma(r_arr: np.ndarray, z_arr: np.ndarray) -> np.ndarray:
        if cfg.absorber_width <= 0.0:
            return np.zeros((len(r_arr), len(z_arr)), dtype=np.float64)
        w_abs = cfg.absorber_width
        d_r = np.maximum(r_arr - (cfg.r_max - w_abs), 0.0) / w_abs
        d_z = np.maximum(np.abs(z_arr) - (cfg.z_half - w_abs), 0.0) / w_abs
        return cfg.absorber_sigma * (d_r[:, None] ** 3 + d_z[None, :] ** 3)

    sig_r = make_sigma(r_half, z_node)    # (Nr, Nz)  for D_r, B_z
    sig_p = make_sigma(r_node, z_node)    # (Nr+1, Nz) for D_phi, Pi
    sig_z = make_sigma(r_node, z_half)    # (Nr+1, Nz) for D_z, B_r
    sig_bp = make_sigma(r_half, z_half)   # (Nr, Nz)  for B_phi

    # Multiplicative exponential damping factors for matched conductive sponge (E, B, Pi)
    damp_r = np.exp(-sig_r * dt)
    damp_p = np.exp(-sig_p * dt)
    damp_z = np.exp(-sig_z * dt)
    damp_bp = np.exp(-sig_bp * dt)
    # Strict interior mask (1 cell inside the absorber boundary and PEC walls) for divergence checks
    in_r = sig_r == 0.0
    in_p = sig_p == 0.0
    in_z = sig_z == 0.0
    in_bp = sig_bp == 0.0
    in_div = in_p.copy()
    in_div[:, 0] = False
    in_div[:, -1] = False
    in_div[-1, :] = False
    # Exclude the 1-cell transition rim right next to nonzero absorber conductivity
    if cfg.absorber_width > 0.0:
        in_div[1:nr, 1:-1] &= (
            (sig_r[:-1, 1:-1] == 0.0)
            & (sig_r[1:, 1:-1] == 0.0)
            & (sig_z[1:nr, :-2] == 0.0)
            & (sig_z[1:nr, 1:-1] == 0.0)
        )
        in_div[0, 1:-1] &= (sig_r[0, 1:-1] == 0.0) & (sig_z[0, :-2] == 0.0) & (sig_z[0, 1:-1] == 0.0)

    # Complex field arrays (representing Re(F * exp(i m phi)))
    Dr = np.zeros((nr, nz), dtype=np.complex128)
    Dp = np.zeros((nr + 1, nz), dtype=np.complex128)
    Dz = np.zeros((nr + 1, nz), dtype=np.complex128)
    Br = np.zeros((nr + 1, nz), dtype=np.complex128)
    Bp = np.zeros((nr, nz), dtype=np.complex128)
    Bz = np.zeros((nr, nz), dtype=np.complex128)
    Pi = np.zeros((nr + 1, nz), dtype=np.complex128)  # B17 scalar pivot field at (r_i, z_k)

    # Collocated single-collective linear dipole state (for linear cylindrical mode-m runs)
    Pr = np.zeros_like(Dr)
    Pp = np.zeros_like(Dp)
    Pz = np.zeros_like(Dz)
    Vr = np.zeros_like(Dr)
    Vp = np.zeros_like(Dp)
    Vz = np.zeros_like(Dz)

    # Safe 1/r arrays for interior nodes i >= 1
    inv_r_node = np.zeros(nr + 1, dtype=np.float64)
    inv_r_node[1:] = 1.0 / r_node[1:]
    inv_r_half = 1.0 / r_half

    # --- Initialise seed ---
    R0 = cfg.seed_radius
    w0s = cfg.seed_width
    if cfg.seed_type == "torus_ring":
        # Divergence-free circulating toroidal packet constructed from a vector potential A:
        # Take A_z(r, z) = r^|m| * exp(-((r - R0)^2 + z^2)/(2*w0s^2)) (smooth at r=0 for any m!),
        # and set B = curl(A) (identically div B = 0!), plus E_phi / E_z travelling excitation.
        # Actually to make BOTH E and B cleanly div-free, build E = curl(F_e) and B = curl(F_b)!
        # Let scalar gauge potential psi_e(r, z) = (r/R0)^|m| * exp(-((r-R0)^2 + z^2)/(2 w^2))
        # Using F_e = (0, 0, psi_e) at (r_i, z_k):
        #   E_r = (im/r) psi_e, E_phi = -d_r psi_e, E_z = 0 -> div E = (1/r)d_r(r (im/r) psi_e) + (im/r)(-d_r psi_e) = 0 IDENTICALLY!
        # Let F_b = (0, 0, i * psi_e) at (r_i, z_{k+1/2})? Check discrete div = 0:
        # Place psi_e at (r_i, z_k) -> E_phi = -d_r psi_e? Wait: E_phi is at (r_i, z_k) while d_r psi_e is at (r_{i+1/2}, z_k)!
        # Instead, place A_phi at (r_{i+1/2}, z_{k+1/2}) (same as B_phi!) -> curl(A) gives (E_r, 0, E_z) with EXACT discrete div E = 0!
        # And for m != 0, place A_z at (r_{i+1/2}, z_k) (same as B_z!) -> curl(A) gives (B_r, B_phi, 0) with EXACT discrete div B = 0!
        # Let's use BOTH so E and B are exact discrete curls and carry azimuthal Poynting flux S_phi!
        rr_bp, zz_bp = np.meshgrid(r_half, z_half, indexing="ij")
        env_bp = ((rr_bp / R0) ** max(abs(m), 1)) * np.exp(-((rr_bp - R0) ** 2 + zz_bp**2) / (2.0 * w0s * w0s))
        # Build exact discrete E = curl(0, A_phi, 0) => E_r = -d_z A_phi, E_z = (1/r) d_r(r A_phi) (div E = 0 identically!)
        A_phi = env_bp.astype(np.complex128)
        Er0 = np.zeros_like(Dr)
        Ez0 = np.zeros_like(Dz)
        Er0[:, 1:] = -(A_phi[:, 1:] - A_phi[:, :-1]) / dz
        Ez0[1:nr, :] = (r_half[1:, None] * A_phi[1:, :] - r_half[:-1, None] * A_phi[:-1, :]) / (r_node[1:nr, None] * dr)
        if m == 0:
            Ez0[0, :] = 4.0 * A_phi[0, :] / dr
        # Add circulating magnetic component B_phi = i * c_mix * A_phi (only for m = 0) or exact curl(0, 0, A_z):
        # For any m, B = curl(0, 0, A_z) with A_z at (r_node, z_half) gives:
        #   B_r = (im/r) A_z (at r_node, z_half), B_phi = -d_r A_z (at r_half, z_half), B_z = 0 (EXACT discrete div B = 0!)
        rr_z, zz_z = np.meshgrid(r_node, z_half, indexing="ij")
        env_z = ((rr_z / R0) ** max(abs(m), 1)) * np.exp(-((rr_z - R0) ** 2 + zz_z**2) / (2.0 * w0s * w0s))
        A_z = (1j * env_z) if m != 0 else env_z.astype(np.complex128)
        Br[1:nr, :] = (1j * m * inv_r_node[1:nr, None]) * A_z[1:nr, :]
        Bp[:, :] = -(A_z[1:, :] - A_z[:-1, :]) / dr
        if abs(m) == 1:
            Br[0, :] = -1j * m * Bp[0, :]

        # Dressed slow-wave electric displacement D = eps_eff * E (at omega ~ 0, eps_eff = s + g/w0^2 = 1 for s < 1)
        chi0 = g / (cfg.omega0**2) if has_dipoles else 0.0
        Dr[:] = (s + chi0) * Er0
        Dz[:] = (s + chi0) * Ez0
        if has_dipoles:
            Pr[:] = chi0 * Er0
            Pz[:] = chi0 * Ez0
    elif cfg.seed_type == "b17_pivot_pulse":
        # Smooth spherically-symmetric (m = 0) or azimuthal scalar pivot pulse Pi(r, z) at (r_node, z_node)
        # to directly test linear B17 longitudinal wave propagation (S8)!
        rr_p, zz_p = np.meshgrid(r_node, z_node, indexing="ij")
        rad_factor = ((rr_p / R0) ** abs(m)) if m != 0 else 1.0
        Pi[:, :] = rad_factor * np.exp(-(rr_p**2 + zz_p**2) / (2.0 * w0s * w0s))
        if m != 0:
            Pi[0, :] = 0.0
    elif cfg.seed_type == "cavity_eigen":
        # Pure single-frequency PEC cylindrical cavity mode (for verifying exact Heitler J_z * omega / U = m!)
        # For m >= 1, seed a travelling-in-phi TM_{m,1,1} mode with E_z ~ J_m(k_r r) cos(k_z z) (approx via smooth ansatz)
        # or run a cavity with absorber_width=0 and measure J_z and U at a single cavity frequency!
        # Better: seed exact curl-free-free B_z = 0, E = (E_r, E_phi, E_z) via vector potential with PEC walls.
        rr_z, zz_z = np.meshgrid(r_node, z_half, indexing="ij")
        # Smooth radial profile vanishing at r=0 (for m!=0) and r=r_max, and cos(pi z / (2 z_half))
        u_r = rr_z / cfg.r_max
        radial_prof = (u_r ** max(abs(m), 1)) * ((1.0 - u_r**2) ** 2)
        axial_prof = np.cos(0.5 * PI * zz_z / cfg.z_half)
        A_z = radial_prof * axial_prof
        # E_z = A_z, B_r = (im/r) A_z, B_phi = -d_r A_z (note E and B are 90 deg out of phase in a standing cavity,
        # wait: for real rotating azimuth exp(i m phi - i w t), B_r = (im / (w r)) E_z => B_r is +i*m * E_z!
        # Setting E_z = A_z and B_r = (im/r) A_z / k0, B_phi = -d_r A_z / k0 gives S_phi = Re(E_z* B_r) = (m/r)|A_z|^2 / k0 != 0!)
        k0 = math.sqrt((2.4 / cfg.r_max) ** 2 + (0.5 * PI / cfg.z_half) ** 2)
        Dz[:] = s * A_z
        Br[1:nr, :] = (1j * m * inv_r_node[1:nr, None] / k0) * A_z[1:nr, :]
        Bp[:, :] = -(A_z[1:, :] - A_z[:-1, :]) / (dr * k0)
        # Wait: ensure div(D) = 0 by setting D_r = (1/k_r^2) d_r d_z D_z? Or simpler: TE mode with E_z = 0, B_z = A_z!
        # Actually for TE mode: H_z = B_z at (r_half, z_node) ~ r^|m| (1-u^2)^2 cos(pi z / 2Z), and
        # E_r = (m / (w r)) B_z, E_phi = i / w d_r B_z -> Wait: div(E) = (1/r)d_r(r E_r) + (im/r)E_phi = (m/wr)d_r B_z - (m/wr)d_r B_z = 0 IDENTICALLY!
        Dz[:] = 0.0
        Br[:] = 0.0
        Bp[:] = 0.0
        rr_r, zz_r = np.meshgrid(r_half, z_node, indexing="ij")
        u_rh = rr_r / cfg.r_max
        # Use a smooth Bessel-like envelope at (r_node, z_node) to generate E = curl(0, 0, psi) cleanly!
        rr_n, zz_n = np.meshgrid(r_node, z_node, indexing="ij")
        u_rn = rr_n / cfg.r_max
        psi = (u_rn ** max(abs(m), 1)) * ((1.0 - u_rn**2) ** 2) * np.cos(0.5 * PI * zz_n / cfg.z_half)
        # B_z at (r_half, z_node) = psi_half, and E_r = (m/r) psi_half / k0, E_phi = i d_r psi / k0:
        # Check discrete div(E) at (r_i, z_k) = (1/r_i)[r_{i+1/2} E_r(i) - r_{i-1/2} E_r(i-1)]/dr + (im/r_i) E_phi(i):
        # Put phi_pot at (r_half, z_node): E_r = (m / r_half) * phi_pot / k0? Wait: then r_{i+1/2} E_r = m * phi_pot / k0,
        # so d_r(r E_r) = m * (phi_pot(i) - phi_pot(i-1)) / dr / k0, which cancels (im/r_i) E_phi(i)
        # if E_phi(i) = +i * (phi_pot(i) - phi_pot(i-1)) / dr / k0!! EXACT DISCRETE div(E) = 0!!
        phi_pot = (u_rh ** max(abs(m), 1)) * ((1.0 - u_rh**2) ** 2) * np.cos(0.5 * PI * zz_r / cfg.z_half)
        Bz[:] = phi_pot.astype(np.complex128)
        Er0 = (m * inv_r_half[:, None] / k0) * phi_pot
        Ep0 = np.zeros_like(Dp)
        Ep0[1:nr, :] = (1j / k0) * (phi_pot[1:, :] - phi_pot[:-1, :]) / dr
        if abs(m) == 1:
            Ep0[0, :] = 1j * m * Er0[0, :]
        Dr[:] = s * Er0
        Dp[:] = s * Ep0
    else:
        raise ValueError(f"Unknown seed_type: {cfg.seed_type}")

    def apply_axis_and_outer_bc():
        # Outer PEC walls (harmless when padded by absorber; exact cavity walls when absorber_width == 0)
        Dp[nr, :] = 0.0
        Dz[nr, :] = 0.0
        Br[nr, :] = 0.0
        Pi[nr, :] = 0.0
        Dr[:, 0] = 0.0
        Dr[:, -1] = 0.0
        Dp[:, 0] = 0.0
        Dp[:, -1] = 0.0
        Bz[:, 0] = 0.0
        Bz[:, -1] = 0.0
        Pi[:, 0] = 0.0
        Pi[:, -1] = 0.0
        # Axis r = 0 regularity
        if m == 0:
            Dp[0, :] = 0.0
            Br[0, :] = 0.0
        elif abs(m) == 1:
            Dz[0, :] = 0.0
            Pi[0, :] = 0.0
            Dp[0, :] = 1j * m * Dr[0, :]
            Br[0, :] = -1j * m * Bp[0, :]
        else:
            Dp[0, :] = 0.0
            Dz[0, :] = 0.0
            Br[0, :] = 0.0
            Pi[0, :] = 0.0

    apply_axis_and_outer_bc()

    def get_E():
        if has_dipoles:
            return (Dr - Pr) / s, (Dp - Pp) / s, (Dz - Pz) / s
        return Dr / s, Dp / s, Dz / s

    # Cylindrical volume integration weights (real physical field Re(F exp(i m phi)) has phi-integral pi for m!=0, 2*pi for m=0)
    phi_weight = TAU if m == 0 else PI
    vol_half = phi_weight * r_half[:, None] * dr * dz
    vol_node = phi_weight * r_node[:, None] * dr * dz
    vol_node[0, :] = phi_weight * (0.125 * dr * dr) * dz  # area of r in [0, dr/2] disc = pi*(dr/2)^2 / (2*pi)

    def measure_state() -> dict[str, float]:
        Er, Ep, Ez = get_E()
        u_e = 0.5 * s * (
            float((np.abs(Er) ** 2 * vol_half).sum())
            + float((np.abs(Ep) ** 2 * vol_node).sum())
            + float((np.abs(Ez) ** 2 * vol_node).sum())
        )
        u_b = 0.5 * (
            float((np.abs(Br) ** 2 * vol_node).sum())
            + float((np.abs(Bp) ** 2 * vol_half).sum())
            + float((np.abs(Bz) ** 2 * vol_half).sum())
        )
        u_pi = 0.5 * float((np.abs(Pi) ** 2 * vol_node).sum()) if cfg.b17_pivot else 0.0
        u_dip = 0.0
        if has_dipoles:
            u_dip = (0.5 / g) * (
                float(((np.abs(Vr) ** 2 + cfg.omega0**2 * np.abs(Pr) ** 2) * vol_half).sum())
                + float(((np.abs(Vp) ** 2 + cfg.omega0**2 * np.abs(Pp) ** 2) * vol_node).sum())
                + float(((np.abs(Vz) ** 2 + cfg.omega0**2 * np.abs(Pz) ** 2) * vol_node).sum())
            )
        # Interior energy (outside absorber)
        u_in = 0.5 * s * (
            float((np.abs(Er) ** 2 * vol_half * in_r).sum())
            + float((np.abs(Ep) ** 2 * vol_node * in_p).sum())
            + float((np.abs(Ez) ** 2 * vol_node * in_z).sum())
        ) + 0.5 * (
            float((np.abs(Br) ** 2 * vol_node * in_z).sum())
            + float((np.abs(Bp) ** 2 * vol_half * in_bp).sum())
            + float((np.abs(Bz) ** 2 * vol_half * in_r).sum())
        ) + (0.5 * float((np.abs(Pi) ** 2 * vol_node * in_p).sum()) if cfg.b17_pivot else 0.0)

        # Axial angular momentum J_z = int r * S_phi dV = int r * Re(Ez* Br - Er* Bz) dV (using s*E x B bare)
        # Note for B17, S = E x B + Pi E so S_phi includes Re(Pi* E_phi)
        # Evaluate on half-grid (Er, Bz) and node-grid (Ez, Br) separately for exact staggering alignment!
        Jz_ezbr = float((r_node[:, None] * np.real(np.conj(Ez) * Br) * vol_node).sum())
        Jz_erbz = float((-r_half[:, None] * np.real(np.conj(Er) * Bz) * vol_half).sum())
        Jz_pi = float((r_node[:, None] * np.real(np.conj(Pi) * Ep) * vol_node).sum()) if cfg.b17_pivot else 0.0
        Jz = s * (Jz_ezbr + Jz_erbz) + Jz_pi

        # Interior divergence residual of D (excluding PEC walls and 1-cell absorber rim)
        divD = np.zeros((nr + 1, nz), dtype=np.complex128)
        divD[1:nr, 1:-1] = (
            (r_half[1:, None] * Dr[1:, 1:-1] - r_half[:-1, None] * Dr[:-1, 1:-1]) / (r_node[1:nr, None] * dr)
            + (1j * m * inv_r_node[1:nr, None]) * Dp[1:nr, 1:-1]
            + (Dz[1:nr, 1:-1] - Dz[1:nr, :-2]) / dz
        )
        if m == 0:
            divD[0, 1:-1] = 4.0 * Dr[0, 1:-1] / dr + (Dz[0, 1:-1] - Dz[0, :-2]) / dz
        divD_int = divD * in_div
        D_norm = math.sqrt(
            float((np.abs(Dr) ** 2 * vol_half * in_r).sum())
            + float((np.abs(Dp) ** 2 * vol_node * in_p).sum())
            + float((np.abs(Dz) ** 2 * vol_node * in_z).sum())
        ) + 1e-30
        div_norm = math.sqrt(float((np.abs(divD_int) ** 2 * vol_node).sum()))

        return {
            "U_total": u_e + u_b + u_pi + u_dip,
            "U_em": u_e + u_b,
            "U_pi": u_pi,
            "U_dip": u_dip,
            "U_interior": u_in,
            "Jz": Jz,
            "divD_rel": div_norm / D_norm,
        }

    m0 = measure_state()
    U0 = m0["U_total"]
    n_steps = int(round(cfg.periods / dt))

    # Track time trace of a probe for frequency estimation (cavity eigenmode check)
    probe_i = min(nr - 2, max(2, int(round(cfg.seed_radius / dr))))
    probe_k = nz // 2
    probe_trace = []
    t = 0.0

    for _ in range(n_steps):
        Er, Ep, Ez = get_E()

        # 1. Advance B by full leapfrog step: d_t B = -curl(E)
        # (curl E)_r = (im/r) Ez - d_z Ep   at (r_node, z_half)
        curlE_r = np.zeros_like(Br)
        curlE_r[1:nr, :-1] = (1j * m * inv_r_node[1:nr, None]) * Ez[1:nr, :-1] - (Ep[1:nr, 1:] - Ep[1:nr, :-1]) / dz
        # (curl E)_phi = d_z Er - d_r Ez    at (r_half, z_half)
        curlE_p = np.zeros_like(Bp)
        curlE_p[:, :-1] = (Er[:, 1:] - Er[:, :-1]) / dz - (Ez[1:, :-1] - Ez[:-1, :-1]) / dr
        # (curl E)_z = (1/r) d_r(r Ep) - (im/r) Er   at (r_half, z_node)
        curlE_z = (r_node[1:, None] * Ep[1:, :] - r_node[:-1, None] * Ep[:-1, :]) / (r_half[:, None] * dr) - (
            1j * m * inv_r_half[:, None]
        ) * Er

        Br = damp_z * (Br - dt * curlE_r)
        Bp = damp_bp * (Bp - dt * curlE_p)
        Bz = damp_r * (Bz - dt * curlE_z)

        # B17 pivot advance: d_t Pi = -div(E) at (r_node, z_node)
        if cfg.b17_pivot:
            divE = np.zeros_like(Pi)
            divE[1:nr, 1:] = (
                (r_half[1:, None] * Er[1:, 1:] - r_half[:-1, None] * Er[:-1, 1:]) / (r_node[1:nr, None] * dr)
                + (1j * m * inv_r_node[1:nr, None]) * Ep[1:nr, 1:]
                + (Ez[1:nr, 1:] - Ez[1:nr, :-1]) / dz
            )
            if m == 0:
                divE[0, 1:] = 4.0 * Er[0, 1:] / dr + (Ez[0, 1:] - Ez[0, :-1]) / dz
            Pi = damp_p * (Pi - dt * divE)

        # Update axis BCs for B and Pi
        Br[nr, :] = 0.0
        Bz[:, 0] = 0.0
        Bz[:, -1] = 0.0
        Pi[nr, :] = 0.0
        Pi[:, 0] = 0.0
        Pi[:, -1] = 0.0
        if m == 0:
            Br[0, :] = 0.0
        elif abs(m) == 1:
            Br[0, :] = -1j * m * Bp[0, :]
            Pi[0, :] = 0.0
        else:
            Br[0, :] = 0.0
            Pi[0, :] = 0.0

        # 2. Advance dipoles (if enabled): half-v, full-p, half-v? Use exact leapfrog V at half-steps aligned with B!
        if has_dipoles:
            Vr += dt * (g * Er - cfg.gamma * Vr - (cfg.omega0**2) * Pr)
            Vp += dt * (g * Ep - cfg.gamma * Vp - (cfg.omega0**2) * Pp)
            Vz += dt * (g * Ez - cfg.gamma * Vz - (cfg.omega0**2) * Pz)
            Pr += dt * Vr
            Pp += dt * Vp
            Pz += dt * Vz

        # 3. Advance D by full leapfrog step: d_t D = curl(B) (- grad Pi for B17)
        # (curl B)_r = (im/r) Bz - d_z Bp   at (r_half, z_node)
        curlB_r = np.zeros_like(Dr)
        curlB_r[:, 1:] = (1j * m * inv_r_half[:, None]) * Bz[:, 1:] - (Bp[:, 1:] - Bp[:, :-1]) / dz
        # (curl B)_phi = d_z Br - d_r Bz    at (r_node, z_node)
        curlB_p = np.zeros_like(Dp)
        curlB_p[1:nr, 1:] = (Br[1:nr, 1:] - Br[1:nr, :-1]) / dz - (Bz[1:, 1:] - Bz[:-1, 1:]) / dr
        # (curl B)_z = (1/r) d_r(r Bp) - (im/r) Br   at (r_node, z_half)
        curlB_z = np.zeros_like(Dz)
        curlB_z[1:nr, :] = (r_half[1:, None] * Bp[1:, :] - r_half[:-1, None] * Bp[:-1, :]) / (
            r_node[1:nr, None] * dr
        ) - (1j * m * inv_r_node[1:nr, None]) * Br[1:nr, :]
        if m == 0:
            curlB_z[0, :] = 4.0 * Bp[0, :] / dr

        if cfg.b17_pivot:
            # Subtract grad(Pi): (d_r Pi, (im/r) Pi, d_z Pi)
            gradPi_r = (Pi[1:, :] - Pi[:-1, :]) / dr
            gradPi_p = np.zeros_like(Dp)
            gradPi_p[1:nr, :] = (1j * m * inv_r_node[1:nr, None]) * Pi[1:nr, :]
            gradPi_z = np.zeros_like(Dz)
            gradPi_z[:, :-1] = (Pi[:, 1:] - Pi[:, :-1]) / dz
            Dr = damp_r * (Dr + dt * (curlB_r - gradPi_r))
            Dp = damp_p * (Dp + dt * (curlB_p - gradPi_p))
            Dz = damp_z * (Dz + dt * (curlB_z - gradPi_z))
        else:
            Dr = damp_r * (Dr + dt * curlB_r)
            Dp = damp_p * (Dp + dt * curlB_p)
            Dz = damp_z * (Dz + dt * curlB_z)

        apply_axis_and_outer_bc()
        t += dt
        probe_trace.append(complex(Dr[probe_i, probe_k]))

    m_end = measure_state()

    # Estimate dominant frequency from probe trace if oscillating
    omega_est = float("nan")
    if len(probe_trace) >= 16:
        sig = np.real(np.array(probe_trace))
        sig -= sig.mean()
        if np.linalg.norm(sig) > 1e-12:
            spec = np.abs(np.fft.rfft(sig))
            freqs = np.fft.rfftfreq(len(sig), dt)
            peak_idx = 1 + int(np.argmax(spec[1:]))
            omega_est = float(TAU * freqs[peak_idx])

    return {
        "config": cfg.__dict__,
        "dt": dt,
        "n_steps": n_steps,
        "U0": U0,
        "U_end": m_end["U_total"],
        "U_end_ratio": m_end["U_total"] / max(U0, 1e-30),
        "U_interior_ratio": m_end["U_interior"] / max(U0, 1e-30),
        "U_pi_0_ratio": m0["U_pi"] / max(U0, 1e-30),
        "U_pi_end_ratio": m_end["U_pi"] / max(U0, 1e-30),
        "Jz_0": m0["Jz"],
        "Jz_end": m_end["Jz"],
        "omega_est": omega_est,
        "Jz_omega_over_U": (m_end["Jz"] * omega_est / max(m_end["U_total"], 1e-30)) if math.isfinite(omega_est) else float("nan"),
        "divD_rel_0": m0["divD_rel"],
        "divD_rel_end": m_end["divD_rel"],
    }
