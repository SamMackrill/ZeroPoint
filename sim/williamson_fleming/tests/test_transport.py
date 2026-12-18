"""Analytic controls and consistency checks for the published transport runs."""
import base64
import gzip
import math
import unittest

import numpy as np

from sim.williamson_fleming.launch_flux import resolve_launch
from sim.williamson_fleming.trace_energy import Tracers, seed_positions
from sim.williamson_fleming.transport import flux_parts, interpolate
from sim.williamson_fleming.vortex_lab import transport_data


class TransportTests(unittest.TestCase):
    def setUp(self):
        self.h = 0.1
        axis = (np.arange(16)-7.5)*self.h
        self.xyz = np.stack(np.meshgrid(axis, axis, axis, indexing="ij"), axis=-1)
        self.mask = np.linalg.norm(self.xyz, axis=-1) < 0.5
        self.energy = self.mask.sum()*self.h**3

    def parts(self, S):
        return flux_parts(S, self.h, 0.5, self.xyz, self.mask, self.energy, 1.)

    def test_radial_flux_and_inward_sign(self):
        # F = r has normal speed R everywhere on the sphere.
        expected = 4*math.pi*0.5**3
        np.testing.assert_allclose(self.parts(self.xyz), [expected, 0, 0, 0], atol=1e-12)
        np.testing.assert_allclose(self.parts(-self.xyz), [0, expected, 0, 0], atol=1e-12)

    def test_counter_rotation_survives_zero_net_flux(self):
        x, y, z = self.xyz.transpose(3, 0, 1, 2)
        spin = np.stack([-y, x, 0*z], axis=-1)*math.tau
        np.testing.assert_allclose(self.parts(spin), [0, 0, 1, 0], atol=1e-12)
        np.testing.assert_allclose(self.parts(spin*np.sign(z[..., None])), [0, 0, .5, .5], atol=1e-12)

    def test_midpoint_follows_a_full_turn_and_stops_at_exit(self):
        x, y, z = self.xyz.transpose(3, 0, 1, 2)
        field = np.stack([-y, x, 0*z, np.ones_like(x)], axis=-1)
        tracer = Tracers(np.array([[.3, 0, 0]]), self.h, .5, 1e-6)
        for _ in range(256):
            tracer.step(field, field, math.tau/256)
        self.assertAlmostEqual(tracer.turns[0], 1, delta=.0002)
        field[..., :3] = [1., 0, 0]
        tracer.step(field, field, .25)
        self.assertEqual(tracer.exited, 1)
        self.assertEqual(tracer.packed(), bytes([255]*3))
        self.assertIsNone(tracer.summary()["median_abs_turns"])

    def test_low_signal_and_outside_volume(self):
        starts = seed_positions(self.mask.astype(float), self.h, .5, 20)
        self.assertTrue(np.all(np.linalg.norm(starts, axis=1)<.5))
        tracer = Tracers(starts, self.h, .5, 1e-5)
        empty = np.zeros((16, 16, 16, 4))
        tracer.step(empty, empty, .04)
        self.assertFalse(tracer.alive.any())
        self.assertEqual(tracer.exited, 0)
        with self.assertRaises(ValueError):
            interpolate(empty, np.array([[3., 0, 0]]), self.h)

    def test_launch_bin_means_include_release_half_interval(self):
        rows = [[i*.5]+[0.]*8 for i in range(4)]
        ts = np.arange(0, 1.4, .1)
        resolve_launch(rows, np.column_stack([ts, ts, ts*2]))
        np.testing.assert_allclose(np.array(rows)[:, 5:7], [[.125, .25], [.5, 1.], [1., 2.], [0., 0.]])

    def test_published_histories_and_markers(self):
        data = transport_data()
        for key, record in data.items():
            with self.subTest(run=key):
                rows = np.asarray(record["rows"])
                t, core, total, em, _, out, inward, ccw, cw = rows.T
                self.assertTrue(np.isfinite(rows).all())
                self.assertTrue(np.all(np.diff(t)>0))
                self.assertTrue(np.all((total >= core) & (core >= em) & (em >= 0)))
                self.assertGreaterEqual(min(out.min(), inward.min(), ccw.min(), cw.min()), 0.)
                net = out-inward
                integrated = np.sum((net[1:]+net[:-1]) * np.diff(t) / 2)
                self.assertAlmostEqual(core[0]-core[-1], integrated, delta=.003)
                if "paths" not in record:
                    self.assertAlmostEqual(t[-1], 640, delta=.003)
                    continue
                raw = gzip.decompress(base64.b64decode(record["paths"]))
                markers = np.frombuffer(raw, np.uint8).reshape(len(rows), record["n"], 3)
                counts = (markers[..., 0]<255).sum(axis=1)
                self.assertTrue(np.all(np.diff(counts) <= 0))
                self.assertEqual(counts[-1], record["checks"]["80"][0]["alive"])
                name = "plain56" if "plain" in key else "matched56"
                control = np.asarray(data["transport_"+name]["rows"])
                start = record["start"]*2
                np.testing.assert_allclose(rows[::4, :5], control[start:start+161, :5], atol=1e-7)
