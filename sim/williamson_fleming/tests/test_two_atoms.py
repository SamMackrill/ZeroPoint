import copy
import json
import math
import unittest
from dataclasses import replace

import numpy as np

from sim.williamson_fleming import two_atoms
from sim.williamson_fleming.atom import echo, waves


class SolverTest(unittest.TestCase):
    def test_long_waves_are_alike_at_both_atoms_and_short_ones_are_not(self):
        np.testing.assert_allclose(two_atoms.shapes(np.array([1e-3]))[:, 0], 1, atol=1e-6)
        self.assertLess(abs(two_atoms.shapes(np.array([200.]))).max(), .01)
        # Averaged by hand over every way a wave can go
        z = (np.arange(4000)+.5)/2000-1
        for x in (.3, 2., 7.):
            by_hand = [(1.5*(1-z*z)*np.cos(x*z)).mean(), (.75*(1+z*z)*np.cos(x*z)).mean()]
            np.testing.assert_allclose(two_atoms.shapes(np.array([x]))[:, 0], by_hand, atol=1e-5)

    def test_a_jump_is_felt_no_sooner_than_light_could_bring_it(self):
        # Both electrons are blurs, so it starts a little before the time from middle to middle
        R = 2.
        before, after = (two_atoms.cross(R, np.linspace(*q, 81)) for q in ((0, R-8*.12), (R-8*.12, R+2)))
        for early, late in zip(before, after):
            self.assertLess(abs(early).max(), 1e-3*abs(late).max())
        np.testing.assert_allclose(two_atoms.cross(R, np.array([400.]))[0][:, 0], two_atoms.STILL/R**3, rtol=.02)

    def test_what_it_settles_to_is_the_field_of_two_blurs(self):
        for gap, width in ((.8, .12), (.8, .15), (3., .12)):
            end, change = two_atoms.settled(two_atoms.Case(apart=gap, width=width))
            r, a = gap/(2*width), 1/(4*math.pi*gap**3)
            inside, bell = math.erf(r), 2/math.sqrt(math.pi)*math.exp(-r*r)
            overlap = a*2*r**3*bell                            # left out, so that nothing is felt at once
            np.testing.assert_allclose(end-overlap, [a*(2*(inside-r*bell)-overlap/a), -a*(inside-r*bell)], rtol=1e-4, atol=2e-6)
            h = 1e-3
            low, high = (two_atoms.settled(two_atoms.Case(apart=gap+d, width=width))[0] for d in (-h, h))
            np.testing.assert_allclose(change, (high-low)/2/h, rtol=1e-3, atol=1e-5)

    def test_jumping_to_and_fro_never_gets_wilder(self):
        # If each jump were the last one turned round, the electrons would stand still on average and shed no light. Only the sums decide whether that grows.
        for c in (two_atoms.Case(apart=.8), two_atoms.Case(apart=.8, width=.15)):
            z, amount = echo(c.width)
            many = round((c.apart+two_atoms.LATE)/c.wait)
            felt, end = two_atoms.felt(c, many)[0], two_atoms.settled(c)[0]
            left = lambda q: (amount.sum().real+c.hold)/2+(amount*np.exp(-z*c.wait)*q/(1-np.exp(-z*c.wait)*q)).sum()+c.hold*q/(1-q)
            for way in (0, 1):
                other = lambda q: ((felt[way]-end[way])*q**np.arange(1, many+1)).sum()+end[way]*q/(1-q)
                for sign in (1, -1):
                    f, h = lambda q: complex(left(q)-sign*other(q)).real, 1e-4
                    grows = -f(-1.)/((f(-1+h)-f(-1-h))/2/h)          # how much further than the last each jump goes, less what makes it die out
                    self.assertLess(abs(grows), 5e-5)

    def test_how_it_changes_with_the_gap_is_right(self):
        t, h = np.array([1.3, 2.2]), 1e-3
        low, high = (two_atoms.cross(1+d, t)[0] for d in (-h, h))
        np.testing.assert_allclose(two_atoms.cross(1., t)[1], (high-low)/2/h, rtol=1e-3, atol=1e-4)

    def test_the_random_light_is_as_strong_and_as_alike_as_it_should_be(self):
        c = two_atoms.Case(apart=.8)
        pull, change = two_atoms.light(c, 1024, 64, np.random.default_rng(2))
        k, w, g = waves(c.width)
        power = g*w/2
        same, slope, bend = two_atoms.alike(k, c.apart)
        mean = lambda a, b: (a*b).mean((1, 2))
        all_ = power.sum()
        for atom in (0, 1):
            np.testing.assert_allclose(mean(pull[atom], pull[atom]), all_, rtol=.06)
            np.testing.assert_allclose(mean(change[atom], change[atom]), np.array([.2, .4, .4])*(power*k*k).sum(), rtol=.06)
        ways = two_atoms.WAYS
        np.testing.assert_allclose(mean(pull[0], pull[1]), (same@power)[ways], atol=.03*all_)
        size = math.sqrt(all_*.4*(power*k*k).sum())
        np.testing.assert_allclose(mean(pull[0], change[1]), (slope@power)[ways], atol=.03*size)
        np.testing.assert_allclose(mean(change[0], pull[1]), -(slope@power)[ways], atol=.03*size)
        np.testing.assert_allclose(mean(change[0], change[1]), -(bend@power)[ways], atol=.03*(power*k*k).sum())
        # With light of its own for each, nothing is alike
        pull, change = two_atoms.light(replace(c, shared=False), 1024, 64, np.random.default_rng(2))
        self.assertLess(abs(mean(pull[0], pull[1])).max(), .03*all_)

    def test_quantum_mechanics_gives_london_s_law_near_and_casimir_and_polder_s_far_off(self):
        # London left out how long light takes, which is fair for electrons that swing slowly
        slow, far = two_atoms.Case(hold=1e-4, apart=20.), two_atoms.Case(apart=20.)
        self.assertAlmostEqual(two_atoms.exact(slow)[0]/two_atoms.laws(slow)[0], 1, delta=.01)
        self.assertAlmostEqual(two_atoms.exact(far, 2000)[0]/two_atoms.laws(far)[1], 1, delta=.02)

    def test_the_oftener_they_jump_the_nearer_quantum_mechanics(self):
        c = two_atoms.Case(apart=.8)
        want = two_atoms.exact(c)[0]
        off = [abs(two_atoms.jumping(replace(c, wait=wait), 20000)/want-1) for wait in (.1, .05, .02)]
        self.assertGreater(off[0], off[1])
        self.assertGreater(off[1], off[2])
        self.assertLess(off[2], .003)

    def test_a_rod_twists_towards_the_line(self):
        for turn, less in ((0., False), (30., True), (60., True), (90., False)):
            pull, twist = two_atoms.exact(two_atoms.Case(apart=.8, turn=turn))
            self.assertEqual(twist < -1e-6, less)
        # Both come from the same energy: the twist is how that changes with the angle, and the pull how it changes with the gap
        h = .01
        low, high = (two_atoms.exact(two_atoms.Case(apart=.8+d, turn=30.))[1] for d in (-h, h))
        up, down = (two_atoms.exact(two_atoms.Case(apart=.8, turn=30.+d))[0] for d in (.5, -.5))
        self.assertAlmostEqual((high-low)/2/h/((up-down)/math.radians(1)), -1, delta=.01)

    def test_a_short_run_pulls_or_pushes_as_the_sums_say(self):
        for c in (two_atoms.Case(apart=.8), two_atoms.Case(apart=.8, shared=False)):
            q = two_atoms.batch(c, np.random.default_rng(4), 204.8, 256)
            got = q["pull"]-q["alone"]
            self.assertLess(abs(got.mean()-two_atoms.jumping(c, 20000)), 4*got.std()/math.sqrt(len(got)))
            self.assertGreater(abs(got.mean()), 4*got.std()/math.sqrt(len(got)))


class ArchiveTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads(two_atoms.OUT.read_text(encoding="utf-8"))

    def test_the_archive_is_whole(self):
        two_atoms.check(self.data)

    def test_a_damaged_archive_is_refused(self):
        def lose(d): d["runs"].pop("gap/2")
        def other(d): d["ours"]["wait"] = .05
        def nothing(d): d["runs"]["gap/1"]["pull"] = None
        def harder(d): d["runs"]["gap/0.8"]["pull"] *= 1.1
        def pulls(d): d["runs"]["own/1"]["pull"] *= -1
        def turned(d): d["runs"]["rod/45"]["twist"] *= -1
        def sums(d): d["runs"]["gap/1"]["says"] *= 1.1
        def short(d): d["sweep"].pop()
        def jump(d): d["sweep"][30][1] *= 1.5
        def own(d): d["own"][3][1] = 1.
        def holds(d): d["holds"][0][0] = 2.
        def rods(d): d["rods"][10][2] = .1
        for harm in (lose, other, nothing, harder, pulls, turned, sums, short, jump, own, holds, rods):
            data = copy.deepcopy(self.data)
            harm(data)
            with self.subTest(harm.__name__), self.assertRaises(ValueError):
                two_atoms.check(data)


if __name__ == "__main__":
    unittest.main()
