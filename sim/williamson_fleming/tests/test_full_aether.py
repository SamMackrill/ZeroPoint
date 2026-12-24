from concurrent.futures import Future
import json
import math
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest import mock

import numpy as np
import torch

from sim.williamson_fleming import full_aether as fa
from sim.williamson_fleming import full_aether_runs as runs
from sim.williamson_fleming.full_aether_runs import cases
from sim.williamson_fleming.solver_3d import _yee_div_E, sample_steps, sample_times

ARCHIVE = Path(__file__).resolve().parents[1]/"output"/"full_aether.json"


class LawTests(unittest.TestCase):
    def test_force_is_the_gradient_of_the_energy(self):
        p = np.linspace(.02, .95, 40)
        d = 1e-6
        for law in fa.LAWS:
            slope = (fa.potential((p+d)**2, law)-fa.potential((p-d)**2, law))/(2*d)
            np.testing.assert_allclose(slope, fa.stiffness(p*p, law)*p, rtol=1e-6)

    def test_trap_needs_a_charge_and_a_limit_on_alignment(self):
        for law in ("share", "rotor", "barrier"):
            m = fa.mode(law)
            self.assertGreater(m.f, fa.band_top(.06))
        self.assertIsNone(fa.mode("plain"))
        self.assertIsNone(fa.mode("soft"))
        self.assertIsNone(fa.mode(align=.01))


class ElectronTests(unittest.TestCase):
    def test_energies_agree_with_the_3d_run_and_with_coulomb(self):
        e, m = fa.electron_test(.06, .12), fa.mode()
        shell = 4*math.pi*m.r**2*(m.r[1]-m.r[0])
        light = float((fa.stiffness(m.p0**2, "share")*m.p**2*shell).sum())*2/3*.02**2
        run = fa.simulate(fa.Run(n=48, periods=0.))["rows"][0]
        self.assertAlmostEqual(run[1]/light, 1, delta=.02)
        self.assertAlmostEqual(e["quantum"], e["crest"]/math.pi, places=9)
        # A weak smeared charge q has energy q^2/(8 pi^1.5 width).
        weak = fa.electron_test(.06, .05, align=.35)
        got = weak["static"]*math.pi/weak["radius"]/(4*math.pi*fa.ALPHA)
        self.assertAlmostEqual(got*8*math.pi**1.5*.05, 1, delta=.06)


    def test_barely_held_light_needs_less_tilt_but_spreads_far_beyond_the_electron(self):
        for width, tilt, spread in ((.009, .5, 5), (.008, .3, 9), (.007, .17, 15)):    # quoted in full_aether.md
            e = fa.electron_test(.04, width, "barrier", .95, points=1280, span=3.2, margin=1e-4)
            self.assertAlmostEqual(e["needed"], tilt, delta=.02)
            self.assertAlmostEqual(e["half"]/e["radius"], spread, delta=.7)
            self.assertAlmostEqual(e["crest"], 1.15, delta=.1)


class TorqueTests(unittest.TestCase):
    def test_growing_resistance_to_turning_weakens_the_trap_and_ends_it(self):
        same = fa.heavier_mode(0.)
        self.assertAlmostEqual(same[0], fa.mode().f, places=6)
        for law in ("share", "rotor", "barrier"):
            f = [fa.heavier_mode(b, law) for b in (0., 1., 2.)]
            self.assertTrue(f[0][0] > f[1][0] > f[2][0])
            self.assertEqual([x[2] for x in f], [True, True, False])


