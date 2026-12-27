"""Light round a charge that slows it: the speeds, the rates, and the packed results."""
import copy
import json
import math
from pathlib import Path
import unittest

import numpy as np

from sim.williamson_fleming import full_aether as fa, slow_light as sl

OUT = Path(sl.OUT).parent


def curl(field, h):
    d = lambda i, j: np.gradient(field[i], h, axis=j)
    return [d(2, 1)-d(1, 2), d(0, 2)-d(2, 0), d(1, 0)-d(0, 1)]


def in_space(kind, l, law, beta, m, align=.9, n=121, half=.9):
    """The rate the same light has when its energies are added up on a grid in x, y and z, with every curl taken there."""
    f, _, r, shape = sl.light(kind, law, beta, m, align, l)
    x = np.meshgrid(*(np.linspace(-half, half, n),)*3, indexing="ij")
    h, R = 2*half/(n-1), np.maximum(np.sqrt(sum(v*v for v in x)), 1e-9)
    size = align/(fa.enclosed(r, sl.WIDTH)/r**2).max()
    p = np.minimum(size*fa.enclosed(R, sl.WIDTH)/R**2, align)
    out, F, G, M = [v/R for v in x], fa.stiffness(p*p, law), fa.stiffness(p*p, law)**beta, sl.along(p, law)**m
    z = (x[0]+1j*x[1])
    slope = [l*z**(l-1), 1j*l*z**(l-1), 0*z]        # of (x + iy)^l, whose part along r drops out of r x slope
    X = [((x[(i+1) % 3]*slope[(i+2) % 3]-x[(i+2) % 3]*slope[(i+1) % 3])/R**l).real for i in range(3)]
    at = lambda s: np.interp(R, np.r_[0, r], np.r_[0, s], right=0)
    if kind == "through":       # the magnetic field runs along the shells and the pairs swing as its curl
        B = [at(shape)*v for v in X]
        v = curl(B, h)
    else:                       # the pairs swing along the shells, and M B is a curl
        v = [at(shape)*q for q in X]
        step = r[0]
        D = (np.eye(len(r)+1, len(r))-np.eye(len(r)+1, len(r), -1))/step
        weak = lambda x: 1/sl.along(np.minimum(size*fa.enclosed(x, sl.WIDTH)/x**2, align), law)**m
        A = D.T@(weak((np.arange(len(r)+1)+.5)*step)[:, None]*D)+np.diag(weak(r)*l*(l+1)/r**2)
        B = [q/M for q in curl([at(np.linalg.solve(A, shape*r)/r)*q for q in X], h)]
        inside = R < .5
        same = [np.sum((a-b)[inside]**2) for a, b in zip(curl(B, h), v)]
        assert sum(same) < .003*sum(np.sum(b[inside]**2) for b in v), "curl B isn't how fast the pairs swing"
    twist, radial = curl(v, h), sum(a*b for a, b in zip(v, out))
    line_up = np.sum(F*sum(a*a for a in v)+(sl.along(p, law)-F)*radial**2)
    move = np.sum(M*sum(b*b for b in B)+G*(sum(a*a for a in v)+sl.A**2*sum(a*a for a in twist))/fa.W0**2)
    return f, math.sqrt(line_up/move)/math.tau


