import json
import math
import unittest

from sim.williamson_fleming import moment as m


class MagneticMomentTests(unittest.TestCase):
    def test_equal_mass_loop_against_exact_value(self):
        self.assertAlmostEqual(m.contribution("electrons")/(m.ALPHA/math.pi)**2, m.SAME, places=10)
        self.assertAlmostEqual(m.SECOND, -.32847896557919378, places=14)

    def test_pair_terms_and_quadrature(self):
        data, finer = m.make(), m.make(nodes=128, inner=8000)
        for name in ("electron", "other", "heavy"):
            self.assertGreater(data[name], 0)
            self.assertAlmostEqual(data[name]/finer[name], 1, places=6)
        expected, error = m.HADRONIC
        self.assertLess(abs(data["heavy"]-expected), error)

    def test_no_double_count_and_no_exact_agreement(self):
        data = json.loads(m.OUT.read_text(encoding="utf-8"))
        m.check(data)
        first = data["first"]
        pairs = data["electron"]+data["other"]+data["heavy"]
        complete = first+pairs+data["rest"]
        self.assertGreater(first+pairs, first)
        self.assertGreater(first, m.READ)
        self.assertAlmostEqual((complete-first-data["other"]-data["heavy"])/(m.ALPHA/math.pi)**2,
                               m.SECOND, places=9)
        self.assertAlmostEqual((complete-m.READ)*1e6, -.01475, places=5)
        data["electron"] *= 2
        with self.assertRaises(ValueError):
            m.check(data)
