import copy
import json
import math
import unittest

import numpy as np

from sim.williamson_fleming import push3d as ps


class RoundTest(unittest.TestCase):
    def world(self, n=24, h=1/16, **k):
        w = ps.Round(n, 2*n, h, **k)
        w.charges = [dict(at=0., align=.4, speed=0.)]
        w.p = w.at_rest(w.charges)
        return w

    def stirred(self, slow):
        """A world with a charge, and pairs that turn any old way, all smooth"""
        w = self.world(slow=slow, damp=0.)
        bump = lambda r, z, s: s*np.exp(-((w.r-r)**2+(w.z-z)**2)/.1)
        w.H = bump(.4, .2, .3)-bump(.3, -.3, .2)
        w.H[0] = 0
        w.p = w.p+w.curl(bump(.4, -.1, .02)*np.arange(w.nr+1)[:, None]*w.h)
        _, _, G, M = w.stiff(w.p)
        w.Pi = w.momentum(w.H, G, M)
        w.Pi[0] = 0
        return w

    def test_the_two_curls_match(self):
        w, dice = self.world(), np.random.default_rng(0)
        H, x = dice.normal(size=w.H.shape), dice.normal(size=w.p.shape)
        H[0] = x[0, 0] = x[1, -1] = 0
        v = w.curl(H)
        self.assertAlmostEqual((w.face*x[0]*v[0]).sum()+(w.node*x[1]*v[1]).sum(), (w.face*w.whirl(x)*H).sum(), places=9)
        np.testing.assert_allclose(w.curl(w.unswirl(v)), v, atol=1e-10)

    def test_the_forces_are_the_slope_of_the_energy(self):
        for slow in (0., 1.):
            w = self.stirred(slow)
            p, Pi, e = w.p, w.Pi, 1e-5
            X = np.exp(-((w.r-.5)**2+(w.z+.1)**2)/.1)
            X[0] = 0
            q, F, G, M = w.stiff(p)
            H = w.solve(Pi, G, M, 1e-12)
            W = w.pull_back(p, H, w.curl(H), q, F, G, M)
            slope = []
            for dp, dPi, want in ((w.curl(X), 0, (w.face*W[0]*w.curl(X)[0]).sum()+(w.node*W[1]*w.curl(X)[1]).sum()), (0, X, (w.face*H*X).sum())):
                w.p, w.Pi = p+e*dp, Pi+e*dPi
                up = w.total()
                w.p, w.Pi = p-e*dp, Pi-e*dPi
                slope.append(((up-w.total())/(2*e), want))
            for got, want in slope:
                self.assertAlmostEqual(got/want, 1, places=4)

    def test_the_energy_lasts(self):
        for slow in (0., 1.):
            w = self.stirred(slow)
            w.charges = []
            first = w.total()
            for _ in range(50):
                w.step(.02)
            self.assertAlmostEqual(w.total()/first, 1, places=5)

    def test_a_ball_of_charge_lines_pairs_up_as_much_as_it_should(self):
        w = self.world(48, 1/32)
        self.assertAlmostEqual(w.stiff(w.p)[0].max()**.5, .4, delta=.008)
        at = w.face[1:, 0]*0+np.arange(1, w.nr+1)*w.h
        k = np.argmin(abs(at-.5))
        self.assertAlmostEqual(w.p[0, k+1, w.nz//2]*4*math.pi*at[k]**2/ps.size(.4), 1, delta=.02)

    def test_a_charge_that_moves_leaves_nothing_behind(self):
        w = self.world(32, 1/16)
        there = w.p
        for _ in range(100):
            w.hand(w.charges[0], .005)
        want = w.at_rest(w.charges)
        div = lambda p: w.ratio[1][:-1]*p[0, 1:]-w.ratio[0][:-1]*p[0, :-1]+(p[1]-np.roll(p[1], 1, 1))[:-1]
        self.assertLess(abs(div(w.p)-div(want)).max(), 1e-3*abs(div(there)).max())

    def test_a_jump_keeps_the_energy(self):
        w = self.world(32, 1/16)
        w.p = w.p+w.curl(.02*np.exp(-((w.r-.3)**2+(w.z-.1)**2)/.05)*np.minimum(1, np.arange(w.nr+1)[:, None]*w.h*4))
        first, pull = w.total(), w.pulls()[0]
        w.jump()
        self.assertAlmostEqual(w.total()/first, 1, places=7)
        self.assertGreater(w.charges[0]["at"]*pull, 0)
        self.assertAlmostEqual(w.pulls()[0]/pull, -1, delta=.05)

    def test_it_is_as_hard_to_move_as_it_should_be_in_the_open(self):
        w = ps.Round(64, 128, 1/16)
        w.put(0, .02)
        still, magnetic, own = ps.in_the_open()
        one = ps.size(.02)**2
        self.assertAlmostEqual(sum(w.carried())/one/(magnetic+own), 1, delta=.03)
        self.assertAlmostEqual(magnetic/still, 4/3, places=9)

    def test_two_charges_pull_by_the_inverse_square_law(self):
        w = ps.Round(64, 128, 1/16)
        for other in (.02, -.02):
            w.charges = [dict(at=-.4, align=.02, speed=0.), dict(at=.4, align=other, speed=0.)]
            w.p = w.at_rest(w.charges)
            left, right = w.pulls()
            law = ps.size(.02)**2/(4*math.pi*.8**2)
            self.assertAlmostEqual(left/right, -1, places=6)
            self.assertAlmostEqual(right/law*np.sign(other), 1, delta=.02)

    def test_opposite_charges_cancel_when_they_meet(self):
        w = self.world(32, 1/16)
        w.charges = [dict(at=-.02, align=.4, speed=0.), dict(at=.02, align=-.4, speed=0.)]
        w.p = w.at_rest(w.charges)
        self.assertTrue(w.cancel())
        self.assertEqual(w.charges, [])
        self.assertLess(w.total(), 1e-9)


class ArchiveTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads(ps.OUT.read_text(encoding="utf-8"))

    def test_it_holds_up(self):
        ps.check(self.data)

    def test_damage_is_noticed(self):
        def spoil(f):
            data = copy.deepcopy(self.data)
            f(data)
            with self.assertRaises(ValueError):
                ps.check(data)
        spoil(lambda d: d["runs"].pop("keep/0.4"))
        spoil(lambda d: d["runs"]["base"].update(took=float("nan")))
        spoil(lambda d: d["runs"]["base"].update(late=.01))
        spoil(lambda d: d["runs"]["aim/3.27"].update(top=1.2))
        spoil(lambda d: d["runs"]["slowed/0.9"].update(foretold=.14))
        spoil(lambda d: d["broke"].update({"slowed/0.9/0.15": [3.18, .3]}))
        spoil(lambda d: d["law"]["weak"].__setitem__(4, .9))
        spoil(lambda d: d["law"].update(alike=d["law"]["unlike"]))
        spoil(lambda d: d["long"].pop("fine"))
        spoil(lambda d: d["long"].update({"1.96": d["long"]["0.33"]}))
        spoil(lambda d: d["open"].__setitem__(1, .2))
        spoil(lambda d: d.update(met=None))
        spoil(lambda d: d["two"]["alike"][5].pop())
        spoil(lambda d: d["budget"].update(kept=0))


if __name__ == "__main__":
    unittest.main()
