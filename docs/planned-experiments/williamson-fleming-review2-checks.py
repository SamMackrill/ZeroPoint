"""Arithmetic and 1D/topology checks behind the second review (S1-S12) in
williamson-fleming-plan.html (14 December 2026).

Needs NumPy only. Runs in ~10 seconds. Units: wavelength = period = eps0 = mu0 = c = 1.
These are independent checks of the plan and first review (R1-R18). Not the planned simulation.
"""
import math
import numpy as np

PI = np.pi


# --- S1: Exact Călugăreanu-White-Fuller decomposition (Lk = Tw + Wr) on the (2,1) curve ---
def _exact_linking(X, V, eps):
    Y = X + eps * V
    dX = np.roll(X, -1, axis=0) - X
    dY = np.roll(Y, -1, axis=0) - Y
    Xm = 0.5 * (X + np.roll(X, -1, axis=0))
    Ym = 0.5 * (Y + np.roll(Y, -1, axis=0))
    Lk = 0.0
    for i in range(len(X)):
        r = Xm[i] - Ym
        dist = np.linalg.norm(r, axis=1)
        Lk += np.sum((np.cross(dX[i], dY) * r).sum(1) / dist**3)
    return Lk / (4 * PI)


def check_s1_calugareanu(beta=0.34, n=1200):
    print("S1  Călugăreanu-White-Fuller check (Lk = Tw + Wr) at beta =", beta)
    u = np.linspace(0, 2 * PI, n, endpoint=False)
    du = 2 * PI / n
    speed = np.sqrt(4 * (1 + beta * np.cos(u)) ** 2 + beta**2)
    A = 1.0 / (speed.sum() * du)
    b = beta * A
    phi = 2 * u
    rho = A + b * np.cos(u)
    radial = np.stack([np.cos(phi), np.sin(phi), np.zeros_like(phi)], 1)
    around = np.stack([-np.sin(phi), np.cos(phi), np.zeros_like(phi)], 1)
    up = np.array([0.0, 0.0, 1.0])
    X = rho[:, None] * radial + (b * np.sin(u))[:, None] * up
    dX = (-b * np.sin(u))[:, None] * radial + (2 * rho)[:, None] * around + (b * np.cos(u))[:, None] * up
    t = dX / np.linalg.norm(dX, axis=1)[:, None]
    nvec = np.cos(u)[:, None] * radial + np.sin(u)[:, None] * up
    mvec = np.cross(t, nvec)
    s = np.cumsum(speed) * du
    s = np.concatenate([[0.0], s[:-1]]) / (speed.sum() * du)

    eps = 0.05 * b
    Lk_n = _exact_linking(X, nvec, eps)
    dn = (np.roll(nvec, -1, axis=0) - np.roll(nvec, 1, axis=0)) / (2 * du)
    Tw_n = np.sum((mvec * dn).sum(1)) * du / (2 * PI)
    Wr = Lk_n - Tw_n
    print(f"  curve writhe Wr = {Wr:+.3f} (Lk(n̂) = {Lk_n:+.3f}, Tw(n̂) = {Tw_n:+.3f})")
    for k in (1, 0, 2, -1):
        chi = 2 * PI * k * s
        e = nvec * np.cos(chi)[:, None] + mvec * np.sin(chi)[:, None]
        B = np.cross(t, e)
        Lk_e = _exact_linking(X, e, eps)
        de = (np.roll(e, -1, axis=0) - np.roll(e, 1, axis=0)) / (2 * du)
        Tw_e = np.sum((np.cross(t, e) * de).sum(1)) * du / (2 * PI)
        print(f"  k={k:+d}  Lk={Lk_e:+.3f}  Tw={Tw_e:+.3f}  <E·ρ̂>={(e*radial).sum(1).mean():+.3f}  <B_z>={B[:,2].mean():+.3f}±{B[:,2].std():.3f}")


