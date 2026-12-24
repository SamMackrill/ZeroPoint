import json
import math
from pathlib import Path
import unittest

import numpy as np

from sim.williamson_fleming import self_trap as st
from sim.williamson_fleming.self_trap_runs import COLUMNS, Run, cases, lump, packets, simulate, tiles

ARCHIVE = Path(__file__).resolve().parents[1]/"output"/"self_trap.json"


class ExactBallTests(unittest.TestCase):
    def test_profile_solves_the_full_time_dependent_equations(self):
        """Check every field equation by finite differences, using only the launch formulas."""
        b = st.ball(1.8)
        rng = np.random.default_rng(3)
        pts = rng.normal(size=(40, 3))*.09
        d, dt = 2e-3, 2e-5
        def fields(x, t):
            out = {}
            def keep(name):
                def sample(fn):
                    return fn(*x.T)
                return sample
            s = st.launch(b, phase=b.w*t)(keep("e"), keep("f"), keep("v"))
            E = [(a-c)/st.SHARE for a, c in zip(s["D"], s["p"])]
            out.update(E=np.array(E), B=np.array(s["B"]), D=np.array(s["D"]), p=np.array(s["p"]),
                       v=np.array(s["v"]), Pi=np.array(s["Pi"]))
            return out
        step = np.eye(3)*d
        def grad(name):
            return np.array([(fields(pts+e, 0)[name]-fields(pts-e, 0)[name])/(2*d) for e in step])
        def rate(name):
            return (fields(pts, dt)[name]-fields(pts, -dt)[name])/(2*dt)
        def curl(g):
            return np.array([g[1, 2]-g[2, 1], g[2, 0]-g[0, 2], g[0, 1]-g[1, 0]])
        now, gE, gB, gPi = fields(pts, 0), grad("E"), grad("B"), grad("Pi")
        p2 = (now["p"]**2).sum(0)
        force = st.G*now["E"]-st.W0**2*(1-st.ZETA+st.ZETA/(1+p2))*now["p"]
        for left, right in ((rate("B"), -curl(gE)), (rate("Pi"), -np.trace(gE)),
                            (rate("D"), curl(gB)-gPi), (rate("p"), now["v"]), (rate("v"), force)):
            np.testing.assert_allclose(left, right, atol=3e-3*abs(left).max())

    def test_family_obeys_the_rotation_identity_and_has_a_least_energy(self):
        a, b = st.ball(1.6).summary(), st.ball(1.602).summary()
        w = math.pi*(a["f"]+b["f"])
        self.assertAlmostEqual((b["U"]-a["U"])/(w*(b["J"]-a["J"])), 1, places=3)
        U = [st.ball(x).summary()["U"] for x in (1.95, 1.97, 1.985)]
        self.assertGreater(U[0], U[1])
        self.assertGreater(U[2], U[1])
        for x in (st.FLOOR-.01, 2.01):
            with self.assertRaises(ValueError):
                st.ball(x)

    def test_energy_current_is_a_steady_circle_only_with_the_pivot(self):
        b = st.ball(1.8)
        x = np.array([[.07, .03, .02]])
        def at(phase):
            s = st.launch(b, phase=phase)(*[lambda fn: np.array(fn(*x.T))]*3)
            E = (s["D"]-s["p"])/st.SHARE
            return np.cross(E.T, s["B"].T)[0], (s["Pi"]*E).T[0]
        plain, total = zip(*[(q, q+r) for q, r in (at(a) for a in np.linspace(0, math.tau, 17))])
        np.testing.assert_allclose(total, np.tile(total[0], (17, 1)), atol=1e-12)
        self.assertAlmostEqual(float(total[0]@x[0]), 0, places=12)
        self.assertGreater(np.ptp(np.array(plain)[:, 1]), .9*np.linalg.norm(total[0]))

    def test_tiles_conserve_energy(self):
        a = np.random.default_rng(1).random((80, 80))
        self.assertAlmostEqual(tiles(a, 80).sum(), a.sum())

    def test_pulse_launch_has_no_pivot_or_ball(self):
        state, wavelength = packets(Run(kind="packets", x=2.1))
        self.assertAlmostEqual(wavelength, .6473, places=3)
        self.assertNotIn("Pi", state(*[lambda fn: np.array(fn(*np.zeros((3, 1))))]*3))
        b = lump(.04, .15)
        self.assertAlmostEqual(b.w, .2*st.W0)


class TrappedRunTests(unittest.TestCase):
    def test_short_3d_hold_and_pivot_control(self):
        base = dict(n=40, length=1.4, periods=3., every=1., absorber=.25)
        kept, open_ = simulate(Run(**base)), simulate(Run(**{**base, "periods": 12.}, pivot=False))
        first, last = kept["rows"][0], kept["rows"][-1]
        self.assertAlmostEqual(first[1]/kept["U0"], 1, places=6)
        self.assertGreater(last[1]/kept["U0"], .999)
        self.assertAlmostEqual(last[COLUMNS.index("turning")], st.ball(1.8).w/math.tau, delta=.03)
        # Without the pivot the energy stays as ripples, but the rotation goes.
        spin = COLUMNS.index("spin")
        self.assertGreater(last[spin]/first[spin], .99)
        self.assertLess(abs(open_["rows"][-1][spin]/open_["rows"][0][spin]), .2)

    def test_archive_matches_the_declared_cases(self):
        data = json.loads(ARCHIVE.read_text(encoding="utf-8"))
        self.assertEqual(tuple(data["columns"]), COLUMNS)
        declared = dict(cases())
        self.assertEqual(set(data["runs"]), set(declared))
        for name, r in data["runs"].items():
            self.assertEqual(r["config"], json.loads(json.dumps(declared[name].__dict__)))
            self.assertLess(r["error"], .002)
            self.assertAlmostEqual(r["rows"][0][1]/r["U0"], 1, places=5)
        for n in (80, 120, 160):
            r = data["runs"][f"hold/{n}"]
            self.assertGreater(r["rows"][-1][1]/r["U0"], .9999)
        coarse, fine = (data["runs"][f"kick/1.9{q}"] for q in ("long", "longfine"))
        ends = [r["rows"][-1][1]/r["U0"] for r in (coarse, fine)]
        self.assertAlmostEqual(*ends, delta=5e-4)
        self.assertGreater(min(ends), .97)


if __name__ == "__main__":
    unittest.main()
