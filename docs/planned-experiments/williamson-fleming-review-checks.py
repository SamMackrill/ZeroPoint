"""Arithmetic behind the review notes in williamson-fleming-plan.html (14 December 2026).

Needs NumPy only. Takes about two minutes. Units: wavelength = period = eps0 = mu0 = c = 1.
These are small checks of the plan's own formulas. They are not the planned simulation.
"""
import math
import numpy as np

PI = np.pi


# --- The reference curve and its frames (plan section 3, sigma = eta = +1) ---
def curve(beta, n=8001):
    u = np.linspace(0, 2 * PI, n)
    speed = np.sqrt(4 * (1 + beta * np.cos(u)) ** 2 + beta**2)
    A = 1 / np.trapezoid(speed, u)
    b, phi = beta * A, 2 * u
    rho = A + b * np.cos(u)
    radial = np.stack([np.cos(phi), np.sin(phi), 0 * phi], 1)
    around = np.stack([-np.sin(phi), np.cos(phi), 0 * phi], 1)
    up = np.array([0, 0, 1.0])
    X = rho[:, None] * radial + (b * np.sin(u))[:, None] * up
    d = (-b * np.sin(u))[:, None] * radial + (2 * rho)[:, None] * around + (b * np.cos(u))[:, None] * up
    t = d / np.linalg.norm(d, axis=1)[:, None]
    s = np.concatenate([[0], np.cumsum((speed[1:] + speed[:-1]) / 2 * np.diff(u))])
    normal = np.cos(u)[:, None] * radial + np.sin(u)[:, None] * up
    return dict(s=s / s[-1], X=X, t=t, n=normal, m=np.cross(t, normal), radial=radial, A=A, b=b)


def transported(c):
    """Minimal-rotation frame: each step removes only the part along the new tangent."""
    e = np.zeros_like(c["t"])
    e[0] = c["n"][0]
    for i in range(1, len(e)):
        v = e[i - 1] - c["t"][i] * (e[i - 1] @ c["t"][i])
        e[i] = v / np.linalg.norm(v)
    return e, np.cross(c["t"], e)


def seed(c, k, chi0=0.0):
    """Plan formula with added phase chi = 2 pi k s + chi0. k = +1, -1 are H = +1, -1."""
    chi = 2 * PI * k * c["s"] + chi0
    return c["n"] * np.cos(chi)[:, None] + c["m"] * np.sin(chi)[:, None]


def twist_table():
    print("R3/R4  added phase k | twist against transported frame | mean outward field at t = 0, T/2 | cycle mean")
    for beta in (0.2, 0.34, 0.5):
        c = curve(beta)
        e1, e2 = transported(c)
        for k in (1, 0, 2, -1):
            e = seed(c, k)
            a = np.unwrap(np.arctan2((e * e2).sum(1), (e * e1).sum(1)))
            out = [np.trapezoid((seed(c, k, -w) * c["radial"]).sum(1), c["s"]) for w in np.arange(8) * PI / 4]
            print(f"  beta={beta:<5}k={k:+d}  twist={(a[-1]-a[0])/2/PI:+.3f}  {out[0]:+.3f} {out[4]:+.3f}  {np.mean(out):+.3f}")


