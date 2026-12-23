"""Analytic controls and consistency checks for the published transport runs."""
import base64
import gzip
import json
import math
import unittest

import numpy as np

from sim.williamson_fleming.dipole_view import pack_plane
from sim.williamson_fleming.launch_flux import resolve_launch
from sim.williamson_fleming.trace_energy import Tracers, seed_positions
from sim.williamson_fleming.transport import flux_parts, interpolate
from sim.williamson_fleming.vortex_lab import OUT, transport_data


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

    def test_segment_through_the_axis_is_unresolved(self):
        """Both ends lie outside h/2 but the straight step between them passes inside it."""
        field = np.zeros((16, 16, 16, 4))
        field[..., 3] = 1
        for speed, resolved in (((-.35, 0, 0), 0), ((0, .35, 0), 1)):
            field[..., :3] = speed
            tracer = Tracers(np.array([[.175, self.h/4, 0]]), self.h, .5, 1e-6)
            tracer.step(field, field, 1.)
            self.assertGreater(np.linalg.norm(tracer.pos[0, :2]), self.h/2)
            self.assertTrue(tracer.alive[0])
            self.assertEqual(tracer.summary()["resolved"], resolved)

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

    def test_dipole_plane_records_orientation_and_spin_before_quantization(self):
        p = np.array([[3., 0., 0.], [3., 0., 0.], [0., 0., 0.]])
        v = np.array([[0., 1., 0.], [0., -1., 0.], [0., 1., 0.]])
        decoded = np.frombuffer(pack_plane(p, v), np.int8).reshape(-1, 4)
        np.testing.assert_array_equal(decoded, [[120, 0, 0, 127], [120, 0, 0, -127], [0, 0, 0, 0]])

    def test_published_histories_and_markers(self):
        data = transport_data()
        studies = json.loads((OUT/"neighbours.json").read_text(encoding="utf-8"))
        checks = studies["check"]
        for name in studies["traces"]:
            for suffix in ("", "_late"):
                self.assertIn(f"tracers_{name}{suffix}", data)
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
                if "audit" in record:
                    # Test the actual cell boundary when the field varies below
                    # the interpolation scale of the spherical quadrature.
                    audit = record["audit"]
                    self.assertAlmostEqual(core[0]-core[-1], audit["loss"], delta=1e-7)
                    self.assertAlmostEqual(audit["loss"], audit["outward"], delta=.001)
                    a, b = np.array(audit["face_rates"]).T
                    self.assertTrue(np.all(a>=0) and np.all(b>=0))
                    flow = a-b
                    net = np.sum((flow[:-1]+flow[1:])*.5*np.diff(t))
                    self.assertAlmostEqual(net, audit["outward"], delta=1.e-7)
                else:
                    self.assertAlmostEqual(core[0]-core[-1], integrated, delta=.003)
                if "paths" not in record:
                    self.assertAlmostEqual(t[-1], 640, delta=.003)
                    continue
                raw = gzip.decompress(base64.b64decode(record["paths"]))
                plane = record["plane"]
                fields = np.frombuffer(gzip.decompress(base64.b64decode(plane["blob"])), np.int8)
                fields = fields.reshape(len(rows), plane["side"], plane["side"], 4)
                self.assertTrue(np.any(fields[..., 3] != 0))
                self.assertTrue(np.any(fields[0, ..., :3] != fields[1, ..., :3]))
                markers = np.frombuffer(raw, np.uint8).reshape(len(rows), record["n"], 3)
                counts = (markers[..., 0]<255).sum(axis=1)
                self.assertTrue(np.all(np.diff(counts) <= 0))
                self.assertEqual(counts[-1], record["checks"]["80"][0]["alive"])
                if "bond" in record:
                    case = checks[key.split("_")[1]+"56"]
                    self.assertEqual(case["changes"]["bond"], record["bond"])
                    self.assertEqual(case["changes"]["coupling"], record["coupling"])
                    start = record["start"]//10
                    history = np.asarray(case["history"][start:start+9], dtype=float)
                    np.testing.assert_allclose(rows[::80, 1:3], history[:, 1:3], atol=3e-7)
                    self.assertAlmostEqual(record["audit"]["half_T0_transport"],
                                           case["windows"][start//8]["transport"], delta=1e-7)
                    continue
                name = "plain56" if "plain" in key else "matched56"
                control = np.asarray(data["transport_"+name]["rows"])
                start = record["start"]*2
                np.testing.assert_allclose(rows[::4, :5], control[start:start+161, :5], atol=1e-7)
