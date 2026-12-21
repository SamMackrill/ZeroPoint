"""An unbound control for slow motion in the pivot lab.

A one-dimensional, right-going, linear longitudinal packet has no winding
axis. Compare exact evolution of the staggered lower branch to continuum
dispersion at the same physical wavelengths. All Fourier modes evolve
independently, so no integration loop or fitted frequency is needed.
"""
from __future__ import annotations

import math

import numpy as np

from sim.williamson_fleming import collisions as c

OUT = c.OUT.with_name("pivot_wave.json")
MEDIUM = c.MEDIA["linear"]
H = MEDIUM.box_length/192
WIDTH = .24
WAVES = {"short": 3*H, "long": .25}
FACTORS = (1, 2, 4, 8, 16, 32)
TIMES = np.linspace(0., 24., 49)
BINS = 192


def step(h):
    """Use the same step restriction as the three-dimensional runs."""
    s, g = MEDIUM.share, MEDIUM.g_coupling()
    return min(.30*h*math.sqrt(s/3), .09/math.sqrt(MEDIUM.omega0**2+g/s),
               MEDIUM.lifetime/40)


def mode(k, h=0., dt=0.):
    """Frequency, group velocity and staggered symbols of the lower branch.

    h = dt = 0 gives the continuum dispersion. k is a positive angular
    wavenumber. Use the smaller quadratic root without cancellation.
    """
    s, g, w2 = MEDIUM.share, MEDIUM.g_coupling(), MEDIUM.omega0**2
    q = 2*np.sin(k*h/2)/h if h else k
    a = q*q+s*w2+g
    f = np.sqrt(2*q*q*w2/(a+np.sqrt(a*a-4*s*q*q*w2)))
    omega = 2*np.arcsin(dt*f/2)/dt if dt else f
    v = q*np.cos(k*h/2)/(f*(s+g*w2/(w2-f*f)**2)*np.cos(omega*dt/2))
    return omega, v, q, f


def fields(wavelength, factor, length, continuum=False):
    """Prepare the same Gaussian polarisation spectrum at each resolution.

    Return a function of time giving real E, p, v on edges and Pi at
    vertices. For continuum quadrature all components are sampled at
    vertices, with h setting the quadrature spacing only. The DC and
    Nyquist modes are excluded.
    """
    h = H/factor
    n = round(length/h)
    dt = 0. if continuum else step(h)
    k = math.tau*np.fft.rfftfreq(n, h)[1:-1]
    omega, _, q, f = mode(k, 0. if continuum else h, dt)
    envelope = np.exp(-.5*(WIDTH*(k-math.tau/wavelength))**2)
    # Origin at the centre. Yee edges are half a cell to the right.
    shift = 1. if continuum else np.exp(.5j*k*h)
    p = envelope*shift/h
    p[::2] *= -1
    E = p*(MEDIUM.omega0**2-f*f)/MEDIUM.g_coupling()
    # A kick-drift-kick state stores the mean of adjacent half-step
    # momenta. Their amplitudes carry the following cosine factor.
    half = np.cos(omega*dt/2)
    v = -1j*f*half*p
    pi = (q/f)*half*E/shift
    amplitudes = np.array([E, p, v, pi])
    transformed = np.zeros((4, n//2+1), dtype=complex)

    def evaluate(t):
        transformed[:, 1:-1] = amplitudes*np.exp(-1j*omega*t)
        return np.fft.irfft(transformed, n=n, axis=-1)

    return evaluate


def record(wavelength, span, length, times, factor, continuum=False):
    h = H/factor
    dt = 0. if continuum else step(h)
    _, speed, _, _ = mode(math.tau/wavelength, 0. if continuum else h, dt)
    at = fields(wavelength, factor, length, continuum)
    n = round(length/h)
    x = (np.arange(n)+(0. if continuum else .5)-n/2)*h
    # The continuum quadrature integrates pairs of intervals with Simpson's
    # rule. All measurement boundaries and bin edges coincide with pair edges.
    spacing = 2*h if continuum else h
    origin = round(length/(2*spacing))
    inner = slice(origin-round(c.LIMIT/spacing), origin+round(c.LIMIT/spacing))
    view = slice(*(origin+round(q/spacing) for q in span))
    rows, profiles = [], []
    for target in times:
        t = round(target/dt)*dt if dt else target
        E, p, v, pi = at(t)
        density = .5*(MEDIUM.share*E**2+(v**2+MEDIUM.omega0**2*p**2)/MEDIUM.g_coupling())
        if continuum:
            density += .5*pi**2
            centre = (density*x).sum()/density.sum()
            even = density[::2]
            u = h/3*(even+4*density[1::2]+np.roll(even, -1))
        else:
            # The vertex energy is shared equally by its two adjacent cells.
            u = h*(density+.25*(pi**2+np.roll(pi, -1)**2))
            centre = (u*x).sum()/u.sum()
        total = u.sum()
        if not rows:
            launch = total
        rows.append([t, u[inner].sum()/launch, centre, total/launch])
        profiles.append(u[view].reshape(BINS, -1).sum(axis=1)/launch)
    return dict(h=h, dt=dt, continuum=continuum, group_speed=float(speed),
                rows=np.asarray(rows).round(12).tolist(), profiles=np.asarray(profiles).round(8).tolist())


def controls():
    waves = {}
    for name, wavelength in WAVES.items():
        # Same physical bins in all refinements, with enough room for travel.
        short = name == "short"
        span = (-2.16, 6.48 if short else 23.76)
        # Put the nearest periodic boundary beyond even the bare wavefront.
        length = (96 if short else 20)*MEDIUM.box_length
        times = np.r_[TIMES, np.arange(26., 129., 2.)] if short else TIMES
        args = wavelength, span, length, times
        runs = {str(factor): record(*args, factor) for factor in FACTORS}
        runs["continuum"] = record(*args, 16, True)
        waves[name] = dict(wavelength=wavelength, span=span, length=length,
                           times=times.tolist(), runs=runs)
    return dict(columns=("t", "region", "centroid", "total"), half_width=c.LIMIT,
                width=WIDTH, waves=waves)


if __name__ == "__main__":
    OUT.parent.mkdir(exist_ok=True)
    c.save(OUT, controls())