class SolverTests(unittest.TestCase):
    def test_small_waves_follow_the_band_and_light_travels_at_c(self):
        """A plane wave on the periodic grid with no charge and no loss."""
        n, L = 32, 2.
        s = fa.Aether(fa.Run(n=n, length=L, bare=True))
        s.loss = [torch.zeros_like(x) for x in s.loss]
        for cycles in (1, 5):
            k = math.tau*cycles/L
            K = 2/s.h*math.sin(k*s.h/2)
            w = fa.W0*K/math.sqrt(fa.W0**2+K*K+(.06*K*K)**2)
            s.p = [1e-4*torch.cos(k*torch.from_numpy(s.xv))[None, None, :].expand(n, n, n).clone(),
                   *(torch.zeros((n,)*3, dtype=torch.float64) for _ in range(2))]
            start = s.p[0].clone()
            s.B = [torch.zeros_like(x) for x in s.p]
            steps = round(.4*math.tau/w/s.dt)
            s.advance(steps)
            got = float((s.p[0]*start).sum()/(start*start).sum())
            self.assertAlmostEqual(got, math.cos(w*steps*s.dt), delta=4e-3)
        self.assertLess(w, math.tau*fa.band_top(.06))
        self.assertAlmostEqual(fa.W0*1e-3/math.sqrt(fa.W0**2+1e-6)/1e-3, 1, places=6)

    def test_charge_settles_is_conserved_and_energy_never_grows(self):
        s = fa.Aether(fa.Run(n=32))
        self.assertLess(s.residual, 1e-10)
        self.assertLess(s.charge_error, 1e-10)
        before = _yee_div_E(*s.p, 1/s.h)
        gen = torch.Generator().manual_seed(1)
        s.B = [1e-3*torch.randn(x.shape, generator=gen, dtype=torch.float64) for x in s.B]
        total = lambda: sum(float(x.sum()) for part in s.energy() for x in part)
        first = total()
        loss, s.loss = s.loss, [torch.zeros_like(x) for x in s.loss]
        s.advance(200)
        self.assertAlmostEqual(total()/first, 1, delta=2e-3)
        s.loss = loss
        s.advance(200)
        self.assertLess(total(), first)
        self.assertLess(float((_yee_div_E(*s.p, 1/s.h)-before).abs().max()), 1e-9)

    def test_short_hold_and_controls(self):
        base = dict(n=40, periods=6., every=3.)
        core = lambda **k: (lambda r: r[-1][2]/r[0][1])(fa.simulate(fa.Run(**base, **k))["rows"])
        self.assertGreater(core(), .98)
        self.assertLess(core(bare=True), .5)
        self.assertLess(core(law="plain"), .5)


    def test_every_bounded_law_stops_at_full_alignment(self):
        for law in fa.BOUNDED:
            sim = fa.Aether(fa.Run(law=law, bare=True, n=16, length=1.))
            x = torch.arange(16, dtype=torch.float64)*2*math.pi/16
            sim.p[1] = .97*torch.cos(x)[:, None, None].expand(16, 16, 16).clone()
            sim.B[2] = -40*torch.sin(x)[:, None, None].expand(16, 16, 16).clone()     # drives p past 1 in one step
            with self.assertRaises(FloatingPointError):
                sim.advance(1)

    def test_samples_stay_within_the_run_and_end_on_it(self):
        self.assertEqual(sample_times(3., 2.).tolist(), [0., 2., 3.])
        self.assertEqual(sample_times(4., 2.).tolist(), [0., 2., 4.])
        self.assertEqual(sample_times(1., 2.).tolist(), [0., 1.])
        self.assertEqual(sample_times(0., 2.).tolist(), [0.])
        for end in (1.9999999999, 2.0000000001, 2.001):     # never past the end
            self.assertEqual(sample_times(end, 2.).tolist(), [0., end])
        self.assertEqual(sample_steps(3., 2., .5).tolist(), [0, 4, 6])
        self.assertEqual(sample_steps(2.12, 2., 1.).tolist(), [0, 2])


class PackTests(unittest.TestCase):
    def test_a_failed_rerun_is_not_packed_from_an_older_recording(self):
        class Pool:
            def __init__(self, workers): pass
            def __enter__(self): return self
            def __exit__(self, *error): return False
            def submit(self, work, *job):
                done = Future()
                done.set_exception(ValueError("Out of range float values are not JSON compliant"))
                return done
        with mock.patch.object(runs, "ProcessPoolExecutor", Pool), mock.patch.object(runs, "pack") as pack, \
                mock.patch.object(runs, "cases", lambda: [("hold/64", fa.Run())]), mock.patch("sys.argv", ["runs"]):
            with self.assertRaises(SystemExit):
                runs.main()
        pack.assert_not_called()

    def test_a_recording_with_other_settings_is_not_packed(self):
        with TemporaryDirectory() as folder:
            file, out = Path(folder)/"run.json", Path(folder)/"out.json"
            file.write_text(json.dumps(dict(config=fa.Run(n=32).__dict__, rows=[])), encoding="utf-8")
            with mock.patch.object(runs, "cases", lambda: [("hold/64", fa.Run())]), mock.patch.object(runs, "OUT", out), \
                    mock.patch.object(runs, "path", lambda name: file), mock.patch.object(runs, "table", list), \
                    mock.patch.object(runs, "electron", list):
                with self.assertRaises(SystemExit):
                    runs.pack()
            self.assertFalse(out.exists())


class ArchiveTests(unittest.TestCase):
    def test_archive_matches_the_declared_cases(self):
        data = json.loads(ARCHIVE.read_text(encoding="utf-8"))
        declared = dict(cases())
        self.assertEqual(set(data["runs"]), set(declared))
        for name, r in data["runs"].items():
            self.assertEqual(r["config"], json.loads(json.dumps(declared[name].__dict__)))
            # Leftover static force, against waves of 0.004 or more. Early runs settled to about 1e-9.
            self.assertLess(r["settle"], 1e-8)
            self.assertTrue(r["failed"] or abs(r["rows"][-1][0]-r["config"]["periods"]) < .1, name)
        # One quantum of light at Fleming's speed would need the pairs tipped to about full alignment or beyond.
        self.assertGreater(len(data["electron"]), 20)
        self.assertGreater(min(e["needed"] for e in data["electron"]), .8)
        for row in data["table"]:
            self.assertEqual(row["f"] is not None, row["law"] in ("share", "rotor", "barrier"))


if __name__ == "__main__":
    unittest.main()