# --- S2: Dark inter-group modes & forward flux loss under R2's conserving rule, plus Floquet check ---
def check_s2_dark_modes_and_floquet():
    print("\nS2  Anatomy of R2 energy-conserving pulse at t = 10 (linear 1D, 4 groups, tau = 0.5)")
    L, N = 16, 48
    dx = 1.0 / N
    x = np.arange(L * N) * dx
    groups, life = 4, 0.5
    w = 1.0 / groups

    for name, share, w0 in [
        ("plan (s=1.0), conserve", 1.0, 4 * PI),
        ("s=0.50, conserve", 0.5, 8 * PI),
        ("s=0.35, conserve", 0.35, 8 * PI),
        ("s=0.20, conserve", 0.2, 8 * PI),
    ]:
        g = w0**2 * (1 - share) if share < 1 else (0.5 * w0) ** 2
        dt = min(0.4 * dx * np.sqrt(share), 0.08 / np.sqrt(w0**2 + g / share))
        dt = life / math.ceil(life / dt)  # same convention as the first review: whole steps per lifetime
        shape = lambda y: np.exp(-(((y - 4) / 2) ** 2))
        D = np.cos(2 * PI * (x - 4)) * shape(x)
        B = np.cos(2 * PI * (x + dx / 2 - 4)) * shape(x + dx / 2)
        p = np.zeros((groups, len(x)))
        v = np.zeros((groups, len(x)))
        if share < 1:
            p[:] = (1 - share) * D
            v[:] = (1 - share) * 2 * PI * np.sin(2 * PI * (x - 4)) * shape(x)
        age = np.arange(groups) / groups * life
        field = lambda: (D - w * p.sum(0)) / share
        energy = lambda: ((share * field() ** 2 + B**2).sum() / 2 + (w * (v**2 + w0**2 * p**2) / (2 * g)).sum()) * dx
        u0 = energy()
        Sx0 = (field() * 0.5 * (B + np.roll(B, 1))).sum() * dx
        for _ in range(round(10.0 / dt)):  # ends exactly at t = 10, after the handovers due then
            for half in (0, 1):
                E = field()
                B = B - dt / 2 * (np.roll(E, -1) - E) / dx
                v += dt / 2 * (g * E - w0**2 * p)
                if half == 0:
                    D = D - dt * (B - np.roll(B, 1)) / dx
                    p += dt * v
            age += dt
            for j in np.nonzero(age >= life - 1e-9 * dt)[0]:
                age[j] -= life
                E0 = (D - w * (p.sum(0) - p[j])) / share
                held = share * (E0 - w * p[j] / share) ** 2 / 2 + w * (v[j] ** 2 + w0**2 * p[j] ** 2) / (2 * g)
                a = w * w / (2 * share) + w * w0**2 / (2 * g)
                disc = np.maximum((w * E0) ** 2 - 4 * a * (share * E0**2 / 2 - held), 0.0)
                p[j] = (w * E0 + np.where(E0 < 0, -1, 1) * np.sqrt(disc)) / (2 * a)
                v[j] = 0.0
        E = field()
        u10 = energy()
        Pbar, Vbar = w * p.sum(0), w * v.sum(0)
        u_dark = (w * ((v - Vbar) ** 2 + w0**2 * (p - Pbar) ** 2) / (2 * g)).sum() * dx
        Sx10 = (E * 0.5 * (B + np.roll(B, 1))).sum() * dx
        print(f"  {name:24s}  U10/U0={u10/u0:.3f}  Sx10/Sx0={Sx10/Sx0:+.3f}  u_dark/U0={u_dark/u0:.3f}")

    print("S2  Floquet spectral radius |lambda_max| for periodic kappa = 0 resets at k = 2 pi (w0 = 8 pi, tau = 0.5)")
    k, w0 = 2 * PI, 8 * PI
    for m in (4, 8):
        for s in (0.35, 0.25, 0.20, 0.15):
            g, w = w0**2 * (1 - s), 1.0 / m
            Nsys = 2 + 2 * m
            A = np.zeros((Nsys, Nsys), dtype=complex)
            A[0, 1] = -1j * k
            A[1, 0] = -1j * k / s
            A[1, 2 : 2 + m] = 1j * k * w / s
            A[2 : 2 + m, 2 + m :] = np.eye(m)
            A[2 + m :, 0] = g / s
            A[2 + m :, 2 : 2 + m] = -(w0**2) * np.eye(m) - (g * w / s) * np.ones((m, m))
            evals, evecs = np.linalg.eig(A)
            E_step = (evecs * np.exp(evals * (life / m))) @ np.linalg.inv(evecs)
            M = np.eye(Nsys, dtype=complex)
            for j in range(m):
                R = np.eye(Nsys, dtype=complex)
                R[2 + j, 2 + j] = 0
                R[2 + m + j, 2 + m + j] = 0
                M = R @ E_step @ M
            rho = max(abs(np.linalg.eigvals(M)))
            print(f"  m={m}  s={s:<4}  |lambda_max|={rho:.4f}  |lambda_max|^40={rho**40:9.3g}")


