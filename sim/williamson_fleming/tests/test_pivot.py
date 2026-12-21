"""Independent controls for Williamson's pivot and the optional material coupling."""
from contextlib import redirect_stderr, redirect_stdout
from dataclasses import replace
import io
import json
import math
import os
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import numpy as np
import torch

from sim.williamson_fleming import collisions as c, pivot as p, pivot_modes as modes, pivot_paths as late
from sim.williamson_fleming import pivot_escape as extended, pivot_return as r
from sim.williamson_fleming.gpu_backend import gpu_available
from sim.williamson_fleming.solver_3d import (
    _edges_to_centres, _faces_to_centres, _yee_curl_B, _yee_curl_E, _yee_div_B, _yee_div_E,
    _yee_grad_vertex, run_3d_simulation,
)


def small(medium="soft"):
    return replace(p.Trial(medium).config(True), n=20, periods=.24)


def last_state(cfg, **kwargs):
    state = {}

    def read(t, fields):
        state.update(t=t, E=np.stack(fields.E), B=np.stack(fields.B),
                     Pi=fields.Pi.numpy().copy() if fields.Pi is not None else None)

    run = run_3d_simulation(cfg, on_yee=read, sample_times=[cfg.periods], **kwargs)
    return state, run


class PivotEquations(unittest.TestCase):
    def test_both_free_scalar_sectors_remain_unforced(self):
        # Eq. 3 of Williamson, Benn and Rudolph. The magnetic analogue
        # would be driven by -div B. Check it on the dual Yee grid.
        rng = np.random.default_rng(18)
        xyz = torch.from_numpy(rng.normal(size=(3, 9, 9, 9)))
        for curl, div in ((_yee_curl_E, _yee_div_B), (_yee_curl_B, _yee_div_E)):
            self.assertLess(float(div(*curl(*xyz, 2.), 2.).abs().max()), 2.e-14)
        for same in (True, False):
            cfg = replace(small("vacuum"), same_helicity=same, periods=1.5)
            samples = []

            def check(t, fields):
                samples.append(t)
                for div, vector in ((_yee_div_B, fields.B), (_yee_div_E, fields.E)):
                    self.assertLess(float(div(*vector, cfg.n/cfg.box_length).abs().max()), 1.e-11)
                self.assertLess(float(fields.Pi.abs().max()), 1.e-12)

            times = np.linspace(0., cfg.periods, 25)
            p.evolve(cfg, times, check, step_scale=.5)
            self.assertEqual(len(samples), len(times))

    def test_discrete_exchange_cancels_and_current_is_orthogonal(self):
        rng = np.random.default_rng(27)
        grid = torch.from_numpy(rng.normal(size=(7, 6, 6, 6)))
        x, y, z, a, b, d, pi = grid
        power = sum(e*g for e, g in zip((x, y, z), _yee_grad_vertex(pi, 3.)))
        power += pi*_yee_div_E(x, y, z, 3.)
        self.assertAlmostEqual(float(power.sum()), 0., places=11)
        E = np.stack((x, y, z), axis=-1)
        B = np.stack((a, b, d), axis=-1)
        pe = pi.numpy()[..., None]*E
        cross = np.cross(E, B)
        np.testing.assert_allclose((pe*cross).sum(-1), 0, atol=1.e-14)
        e2, b2, p2 = (E*E).sum(-1), (B*B).sum(-1), pi.numpy()**2
        u = .5*(e2+b2+p2)
        # The scalar and pseudoscalar constraints of the seven-field model.
        np.testing.assert_allclose(u*u-((cross+pe)**2).sum(-1),
                                   .25*(e2-b2-p2)**2+(E*B).sum(-1)**2, atol=5.e-14)

    def test_single_fourier_mode_and_transverse_independence(self):
        cfg = replace(small("vacuum"), periods=1.)
        baseline, run = last_state(cfg)
        self.assertLess(abs(baseline["Pi"]).max(), 1.e-13)
        phase = np.arange(cfg.n)*2*math.pi/cfg.n
        seed = np.broadcast_to(np.cos(phase), (cfg.n,)*3).copy()
        results = []
        for sign in (-1, 1):
            measured, d = last_state(cfg, initial_pivot=sign*seed)
            # Exact discrete dispersion of the symmetric velocity-Verlet update.
            kh = 2*math.sin(math.pi/cfg.n)/d["h"]
            theta = 2*math.asin(.5*kh*d["dt"])
            np.testing.assert_allclose(measured["Pi"], sign*seed*math.cos(theta*d["n_steps"]),
                                       rtol=0., atol=1.e-13)
            np.testing.assert_allclose(measured["B"], baseline["B"], atol=1.e-13)
            results.append(measured)
        np.testing.assert_allclose(results[0]["E"]+results[1]["E"], 2*baseline["E"], atol=1.e-13)
        self.assertFalse(run["material_pivot"])

    def test_pivot_rate_and_native_sampling_on_both_clocks(self):
        cfg = small()
        _, reference = last_state(cfg, material_pivot=True)
        dt = reference["dt"]
        native, regular = [], []
        def capture(t, y):
            native.append((t, y.Pi.numpy().copy(), _yee_div_E(*y.E, cfg.n/cfg.box_length).numpy()))
        # Some steps are on the detector clock and others are independent.
        times = np.arange(0, reference["n_steps"])*dt
        result = run_3d_simulation(cfg, material_pivot=True, on_yee=capture, sample_times=times)
        self.assertEqual(result["time_series"], reference["time_series"])
        np.testing.assert_allclose([a[0] for a in native], times, atol=1.e-13)
        for (_, a, da), (_, b, db) in zip(native, native[1:]):
            np.testing.assert_allclose((b-a)/dt, -.5*(da+db), atol=1.e-12)
        measured = run_3d_simulation(cfg, material_pivot=True,
                                     on_sample=lambda s, y: regular.append((s.t, y.Pi.numpy().copy())),
                                     sample_times=times[:3])
        self.assertTrue(measured["material_pivot"])
        self.assertEqual(len(regular), 3)
        for (t, pi), (s, truth, _) in zip(regular, native):
            self.assertEqual(t, s)
            np.testing.assert_array_equal(pi, truth)

    def test_two_longitudinal_branches_of_the_linear_material(self):
        cfg = replace(small("linear"), periods=.75)
        phase = np.arange(cfg.n)*math.tau/cfg.n
        mode = 2
        seed = np.broadcast_to(np.cos(mode*phase), (cfg.n,)*3).copy()
        samples = []
        run = run_3d_simulation(cfg, material_pivot=True, initial_pivot=seed,
                                native_only=True, sample_times=np.arange(0., .75, .05),
                                on_yee=lambda t, y: samples.append((t, y.Pi.numpy().copy())))
        # The transverse launch drops out of the pivot. The two squared
        # eigenfrequencies are roots of (k² - s w²)(w0² - w²) = g w².
        k2 = (2*math.sin(math.pi*mode/cfg.n)/run["h"])**2
        s, w2 = cfg.share, cfg.omega0**2
        a = k2+s*w2+cfg.g_coupling()
        split = math.sqrt(a*a-4*s*k2*w2)
        lo, hi = (a-split)/(2*s), (a+split)/(2*s)
        high = (k2/s-lo)/(hi-lo)
        theta = 2*np.arcsin(np.sqrt([lo, hi])*run["dt"]/2)
        for t, actual in samples:
            n = round(t/run["dt"])
            amplitude = np.dot([1-high, high], np.cos(n*theta))
            np.testing.assert_allclose(actual, amplitude*seed, atol=2.e-12, rtol=0)

    def test_homogeneous_linear_control_and_nonlinear_generation(self):
        linear, _ = last_state(small("linear"), material_pivot=True)
        self.assertLess(abs(linear["Pi"]).max(), 1.e-13)
        off, old = last_state(small())
        self.assertIsNone(off["Pi"])
        self.assertEqual(old["U_pi_end_ratio"], 0.)
        on, run = last_state(small(), material_pivot=True)
        self.assertGreater(run["U_pi_end_ratio"], 1.e-5)
        self.assertGreater(abs(on["Pi"]).max(), .01)
        self.assertLess(run["delta_U"], .001)
        self.assertAlmostEqual(on["Pi"].sum(), 0., places=11)
        rev, _ = last_state(replace(small(), field_flip=True), material_pivot=True)
        np.testing.assert_allclose(on["Pi"], -rev["Pi"], atol=1.e-13)

    def test_native_energy_crops_and_analytic_planar_slices(self):
        cfg = small()
        core = slice(4, 16)
        def read(t, y):
            E, B, rho = p.local_fields(y, core)
            self.assertEqual(E.shape, (12, 12, 12, 3))
            self.assertEqual(B.shape, E.shape)
            self.assertEqual(rho.shape, (13,)*3)
            np.testing.assert_allclose(rho, _yee_div_E(*y.E, 1.)[4:17, 4:17, 4:17])
        run_3d_simulation(cfg, material_pivot=True, on_yee=read, sample_times=[.1])
        x, y, z = np.indices((7,)*3)-3
        np.testing.assert_array_equal(p.cells(x), x[:-1, :-1, :-1]+.5)
        np.testing.assert_array_equal(p.plane(x+2*y+3*z, "xz"), (x+3*z)[::-1, 3, :])
        np.testing.assert_array_equal(p.plane(x+2*y+3*z, "xy"), (x+2*y)[:, :, 3].T[::-1])

    def test_material_mode_and_clock_guards(self):
        with self.assertRaises(ValueError):
            run_3d_simulation(small("vacuum"), material_pivot=True)
        with self.assertRaises(ValueError):
            run_3d_simulation(small(), initial_pivot=np.zeros((20,)*3))
        for seed in [np.zeros((3, 3)), np.full((20,)*3, np.nan)]:
            with self.assertRaises(ValueError):
                run_3d_simulation(small("vacuum"), initial_pivot=seed)
        for scale in [0., 1.01, float("nan")]:
            with self.assertRaises(ValueError):
                run_3d_simulation(small(), step_scale=scale)
        with self.assertRaises(ValueError):
            run_3d_simulation(small(), native_only=True)

    def test_native_only_still_audits_last_step_when_last_sample_is_earlier(self):
        cfg = replace(small(), absorber_width=.81)
        def observe(native_only, times):
            states = []
            out = run_3d_simulation(cfg, material_pivot=True, native_only=native_only,
                                    sample_times=times, on_yee=lambda t, y: states.append((t, y.Pi.clone())))
            return out, states
        for times in ([0., .1], [.07, cfg.periods]):
            ref, truth = observe(False, times)
            out, states = observe(True, times)
            self.assertNotIn("detector", out)
            self.assertEqual(len(states), len(times))
            for (t, y), (x, z) in zip(states, truth):
                self.assertEqual(t, x)
                self.assertTrue(torch.equal(y, z))
            for k in ["U_end_ratio", "U_pi_end_ratio", "U_absorbed_ratio", "delta_U", "n_steps"]:
                self.assertEqual(out[k], ref[k])

    @unittest.skipUnless(gpu_available("float64"), "OpenCL FP64 required")
    def test_cpu_and_opencl_evolve_pivot_with_dipoles_and_absorber(self):
        cfg = replace(small(), absorber_width=.81)
        with patch.dict(os.environ, WF_DEVICE="cpu"):
            cpu, ref = last_state(cfg, material_pivot=True, initial_pivot=p.supplied_scalar(cfg))
        with patch.dict(os.environ, WF_DEVICE="gpu"):
            gpu, run = last_state(cfg, material_pivot=True, initial_pivot=p.supplied_scalar(cfg))
        for key in ("E", "B", "Pi"):
            np.testing.assert_allclose(gpu[key], cpu[key], atol=2.e-12, rtol=0)
        self.assertGreater(ref["U_absorbed_ratio"], 0.)
        for key in ("U_absorbed_ratio", "U_end_ratio", "U_pi_end_ratio", "delta_U"):
            self.assertAlmostEqual(run[key], ref[key], places=11)


