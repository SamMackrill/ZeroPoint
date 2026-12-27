from dataclasses import asdict
import json
import math
import unittest

from sim.williamson_fleming import full_aether as fa, quantum_charge as qc, torque_check as tc


class ChargeTests(unittest.TestCase):
    def test_electron_charge_matches_the_radial_electron_test(self):
        """There the charge is given and alpha sets hbar. Here the light sets hbar and alpha the charge."""
        e = fa.electron_test(.06, .12)
        scale = .9/qc.alignment(4*math.pi, .12)         # p0 = scale/r^2 far away, at an alignment of 0.9
        hbar = (4*math.pi*scale)**2/(4*math.pi*fa.ALPHA)
        self.assertAlmostEqual(qc.electron_charge(hbar*2., 2.)/(4*math.pi*scale), 1, places=9)
        # The energy of one quantum over the energy of light at unit tilt is needed^2.
        m = fa.mode()
        shell = 4*math.pi*m.r**2*(m.r[1]-m.r[0])
        unit = float((fa.stiffness(m.p0**2, "share")*m.p**2*shell).sum())*2/3
        self.assertAlmostEqual(hbar*math.tau*m.f/unit/e["needed"]**2, 1, delta=1e-3)

    def test_one_electron_charge_barely_lines_pairs_up(self):
        r = qc.simulate(qc.One(1., scale=2., periods=0.), log=False)
        self.assertLess(r["align"], .004)
        self.assertLess(r["settle"], 1e-10)
        self.assertAlmostEqual(r["rows"][0][1]/r["light"], 1, delta=1e-3)


class ArchiveTests(unittest.TestCase):
    def test_archive_and_the_claims(self):
        data = json.loads(qc.OUT.read_text(encoding="utf-8"))
        runs = data["runs"]
        self.assertEqual({k: r["config"] for k, r in runs.items()}, {k: asdict(c) for k, c in qc.cases()})
        self.assertTrue(all(tc.stands(r["solver"], r["config"]) for r in runs.values()))
        half, energy = data["columns"].index("half"), data["columns"].index("energy")
        widest = lambda k: max(row[half] for row in runs[k]["rows"])
        for none, single in (("alone/0", "alone/1"), ("both/0", "both/1")):
            self.assertAlmostEqual(widest(none), widest(single), delta=.01)
            self.assertAlmostEqual(runs[none]["rows"][-1][energy]/runs[single]["rows"][-1][energy], 1, delta=.01)
        for k in ("both/0", "both/1", "both/30", "both/finebare", "stronger/1", "share/0"):
            self.assertGreater(widest(k), .55)
        self.assertIsNone(runs["stronger/1"]["failed"])
        for k in ("both/60", "both/100", "both/push", "both/fine", "both/step", "stronger/100", "share/100"):
            self.assertIsNone(runs[k]["failed"])
            self.assertLess(widest(k), .4)
        left = lambda k: runs[k]["rows"][-1][energy]/runs[k]["rows"][0][energy]
        for k in ("stronger/1", "both/300"):
            self.assertAlmostEqual(left(k), .75, delta=.02)
        self.assertGreater(left("stronger/100"), .88)


if __name__ == "__main__":
    unittest.main()
