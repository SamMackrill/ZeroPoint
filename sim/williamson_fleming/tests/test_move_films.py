import contextlib
import copy
from dataclasses import asdict, replace
import io
import json
import math
from pathlib import Path
import sys
import tempfile
import unittest
from unittest import mock

import numpy as np

from sim.williamson_fleming import full_aether as fa, gradual as gr, handover as ho, move_films as mf, own_light as ow


def drawn(frames, columns=9, rows=5):
    """A camera that has seen a pattern going along x by one place each frame."""
    camera = mf.Camera(ho.Carry(.02, n=32))
    x, y = np.meshgrid(np.arange(columns)-4., np.arange(rows)-2., indexing="ij")
    for i in range(frames):
        own, light = .9*np.exp(-(x*x+y*y)/8), .02*np.exp(-((x-1)**2+y*y)/4)*np.exp(.7j*i)
        camera.frames.append((i, i*1., own, -own/2, light.real, light.imag))
    return camera


class PackingTests(unittest.TestCase):
    def test_a_film_comes_back_as_it_went_in(self):
        camera = drawn(6)
        film = camera.pack()
        px, py, a, b = mf.unpack(film)
        self.assertEqual(px.shape, (6, 9, 5))
        self.assertEqual(film["first"], list(range(6)))
        for got, k, within in ((px, 2, .5/127), (py, 3, .5/127), (a, 4, film["top"]*1.1/127), (b, 5, film["top"]*1.1/127)):
            np.testing.assert_allclose(got, [f[k] for f in camera.frames], atol=within+1e-9)

    def test_big_changes_between_frames_wrap_and_come_back(self):
        camera = drawn(2)
        camera.frames[1] = (*camera.frames[1][:2], *(-x for x in camera.frames[0][2:]))
        px, *_ = mf.unpack(camera.pack())
        np.testing.assert_allclose(px[1], -px[0], atol=1/127)

    def test_places_kept_must_fall_on_the_grid(self):
        with self.assertRaises(ValueError):
            mf.Camera(ho.Carry(.02, n=60))


class PlaceTests(unittest.TestCase):
    def test_a_gradual_step_splits_the_charge(self):
        c = gr.Relay(1., 2.)
        for (time, want) in ((0., [[0., 1.]]), (1., [[0., .5], [1., .5]]), (2.5, [[1., 1.]])):
            [got] = mf.places("gradual", c, [time])
            self.assertEqual([x for x, _ in got], [x for x, _ in want])
            np.testing.assert_allclose([s for _, s in got], [s for _, s in want], atol=.06)

    def test_the_whole_charge_is_always_somewhere(self):
        for name, (kind, _, every) in mf.cases().items():
            c = mf.filmed(name)
            for q in mf.places(kind, c, np.arange(0, c.periods, every)):
                self.assertAlmostEqual(sum(s for _, s in q), 1, places=2, msg=name)