# --- Seed contents after the plan's divergence projection (section 5, test B) ---
def seed_contents(beta, ratio, k, N=112):
    c = curve(beta, 4001)
    w = ratio * c["b"]
    half = (c["A"] + c["b"] + 4.2 * w) * 1.25
    g = (np.arange(N) + 0.5) / N * 2 * half - half
    h = g[1] - g[0]
    G = np.stack(np.meshgrid(g, g, g, indexing="ij"), -1)
    P, C = G.reshape(-1, 3), c["X"][:-1:8]
    near, dist = np.empty(len(P), int), np.empty(len(P))
    for a in range(0, len(P), 40000):
        Q = P[a : a + 40000]
        d2 = (Q**2).sum(1)[:, None] + (C**2).sum(1)[None] - 2 * Q @ C.T
        j = d2.argmin(1)
        near[a : a + 40000] = 8 * j
        dist[a : a + 40000] = np.sqrt(np.maximum(d2[np.arange(len(Q)), j], 0))
    envelope = np.exp(-(dist**2) / (2 * w * w)).reshape(N, N, N)[..., None]
    near = near.reshape(N, N, N)
    e = seed(c, k)
    E, B = e[near] * envelope, np.cross(c["t"], e)[near] * envelope
    q = np.fft.fftfreq(N, h) * 2 * PI
    KP = np.stack(np.meshgrid(q, q, q, indexing="ij"), -1)  # physical wavenumbers, for counting cycles
    if N % 2 == 0:
        q[N // 2] = 0.0  # the Nyquist derivative of a real field is zero; this keeps the projection real
    K = np.stack(np.meshgrid(q, q, q, indexing="ij"), -1)
    K2 = (K**2).sum(-1)
    K2[K2 == 0] = 1  # only the mean (and, with the Nyquist symbol zeroed, its aliases) has no derivative

    def project(F):
        f = np.fft.fftn(F, axes=(0, 1, 2))
        return f, f - ((f * K).sum(-1) / K2)[..., None] * K

    (fE, tE), (fB, tB) = project(E), project(B)
    power = (abs(tE) ** 2 + abs(tB) ** 2).sum(-1)
    raw = (abs(fE) ** 2 + abs(fB) ** 2).sum()
    cycles = np.sqrt((KP**2).sum(-1)) / 2 / PI  # not K2: zeroing the Nyquist derivative must not lower a mode's frequency
    Et_c = np.fft.ifftn(tE, axes=(0, 1, 2))
    assert abs(Et_c.imag).max() <= 1e-9 * abs(Et_c.real).max(), "projection left an imaginary part"
    Et = Et_c.real
    r = np.hypot(G[..., 0], G[..., 1]) + 1e-30
    R = np.stack([G[..., 0] / r, G[..., 1] / r, 0 * r], -1)
    outward = lambda F: (F * R).sum() / np.sqrt((F**2).sum(-1)).sum()
    print(f"  beta={beta:<5}w/b={ratio:<4}k={k:+d}  energy removed={1-power.sum()/raw:.2f}"
          f"  mean cycles per wavelength={(power*cycles).sum()/power.sum():5.1f}"
          f"  energy below two={power[cycles<2].sum()/power.sum():.3f}"
          f"  net outward field {outward(E):+.2f} -> {outward(Et):+.3f}")


# --- A straight pulse through the plan's medium with its renewal rules (section 4) ---
def pulse(rule, share=1.0, w0=4 * PI, coupling=0.5, life=0.5, groups=4, periods=10, N=48):
    """D = share*E + P. share = 1 is the plan. rule: off, none, reset (kappa), conserve."""
    L, dx = 16, 1 / N
    g = w0**2 * (1 - share) if share < 1 else (coupling * w0) ** 2
    if rule == "off":
        g = 1e-12
    dt = min(0.4 * dx * np.sqrt(share), 0.08 / np.sqrt(w0**2 + g / share))
    dt = life / math.ceil(life / dt)  # whole steps per lifetime, so renewals and samples fall on exact times
    x = np.arange(L * N) * dx
    shape = lambda y: np.exp(-(((y - 4) / 2) ** 2))
    D, B = np.cos(2 * PI * (x - 4)) * shape(x), np.cos(2 * PI * (x + dx / 2 - 4)) * shape(x + dx / 2)
    w = 1 / groups
    p, v = np.zeros((groups, len(x))), np.zeros((groups, len(x)))
    if share < 1:  # begin with the medium already following the slow wave
        p[:] = (1 - share) * D
        v[:] = (1 - share) * 2 * PI * np.sin(2 * PI * (x - 4)) * shape(x)
    age = np.arange(groups) / groups * life
    field = lambda: (D - w * p.sum(0)) / share
    energy = lambda: ((share * field() ** 2 + B**2).sum() / 2 + (w * (v**2 + w0**2 * p**2) / (2 * g)).sum()) * dx
    start, D2, marks, t = energy(), (D**2).sum(), {}, 0.0
    sample_at = {round(T / dt): T for T in (1, 5, 10)}  # sampled after the handovers due at that instant
    for step in range(1, round(periods / dt) + 1):
        for half in (0, 1):
            E = field()
            B = B - dt / 2 * (np.roll(E, -1) - E) / dx
            v += dt / 2 * (g * E - w0**2 * p)
            if half == 0:
                D = D - dt * (B - np.roll(B, 1)) / dx
                p += dt * v
        t += dt
        age += dt
        for j in np.nonzero(age >= life - 1e-9 * dt)[0]:
            age[j] -= life
            if isinstance(rule, float):
                p[j] *= rule
                v[j] *= rule
            elif rule == "conserve":
                # The successor keeps the local energy. The local field alone sets its direction.
                E0 = (D - w * (p.sum(0) - p[j])) / share
                held = share * (E0 - w * p[j] / share) ** 2 / 2 + w * (v[j] ** 2 + w0**2 * p[j] ** 2) / (2 * g)
                a = w * w / (2 * share) + w * w0**2 / (2 * g)
                disc = np.maximum((w * E0) ** 2 - 4 * a * (share * E0**2 / 2 - held), 0)
                p[j] = (w * E0 + np.where(E0 < 0, -1, 1) * np.sqrt(disc)) / (2 * a)
                v[j] = 0
        if step in sample_at:
            marks[sample_at[step]] = energy() / start
    f = abs(np.fft.rfft(D)) ** 2
    cyc = np.arange(len(f)) / L
    return marks, (D**2).sum() / D2, f[(cyc > 0.7) & (cyc < 1.3)].sum() / f.sum()


def pulse_table():
    print("R1/R2  energy left after 1, 5, 10 periods | D squared left | share of D still near the input wavelength")
    rows = [("plan, medium off", dict(rule="off")), ("plan, no renewal", dict(rule="none")),
            ("plan, kappa = 0.5", dict(rule=0.5)), ("plan, kappa = 0", dict(rule=0.0)),
            ("plan, kappa = 0, finer mesh", dict(rule=0.0, N=96)),
            ("plan, kappa = 0, coupling 0.1", dict(rule=0.0, coupling=0.1)),
            ("plan, conserving", dict(rule="conserve"))]
    for s in (0.8, 0.5, 0.35, 0.2):
        for r in (0.0, "conserve"):
            rows.append((f"bare share {s}, {'kappa = 0' if r == 0.0 else r}", dict(rule=r, share=s, w0=8 * PI)))
    for name, kw in rows:
        m, d2, band = pulse(**kw)
        print(f"  {name:32s}" + " ".join(f"{m[T]:9.3f}" for T in (1, 5, 10)) + f"   {d2:8.3f}   {band:.2f}")


def arithmetic():
    print("R6  radius growth in empty space over one period, starting at lambda/(4 pi):", round(np.sqrt(1 + 16 * PI**2), 2))
    h, c, me = 6.62607015e-34, 299792458.0, 9.1093837139e-31
    lam = h / me / c
    print("R6  mean pressure U/(3V) in a sphere of diameter lambda_C:", f"{me*c*c/(3*PI*lam**3/6):.2e} Pa")
    print("R10 group speed / c for a wave at 2 pi / T0, linear medium")
    for w0 in (0.5, 2.0):
        for r in (0.1, 0.5):
            k = lambda w: w * np.sqrt(1 + (r * w0) ** 2 / (w0**2 - w**2))
            sat = 1 + (r * w0) ** 2 / (w0**2 / 2 - 1)
            print(f"  omega0 T0 = {2*w0:g} pi, ratio {r}: {2e-5/(k(1+1e-5)-k(1-1e-5)):.3f}   index {k(1.0):.3f}, fully softened {np.sqrt(sat):.3f}")
    print("R12 uniform mesh, six cells per tube width, box three wavelengths wide, plan's 240 bytes per cell")
    for beta, ratio in ((0.2, 0.2), (0.2, 0.3), (0.34, 0.2), (0.34, 0.3), (0.5, 0.3), (0.5, 0.8)):
        q = curve(beta)
        w = ratio * q["b"]
        for box in (2, 3):
            N = box * 6 / w
            print(f"  beta={beta:<5}w/b={ratio}: cell = 1/{6/w:.0f}, box {box}: {N:.0f} per side, {240*N**3/2**40:.3f} TiB,"
                  f" 256 cells span {256*w/6:.2f}, loop diameter {2*(q['A']+q['b']):.2f}")
    print("R15 upper 95% Wilson limit for 0 of 20:", round(3.8416 / 23.8416, 3), " runs for a limit under 5%:", int(np.ceil(3.8416 * 0.95 / 0.05)))


if __name__ == "__main__":
    twist_table()
    pulse_table()
    arithmetic()
    print("R11 seed after removing its divergence")
    for beta, ratio in ((0.2, 0.3), (0.34, 0.3), (0.5, 0.3), (0.5, 0.8)):
        for k in (1, 0, -1):
            seed_contents(beta, ratio, k)