class LocalGridChecks(unittest.TestCase):
    def test_larger_domain_preserves_launch_spacing_and_crop(self):
        base = extended.trials((128,))
        wide = extended.trials((128,), wider=True)
        for (key, a, on), (other, b, enabled) in zip(base, wide, strict=True):
            self.assertEqual((key, on), (other, enabled))
            self.assertEqual(b, replace(a, n=192, box_length=6.48))
            self.assertAlmostEqual(a.box_length/a.n, b.box_length/b.n)
            for cfg in (a, b):
                s = c.region(cfg)
                self.assertEqual((s.stop-s.start, s.stop+s.start), (64, cfg.n))

    def test_extra_runs_are_isolated_and_reusable(self):
        # Exercise the real solver with a short schedule, including two bands.
        with (tempfile.TemporaryDirectory() as cache, redirect_stdout(io.StringIO()) as log,
              patch.object(extended, "CACHE", Path(cache)),
              patch.object(extended, "OUT", Path(cache)/"published.json"),
              patch.object(extended, "TIMES", np.array([.03125, .0625])),
              patch.object(extended, "ENDS", (.03125, .0625)),
              patch.object(modes, "TIMES", np.array([.046875, .0546875, .0625]))):
            extended.OUT.write_bytes(b"published")
            for option, stem, n in (("--probe-grid", "probe_40", 40), ("--wider-grid", "wider_40", 60)):
                args = [option, "40", "--only", "40_on_same"]
                extended.main(args)
                path = Path(cache)/stem/"40_on_same.json"
                raw = path.read_bytes()
                run = json.loads(raw)
                self.assertEqual(run["config"]["n"], n)
                self.assertTrue(run["enabled"])
                t, outer, inner, low, high, magnetic = list(extended.probe_table(run))[-1]
                last = run["rows"][-1]
                self.assertEqual((t, outer, inner), (last[0], last[1], last[7]))
                v = np.array(run["spectrum"][-1])
                w = np.diff(v[:, 0])
                mean = np.average((v[1:]+v[:-1])/2, axis=0, weights=w)
                np.testing.assert_allclose([low+high, high, magnetic], mean[[1, 2, 7]])
                with patch.object(extended, "measure", side_effect=AssertionError):
                    extended.main(args+["--reuse"])
                self.assertEqual(path.read_bytes(), raw)
            self.assertIn("K_long", log.getvalue())
            self.assertEqual(extended.OUT.read_bytes(), b"published")
            self.assertEqual(len(list(Path(cache).rglob("*_same.json"))), 2)

    def test_reject_ambiguous_or_misaligned_probes(self):
        for args in (["--probe-grid", "32"], ["--wider-grid", "177"],
                     ["--probe-grid", "224", "--wider-grid", "128"],
                     ["--probe-grid", "224", "--only", "192_on_same"]):
            with self.subTest(args=args), redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                extended.main(args)


