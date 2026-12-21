"""Independent checks of the straight, freely moving reference packet."""
import json
import math
import unittest

import numpy as np

from sim.williamson_fleming import pivot_wave as wave


class StraightPacket(unittest.TestCase):
    def test_group_speed_is_the_frequency_derivative(self):
        for spacing in [0., wave.H, wave.H/2]:
            for wavelength in wave.WAVES.values():
                k = math.tau/wavelength
                dt = wave.step(spacing) if spacing else 0.
                _, speed, _, _ = wave.mode(k, spacing, dt)
                eps = 1.e-5*k
                plus = wave.mode(k+eps, spacing, dt)[0]
                minus = wave.mode(k-eps, spacing, dt)[0]
                self.assertAlmostEqual(speed, (plus-minus)/(2*eps), places=8)
        # The axial Yee group speed vanishes at the spatial Nyquist limit.
        self.assertAlmostEqual(wave.mode(math.pi/wave.H, wave.H, wave.step(wave.H))[1], 0.)

    def test_fourier_replay_against_real_space_staggered_steps(self):
        cfg = wave.MEDIUM
        g, w2 = cfg.g_coupling(), cfg.omega0**2
        for wavelength in wave.WAVES.values():
            for factor in (1, 2):
                h = wave.H/factor
                dt = wave.step(h)
                exact = wave.fields(wavelength, factor, cfg.box_length, False)
                E, p, v, pi = exact(0.)
                D = cfg.share*E+p
                for _ in range(97):
                    v += dt/2*(g*E-w2*p)
                    pi -= dt/(2*h)*(E-np.roll(E, 1))
                    D -= dt/h*(np.roll(pi, -1)-pi)
                    p += dt*v
                    E = (D-p)/cfg.share
                    v += dt/2*(g*E-w2*p)
                    pi -= dt/(2*h)*(E-np.roll(E, 1))
                np.testing.assert_allclose([E, p, v, pi], exact(97*dt), rtol=0., atol=1.e-11)

    def test_archive_matches_quadrature_and_central_interval(self):
        data = json.loads(wave.OUT.read_text(encoding="utf8"))
        self.assertEqual(set(data["waves"]), set(wave.WAVES))
        for name, ref in data["waves"].items():
            self.assertEqual(set(ref["runs"]), {"continuum", *map(str, wave.FACTORS)})
            width = ref["span"][1]-ref["span"][0]
            dx = width/wave.BINS
            a, b = [round((s*data["half_width"]-ref["span"][0])/dx) for s in (-1, 1)]
            expected = np.array(ref["times"])
            self.assertGreater(ref["length"]/2, expected[-1]/math.sqrt(wave.MEDIUM.share))
            self.assertEqual(ref["wavelength"], wave.WAVES[name])
            for key, run in ref["runs"].items():
                with self.subTest(wave=name, grid=key):
                    table = np.array(run["rows"])
                    p = np.asarray(run["profiles"])
                    self.assertEqual(table.shape, (len(expected), len(data["columns"])))
                    self.assertEqual(p.shape, (len(expected), wave.BINS))
                    self.assertTrue(np.isfinite(p).all() and (p >= 0).all())
                    self.assertTrue((np.diff(table[:, 2]) > 0).all())
                    self.assertEqual(run["continuum"], key == "continuum")
                    np.testing.assert_allclose(table[:, 0], expected, atol=.501*run["dt"], rtol=0)
                    np.testing.assert_allclose(table[:, 3], 1., atol=2.e-12, rtol=0)
                    np.testing.assert_allclose(p[:, a:b].sum(axis=1), table[:, 1], atol=1.e-7, rtol=0)
                    self.assertLess(table[-1, 1], .0001)
                    self.assertGreater(table[0, 1], .999)
            # Double the continuum quadrature resolution near the crossing.
            at = ref["times"].index(56. if name == "short" else 2.)
            finer = wave.record(ref["wavelength"], ref["span"], ref["length"],
                                expected[[0, at, -1]], 32, continuum=True)
            reference = np.array(ref["runs"]["continuum"]["rows"])
            np.testing.assert_allclose(finer["rows"], reference[[0, at, -1]], rtol=0., atol=1.e-7)
            self.assertAlmostEqual(reference[0, 2], 0., places=8)
            if name == "short":
                self.assertGreater(reference[ref["times"].index(24.)][1], .999)
            last = [abs(ref["runs"][str(i)]["rows"][-1][2]-reference[-1, 2])
                    for i in wave.FACTORS]
            self.assertLess(last[-1], .002*last[0])
            # Unlike the sampled centre, group speed has no discrepancy from
            # rounding the target time. Expect second-order convergence near h=0.
            k = math.tau/ref["wavelength"]
            exact = wave.mode(k)[1]
            error = []
            for factor in (16, 32, 64):
                h = wave.H/factor
                v = wave.mode(k, h, wave.step(h))[1]
                error.append(abs(v-exact))
            np.testing.assert_allclose(np.divide(error[:-1], error[1:]), 4., atol=.25)
