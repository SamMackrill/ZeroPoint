import copy
import json
import math
import unittest

import numpy as np

from sim.williamson_fleming import inertia as it


class DrawnTest(unittest.TestCase):
    def charge(self, **k):
        w = it.Drawn(n=48, length=4., **k)
        w.put(0, 0, .4)
        return w

    def test_a_charge_at_rest_stays(self):
        w = self.charge()
        for _ in range(20):
            w.step(.02)
        np.testing.assert_allclose(w.charges[0]["at"], 0, atol=1e-6)

    def test_a_jump_keeps_the_energy_and_goes_the_way_it_is_pulled(self):
        w = self.charge()
        w.p = w.p+np.array([.03*np.exp(-((w.x-.1)**2+(w.y-.05)**2)/.08), .02*np.exp(-(w.x**2+w.y**2)/.08)])
        before, pull = w.total(), w.pulls()[0]
        w.jump()
        at = w.charges[0]["at"]
        self.assertAlmostEqual(w.total()/before, 1, places=8)
        self.assertGreater(np.hypot(*at), .005)
        self.assertAlmostEqual(at[0]*pull[1]-at[1]*pull[0], 0, places=9)
        # It has gone as far past the balance as it was short of it, so the pull is about as strong the other way.
        self.assertAlmostEqual(w.pulls()[0]@pull/(pull@pull), -1, delta=.05)

    def test_half_the_jump_goes_to_the_lowest_energy(self):
        w = self.charge()
        w.p = w.p+np.array([.03*np.exp(-(w.x**2+w.y**2)/.08), 0*w.x])
        before, pull = w.total(), w.pulls()[0]
        w.jump(.5)
        self.assertLess(np.hypot(*w.pulls()[0]), .03*np.hypot(*pull))
        self.assertAlmostEqual((before-w.total())/w.lost, 1, places=6)
        self.assertGreater(w.lost, 0)

    def test_an_outside_pull_does_work(self):
        w = self.charge(damp=0.)
        first = w.total()
        w.outside = np.array([.016, 0.])
        for _ in range(50):
            w.step(.02)
        work = .016*w.size(.4)*w.charges[0]["at"][0]
        self.assertGreater(work, 0)
        self.assertAlmostEqual((w.total()-first)/work, 1, delta=.01)

    def test_it_makes_no_difference_which_way_it_is_pushed(self):
        went = []
        for a in (0, math.pi/2, math.pi):
            w = self.charge()
            w.outside = .016*np.array([math.cos(a), math.sin(a)])
            for _ in range(30):
                w.step(.02)
            went.append(w.charges[0]["at"]@w.outside/.016)
        np.testing.assert_allclose(went, went[0], rtol=1e-6)

    def test_the_view_follows_without_changing_anything(self):
        w = self.charge()
        w.p, w.S = np.roll(w.p, 5, 1), np.roll(w.S, 5, 0)
        w.charges[0]["at"] = np.array([5*w.h, 0.])
        before = w.total()
        w.follow()
        np.testing.assert_allclose(w.charges[0]["at"]+w.gone, [5*w.h, 0])
        np.testing.assert_allclose(w.charges[0]["at"], 0, atol=1e-12)
        self.assertAlmostEqual(w.total()/before, 1, places=9)
        np.testing.assert_allclose(w.d(w.p[0], w.kx)+w.d(w.p[1], w.ky), w.lump((0, 0), .4), atol=1e-4*w.lump((0, 0), .4).max())

    def test_unlike_charges_that_meet_cancel(self):
        for other, near, gone in ((-.4, .04, True), (-.4, .06, False), (.4, .04, False), (-.3, .04, False)):
            w = it.Drawn(n=48, length=4.)
            w.put(-near/2, 0, .4)
            w.put(near/2, 0, other)
            self.assertEqual(w.cancel(), gone)
            self.assertEqual(len(w.charges), 0 if gone else 2)
            if gone:
                np.testing.assert_allclose(w.p, 0, atol=1e-12)


class ResultsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads(it.OUT.read_text(encoding="utf-8"))

    def test_the_results_pass(self):
        it.check(self.data)

    def test_damaged_results_are_refused(self):
        def spoil(change):
            d = copy.deepcopy(self.data)
            change(d)
            with self.assertRaises(ValueError):
                it.check(d)
        spoil(lambda d: d["runs"].pop("base"))
        spoil(lambda d: d["runs"]["base"].update(speed=math.nan))
        spoil(lambda d: d["runs"]["size/0.9"].update(took=.4))
        spoil(lambda d: d["runs"]["force/0.064"].update(speed=1.01))
        spoil(lambda d: d["runs"]["force/0.08"].update(top=.99))
        spoil(lambda d: d["tops"].update(uneven=[.4, .9]))
        spoil(lambda d: d["runs"]["check/fine"].update(speed=.07))
        spoil(lambda d: d["runs"]["keep/0.5"].update(late=.05))
        spoil(lambda d: d["runs"]["settle/0.02"].update(far=2))
        spoil(lambda d: d.update(broke=[]))
        spoil(lambda d: d["jumps"].pop("slow"))
        spoil(lambda d: d["two"]["unlike"].pop())
        spoil(lambda d: d.update(met=None))
        spoil(lambda d: d["ours"].update(align=.5))
        spoil(lambda d: d["ends"].update({"alike/fine": [0, 0]}))
        spoil(lambda d: d["budget"].update(kept=0))


if __name__ == "__main__":
    unittest.main()