# --- S3: Exact s = 0 (D = P) elliptic curl-curl limit ---
def check_s3_exact_s0():
    print("\nS3  Exact s = 0 (D = P) elliptic curl-curl pulse (w0 = 8 pi, 10 periods)")
    L, N = 16, 48
    dx = 1.0 / N
    nx = L * N
    x = np.arange(nx) * dx
    w0 = 8 * PI
    g = w0**2
    k = np.fft.rfftfreq(nx, dx) * 2 * PI
    k_disc2 = (2 * np.sin(k * dx / 2) / dx) ** 2
    op_inv = 1.0 / (1.0 + k_disc2 / w0**2)
    solve_E = lambda P_arr: np.fft.irfft(np.fft.rfft(P_arr) * op_inv, n=nx)

    dt = 0.05 / w0
    w_wave = 2 * PI
    k_wave = w_wave / np.sqrt(1 - (w_wave / w0) ** 2)
    v_ph = w_wave / k_wave
    v_g = (1 - (w_wave / w0) ** 2) ** 1.5
    shape = lambda y: np.exp(-(((y - 4) / 2) ** 2))
    P = np.cos(k_wave * (x - 4)) * shape(x)
    B = v_ph * np.cos(k_wave * (x + dx / 2 - 4)) * shape(x + dx / 2)
    energy = lambda P_a, B_a: (0.5 * B_a**2 + 0.5 * (-(B_a - np.roll(B_a, 1)) / dx) ** 2 / g + 0.5 * P_a**2).sum() * dx

    u0 = energy(P, B)
    Sx0 = (solve_E(P) * 0.5 * (B + np.roll(B, 1))).sum() * dx
    for _ in range(int(10.0 / dt)):
        E = solve_E(P)
        B = B - dt * (np.roll(E, -1) - E) / dx
        P = P - dt * (B - np.roll(B, 1)) / dx
    u10 = energy(P, B)
    Sx10 = (solve_E(P) * 0.5 * (B + np.roll(B, 1))).sum() * dx
    x_exp = (4.0 + 10.0 * v_g) % L
    x_peak = x[np.argmax(P**2 + (0.5 * (B + np.roll(B, 1))) ** 2)]
    print(f"  U10/U0={u10/u0:.6f}  Sx10/Sx0={Sx10/Sx0:.4f}  v_g={v_g:.4f}  expected x={x_exp:.2f}  peak x={x_peak:.2f}")


