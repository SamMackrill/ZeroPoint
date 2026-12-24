"""Checks for the head-on collision controls, 3D search and offline recordings."""
import base64
from dataclasses import asdict, replace
import gzip
import itertools
import json
import math
import unittest

import numpy as np
import torch

from sim.williamson_fleming import collisions as c
from sim.williamson_fleming import collision_paths as paths
from sim.williamson_fleming.solver_3d import YeeSample, run_3d_simulation


class CollisionControls(unittest.TestCase):
    def test_timed_samples_leave_the_regular_solver_clock_unchanged(self):
        cfg = replace(c.BASE, n=24, absorber_width=0., periods=.12, n_snapshots=9)
        baseline = run_3d_simulation(cfg)
        requests = [0., .011, .043, .072, cfg.periods]
        received = []
        result = run_3d_simulation(cfg, on_sample=lambda s, _: received.append(s.t), sample_times=requests)
        dt = baseline["dt"]
        np.testing.assert_allclose(received, np.rint(np.array(requests)/dt)*dt, rtol=0, atol=1.e-12)
        self.assertEqual(result["time_series"], baseline["time_series"])
        self.assertEqual(result["U_end_ratio"], baseline["U_end_ratio"])
        for times in ([], [-1.], [.011, .011], [cfg.periods+dt]):
            with self.assertRaises(ValueError):
                run_3d_simulation(cfg, on_sample=lambda *_: None, sample_times=times)

    def test_solo_superposition_projected_fields_and_sampling(self):
        # Nonzero phase makes a flipped backward component or wrong sign observable.
        cfg = replace(c.BASE, n=24, absorber_width=0., packet_phase_deg=90.,
                      periods=.14, n_snapshots=10, dtype="float64")
        histories = {}
        for packet in ("forward", "backward", "both"):
            frames = []
            res = run_3d_simulation(
                replace(cfg, packet=packet), history_stride=24,
                on_sample=lambda snap, _: frames.append((snap.t, snap.E.copy(), snap.B.copy())))
            self.assertEqual(len(frames), len(res["time_series"]))
            self.assertGreater(len(frames), 5)
            self.assertLess(res["divD_rel_end"], 1.e-11)
            self.assertLess(res["divB_rel_end"], 1.e-11)
            histories[packet] = frames
        for a, b, ab in zip(*histories.values(), strict=True):
            self.assertEqual((a[0], b[0]), (ab[0], ab[0]))
            for i in (1, 2):
                np.testing.assert_allclose(ab[i], a[i]+b[i], rtol=0, atol=2.e-12)
        # A alone propagates in +z, B alone in -z.
        for key, sign in (("forward", 1), ("backward", -1)):
            _, E, B = histories[key][0]
            self.assertGreater(sign*np.cross(E, B)[..., 2].sum(), 0.)

    def test_native_energy_without_cancellation_or_halo_wrapping(self):
        # Only support far from the cube boundary. Summing shared cell energies
        # must recover the exact full-grid staggered Hamiltonian.
        cfg = replace(c.MEDIA["renew"], n=24, absorber_width=0., groups=2)
        sl = c.region(cfg)
        rng = np.random.default_rng(7)

        def components(shape):
            a = np.zeros((3, *shape, cfg.n, cfg.n, cfg.n))
            a[..., 9:15, 9:15, 9:15] = rng.normal(size=(3, *shape, 6, 6, 6))
            return tuple(torch.from_numpy(a))

        E, B, p, v = (components(s) for s in ((), (), (2,), (2,)))
        fields = YeeSample(E, B, p, v)
        for cfg in (cfg, replace(cfg, zeta=0.), replace(cfg, share=1.)):
            em, dip = c.energy_maps(cfg, fields, sl)
            expected = .5*(cfg.share*sum(f.square().sum() for f in E)+sum(f.square().sum() for f in B))
            self.assertAlmostEqual(em.sum(), float(expected), places=10)
            if cfg.share == 1.:
                self.assertFalse(dip.any())
                continue
            g = cfg.g_coupling()
            pot = sum(c._potential_V_1d(q, cfg.omega0, g, cfg.zeta, cfg.Ps).sum()
                      for q in c._edge_p2_components(*p))/3
            kinetic = sum(f.square().sum() for f in v)/(2*g)
            self.assertAlmostEqual(dip.sum(), float(pot+kinetic)/cfg.groups, places=10)
            self.assertTrue(np.all(dip >= 0))

    def test_exact_local_cancellation_and_projection_order(self):
        n, h = 4, .25
        E = np.zeros((n, n, n, 3))
        E[..., 0] = 1
        B = np.zeros_like(E)
        B[..., :2, 0] = 1
        B[..., 2:, 0] = -1
        B[..., 1] = 1
        a = c.Solo(0, E, np.zeros_like(E), np.full(E.shape[:-1], .5))
        b = c.Solo(0, np.zeros_like(B), B, np.ones(B.shape[:-1]))
        images = []
        row = c.measure(h, 1., E, B, a.energy+b.energy, a.energy*0, a, b, images)
        data = dict(zip(c.COLUMNS[3:], row, strict=True))
        self.assertEqual(data["dot"], 0.)
        self.assertEqual(data["abs_dot"], 1.)
        self.assertEqual(data["residual"], 0.)
        self.assertEqual(data["region"], 1.5)
        self.assertEqual(data["flux"], 1.)
        self.assertTrue((images[0][1, :, :2] == 1).all())
        self.assertTrue((images[0][1, :, 2:] == -1).all())
        self.assertTrue((images[0][3] == 1).all())
        self.assertFalse(images[0][4:].any())

    def test_angular_current_uses_one_common_axis(self):
        x = np.arange(6)-2.5
        X, Y, Z = np.meshgrid(x, x, x, indexing="ij")
        S = np.stack((-Y, X, Z*0), axis=-1)*math.tau
        S[:, :, :3] *= -1
        rate = c.angular_current(1., S)
        np.testing.assert_allclose(rate, np.sign(Z))

    def test_local_tracks_resolve_a_prescribed_double_turn(self):
        # Rigid rotation gives exactly two turns. This is a detector calibration,
        # never an initial condition in the propagation experiments.
        n, h = 32, 2*c.LIMIT/32
        x = (np.arange(n)+.5-n/2)*h
        X, Y, Z = np.meshgrid(x, x, x, indexing="ij")
        energy = np.ones_like(X)
        flow = 2*math.tau*np.stack((-Y, X, Z*0), axis=-1)
        tracks = paths.LocalTracks((12, 12, 12), h, energy)
        times = []
        for i in range(paths.STEPS+1):
            times.append(i/paths.STEPS)
            tracks.sample(i, times, energy, flow)
        for cadence in ("fine", "coarse"):
            result = tracks.result(times)[cadence]
            self.assertGreater(result["resolved"], 200)
            self.assertEqual(result["forward"], result["resolved"])
            self.assertEqual(result["backward"], 0)
            self.assertAlmostEqual(result["max_abs"], 2., delta=.02)
            self.assertGreaterEqual(result["long_enough"], result["resolved"])

    def test_travel_limit_covers_tilted_paths_and_skips_escapes(self):
        # A circle about x crosses the z axis. Its length still permits
        # two turns about a different, fully resolved axis.
        h = .1
        group = paths.CycleTracers(np.zeros((3, 3)), h, 1., 0.)
        group.positions = [np.array([[0., h*math.cos(t), h*math.sin(t)],
                                     [.01*t, 0., 0.], [0., 0., t]])
                           for t in np.linspace(0., 2*math.tau, 129)]
        group.alive[2] = False
        result = paths.travel_limit(group)
        self.assertEqual(result["local"], 2)
        self.assertEqual(result["long_enough"], 1)
        self.assertAlmostEqual(result["longest"], 256*h*math.sin(math.pi/64))
        self.assertAlmostEqual(result["min_length"], 1.9*math.pi*h)
        group.alive[:] = False
        self.assertIsNone(paths.travel_limit(group)["longest"])

    def test_two_windows_match_all_disjoint_pairs(self):
        rng = np.random.default_rng(789)
        for n, w in ((4, 1), (5, 2), (6, 3)):
            for _ in range(3):
                a = rng.random((n, n, n))
                found = c.two_windows(a, w)
                coords = itertools.product(range(n-w+1), repeat=3)
                sums = {p: a[tuple(slice(i, i+w) for i in p)].sum() for p in coords}
                best = max(min(sums[x], sums[y]) for x, y in itertools.combinations(sums, 2)
                           if max(abs(i-j) for i, j in zip(x, y)) >= w)
                self.assertAlmostEqual(found[1][0], best)
                for value, corner in found:
                    self.assertAlmostEqual(value, sums[corner])
        # A single concentrated peak must not count twice, even at a tie.
        a = np.zeros((8, 8, 8))
        a[4, 4, 4] = 11.
        self.assertEqual(c.two_windows(a, 3)[1][0], 0.)
        a[4, 1, 4] = 7.
        self.assertEqual(c.two_windows(a, 3)[1][0], 7.)

    def test_volume_bins_preserve_both_energy_sums_and_axes(self):
        rng = np.random.default_rng(429)
        em, dip = rng.random((2, 8, 8, 8))
        sample = c.volume_bins(em, dip)
        self.assertEqual(sample.shape, (2, 4, 4, 4))
        np.testing.assert_allclose(sample.sum(axis=(1, 2, 3))*8, [em.sum(), dip.sum()])
        self.assertAlmostEqual(sample[1, 2, 1, 0], dip[4:6, 2:4, :2].mean())

    def test_box_identity_follows_position_not_small_energy_differences(self):
        rank = [1, 1, .8, .5, .200001, .2, .11, .01, -.03, .1, .11]
        a, b = [0, 0, .27], [0, 0, -.27]
        f = dict(zip(c.FOLLOW_COLUMNS, c.spatial_order(rank+a+b), strict=True))
        self.assertEqual((f["z1"], f["box1"], f["net1"], f["gross1"]), (-.27, .2, -.03, .11))
        g = dict(zip(c.FOLLOW_COLUMNS, c.spatial_order(rank+b+a), strict=True))
        self.assertEqual((g["z1"], g["box1"], g["net1"], g["gross1"]), (-.27, .200001, .01, .1))

    def test_bad_geometry_and_launch_parameters_rejected(self):
        for cfg in (replace(c.BASE, n=63), replace(c.BASE, n=62), replace(c.BASE, absorber_width=1.1)):
            with self.assertRaises(ValueError):
                c.region(cfg)
        for fields in (dict(packet="third"), dict(packet_distance=-1.), dict(packet_phase_deg=math.inf)):
            with self.assertRaises(ValueError):
                run_3d_simulation(replace(c.BASE, n=16, **fields))
        with self.assertRaises(ValueError):
            run_3d_simulation(c.BASE, history_stride=0)
        with self.assertRaises(ValueError):
            c.two_windows(np.zeros((3, 3, 3)), 2)



