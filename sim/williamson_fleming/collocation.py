"""Gauss collocation: what torque_check.Heavy and gpu_stages.Stages share.

Runge-Kutta steps of 0.01 ask for B four times a step, and each time B is found from the momentum afresh. But nothing here
turns more than about six times per T0, so much longer steps are accurate enough. An interval of length H is solved by
collocation at Gauss's points (order 2s for s stages, and no damping at all):

    p_i = p + H sum_j A_ij curl B_j        Pi_i = Pi + H sum_j A_ij R(p_j, B_j)        momentum(G(p_i)) B_i = Pi_i

All three are corrected together, so the inner solve and the steps in time converge at once.
"""
from __future__ import annotations

import math

import numpy as np

from sim.williamson_fleming import full_aether as fa

STAGES = 4
LONGEST = .45       # an interval lasts at most this many turns of the fastest swing the pairs may have, at a solver step of 0.01
SWAY = .2           # and log(1 - q) may change by at most this much in 0.1 T0. Found by comparing strong waves with Runge-Kutta


class Stuck(Exception):
    """The sweeps do not converge, or pass full alignment, over an interval this long."""


def gauss(s):
    """Points, weights and matrix of Gauss's collocation method with s stages on [0, 1]."""
    x, w = np.polynomial.legendre.leggauss(s)
    c, power = (x+1)/2, np.arange(1, s+1)
    return c, w/2, (c[:, None]**power/power)@np.linalg.inv(np.vander(c, s, increasing=True))


def carry(c, t):
    """Matrix from the values of a polynomial at the points c to its values at t."""
    return np.vander(t, len(c), increasing=True)@np.linalg.inv(np.vander(c, len(c), increasing=True))


class Pace:
    """How long an interval may be. The error of an interval H falls as H^8 and that of Runge-Kutta steps dt as dt^4, so H
    goes as the root of dt, and smaller steps show convergence just as they did."""

    def __init__(self, sim):
        self.sim, self.unit, self.rate = sim, math.sqrt(sim.dt), 0.      # the unit is 0.1 for steps of 0.01

    def longest(self, top):
        """For a largest q of `top`. Pairs near full alignment swing faster along the field. Pairs in strong light also
        change how stiff they are as they go, so what the last interval showed of that counts too."""
        sim, q = self.sim, min(max(top, 0.), .9999)
        F = float(fa.stiffness(np.array([q]), sim.law)[0])
        stiff = {"share": 1/(1-q), "barrier": (1+q)/(1-q)**2, "plain": 1.}[sim.law]
        turns = fa.band_top(sim.a)*math.sqrt(stiff/F**sim.beta)
        return self.unit*min(1., 10*LONGEST/turns, (SWAY/max(1.2*self.rate, 1e-9)/.1)**(1/3))

    def parts(self, top, steps):
        return math.ceil(steps*self.sim.dt/self.longest(top)-1e-9)

    def check(self, sway, H):
        """`sway` is the largest change of log(1 - q) between the first and last stage."""
        self.rate = sway/H
        if self.rate*.1*(H/self.unit)**3 > SWAY:
            raise Stuck


def cover(steps, parts, solve, march):
    """Cover `steps` solver steps by solve(steps) in equal parts. One that sticks is halved. When one of a single step
    sticks too, march() takes it by Runge-Kutta."""
    todo = [steps/parts]*parts if steps else []
    while todo:
        m = todo.pop(0)
        try:
            solve(m)
        except Stuck:
            if m > 1:
                todo[:0] = [m/2]*2
            else:
                march(m)


def least(N, y, cut):
    """x with N x = y in the least-squares sense, for a matrix of dot products."""
    d = 1/np.sqrt(np.maximum(np.diag(N), 1e-300))
    e, V = np.linalg.eigh(N*d*d[:, None])
    good = e > cut*e[-1]
    return d*(V[:, good]@((V[:, good].T@(y*d))/e[good]))


def mixed(M, changes):
    """The next change to B as shares of the corrections so far (Anderson). Each earlier change was itself such a mixture.
    M holds the dot products of the corrections."""
    k = len(changes)
    new = np.eye(k+1)[k]
    if k:
        D = np.eye(k, k+1, 1)-np.eye(k, k+1)        # differences between neighbouring corrections
        x = least(D@M[:k+1, :k+1]@D.T, D@M[:k+1, k], 1e-10)
        new = new-x@D
        for a, change in zip(x, changes):
            new[:len(change)] -= a*change
    return new