# --- S5: Exact Noether canonical momentum in nonlinear uniform medium ---
def check_s5_noether_momentum():
    print("\nS5  Noether canonical momentum vs bare & Minkowski momentum (1D nonlinear, s = 0.4, zeta = 0.5)")
    L, N = 12, 64
    dx = 1.0 / N
    x = np.arange(L * N) * dx
    share, w0, zeta, Ps = 0.4, 4 * PI, 0.5, 1.0
    g = w0**2 * (1 - share)
    dt = 0.3 * dx * np.sqrt(share)
    D = 1.2 * np.exp(-(((x - 5.0) / 0.8) ** 2)) * np.cos(2 * PI * (x - 5.0)) + 0.5 * np.exp(-(((x - 6.0) / 0.6) ** 2))
    B = 0.9 * np.exp(-(((x + dx / 2 - 5.0) / 0.8) ** 2)) * np.cos(2 * PI * (x + dx / 2 - 5.0))
    p = 0.5 * (1 - share) * D.copy()
    v = 0.3 * np.exp(-(((x - 5.2) / 0.7) ** 2))
    F = lambda y: 1.0 - zeta + zeta / (1.0 + (y / Ps) ** 2)
    V = lambda y: (w0**2 / (2 * g)) * ((1 - zeta) * y**2 + zeta * Ps**2 * np.log(1 + (y / Ps) ** 2))

    def meas():
        E = (D - p) / share
        Bc = 0.5 * (B + np.roll(B, 1))
        P_bare = (share * E * Bc).sum() * dx
        P_mink = (D * Bc).sum() * dx
        dp_dx = (np.roll(p, -1) - np.roll(p, 1)) / (2 * dx)
        P_can = P_mink - (v * dp_dx / g).sum() * dx
        U = (0.5 * (share * E**2 + B**2) + 0.5 * v**2 / g + V(abs(p))).sum() * dx
        return U, P_bare, P_mink, P_can

    m0 = meas()
    for _ in range(2000):
        E = (D - p) / share
        B = B - dt / 2 * (np.roll(E, -1) - E) / dx
        v += dt / 2 * (g * E - w0**2 * F(abs(p)) * p)
        D = D - dt * (B - np.roll(B, 1)) / dx
        p += dt * v
        E = (D - p) / share
        B = B - dt / 2 * (np.roll(E, -1) - E) / dx
        v += dt / 2 * (g * E - w0**2 * F(abs(p)) * p)
    m1 = meas()
    print(f"  t=0.00  U={m0[0]:.5f}  P_bare={m0[1]:.5f}  P_mink={m0[2]:.5f}  P_can={m0[3]:.5f}")
    print(f"  t={2000*dt:.2f}  U={m1[0]:.5f}  P_bare={m1[1]:.5f}  P_mink={m1[2]:.5f}  P_can={m1[3]:.5f}  (drift {abs(m1[3]-m0[3])/abs(m0[3]):.2e})")


# --- S9: Bare (p = v = 0) vs dressed initialisation (no renewal) ---
def check_s9_dressed_init():
    print("\nS9  Bare (p = v = 0) vs dressed slow-wave start (1D, no renewal, t = 5)")
    L, N = 16, 48
    dx = 1.0 / N
    x = np.arange(L * N) * dx
    for share, w0 in [(1.0, 4 * PI), (0.35, 8 * PI)]:
        g = w0**2 * (1 - share) if share < 1 else (0.5 * w0) ** 2
        w_wave = 2 * PI
        chi = g / (w0**2 - w_wave**2)
        n_idx = np.sqrt(share + chi)
        k_wave = w_wave * n_idx
        dt = min(0.4 * dx * np.sqrt(share), 0.08 / np.sqrt(w0**2 + g / share))
        shape = lambda y: np.exp(-(((y - 4) / 2) ** 2))
        for mode in ("bare", "dressed"):
            if mode == "bare":
                D = np.cos(2 * PI * (x - 4)) * shape(x)
                B = np.cos(2 * PI * (x + dx / 2 - 4)) * shape(x + dx / 2)
                p, v = np.zeros_like(D), np.zeros_like(D)
            else:
                E0 = np.cos(k_wave * (x - 4)) * shape(x)
                D = (n_idx**2) * E0
                B = n_idx * np.cos(k_wave * (x + dx / 2 - 4)) * shape(x + dx / 2)
                p = chi * E0
                v = w_wave * chi * np.sin(k_wave * (x - 4)) * shape(x)
            E = (D - p) / share
            Sx0 = (E * 0.5 * (B + np.roll(B, 1))).sum() * dx
            for _ in range(int(5.0 / dt)):
                for half in (0, 1):
                    E = (D - p) / share
                    B = B - dt / 2 * (np.roll(E, -1) - E) / dx
                    v += dt / 2 * (g * E - w0**2 * p)
                    if half == 0:
                        D = D - dt * (B - np.roll(B, 1)) / dx
                        p += dt * v
            E = (D - p) / share
            Sx5 = (E * 0.5 * (B + np.roll(B, 1))).sum() * dx
            print(f"  s={share:<4} {mode:8s}  Sx(5)/Sx(0)={Sx5/Sx0:.4f}")


if __name__ == "__main__":
    check_s1_calugareanu()
    check_s2_dark_modes_and_floquet()
    check_s3_exact_s0()
    check_s5_noether_momentum()
    check_s9_dressed_init()
