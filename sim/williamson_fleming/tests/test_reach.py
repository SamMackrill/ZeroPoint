"""Independent checks on the longer-range mass calculation."""
import json
import math
import unittest

import numpy as np

from sim.williamson_fleming import reach as r


def integral_estimate(fraction, central, panels):
    """Repeat the calculation with no tangent equation and no integration by parts.

    Integrate the two pieces of the original integral equation by trapezoids.
    Their current endpoint contributions cancel when forming the next b.
    Differentiate the resulting arrays at fixed physical momenta.
    """
    t = np.linspace(-10., math.log(r.chime.PLANCK/r.HEAVY), panels+1)
    step = t[1]-t[0]
    c = (np.interp(t+math.log(r.HEAVY), *r.electric_table()) if fraction == "electric"
         else np.full_like(t, fraction))
    inv = np.exp(-2*t)
    decay = math.exp(-2*step)

    def profile(start):
        b = np.empty_like(t)
        b[0], a = start, 0.
        g = start/(1+start**2*inv[0])
        for i in range(1, len(t)):
            b[i] = b[i-1] + (c[i]*decay-c[i-1])*(a+step*g)/4
            previous, g = g, b[i]/(1+b[i]**2*inv[i])
            a = decay*(a+step*previous)+step*g
        return b, b[-1]-c[-1]*a/4

    b, source = profile(central)
    plus, high = profile(central+1e-5)
    minus, low = profile(central-1e-5)
    vertex = source*(plus-minus)/(high-low)
    weight = (1+inv*b*b)**-2
    num = np.trapezoid(weight*b**3*vertex, t)
    den = np.trapezoid(weight*(b*b-np.gradient(b*b, t)/8), t)
    return 2*r.HEAVY*math.sqrt(num/den)


class LongerRangeTests(unittest.TestCase):
    def test_local_limit_and_tiny_excess_from_exact_gap(self):
        for mass in (r.ELECTRON, r.HEAVY):
            for row in r.solve(mass, 0):
                scale = (row.cutoff/mass)**2
                lost = math.log1p(scale)/scale
                self.assertAlmostEqual(row.scalar/mass, 2., places=7)
                self.assertEqual(row.critical, 1.)
                self.assertAlmostEqual(row.excess/(lost/(1-lost)), 1, delta=2e-6)

    def test_leading_power_integral_and_large_cutoff(self):
        # Hashimoto (18)-(20). The local and infinite-cutoff limits do not commute.
        t = np.linspace(0., math.log(r.chime.PLANCK/r.HEAVY), 80001)
        for c in (0., .01, .15, .5, 1.):
            b = np.exp((math.sqrt(1-c)-1)*t)
            direct = 2*math.sqrt(np.trapezoid(b**4, t)/np.trapezoid(b*b, t))
            self.assertAlmostEqual(r.leading(c, t[-1]), direct, places=6)
        self.assertAlmostEqual(r.leading(.1, 1000), math.sqrt(2))
        self.assertEqual(r.leading(0, 1000), 2.)

    def test_response_against_integral_equation_and_finite_differences(self):
        for c in ("electric", .2, 1.):
            q = r.solve(r.HEAVY, c)[-1]
            coarse = integral_estimate(c, q.central, 6000)
            fine = integral_estimate(c, q.central, 12000)
            self.assertAlmostEqual(fine, q.scalar, delta=.01)
            self.assertLess(abs(fine-q.scalar), .35*abs(coarse-q.scalar))

    def test_resolution_and_critical_line(self):
        for c in ("electric", .2, .99, 1.):
            for mass in (r.ELECTRON, r.HEAVY):
                q = r.solve(mass, c)[-1]
                finer = r.solve(mass, c, step=.01, infrared=-12., intervals=4096)[-1]
                self.assertAlmostEqual(q.scalar/finer.scalar, 1, delta=1e-7)
                self.assertAlmostEqual(q.excess/finer.excess, 1, delta=2e-6)
                if c != "electric":
                    self.assertAlmostEqual(q.critical, (1+math.sqrt(1-c))**2/4)
                self.assertGreater(q.source, 0)
        for c in (-.01, 1.0001, float("nan")):
            with self.assertRaises(ValueError):
                r.solve(r.HEAVY, c)

    def test_archive_and_input_units(self):
        data = json.loads(r.OUT.read_text(encoding="utf-8"))
        r.check(data)
        self.assertAlmostEqual(1000*r.ELECTRON, r.strength.MEV, places=5)
        self.assertAlmostEqual(data["electric"]["scalar"][-1], 319.6082, places=3)
        self.assertAlmostEqual(data["electric"]["excess"][-1]*1e43, 1.98247, places=4)
        self.assertTrue(all(row["scalar"][-1] > r.SET["atlas"][0] for row in data["fixed"]))
        data["fixed"][2]["scalar"][1] = float("nan")
        with self.assertRaises(ValueError):
            r.check(data)
