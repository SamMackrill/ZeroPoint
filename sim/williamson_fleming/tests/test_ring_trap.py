import json
import math
from pathlib import Path
import unittest

import numpy as np

from sim.williamson_fleming import ring_trap as rt, self_trap as st
from sim.williamson_fleming.ring_runs import RING_COLUMNS, RingRun, cases, simulate_ring
from sim.williamson_fleming.shell_runs import SHELL_COLUMNS, ShellRun, simulate_shell

ARCHIVE = Path(__file__).resolve().parents[1]/"output"/"ring_trap.json"


def sample(state, pts):
    keep = lambda fn: np.array(fn(*pts.T))
    return {k: np.array(v) for k, v in state(keep, keep, keep).items()}


class FreeRingTests(unittest.TestCase):
    def test_ring_solves_the_full_time_dependent_equations(self):
        """Check every field equation by finite differences, using only the launch formulas."""
        r = rt.ring(1.8, 1)
        rng = np.random.default_rng(4)
        angle, rho = rng.uniform(0, math.tau, 30), rng.uniform(.06, .3, 30)
        pts = np.stack([rho*np.cos(angle), rho*np.sin(angle), rng.uniform(-.12, .12, 30)], 1)
        d, dt = 4e-3, 2e-5
        for handed in (1, -1):
            fields = lambda x, t: self.fields(rt.launch(r, handed=handed, phase=r.w*t), x)
            grad = lambda name: np.array([(fields(pts+e, 0)[name]-fields(pts-e, 0)[name])/(2*d) for e in np.eye(3)*d])
            rate = lambda name: (fields(pts, dt)[name]-fields(pts, -dt)[name])/(2*dt)
            curl = lambda g: np.array([g[1, 2]-g[2, 1], g[2, 0]-g[0, 2], g[0, 1]-g[1, 0]])
            now, gE, gB, gPi = fields(pts, 0), grad("E"), grad("B"), grad("Pi")
            p2 = (now["p"]**2).sum(0)
            force = st.G*now["E"]-st.W0**2*(1-st.ZETA+st.ZETA/(1+p2))*now["p"]
            for left, right in ((rate("B"), -curl(gE)), (rate("Pi"), -np.trace(gE)), (rate("D"), curl(gB)-gPi),
                                (rate("p"), now["v"]), (rate("v"), force)):
                np.testing.assert_allclose(left, right, atol=.012*abs(left).max())

    @staticmethod
    def fields(state, x):
        out = sample(state, x)
        out["E"] = (out["D"]-out["p"])/st.SHARE
        return out

    def test_family_identity_and_ring_costs_more_than_a_round_patch(self):
        a, b = rt.ring(1.8, 1, .01).summary(), rt.ring(1.802, 1, .01).summary()
        self.assertAlmostEqual((b["U"]-a["U"])/(math.pi*(a["f"]+b["f"])*(b["N"]-a["N"])), 1, places=3)
        self.assertGreater(a["U"], 3*st.ball(1.8).summary()["U"])

    def test_short_3d_ring_keeps_its_twist_until_pushed_hard(self):
        r = simulate_ring(RingRun(n=48, length=1.6, periods=2., noise=0.))
        twist = RING_COLUMNS.index("twist")
        self.assertGreater(r["rows"][-1][twist], .98)
        self.assertGreater(r["rows"][-1][1]/r["U0"], .999)


class ChargeTests(unittest.TestCase):
    def test_mode_solves_its_equation_and_needs_the_charge(self):
        a = rt.shell(.3, 1)
        u, h = a.r*a.f, a.r[1]-a.r[0]
        F = 1-st.ZETA+st.ZETA/(1+a.p0**2)
        q = a.w**2*(st.SHARE-st.G/(a.w**2-st.W0**2*F))-2/a.r**2
        residual = (u[2:]-2*u[1:-1]+u[:-2])/h**2+q[1:-1]*u[1:-1]
        self.assertLess(abs(residual).max(), 1e-3*abs(q*u).max())
        self.assertIsNone(rt.shell(0., 1, charge=0.))
        self.assertIsNone(rt.shell(.3, 1, zeta=0.))

    def test_energy_equals_frequency_times_action(self):
        for l in (1, 2):
            c = rt.circulation(rt.shell(.3, l), l)
            self.assertAlmostEqual(c["balance"], 1, places=2)
            self.assertLess(c["speed"], 1/math.sqrt(st.SHARE))

    def test_light_runs_along_the_shells_without_divergence(self):
        a, d = rt.shell(.3, 2), 1e-3
        x = np.random.default_rng(2).normal(size=(30, 3))*.12
        def E(q):
            r = np.linalg.norm(q, axis=1)
            return np.array(rt.tangential(2, 2)(*q.T))*np.interp(r, a.r, a.f)
        g = sum((E(x+e)[i]-E(x-e)[i])/(2*d) for i, e in enumerate(np.eye(3)*d))
        self.assertLess(abs(g).max(), .02*abs(E(x)).max()/.12)
        np.testing.assert_allclose((E(x)*x.T).sum(0), 0, atol=1e-12)

    def test_short_3d_hold_and_bare_control(self):
        base = dict(n=48, length=1.8, periods=8., every=4.)
        kept, bare = simulate_shell(ShellRun(**base)), simulate_shell(ShellRun(**base, bare=True))
        self.assertGreater(kept["rows"][-1][1]/kept["rows"][0][1], .999)
        self.assertLess(bare["rows"][-1][1]/bare["rows"][0][1], .4)


class ArchiveTests(unittest.TestCase):
    def test_archive_matches_the_declared_cases(self):
        data = json.loads(ARCHIVE.read_text(encoding="utf-8"))
        declared = dict(cases())
        self.assertEqual(set(data["runs"]), set(declared))
        self.assertEqual((tuple(data["ring_columns"]), tuple(data["shell_columns"])), (RING_COLUMNS, SHELL_COLUMNS))
        for name, r in data["runs"].items():
            self.assertEqual(r["config"], json.loads(json.dumps(declared[name].__dict__)))
        left = lambda k: data["runs"][k]["rows"][-1][1]/data["runs"][k]["rows"][0][1]
        for n in (60, 80, 120):
            self.assertGreater(left(f"charge/hold/{n}"), .999)
        self.assertLess(left("charge/hold/bare"), .02)
        # The trap is long-lived but not permanent, and stronger waves go sooner.
        wave = lambda k: data["runs"][k]["rows"][-1][2]
        self.assertGreater(wave("charge/hold/80"), .99)
        self.assertLess(wave("charge/push/none"), .7)
        self.assertGreater(wave("charge/loud/0.3"), wave("charge/loud/0.5"))
        self.assertGreater(wave("charge/loud/0.5"), wave("charge/loud/1.0"))
        twist = RING_COLUMNS.index("twist")
        for k, r in data["runs"].items():
            if k.startswith("free/") and r["config"]["noise"]:
                self.assertLess(min(p[twist] for p in r["rows"]), .5, k)


if __name__ == "__main__":
    unittest.main()
