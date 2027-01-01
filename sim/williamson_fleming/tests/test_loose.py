"""Weak branch, energy budgets and radial dynamics."""
import json
import math
import unittest

import numpy as np

from sim.williamson_fleming import loose as l


class WeakBranchTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.archive = json.loads(l.OUT.read_text(encoding="utf-8"))
        cls.example = cls.archive["fits"][l.FIRMS.index(l.EXAMPLE)]

    def test_newton_and_independent_radial_identity(self):
        errors = []
        for cells in (400, 800, 1600):
            s = l.stationary(self.example["pull"], l.EXAMPLE, cells, 800.)
            self.assertAlmostEqual((s.u@s.u+s.w@s.w)*s.dr, 1, places=10)
            # Integrate the derivative of r(u²+w²). The electric potential cancels.
            lhs = 4*np.sum(s.p*s.r*s.u*s.at_steps())*s.dr
            rhs = 3-4*(s.w@s.w)*s.dr
            errors.append(abs(lhs-rhs))
            self.assertLess(s.newton(), 1e-9)
        for coarse, fine in zip(errors, errors[1:]):
            self.assertLess(fine, .26*coarse)

    def test_independent_mesh_reproduces_fitted_branch(self):
        a = self.example
        b = l.extrapolate(a["pull"], l.EXAMPLE, 1600, 960.)
        self.assertAlmostEqual(b["g"], l.TARGET, delta=5e-7)
        self.assertAlmostEqual(b["radius"], a["radius"], delta=.002)
        self.assertAlmostEqual(b["binding"], a["binding"], delta=.03)
        self.assertAlmostEqual(b["echo"], a["echo"], delta=.0001)
        self.assertTrue(13.9 < a["floor"] < a["radius"] < 14.3)
        self.assertGreater(a["trial"], 600)
        self.assertGreater(a["shared"], 2200)

    def test_radius_bound_does_not_require_fitting_the_coupling(self):
        self.assertAlmostEqual(l.radius_floor(l.TARGET), .58, places=3)
        original = json.loads(l.polarise.OUT.read_text(encoding="utf-8"))
        for row in original["lines"]:
            self.assertGreater(row["pm"], l.radius_floor(row["g"]))
        self.assertTrue(all(q["radius"] > 11 for q in self.archive["fits"]))
        self.assertEqual(sum(q["binding"] > 0 for q in self.archive["fits"]), 10)

    def test_stationary_control_and_pulse(self):
        a = self.example
        for prepare in (1., l.PREPARE):
            run = l.pulse(a["pull"], a["energy"], end=200, prepare=prepare)
            self.assertLess(run["leak"], 1e-10)
            self.assertLess(run["drift"], 1e-10)
            if prepare == 1.:
                self.assertAlmostEqual(run["rows"][-1][1], run["rows"][0][1], places=9)
            else:
                self.assertLess(run["rows"][-1][1], run["rows"][0][1])
                self.assertTrue(np.allclose(run["rows"], self.archive["pulse"]["rows"][:3], atol=1e-8))
        with self.assertRaises(ValueError):
            l.pulse(a["pull"], a["energy"], dt=.3)

    def test_complete_recording_and_rejection_of_stale_data(self):
        data = json.loads(l.OUT.read_text(encoding="utf-8"))
        l.check(data)
        rows = np.array(data["pulse"]["rows"])
        self.assertGreater(rows[:, 2].min(), .997)
        self.assertTrue(np.all(np.diff(rows[:, 3]) >= 0))
        self.assertGreater(np.ptp(rows[:, 1]), 1.2)
        data["fits"][1]["g"] = math.nan
        with self.assertRaises(ValueError):
            l.check(data)
