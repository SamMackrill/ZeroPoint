import json
import math
import unittest
from dataclasses import asdict
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
import torch

from sim.williamson_fleming import full_aether as fa, torque_check as tc
from sim.williamson_fleming.gpu_backend import gpu_available
from sim.williamson_fleming.gpu_torque import HeavyGPU, law_table, split
from sim.williamson_fleming.solver_3d import _yee_curl_B, _yee_curl_E


class TorqueTests(unittest.TestCase):
    def start(self, sim, size):
        gen = torch.Generator().manual_seed(3)
        k2 = sim.k2.clone()
        k2[0, 0, 0] = 1
        def smooth():
            z = [torch.randn((sim.n,)*3, generator=gen, dtype=torch.float64) for _ in range(3)]
            return sim.base._inverse(z, torch.exp(sim.k2/(2*8**2)))
        p = _yee_curl_B(*smooth(), 1/sim.h)
        p = [size*x/max(float(y.abs().max()) for y in p) for x in p]
        v = _yee_curl_B(*smooth(), 1/sim.h)
        v = [size*10*x/max(float(y.abs().max()) for y in v) for x in v]
        return p, list(sim.base._inverse(list(_yee_curl_E(*v, 1/sim.h)), k2))

    def test_energy_is_conserved_when_the_resistance_to_turning_grows(self):
        for beta, law in ((0., "barrier"), (1., "barrier"), (1., "share")):
            sim = tc.Heavy(20, 1., beta, dt=.01, loss=False, law=law)
            p, B = self.start(sim, .4)
            Pi = sim.momentum(B, fa.stiffness(sim.q(p), law)**beta)
            before, _, peak = sim.energy(p, Pi)
            self.assertGreater(peak, .3)
            p, Pi = sim.advance(p, Pi, 60)
            self.assertAlmostEqual(sim.energy(p, Pi)[0]/before, 1, delta=2e-4)

    @unittest.skipUnless(gpu_available("float64"), "needs a graphics card")
    def test_graphics_card_gives_the_same_answer(self):
        for beta, law in ((0., "share"), (1., "share"), (1., "barrier")):
            for n in (20, 24, 32):
                sim = tc.Heavy(n, n/20, beta, dt=.01, law=law)
                p, B = self.start(sim, .4)
                Pi = sim.momentum(B, fa.stiffness(sim.q(p), law)**beta)
                k2 = sim.k2.clone()
                k2[0, 0, 0] = 1
                # Rounding leaves some divergence in the momentum, which moves nothing. Compare the rest.
                part = lambda x: sim.base._inverse(list(_yee_curl_E(*_yee_curl_B(*x, 1/sim.h), 1/sim.h)), k2)
                (p1, Pi1), (p2, Pi2) = sim.advance(p, Pi, 10), HeavyGPU(sim).advance(p, Pi, 10)
                for x, y in ((p1, p2), (part(Pi1), part(Pi2))):
                    size = max(float(a.abs().max()) for a in x)
                    self.assertLess(max(float((a-b).abs().max()) for a, b in zip(x, y)), 1e-6*size)

    @unittest.skipUnless(gpu_available("float64"), "needs a graphics card")
    def test_every_kind_of_grid_gives_the_same_answer_each_time(self):
        """Odd grids, each factor the transforms are made of, and a law without a limit. A race would differ from run to run."""
        for n, beta, law in ((16, 1., "plain"), (18, 1., "share"), (25, 1., "barrier"), (27, 0., "plain"), (30, .5, "barrier"),
                             (36, 1., "share")):
            sim = tc.Heavy(n, n/20, beta, dt=.01, law=law)
            p, B = self.start(sim, .2)
            Pi = sim.momentum(B, fa.stiffness(sim.q(p), law)**beta)
            engine = HeavyGPU(sim)
            right, first, again = (torch.stack(e.advance(p, Pi, 5)[0]) for e in (sim, engine, engine))
            self.assertTrue(torch.equal(first, again))
            self.assertLess(float((first-right).abs().max()/right.abs().max()), 1e-7, (n, law))

    def test_stiffness_tables_follow_the_law(self):
        q = 1-np.geomspace(1e-3, .999, 4001)
        half, octave = np.frexp(1-q)        # 32 intervals for each halving of 1-q, the last of 26 up to 1
        at = (64*half).astype(int)-32
        t = (128*half-2*at-65)[:, None]**np.arange(8)
        for law in ("plain", "share", "barrier"):
            F, d = fa.stiffness(q, law), 1e-5*(1-q)
            slope = (fa.stiffness(q+d, law)-fa.stiffness(q-d, law))/(2*d)
            for beta in (.5, 1.):
                for table, right, off in zip(law_table(law, beta, 2.), (F, F**beta, beta*F**(beta-1)*slope/2), (1e-12, 1e-12, 1e-6)):
                    np.testing.assert_allclose((table[32*(octave+25)+at]*t).sum(1), right, rtol=off, atol=1e-12)

    def test_grids_are_split_into_short_transforms(self):
        for n in (64, 80, 96, 120, 128, 25, 27):
            self.assertEqual(math.prod(split(n)), n)
            self.assertLessEqual(max(split(n)), 16)
        self.assertRaises(ValueError, split, 77)

    @unittest.skipUnless(gpu_available("float64"), "needs a graphics card")
    def test_planned_solve_is_enough_close_to_full_alignment(self):
        sim = tc.Heavy(24, 1.2, 1., dt=.002)
        shape, B = self.start(sim, .5)
        for top in (.97, .99):
            p = [top/float(sim.q(shape).max())**.5*x for x in shape]
            Pi = sim.momentum([.02*x for x in B], fa.stiffness(sim.q(p), "barrier"))
            planned, more = HeavyGPU(sim).advance(p, Pi, 2)[0], HeavyGPU(sim, rounds=600).advance(p, Pi, 2)[0]
            self.assertGreater(float(sim.q(more).max())**.5, top-.02)
            self.assertLess(max(float((a-b).abs().max()) for a, b in zip(planned, more)), 1e-7)

    def test_circular_wave_frequency_follows_the_estimate(self):
        """A circular wave has steady |p|, so its frequency can be read from a short run."""
        def frequency(beta, size):
            sim = tc.Heavy(16, 2*math.pi/math.sqrt(fa.W0/.06), beta, dt=.004, loss=False)
            K = 2/sim.h*math.sin(math.pi/sim.n)
            z = torch.arange(sim.n, dtype=torch.float64)*2*math.pi/sim.n
            wave = lambda f: f[None, None, :].expand(sim.n, sim.n, sim.n).clone()
            zero = torch.zeros((sim.n,)*3, dtype=torch.float64)
            q = size**2
            F, G = 1/(1-q), (1-q)**-beta
            m = 1+.06**2*K*K
            w = fa.W0*math.sqrt(F/(fa.W0**2/K**2+m*(G+q*beta*G*F)))     # exact for this wave
            p = [size*wave(torch.cos(z)), size*wave(torch.sin(z)), zero]
            v = [size*w*wave(torch.sin(z)), -size*w*wave(torch.cos(z)), zero]
            B = [x/K**2 for x in _yee_curl_E(*v, 1/sim.h)]
            Pi = sim.momentum(B, (1-sim.q(p))**-beta)
            steps = 100
            out, _ = sim.advance(p, Pi, steps)
            c = float((out[0]*p[0]).mean()/(p[0]**2).mean())
            self.assertAlmostEqual(c, math.cos(w*steps*sim.dt), delta=2e-3)
            return w
        self.assertGreater(frequency(.5, .3), frequency(.5, .01))
        self.assertLess(frequency(1.2, .3), frequency(1.2, .01))
        self.assertAlmostEqual(tc.limit(), .827, places=3)