class DirectionProbe(unittest.TestCase):
    def test_current_turns_with_no_orbit_and_rejects_aliases(self):
        phase = np.linspace(0., 4*math.pi, late.STEPS+1)
        points = np.column_stack((np.cos(phase), np.sin(phase), np.zeros_like(phase)))
        velocity = np.stack([points, points[:, [1, 0, 2]], points*.004, points, points], axis=1)
        velocity[15, 3] *= -1.
        clearance, turns = late.winding(velocity[..., :2], True)
        self.assertEqual((clearance >= .01).tolist(), [True, True, False, False, True])
        np.testing.assert_allclose(turns[-1, :2], [2., -2.])
        # Both endpoints pass the speed cutoff but the connecting chord does not.
        velocity = np.array([[[.011, 0., 0.]], [[.003, .011, 0.]]])
        clearance, _ = late.winding(velocity[..., :2], True)
        self.assertLess(clearance[0], .01)

    def test_known_twist_and_turn_in_each_plane(self):
        # Construct an exactly locked 2:1 pair, then keep the endpoints
        # and change only the intervening phase in a second marker.
        a = np.linspace(0, math.tau, late.STEPS+1)[:, None]
        for plane, (i, j) in late.PLANES.items():
            v = np.zeros((len(a), 5, 3))
            v[..., i], v[..., j] = np.cos(2*a), np.sin(2*a)
            normal = np.eye(3)[(j+1) % 3]
            phase = np.hstack((a, a+.6*np.sin(a), -a, 0*a, a))
            e = normal*np.cos(phase[..., None])+np.cross(v, normal)*np.sin(phase[..., None])
            e[:, 3] = v[:, 3]    # No transverse electric component.
            twist = late.electric_twist(v, e)
            np.testing.assert_allclose(twist[1][-1, :3], [1, 1, -1])
            self.assertFalse(twist[0][3])
            pos = .1*np.cross(v, normal)
            pos[:, 1] = pos[0, 1]   # Current direction alone turns twice here.
            group = SimpleNamespace(h=.04, positions=pos, alive=np.array([True]*4+[False]))
            stats, ex = late.projection(pos, v, twist, group, (i, j))
            result = stats["direction"][1]
            self.assertEqual(result["resolved"], 4, plane)
            self.assertEqual(result["in_band"], 4)
            self.assertEqual(result["both"], 3)
            self.assertEqual(result["twist_resolved"], 3)
            self.assertEqual(result["paired"], 3)
            self.assertEqual(result["locked"], 2)
            self.assertLess(ex["marker"], 4)


