import json
import math
import unittest

from sim.williamson_fleming import full_aether as fa
from sim.williamson_fleming import renewal_check as rc


def kept(renewal=None, **run):
    base = fa.Run(**{**dict(n=32, periods=1.5, every=1.5), **run})
    rows = fa.simulate(base, renewal and (lambda q: rc.Renewed(q, renewal)))["rows"]
    return rows[-1][1]/rows[0][1]


class RenewalTests(unittest.TestCase):
    def test_exact_handover_is_the_same_model_as_permanent_pairs(self):
        self.assertAlmostEqual(kept(rc.Renewal(rc.SHORT, keep=1.)), kept(), places=3)

    def test_lost_rotation_costs_the_predicted_energy(self):
        still = kept()
        for q in (rc.Renewal(2.), rc.Renewal(rc.SHORT, keep=.998), rc.Renewal(2., "neighbours", reach=.05)):
            self.assertAlmostEqual(kept(q)/still, math.exp(-rc.predicted(q)*1.5), delta=.03)

    def test_archive_matches_the_declared_cases(self):
        data = json.loads(rc.OUT.read_text(encoding="utf-8"))
        declared = {name: rc.config(run, renewal) for name, run, renewal in rc.cases()}
        self.assertEqual({k: r["config"] for k, r in data["runs"].items()}, declared)
        for name, r in data["runs"].items():
            if not name.startswith("jitter"):
                got = r["rows"][-1][1]/r["rows"][0][1]
                self.assertAlmostEqual(got, math.exp(-r["predicted"]*r["rows"][-1][0]), delta=.01, msg=name)


if __name__ == "__main__":
    unittest.main()