class ReuseTests(unittest.TestCase):
    def test_only_recordings_by_the_present_solver_are_reused(self):
        c = tc.Torque(1.)
        with TemporaryDirectory() as folder:
            file = Path(folder)/"run.json"
            self.assertFalse(tc.finished(file, c))
            for record, good in ((dict(config=asdict(c)), False), (dict(config=asdict(c), solver=1), False),
                                 (dict(config=dict(asdict(c), beta=9.), solver=tc.SOLVER), False),
                                 (dict(config=asdict(c), solver=tc.SOLVER), True)):
                file.write_text(json.dumps(record), encoding="utf-8")
                self.assertEqual(tc.finished(file, c), good)
            file.write_text(file.read_text(encoding="utf-8")[:-5], encoding="utf-8")
            self.assertFalse(tc.finished(file, c))

    def test_an_older_recording_stands_only_where_it_was_shown_to_agree(self):
        held = dict(law="share", align=.9)
        self.assertTrue(tc.stands(2, held))
        self.assertTrue(tc.stands(2, dict(held, bare=False)))
        for c in (dict(law="share"), dict(held, bare=True), dict(held, law="barrier"), dict(held, law="plain"), dict(held, law="rotor")):
            self.assertFalse(tc.stands(2, c))
        for c in (held, dict(law="barrier")):
            self.assertTrue(tc.stands(tc.SOLVER, c))
            self.assertFalse(tc.stands(1, c))
            self.assertFalse(tc.stands(None, c))

    def test_saving_leaves_another_writers_draft_alone(self):
        with TemporaryDirectory() as folder:
            file, draft = Path(folder)/"run.json", Path(folder)/"run.part"
            draft.write_text("half", encoding="utf-8")
            tc.fr.save(file, dict(a=1))
            self.assertEqual(json.loads(file.read_text(encoding="utf-8")), dict(a=1))
            self.assertEqual(sorted(x.name for x in Path(folder).iterdir()), ["run.json", "run.part"])
            self.assertEqual(draft.read_text(encoding="utf-8"), "half")


class ArchiveTests(unittest.TestCase):
    def test_archive_and_the_claims(self):
        data = json.loads(tc.OUT.read_text(encoding="utf-8"))
        self.assertTrue(all(tc.stands(r["solver"], r["config"]) for r in data["runs"].values()))
        self.assertEqual({k: r["config"] for k, r in data["runs"].items()},
                         {k: json.loads(json.dumps(asdict(c))) for k, c in tc.cases()})
        widest = lambda k: max(row[2] for row in data["runs"][k]["rows"])
        for k in ("hold", "push", "fine", "finepush", "share"):
            self.assertIsNone(data["runs"][f"longer/{k}"]["failed"])
            self.assertLess(widest(f"longer/{k}"), .6)
        self.assertGreater(widest("longer/nolimit"), 1.2)
        self.assertGreater(widest("both/1.5"), 1.2)
        # With equal growth nothing pushed or on the finer grid is both tight and lasting.
        for k in ("both/hold", "both/fine", "both/finepush", "window/2.2", "share/3", "share/fine", "share/finepush"):
            self.assertTrue(data["runs"][k]["failed"] or widest(k) > .6, k)


if __name__ == "__main__":
    unittest.main()