class SpatialModes(unittest.TestCase):
    def test_gradient_projection_separates_a_known_curl_and_ignores_the_boundary(self):
        rng = np.random.default_rng(54)
        shape = (16,)*3
        sl, interior = slice(2, 14), slice(3, 14)
        phi = torch.zeros(shape, dtype=torch.float64)
        phi[interior, interior, interior] = torch.from_numpy(rng.normal(size=(11,)*3))
        grad = torch.stack(_yee_grad_vertex(phi, 2.))
        curl = torch.stack(_yee_curl_B(*torch.from_numpy(rng.normal(size=(3, *shape))), 2.))
        expected = float(grad.square().sum())*.5**3/2
        for vector, truth in ((grad, expected), (curl, 0.), (grad+curl, expected),
                              (torch.ones_like(curl), 0.)):
            self.assertAlmostEqual(modes.gradient_energy(vector, sl, .5, 1.), truth, places=10)
        pair = torch.stack([grad+curl, curl], dim=1)
        self.assertAlmostEqual(modes.gradient_energy(pair, sl, .5, 1.), expected/2, places=10)
        for faces, average in ((False, _edges_to_centres), (True, _faces_to_centres)):
            direct = average(*curl.square())[sl, sl, sl].sum()
            energy = modes.vector_energy(curl, sl, .5, .9, faces=faces)
            self.assertAlmostEqual(energy, float(direct)*.5**3*.9/2, places=10)

    def test_parseval_on_staggered_edges_and_groups(self):
        rng = np.random.default_rng(7)
        a = torch.from_numpy(rng.normal(size=(3, 2, 28, 28, 28)))
        s = slice(2, 26)
        expected = _edges_to_centres(*(v.square().mean(0) for v in a))[s, s, s]
        total, short, grid = modes.kinetic(a, s, .09, 1.5)
        self.assertAlmostEqual(total, float(expected.sum())*.09**3/3, places=12)
        self.assertTrue(0 < min(short, grid) < max(short, grid) < total)

    def test_known_wavelengths_on_vertex_and_midpoint_axes(self):
        n = 24
        q = torch.arange(n+1, dtype=torch.float64)
        sl = slice(0, n)
        for axis in range(3):
            for k, fractions in ((0, [0, 0]), (17, [0, 1]), (18, [1, 1])):
                v = torch.zeros((3, 1, n+1, n+1, n+1), dtype=torch.float64)
                v[axis, 0] = torch.cos(math.pi*k*(q+(.5 if axis == 2 else 0.))/n)
                total, short, grid = modes.kinetic(v, sl, .09, 1.)
                np.testing.assert_allclose([short/total, grid/total], fractions, atol=1.e-14)