class LightTest(unittest.TestCase):
    def test_speeds(self):
        for law in sl.LAWS:
            step, p = 1e-6, np.array([.3, .6, .9])
            slope = (fa.stiffness((p+step)**2, law)*(p+step)-fa.stiffness((p-step)**2, law)*(p-step))/(2*step)
            np.testing.assert_allclose(sl.along(p, law), slope, rtol=1e-6)
            across, along = sl.speeds(p, law, 1.)
            np.testing.assert_allclose(along, 1)
            self.assertTrue((across < 1).all())
            self.assertTrue((np.array(sl.speeds(p, law, 1.2)) < 1).all())
            self.assertTrue((np.array(sl.speeds(p, law, 0.)) > 1).all())

    def test_matches_the_older_solver_when_the_magnetic_constant_stays_put(self):
        for law, beta in (("share", 1.), ("share", 0.), ("barrier", 1.)):
            old, new = fa.heavier_shape(beta, law), sl.light("round", law, beta)
            self.assertAlmostEqual(new[0], old[0], delta=.001)
            self.assertAlmostEqual(new[1], old[1], delta=.002)

    def test_matches_the_ringing_heard_in_3d(self):
        # The charge's own field rings as this kind of light. gradual.py heard it on a coarse 3D grid.
        gradual = json.loads((OUT/"gradual.json").read_text(encoding="utf-8"))
        for law, key in (("share", "ringing"), ("barrier", "ringing_stiffest")):
            heard = max(gradual[key][0][1::2])
            self.assertAlmostEqual(sl.light("through", law)[0], heard, delta=.03*heard)

    def test_energies_added_up_in_space_give_the_same_rate(self):
        for kind, l, m in (("through", 1, .3), ("through", 2, 1.), ("through", 3, 1.2), ("round", 1, 0.), ("round", 1, .25)):
            f, seen = in_space(kind, l, "share", 1., m)
            self.assertAlmostEqual(f, seen, delta=.02*f, msg=f"{kind} {l} {m}")

    def test_grid_and_room_hardly_matter(self):
        for kind, law, beta, m, align, l in (("round", "share", 1., 0., .9, 1), ("through", "share", 1., 1., .9, 2),
                                             ("through", "barrier", 0., 0., .95, 5), ("through", "share", 1., 1.3, .6, 3)):
            f = sl.light(kind, law, beta, m, align, l)[0]
            self.assertAlmostEqual(sl.light(kind, law, beta, m, align, l, points=800)[0], f, delta=.001*f)
            self.assertAlmostEqual(sl.light(kind, law, beta, m, align, l, points=720, span=2.4)[0], f, delta=.001*f)

    def test_light_close_to_the_ceiling_is_judged_in_a_wide_box(self):
        # In the narrow box half of this light is far out, and it once passed for light that had got away.
        self.assertIsNotNone(sl.held("through", "share", 1., 1.3, .6, 3))
        self.assertIsNone(sl.held("round", "share", 1., 1., .9, 1))
        self.assertIsNone(sl.held("through", "share", 1., 1., .9, 20))

    def test_half_radius_is_that_of_the_swing(self):
        f, half, r, shape = sl.light("through", m=1., l=2)
        x = np.linspace(1e-3, 1.2, 6000)
        u = np.interp(x, np.r_[0, r], np.r_[0, shape*r])
        swing = np.cumsum(np.gradient(u, x)**2+6*(u/x)**2)
        self.assertAlmostEqual(float(np.interp(.5, swing/swing[-1], x)), half, delta=.003)


class ArchiveTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads(sl.OUT.read_text(encoding="utf-8"))

    def test_archive_is_whole_and_current(self):
        sl.check(self.data)
        for name, i in (("share/1/0.9/round/1", 0), ("share/1/0.9/through/2", 10), ("share/1/0.9/round/1", 10), ("barrier/0/0.8/through/4", 14)):
            law, beta, align, kind, l = name.split("/")
            self.assertEqual(self.data["runs"][name][i], sl.row(kind, law, float(beta), sl.DIALS[i], float(align), int(l)), name)

    def test_what_the_study_says(self):
        limits = self.data["limits"]
        for law in sl.LAWS:
            for beta in ("1", "0"):
                self.assertLess(limits[f"{law}/{beta}/round/1"], 1)
                for l in range(2, 6):
                    self.assertGreater(limits[f"{law}/{beta}/through/{l}"], 1)
            self.assertLess(limits[f"{law}/1/through/1"], 1)
        for align in sl.ALIGNS:
            for l in range(2, 6):
                self.assertIsNotNone(self.data["runs"][f"share/1/{align:g}/through/{l}"][sl.DIALS.index(1.)])
        for name in ("share/1/round/1", "rotor/0/through/3"):
            law, beta, kind, l = name.split("/")
            self.assertAlmostEqual(sl.limit(kind, law, float(beta), .9, int(l)), limits[name], places=6)

    def test_check_refuses_damaged_results(self):
        def spoil(change):
            data = copy.deepcopy(self.data)
            change(data)
            with self.assertRaises(ValueError):
                sl.check(data)
        name = "share/1/0.9/round/1"
        spoil(lambda d: d["runs"].pop(name))
        spoil(lambda d: d["runs"][name].pop())
        spoil(lambda d: d["runs"][name][0].__setitem__(0, None))
        spoil(lambda d: d["runs"][name][0][2].pop())
        spoil(lambda d: d["limits"].popitem())
        spoil(lambda d: d.update(dials=[0, 1]))
        spoil(lambda d: d.pop("lined"))
        spoil(lambda d: d.update(lined=[None]*sl.SHAPE))
        spoil(lambda d: d.update(ceiling=100))
        spoil(lambda d: d["runs"].update({name: 3}))
        spoil(lambda d: d["runs"][name].__setitem__(0, 3))
        spoil(lambda d: d["runs"][name][0].__setitem__(1, -1))
        spoil(lambda d: d["runs"][name][0].__setitem__(2, [0.]*sl.SHAPE))
        spoil(lambda d: d["runs"][name].__setitem__(20, d["runs"][name][0]))
        spoil(lambda d: d["limits"].update({"share/1/round/1": -1}))


if __name__ == "__main__":
    unittest.main()