class RecordingTests(unittest.TestCase):
    def test_a_short_film_agrees_with_the_recorded_run(self):
        c = replace(dict(ho.cases())["glide/0.06"], periods=3., every=1.)
        camera = mf.Camera(c)
        r = ho.simulate(c, log=False, watch=camera)
        old = json.loads(ho.OUT.read_text(encoding="utf-8"))["runs"]["glide/0.06"]
        self.assertLess(max(mf.differs(r, old).values()), 2e-3)
        px, py, a, b = mf.unpack(camera.pack())
        middle = (px.shape[1]//2, mf.ROWS)
        # The field points straight away from the charge, or straight at it, on both sides.
        self.assertGreater(-px[0][middle[0]-2, middle[1]]*px[0][middle[0]+2, middle[1]], .05)
        self.assertLess(abs(py[0][middle[0]+2, middle[1]]), .01)
        # With its fast turning taken out, held light hardly changes from one sample to the next.
        light = a+1j*b
        self.assertGreater(abs(np.vdot(light[0], light[1]))/np.vdot(light[0], light[0]).real, .95)
        self.assertLess(abs(np.angle(np.vdot(light[0], light[1]))), .2)

    def test_a_run_that_breaks_at_another_time_is_noticed(self):
        old = json.loads(gr.OUT.read_text(encoding="utf-8"))["runs"]["walk/0.05/2.5"]
        self.assertEqual(max(mf.differs(old, old).values()), 0)
        for other in (18.35, None):
            self.assertEqual(mf.differs(dict(old, failed=other), old), {"broke": math.inf})

    def test_rounding_left_in_a_still_field_does_not_count(self):
        old = json.loads(ow.OUT.read_text(encoding="utf-8"))["runs"]["walk/random"]
        for name, off, most in (("bare_energy", 1e-16, 1e-3), ("bare_energy", 1e-3*old["rest"], math.inf)):
            i = ho.COLUMNS.index(name)
            new = dict(old, rows=[[q+off if j == i else q for j, q in enumerate(p)] for p in old["rows"]])
            self.assertLess(mf.differs(new, old)[name], most)
        self.assertGreater(mf.differs(new, old)["bare_energy"], mf.CLOSE)

    def test_readings_start_from_one(self):
        r = json.loads(ow.OUT.read_text(encoding="utf-8"))["runs"]["follow/2"]
        rows = mf.readings(r)
        self.assertEqual(rows[0][:3], [0, 1, 1])
        self.assertAlmostEqual(max(q[3] for q in rows[3:]), .2, delta=.05)


class CacheTests(unittest.TestCase):
    def setUp(self):
        kind, source, _ = mf.cases()["jump/0"]
        self.old = json.loads(mf.ARCHIVES[kind].read_text(encoding="utf-8"))["runs"][source]
        self.film = dict(solver=mf.SOLVER, config=json.loads(json.dumps(asdict(mf.filmed("jump/0")))), **{k: self.old[k] for k in ("rows", "rest", "failed")})

    def test_only_a_film_of_todays_run_is_reused(self):
        self.assertTrue(mf.sound("jump/0", self.film))
        self.assertFalse(mf.sound("jump/0", dict(self.film, solver=mf.SOLVER-1)))
        self.assertFalse(mf.sound("jump/0", dict(self.film, config=dict(self.film["config"], width=.13))))
        self.assertFalse(mf.sound("jump/0", dict(self.film, rows=[[q*1.1 for q in p] for p in self.old["rows"]])))

    def test_a_film_that_breaks_when_the_run_did_not_is_set_aside(self):
        with tempfile.TemporaryDirectory() as folder, mock.patch.object(mf.fr, "CACHE", Path(folder)), mock.patch.object(sys, "argv", ["", "--only", "jump/0"]), \
             mock.patch.object(mf, "film", lambda name: dict(self.film, failed=3., seconds=0., film=dict(t=[], blob=""))), contextlib.redirect_stdout(io.StringIO()):
            mf.path("jump/0").write_text(json.dumps(self.film), encoding="utf-8")
            mf.main()
            self.assertFalse(mf.path("jump/0").exists())
            self.assertIsNone(json.loads(mf.path("jump/0").with_suffix(".rejected").read_text(encoding="utf-8"))["differs"])


class ArchiveTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads(mf.OUT.read_text(encoding="utf-8"))

    def test_the_archive_can_be_shown(self):
        mf.check(self.data)

    def test_rates_are_those_the_limits_were_worked_out_from(self):
        trade = json.loads(ho.OUT.read_text(encoding="utf-8"))["trade"]
        k = np.linspace(.01, 60, 60001)
        wave = fa.W0*k/np.sqrt(fa.W0**2+k*k+(.06*k*k)**2)
        for (law, align, f), (*_, limit, _) in zip(self.data["rates"], trade):
            self.assertAlmostEqual(float(((math.tau*f-wave)/k).min()), limit, places=4, msg=f"{law} {align}")

    def test_damage_is_noticed(self):
        name = "jump/follow"
        def spoil(change):
            data = dict(self.data, films=dict(self.data["films"]))
            data["films"][name] = copy.deepcopy(data["films"][name])
            change(data)
            with self.assertRaises(ValueError):
                mf.check(data)
        spoil(lambda d: d["films"].pop(name))
        spoil(lambda d: d["films"][name].update(source="follow/3"))
        spoil(lambda d: d["films"][name].update(differs=.01))
        spoil(lambda d: d["films"][name].update(differs=math.nan))
        spoil(lambda d: d["films"][name].update(failed=3.))
        spoil(lambda d: d["films"][name]["places"].pop())
        spoil(lambda d: d["films"][name]["film"].update(columns=7))
        spoil(lambda d: d["films"][name]["light"][20].__setitem__(1, d["films"][name]["light"][20][1]+.1))
        spoil(lambda d: d["films"][name].update(light=[[q[0]+.01, *q[1:]] for q in d["films"][name]["light"]]))
        spoil(lambda d: d.update(rates=d["rates"][1:]))
        spoil(lambda d: d.update(rates=[[*q[:2], None] for q in d["rates"]]))


if __name__ == "__main__":
    unittest.main()