def check_projection(test, pixels, scale, h, values, levels):
    """Rounding a square-root amplitude by half a level bounds its integral error."""
    q = pixels.astype(np.float64)
    integral = (q*abs(q)).sum(axis=(1, 2))*(scale*h*h/levels**2)
    error = (abs(q)+.25).sum(axis=(1, 2))*(scale*h*h/levels**2)
    test.assertTrue(np.all(abs(integral-values) <= error+1.e-6))


class CollisionArchive(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads(c.OUT.read_text(encoding="utf-8"))

    def test_complete_configuration_and_audit(self):
        data = self.data
        for name, fields in (("columns", c.COLUMNS), ("channels", c.MAPS), ("followColumns", c.FOLLOW_COLUMNS)):
            self.assertEqual(data[name], list(fields))
        self.assertEqual((data["limit"], data["window"], data["size"]), (c.LIMIT, c.WINDOW, c.SIDE))
        for name, base in c.cases():
            for same in (True, False):
                key = name+("_same" if same else "_opposite")
                with self.subTest(key=key):
                    run = data["follow" if name in c.FOLLOW else "runs"][key]
                    self.assertEqual(run["config"], asdict(replace(base, same_helicity=same)))
                    self.assertEqual("movie" in run, name in c.MEDIA or name in c.FOLLOW)
                    rows = np.asarray(run["rows"])
                    self.assertTrue(np.isfinite(rows).all())
                    self.assertEqual(rows[0, 0], 0.)
                    self.assertTrue((np.diff(rows[:, 0]) > 0).all())
                    self.assertLess(abs(rows[-1, 0]-base.periods), run["dt"])
                    self.assertGreaterEqual(len(rows), base.n_snapshots)
                    self.assertAlmostEqual(sum(s["U0"] for s in run["solo"])/run["release"], 1., delta=.001)
                    self.assertLess(max(run["error"], *(s["delta_U"] for s in run["solo"])), .001)

    def test_independent_path_runs_and_reconstructed_excursions(self):
        clips = json.loads(paths.OUT.read_text(encoding="utf-8"))
        self.assertEqual(clips["steps"], paths.STEPS)
        self.assertEqual(clips["markers"], paths.NUM_MARKERS)
        for key, cfg in paths.cases():
            with self.subTest(run=key):
                run = clips["runs"][key]
                self.assertEqual(run["config"], asdict(cfg))
                self.assertLess(run["error"], .001)
                name = "soft"+key.removeprefix("64")
                early = self.data["runs"][name]
                self.assertAlmostEqual(early["rows"][-1][3], run["cohorts"][0]["region"], delta=2.e-6)
                if cfg.n in (64, 80):
                    follow = self.data["follow"]["follow"+key]
                    end = dict(zip(c.FOLLOW_COLUMNS, follow["rows"][-1], strict=True))
                    self.assertAlmostEqual(run["cohorts"][1]["region"], end["region"], delta=2.e-6)
                    self.assertAlmostEqual(run["cohorts"][1]["windows"][1]["weaker"], end["weaker"], delta=2.e-6)
                for start, cohort in zip(paths.STARTS, run["cohorts"], strict=True):
                    for time, goal in ((cohort["start"], start), (cohort["end"], start+1)):
                        self.assertLessEqual(abs(time-goal), .501*run["dt"])
                    self.assertEqual(len(cohort["tracks"]), 2)
                    for v in cohort["windows"]:
                        x, y = np.asarray(v["centres"])
                        self.assertLessEqual(v["weaker"]*2, cohort["region"]+1.e-8)
                        self.assertAlmostEqual(v["gap"], np.linalg.norm(np.maximum(abs(x-y)-v["side"], 0.)))
                    for track in cohort["tracks"]:
                        t, x, y, z = np.array(track["path"]["points"]).T
                        theta = np.unwrap(np.arctan2(y, x))
                        turns = abs(theta-theta[0])/math.tau
                        self.assertEqual(len(t), paths.STEPS+1)
                        self.assertTrue((np.diff(t) > 0).all())
                        self.assertEqual((t[0], t[-1]), (cohort["start"], cohort["end"]))
                        self.assertAlmostEqual(turns.max(), track["fine"]["max_excursion"], places=10)
                        self.assertGreater(np.hypot(x, y).min(), cfg.box_length/(2*cfg.n))
                        self.assertLess(np.sqrt(x*x+y*y+z*z).max(), c.WINDOW/2)
                        length = np.linalg.norm(np.diff(np.array([x, y, z]), axis=1), axis=0).sum()
                        self.assertLessEqual(length, track["fine"]["longest"]+1.e-12)
                        for stats in (track["fine"], track["coarse"]):
                            self.assertTrue(0 < stats["resolved"] <= stats["local"] <= paths.NUM_MARKERS)
                            self.assertTrue(stats["reached"] <= stats["long_enough"] <= stats["local"])
                            self.assertAlmostEqual(stats["min_length"], 1.9*math.pi*cfg.box_length/cfg.n)
                            self.assertEqual(stats["long_enough"] > 0, stats["longest"] >= stats["min_length"])
                            self.assertLessEqual(stats["max_excursion"]*math.pi*cfg.box_length/cfg.n,
                                                 stats["longest"]+1.e-12)
                            self.assertGreaterEqual(stats["max_excursion"], stats["max_abs"])

    def test_budget_interference_and_signed_rates(self):
        for key, run in self.data["runs"].items():
            with self.subTest(key=key):
                t = np.asarray(run["rows"])
                r = dict(zip(c.COLUMNS, t.T, strict=True))
                np.testing.assert_allclose(r["region"], r["em"]+r["dipoles"], atol=2.e-9)
                np.testing.assert_allclose(r["region"], r["minus"]+r["plus"], atol=2.e-9)
                self.assertTrue((r["region"] <= r["interior"]+1.e-6).all())
                self.assertTrue((r["overlap"] <= r["apart"]+1.e-6).all())
                self.assertTrue((abs(r["dot"]) <= r["abs_dot"]+1.e-6).all())
                for side in ("minus", "plus"):
                    self.assertTrue((abs(r["turn_"+side]) <= r["gross_"+side]+1.e-8).all())
                gap = r["box"][-1]+run["absorbed"]-run["work"]-1
                self.assertAlmostEqual(abs(gap), run["error"], places=8)
                self.assertLess(r["residual"][0], 2.e-6)
                if run["config"]["zeta"] == 0.:
                    self.assertLess(max(r["residual"]), 3.e-6)
                if key.startswith("vacuum"):
                    self.assertGreater(max(r["abs_dot"]), .45)
                    if key.endswith("_same"):
                        self.assertGreater(max(abs(r["dot"])), .6)
                    else:
                        self.assertLess(max(abs(r["dot"])), 1.e-6)
                    self.assertLess(r["region"][-1], 1.e-4)

    def test_projected_movies_match_full_volume_integrals(self):
        for key, run in self.data["runs"].items():
            if "movie" not in run:
                continue
            with self.subTest(key=key):
                rows = np.asarray(run["rows"])
                m = run["movie"]
                raw = gzip.decompress(base64.b64decode(m["blob"], validate=True))
                q = np.frombuffer(raw, np.int8).reshape(len(rows), len(c.MAPS), c.SIDE, c.SIDE)
                self.assertEqual(m["scale"][3], m["scale"][4])
                self.assertEqual(m["scale"][5], m["scale"][6])
                h = run["config"]["box_length"]/run["config"]["n"]
                for i, name in ((0, "region"), (1, "dot"), (2, "residual"), (5, "turn_minus"), (6, "turn_plus")):
                    values = rows[:, c.COLUMNS.index(name)]
                    if name == "residual":
                        values = values**2
                    check_projection(self, q[:, i], m["scale"][i], h, values, 127)

    def test_extended_search_disjoint_boxes_shared_clock_and_brightness(self):
        reference = np.array(self.data["follow"]["follow64_same"]["rows"])[:, 0]
        for key, run in self.data["follow"].items():
            with self.subTest(key=key):
                cfg = run["config"]
                rows = np.asarray(run["rows"])
                r = dict(zip(c.FOLLOW_COLUMNS, rows.T, strict=True))
                np.testing.assert_array_equal(r["t"], reference)
                self.assertTrue((r["weaker"] <= r["stronger"]+1.e-9).all())
                self.assertTrue((r["weaker"]+r["stronger"] <= r["region"]+1.e-9).all())
                self.assertTrue((2*r["solo_weaker"] <= r["apart"]+1.e-9).all())
                for j in ("1", "2"):
                    self.assertTrue((abs(r["net"+j]) <= r["gross"+j]+1.e-9).all())
                centres = rows[:, -6:].reshape(-1, 2, 3)
                self.assertTrue((r["z1"] <= r["z2"]).all())
                np.testing.assert_equal(np.minimum(r["box1"], r["box2"]), r["weaker"])
                np.testing.assert_equal(np.maximum(r["box1"], r["box2"]), r["stronger"])
                self.assertTrue((abs(centres)+c.WINDOW/2 <= c.LIMIT+1.e-9).all())
                gap = abs(centres[:, 1]-centres[:, 0]).max(axis=1)
                self.assertTrue((gap >= c.WINDOW-1.e-9).all())
                # An independent run at twice the output cadence must reproduce
                # all shared samples, apart from the truncated last step.
                short_key = key.replace("follow64", "soft").replace("follow80", "soft80")
                short = np.asarray(self.data["runs"][short_key]["rows"])[:-1]
                shared = rows[:2*len(short):2]
                np.testing.assert_allclose(shared[:, 0], short[:, 0], atol=1.e-9, rtol=0)
                np.testing.assert_allclose(shared[:, 1:4], short[:, [3, 5, 6]], atol=2.e-6, rtol=0)
                m = run["movie"]
                ids = m["indices"]
                self.assertEqual((ids[0], ids[-1]), (0, len(rows)-1))
                self.assertTrue((np.diff(ids) > 0).all())
                raw = gzip.decompress(base64.b64decode(m["blob"], validate=True))
                n = cfg["n"]//2
                q = np.frombuffer(raw, np.uint8).reshape(len(ids), 2, n, n)
                for view in (0, 1):
                    check_projection(self, q[:, view], m["scale"], cfg["box_length"]/cfg["n"],
                                     r["region"][ids], 255)
                v = run["volume"]
                self.assertEqual(v["size"], n//2)
                raw = gzip.decompress(base64.b64decode(v["blob"], validate=True))
                voxels = np.frombuffer(raw, np.uint8).reshape(len(ids), 2, n//2, -1)
                h = cfg["box_length"]/cfg["n"]*2
                for i, component in enumerate((r["region"]-r["dipoles"], r["dipoles"])):
                    check_projection(self, voxels[:, i], v["scale"]*h, h, component[ids], 255)