class LocalPeriod(unittest.TestCase):
    def test_known_clock_and_unseen_phase_reversal(self):
        # Include clock jitter like selection of the nearest solver step.
        t = r.TIMES+np.random.default_rng(8).uniform(-.001, .001, len(r.TIMES))
        phi = 2*math.pi*5.125*t
        y = np.column_stack((np.sin(phi), np.cos(phi), np.sin(phi)*.75))
        reverse = y.copy()
        reverse[r.SPLIT:] *= -1
        results = []
        for fields in (y, reverse):
            result = r.validate(t, fields, fields[r.SPLIT:], r.SPLIT, 1)
            self.assertEqual(result["frequency"], 5.125)
            self.assertAlmostEqual(result["fraction"], 1.)
            self.assertLess(result["returns"][1]["field"]["error"], .0001)
            self.assertGreater(result["returns"][0]["field"]["error"], 1.99)
            results.append(result)
        self.assertAlmostEqual(results[0]["skill"], 1.)
        self.assertLess(results[1]["skill"], -2.)
        self.assertEqual(results[0]["scan"], results[1]["scan"])
        np.testing.assert_equal(np.array(results[0]["rows"])[:, 2], np.array(results[1]["rows"])[:, 2])
        with self.assertRaisesRegex(ValueError, "No oscillatory field"):
            r.fit(t[:100], np.ones((100, 3)))

    def test_held_out_split_can_fall_inside_a_batch(self):
        split = 495
        t = r.TIMES
        for stride in (1, 2):
            # An isolated error immediately at the boundary must affect the
            # score, including when the split is off the training cadence.
            phase = math.tau*6*t
            signal = np.column_stack((np.sin(phase), np.cos(phase)))
            observed = signal.copy()
            observed[split] *= -1
            report = r.validate(t, observed, observed[split:], split, stride)
            mean = signal[:split:stride].mean(axis=0)
            norm = np.sum((observed[split::stride]-mean)**2)
            self.assertEqual(report["frequency"], 6.)
            self.assertAlmostEqual(report["skill"], 1-4/norm)
        with self.assertRaisesRegex(ValueError, "held-out"):
            r.validate(t, observed, observed, split, 1)

    def test_native_field_norm_matches_integrated_energy(self):
        cfg = small()
        width = 10
        def capture(t, fields):
            corner = [4]*3
            sl = slice(4, 4+width)
            local = r.local_crop(fields, corner, width)
            a = r.signed_state(cfg, local, width)
            em, _ = c.energy_maps(cfg, fields, sl)
            u = em+.5*p.cells(p.vertex_cube(fields, sl)**2)
            self.assertAlmostEqual(.5*a@a, u.sum(), places=10)
        run_3d_simulation(cfg, material_pivot=True, native_only=True, on_yee=capture, sample_times=[.1])

    def test_cubic_interpolation_is_exact_and_stays_in_range(self):
        t = np.linspace(0., 1., 18)**1.25
        i, j, w = r.interpolation(t, .125)
        self.assertTrue((j >= 0).all() and (j < len(t)).all())
        for k in range(4):
            np.testing.assert_allclose(((t[j]**k)*w).sum(axis=1), (t[i]+.125)**k)
        self.assertIsNone(r.interpolation(t, 3.))
