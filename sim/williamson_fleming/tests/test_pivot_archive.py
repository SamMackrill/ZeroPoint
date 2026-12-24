"""Conservation, sampling, controls and replays in the distributed recordings."""
import base64
from dataclasses import asdict
import gzip
import json
import math
import unittest

import numpy as np

from sim.williamson_fleming import pivot as p, pivot_modes as modes
from sim.williamson_fleming import pivot_paths as late, pivot_return as r


class Archive(unittest.TestCase):
    def check_audit(self, a):
        self.assertGreater(a["U0"], 0)
        self.assertGreater(a["dt"], 0)
        self.assertGreaterEqual(a["absorbed"], 0)
        self.assertAlmostEqual(abs(a["end"]+a["absorbed"]-1), a["error"], places=12)
        self.assertLess(a["error"], .001)

    def record(self, run, columns, times):
        self.check_audit(run["audit"])
        table = np.asarray(run["rows"], float)
        self.assertEqual(table.shape, (len(times), len(columns)))
        values = dict(zip(columns, table.T, strict=True))
        for key, a in values.items():
            if key != "longitudinal":
                self.assertTrue(np.isfinite(a).all(), key)
        self.assertTrue((np.diff(table[:, 0]) > 0).all())
        np.testing.assert_allclose(table[:, 0], times, atol=.501*run["audit"]["dt"], rtol=0)
        np.testing.assert_allclose(values["region"], values["em"]+values["dipoles"]+values["pivot"], atol=2.e-14)
        self.assertTrue((table[:, 1:5] >= 0).all())
        self.assertLess(max(values["region"]), 1.001)
        return values


class Formation(Archive):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads(p.OUT.read_text(encoding="utf8"))
        cls.runs = cls.data["runs"]

    def test_launch_controls_and_decomposition(self):
        self.assertEqual(self.data["columns"], list(p.COLUMNS))
        self.assertEqual(len(self.runs), 2*len(dict(p.cases())))
        for name, trial in p.cases():
            for same in [True, False]:
                key = name+("_same" if same else "_opposite")
                with self.subTest(key=key):
                    run = self.runs[key]
                    self.assertEqual(run["trial"], asdict(trial))
                    self.assertEqual(run["config"], asdict(trial.config(same)))
                    self.assertEqual("movie" in run, trial.movie)
                    self.assertEqual(len(run["solo"]), 2)
                    for audit in run["solo"]:
                        self.check_audit(audit)
                        self.assertEqual(audit["dt"], run["audit"]["dt"])
                    q = self.record(run, p.COLUMNS, p.TIMES)
                    np.testing.assert_allclose(q["pivot"], q["positive"]+q["negative"], atol=1.e-15)
                    np.testing.assert_allclose(q["positive"], q["negative"], atol=1.e-12)
                    self.assertTrue((q["pivot"] <= q["pivot_box"]+1.e-15).all())
                    self.assertTrue(((q["tilt_deg"] >= 0) & (q["tilt_deg"] <= 90.)).all())
                    a, b, d = [np.sqrt(q[k]) for k in ("pivot", "solo", "difference")]
                    self.assertTrue((abs(a-b) <= d+1.e-13).all())
                    self.assertTrue((d <= a+b+1.e-13).all())
                    if name in ("vacuum", "seed"):
                        self.assertLess(np.ptp(q["pivot_box"]+q["longitudinal"]), .0001)
                        self.assertTrue(np.isfinite(q["longitudinal"]).all())
                    else:
                        self.assertTrue(np.isnan(q["longitudinal"]).all())
                    if not trial.supplied:
                        self.assertEqual(q["pivot_box"][0], 0.)
                    if name in ("vacuum", "linear"):
                        self.assertLess(max(q["pivot"]), 1.e-25)
                    if name in ("vacuum", "linear", "seed", "absorber"):
                        self.assertLess(max(q["difference"]), 1.e-25)
                    if name == "seed":
                        self.assertGreater(q["pivot"][0], .1)
                        self.assertGreater(max(q["tilt_deg"]), 20.)
                    if name == "absorber":
                        self.assertGreater(max(q["pivot"]), .0001)
                    if trial.medium == "soft":
                        self.assertGreater(max(q["difference"]), .01)

    def test_decoded_layers_and_linearity(self):
        self.assertEqual(self.data["planes"], list(p.PLANES))
        self.assertEqual(self.data["layers"], list(p.LAYERS))
        self.assertEqual(self.data["arrows"], list(p.ARROWS))
        self.assertEqual(self.data["size"], p.c.SIDE)
        for key, run in self.runs.items():
            if "movie" not in run:
                continue
            with self.subTest(key=key):
                movie = run["movie"]
                n = p.c.SIDE
                def decode(name, *shape):
                    a = gzip.decompress(base64.b64decode(movie[name], validate=True))
                    return np.frombuffer(a, np.int8).reshape(len(p.TIMES), len(p.PLANES), *shape)
                q = decode("layers", len(p.LAYERS), n, n)
                flow = decode("arrows", 8, 8, len(p.ARROWS))
                self.assertGreater(movie["rate"], 0.)
                self.assertEqual(np.max(np.abs(flow)), 127)
                self.assertEqual(np.max(q[:, :, 0]), 127)
                self.assertGreaterEqual(q[:, :, 0].min(), 0)
                self.assertTrue((np.array(movie["scale"]) > 0).all())
                if not run["trial"]["supplied"]:
                    self.assertFalse(q[0, :, 1:3].any())
                if run["config"]["zeta"] == 0:
                    self.assertFalse(q[:, :, 2].any())
                # Delta and both input maps were quantised independently.
                # Invert the square-root encoding and bound the quantisation error.
                maps = q.astype(float)/127
                maps = maps*abs(maps)*np.array(movie["scale"])[None, None, :, None, None]
                discrepancy = maps[:, :, 1]-maps[:, :, 4]-maps[:, :, 2]
                self.assertLessEqual(abs(discrepancy).max(), sum(movie["scale"][j] for j in (1, 2, 4))/127+1.e-12)
                if run["trial"]["medium"] == "soft":
                    self.assertGreater(q[:, :, 1].max(), 100)
                    self.assertLess(q[:, :, 1].min(), -100)
                    self.assertGreater(np.max(abs(q[:, :, 2])), 50)
                    self.assertGreater(np.max(abs(flow[..., 2:])), 20)


class RetentionAndMotion(Archive):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads(late.OUT.read_text(encoding="utf8"))
        cls.runs = cls.data["runs"]

    def test_forward_pulse_uses_its_own_launch_energy(self):
        singles = self.data["single"]
        self.assertEqual(len(singles), 2*len(dict(late.cases())))
        for key, trial in late.cases():
            for flag in ("on", "off"):
                with self.subTest(grid=key, flag=flag):
                    control = singles[f"{key}_{flag}"]
                    joint = self.runs[f"{key}_{flag}_same"]
                    self.assertEqual(control["config"], asdict(trial.config(True, "forward")))
                    self.assertEqual(control["enabled"], flag == "on")
                    self.assertEqual(control["audit"]["dt"], joint["audit"]["dt"])
                    self.assertAlmostEqual(control["audit"]["U0"]/joint["audit"]["U0"], .5, delta=.001)
                    self.assertFalse(control["cohorts"])
                    q = self.record(control, late.COLUMNS, late.TIMES)
                    self.assertEqual(q["pivot"][0], 0.)
                    self.assertEqual(bool(q["pivot"].any()), flag == "on")
                    self.assertEqual(list(q["t"]), [row[0] for row in joint["rows"]])
                    self.assertGreater(q["region"][0], .8)
            self.assertEqual(singles[key+"_on"]["audit"]["U0"], singles[key+"_off"]["audit"]["U0"])

    def test_time_step_controls_preserve_the_launch(self):
        for base, half in (("64", "half"), ("192", "half192")):
            for flag in ("on", "off"):
                for packet in ("same", "opposite", "single"):
                    with self.subTest(grid=base, flag=flag, packet=packet):
                        if packet == "single":
                            runs, suffix = self.data["single"], "_"+flag
                        else:
                            runs, suffix = self.runs, f"_{flag}_{packet}"
                        a, b = runs[base+suffix], runs[half+suffix]
                        self.assertEqual(a["config"], b["config"])
                        self.assertEqual(a["audit"]["dt"]/2, b["audit"]["dt"])
                        self.assertEqual(a["audit"]["U0"], b["audit"]["U0"])
                        np.testing.assert_allclose(a["rows"][0], b["rows"][0], rtol=0, atol=1.e-13)
        # The spatial sensitivity curves change only h at a fixed clock.
        for suffix in ("on_same", "off_same", "on_opposite", "off_opposite"):
            ref = self.runs["192_"+suffix]
            for grid in ("128", "160"):
                test = self.runs[grid+"_"+suffix]
                self.assertEqual(test["audit"]["dt"], ref["audit"]["dt"])
                np.testing.assert_array_equal(np.array(test["rows"])[:, 0], np.array(ref["rows"])[:, 0])

    def test_pairs_spectra_and_independent_clocks(self):
        self.assertEqual(self.data["columns"], list(late.COLUMNS))
        self.assertEqual(self.data["spectrum_columns"], list(modes.COLUMNS))
        self.assertEqual(self.data["planes"], {k: list(v) for k, v in late.PLANES.items()})
        self.assertEqual(self.data["floors"], list(late.FLOORS))
        self.assertEqual(self.data["starts"], list(late.STARTS))
        self.assertEqual(self.data["times"], late.TIMES.tolist())
        self.assertEqual(len(self.runs), 4*len(dict(late.cases())))
        early = json.loads(p.OUT.read_text(encoding="utf8"))["runs"]
        for key, trial in late.cases():
            for same in [True, False]:
                hand = "same" if same else "opposite"
                on, off = [self.runs[f"{key}_{flag}_{hand}"] for flag in ("on", "off")]
                for run in (on, off):
                    with self.subTest(grid=key, hand=hand, enabled=run["enabled"]):
                        self.assertEqual(run["config"], asdict(trial.config(same)))
                        self.assertEqual(run["trial"], asdict(trial))
                        self.assertEqual(run["enabled"], run is on)
                        self.assertEqual(len(run["cohorts"]), len(late.STARTS) if trial.trace else 0)
                        q = self.record(run, late.COLUMNS, late.TIMES)
                        self.assertTrue((2*q["weaker"] <= q["region"]+1.e-13).all())
                        self.assertEqual(q["pivot"][0], 0.)
                        self.assertEqual(max(q["pivot"]) > .01, run["enabled"])
                        if run is off:
                            self.assertFalse(q["pivot"].any())
                        self.assertGreater(run["audit"]["absorbed"], .10)
                        spectrum = np.asarray(run["spectrum"])
                        self.assertEqual(spectrum.shape, (len(modes.TIMES), len(modes.COLUMNS)))
                        np.testing.assert_allclose(spectrum[:, 0], modes.TIMES, atol=.501*run["audit"]["dt"], rtol=0)
                        self.assertTrue(np.isfinite(spectrum).all() and (spectrum[:, 1:] >= 0).all())
                        self.assertTrue((spectrum[:, 2:] <= spectrum[:, 1:2]).all())
                        self.assertTrue((spectrum[::16, 1] <= q["dipoles"][-3:]).all())
                self.assertEqual(on["audit"]["U0"], off["audit"]["U0"])
                np.testing.assert_allclose(on["rows"][0], off["rows"][0], atol=1.e-13)
                if key == "64":
                    # The first two periods have every third short sample in common.
                    a = np.asarray(early["open_"+hand]["rows"], float)[::3, :5]
                    b = np.asarray(on["rows"])[:len(a), :5]
                    np.testing.assert_allclose(a, b, atol=5.e-13, rtol=0)

    def test_each_stored_marker_and_projection(self):
        for key, run in self.runs.items():
            h = run["config"]["box_length"]/run["config"]["n"]
            for start, cohort in zip(late.STARTS, run["cohorts"]):
                self.assertAlmostEqual(cohort["start"], start, delta=.501*run["audit"]["dt"])
                self.assertAlmostEqual(cohort["end"], start+1, delta=.501*run["audit"]["dt"])
                self.assertEqual(len(cohort["tracks"]), 2)
                for track in cohort["tracks"]:
                    chosen = set()
                    for name, axes in late.PLANES.items():
                        with self.subTest(key=key, start=start, plane=name):
                            view = track["views"][name]
                            for cadence in ("fine", "coarse"):
                                stats = view[cadence]
                                self.assertLessEqual(stats["local"], late.paths.NUM_MARKERS)
                                self.assertLessEqual(stats["resolved"], stats["local"])
                                self.assertLessEqual(stats["long_enough"], stats["local"])
                                self.assertAlmostEqual(stats["min_length"], 1.9*math.pi*h)
                                self.assertEqual(len(stats["direction"]), len(late.FLOORS))
                                previous = stats["local"]
                                for d in stats["direction"]:
                                    self.assertLessEqual(d["resolved"], previous)
                                    previous = d["resolved"]
                                    self.assertLessEqual(d["in_band"], d["resolved"])
                                    self.assertLessEqual(d["both"], min(stats["in_band"], d["in_band"]))
                                    self.assertLessEqual(d["paired"], min(d["in_band"], d["twist_resolved"]))
                                    self.assertLessEqual(d["locked"], d["paired"])
                            info = view["fine"]["direction"][1]
                            e = view["example"]
                            self.assertEqual(e is None, info["resolved"] == 0)
                            if e is None:
                                continue
                            self.assertTrue(0 <= e["marker"] < late.paths.NUM_MARKERS)
                            chosen.add(str(e["marker"]))
                            pts = np.array(track["points"][str(e["marker"])])
                            self.assertEqual(pts.shape, (late.STEPS+1, 10))
                            self.assertTrue(np.isfinite(pts).all())
                            np.testing.assert_allclose(pts[:, 0], start+np.arange(late.STEPS+1)/late.STEPS,
                                                       atol=.501*run["audit"]["dt"], rtol=0)
                            pos, v = pts[:, 1:4], pts[:, 4:7]
                            self.assertLessEqual(np.linalg.norm(pos, axis=1).max(), p.c.WINDOW/2+1.e-9)
                            self.assertLessEqual(np.linalg.norm(v, axis=1).max(), 1/math.sqrt(run["config"]["share"])+1.e-9)
                            self.check_example(pos, v, pts[:, 7:], e, view["fine"], h, axes)
                    self.assertEqual(set(track["points"]), chosen)

    def check_example(self, pos, v, field, e, stats, h, axes):
        velocity = v[:, axes]
        radii = np.linalg.norm(velocity, axis=1)
        self.assertGreaterEqual(radii.min(), late.FLOORS[1]-1.e-8)
        phase = np.unwrap(np.arctan2(velocity[:, 1], velocity[:, 0]))
        self.assertLess(abs(np.diff(phase)).max(), math.pi/2+1.e-8)
        d = stats["direction"][1]
        self.assertLessEqual(abs(phase-phase[0]).max()/math.tau, d["peak"]+1.e-7)
        if d["in_band"]:
            self.assertLessEqual(abs(abs(phase[-1]-phase[0])/math.tau-2), .1+1.e-7)
        clearance, angle = late.winding(pos[:, None, axes], False)
        self.assertEqual(e["position_resolved"], bool(clearance[0] > h/2))
        if e["position_resolved"]:
            self.assertLessEqual(abs(angle).max(), stats["max_excursion"]+1.e-7)
        ok, _ = late.electric_twist(v[:, None], field[:, None])
        self.assertEqual(e["twist_resolved"], bool(ok[0]))


class IndependentReturn(Archive):
    def test_forecast_and_displacement(self):
        archive = json.loads(r.OUT.read_text(encoding="utf8"))
        self.assertEqual(archive["columns"], list(r.COLUMNS))
        self.assertEqual(archive["sampling"], r.SAMPLING)
        self.assertEqual(archive["split"], r.SPLIT)
        self.assertEqual(archive["frequencies"], r.FREQUENCIES.tolist())
        self.assertEqual(archive["grids"], list(r.GRIDS))
        runs = archive["runs"]
        self.assertEqual(len(runs), 4*len(r.GRIDS))
        long = json.loads(late.OUT.read_text(encoding="utf8"))["runs"]
        for key, item in runs.items():
            with self.subTest(key=key):
                self.assertEqual(item["config"], long[key]["config"])
                self.assertEqual(item["enabled"], long[key]["enabled"])
                self.check_audit(item["audit"])
                for k, value in item["audit"].items():
                    self.assertAlmostEqual(value, long[key]["audit"][k], places=11)
                self.assertEqual(len(item["probes"]), 2)
                for box in item["probes"]:
                    full = box["full"]
                    table = np.array(full["rows"])
                    self.assertEqual(table.shape, (len(r.TIMES), len(r.COLUMNS)))
                    np.testing.assert_allclose(table[:, 0], r.TIMES, atol=.501*item["audit"]["dt"], rtol=0)
                    self.assertTrue(np.isfinite(table).all())
                    self.assertTrue((table[:, 3:] >= 0).all())
                    self.assertAlmostEqual(table[:r.SPLIT, 3].mean(), 1., places=8)
                    # The projection has unit norm. Its residual cannot exceed the whole field residual.
                    self.assertTrue((((table[:, 1]-table[:, 2])**2) <= table[:, 4]+1.e-8).all())
                    self.assertEqual(len(full["scan"]), len(r.FREQUENCIES))
                    self.assertGreaterEqual(full["fraction"]+1.e-8, max(full["scan"]))
                    self.assertEqual(len(box["cycles"]), len(r.STARTS))
                    for sample in ("full", "half"):
                        q = box[sample]
                        self.assertTrue(0 <= q["fraction"] <= 1.000001 and q["skill"] <= 1.000001)
                        self.assertTrue(r.FREQUENCIES[0] <= q["frequency"] <= r.FREQUENCIES[-1])
                        for n, point in zip(r.MULTIPLES, q["returns"], strict=True):
                            self.assertEqual(point["cycles"], n)
                            for m in ("field", "matter"):
                                self.assertGreater(point[m]["count"], 0)
                                self.assertLessEqual(abs(point[m]["cosine"]), 1.000001)
                                self.assertGreaterEqual(point[m]["error"], 0.)
                    for origin, cycle in zip(r.STARTS, box["cycles"], strict=True):
                        self.assertEqual(cycle["steps"], round(r.SAMPLING/full["frequency"]))
                        self.assertAlmostEqual(cycle["start"], origin, delta=.501*item["audit"]["dt"])
                        for cadence in ("fine", "coarse"):
                            q = cycle[cadence]
                            expected = 1/full["frequency"]
                            self.assertAlmostEqual(q["end"]-cycle["start"], expected, delta=2/r.SAMPLING)
                            self.assertLessEqual(q["long_enough"], q["local"])
                            if q["local"]:
                                self.assertEqual(q["longest"] >= q["min_length"], bool(q["long_enough"]))
                            for plane in q["planes"].values():
                                self.assertLessEqual(plane["in_band"], q["long_enough"])
                                self.assertLessEqual(plane["resolved"], q["local"])


class FixedPair(Archive):
    def test_repeated_starts_and_resolution(self):
        from sim.williamson_fleming import pivot_refinement as s
        check = json.loads(s.OUT.read_text(encoding="utf8"))
        original = json.loads(late.OUT.read_text(encoding="utf8"))["runs"][s.REFERENCE]
        ref = s.reference(original)
        self.assertEqual(check["reference"], ref)
        self.assertEqual(check["columns"], list(s.COLUMNS))
        self.assertEqual(set(check["runs"]), set(s.TRIALS))
        window = original["cohorts"][ref["window"]]
        for box, track in enumerate(window["tracks"]):
            marker = ref["markers"][box]["marker"]
            points = np.asarray(track["points"][str(marker)])
            record = check["runs"]["128"]["tracks"][box][str(late.STEPS)]
            for offset, key in [(1, "position"), (4, "direction")]:
                a, b = late.PLANES[ref["plane"]]
                angles = np.unwrap(np.arctan2(points[:, offset+b], points[:, offset+a]))
                self.assertAlmostEqual(record[key], math.degrees(angles[-1]-angles[0]), places=4)
            self.assertLessEqual(abs(abs(record["direction"])-720), 36.)
            # The original selection and the independent local integration
            # use different crops and the published starting point is rounded.
            np.testing.assert_allclose(record["points"], points, atol=1.e-7, rtol=0)
        for name, (n, scale) in s.TRIALS.items():
            run = check["runs"][name]
            self.check_audit(run["audit"])
            self.assertEqual(run["audit"]["dt"], ref["dt"]*scale)
            self.assertEqual(run["config"]["n"], n)
            self.assertEqual(len(run["tracks"]), 2)
            dt, start = run["audit"]["dt"], ref["start"]
            count = round((start+1)/dt)-round(start/dt)
            for box, t in enumerate(run["tracks"]):
                self.assertEqual(t["native"]["steps"], count)
                self.assertEqual(len(t), len(s.RATES)+1)
                for rate, sample in t.items():
                    if rate != "native":
                        self.assertEqual(sample["steps"], int(rate))
                    good = sample["local"] and sample["min_speed"] >= late.FLOORS[1] and sample["max_step"] < 90
                    self.assertEqual(sample["direction"] is not None, good)
                    if not good:
                        self.assertIsNone(sample["twist"])
                    pts = np.asarray(sample["points"])
                    self.assertEqual(pts.shape, (sample["steps"]+1, len(s.COLUMNS)))
                    np.testing.assert_equal(pts[0, 1:4], ref["markers"][box]["relative"])
                    if rate == "native":
                        np.testing.assert_allclose(np.diff(pts[:, 0]), dt, atol=1.e-10)
                    else:
                        np.testing.assert_allclose(pts[:, 0], np.linspace(start, start+1, int(rate)+1),
                                                   atol=.501*dt, rtol=0)
                    # Recover the failure reason and angle from the actual
                    # trajectory even when the default speed cutoff rejects it.
                    v = pts[:, None, 4:7]
                    yz = v[..., late.PLANES[s.VIEW]]
                    speed = late.minimum_radius(yz[:-1], yz[1:])[0]
                    self.assertAlmostEqual(sample["min_speed"], speed, places=8)
                    _, turn = late.winding(yz, False)
                    self.assertAlmostEqual(sample["max_step"], 360*abs(np.diff(turn[:, 0])).max(), places=4)
                    if good:
                        self.assertAlmostEqual(sample["direction"], 360*turn[-1, 0], places=4)
                    spin_ok, spin = late.electric_twist(v, pts[:, None, 7:])
                    self.assertEqual(sample["twist_resolved"], bool(spin_ok[0]))
                    if good and spin_ok[0]:
                        self.assertAlmostEqual(sample["twist"], 360*spin[-1, 0], places=4)


class LongRun(Archive):
    def test_boundary_control_keeps_physical_spacing_and_sampling(self):
        from sim.williamson_fleming import pivot_escape as long
        data = json.loads(long.OUT.read_text(encoding="utf8"))
        self.assertEqual(data["wall_grid"], long.WALL_GRID)
        wider = data["wider"]
        cases = [(k, cfg, on) for k, cfg, on in long.trials((long.WALL_GRID,), wider=True)
                 if k.endswith("_same")]
        self.assertEqual(set(wider), {k for k, _, _ in cases})
        for key, cfg, on in cases:
            run, reference = wider[key], data["runs"][key]
            self.assertEqual(run["config"], asdict(cfg))
            self.assertEqual(run["enabled"], on)
            self.assertEqual(run["config"], {**reference["config"], "n": 192, "box_length": 6.48})
            self.assertAlmostEqual(run["audit"]["dt"], reference["audit"]["dt"])
            r = self.record(run, long.COLUMNS, long.TIMES)
            self.assertTrue(((r["inner"] >= 0) & (r["inner"] <= r["region"])).all())
            self.assertEqual(bool(r["pivot"].any()), on)
            np.testing.assert_allclose(r["t"], np.array(reference["rows"])[:, 0], atol=1.e-11, rtol=0)
            spectrum = np.asarray(run["spectrum"])
            self.assertEqual(spectrum.shape, (len(long.ENDS), len(modes.TIMES), len(long.SPECTRUM)))
            self.assertTrue(np.isfinite(spectrum).all())
            np.testing.assert_allclose(spectrum[:, :, 0], np.asarray(reference["spectrum"])[:, :, 0],
                                       atol=1.e-11, rtol=0)
            self.assertEqual(len(gzip.decompress(base64.b64decode(run["movie"]))), len(long.TIMES)*long.c.SIDE**2)

    def test_projection_through_the_entire_cube(self):
        from sim.williamson_fleming import pivot_escape as long
        for n in long.GRIDS:
            width = n//2
            w = long.overlap(width, long.c.SIDE)
            self.assertGreaterEqual(w.min(), 0)
            np.testing.assert_allclose(w.sum(axis=0), 1.)
            np.testing.assert_allclose(w.sum(axis=1), width/long.c.SIDE)
            cells = np.zeros((width,)*3)
            cells[-1, :, -1] = 1.
            image = long.project(cells, w)
            self.assertEqual(image[0, -1], width)  # +x up, +z right
            self.assertEqual(image.sum(), width)
            # For 160³ the native projection has 80 cells per side.
            # Splitting cells across tile boundaries must conserve the sum.
            cells.fill(1.)
            image = long.project(cells, w)
            np.testing.assert_allclose(image, width**3/long.c.SIDE**2, rtol=1.e-14)

    def test_energy_at_the_overlap_late_spectra_and_movies(self):
        from sim.williamson_fleming import pivot_escape as long
        data = json.loads(long.OUT.read_text(encoding="utf8"))
        prior = json.loads(late.OUT.read_text(encoding="utf8"))
        self.assertEqual(data["columns"], list(long.COLUMNS))
        self.assertEqual(data["spectrum_columns"], list(long.SPECTRUM))
        self.assertEqual(data["times"], long.TIMES.tolist())
        self.assertEqual(data["grids"], list(long.GRIDS))
        self.assertEqual(data["ends"], list(long.ENDS))
        self.assertEqual(data["size"], long.c.SIDE)
        self.assertEqual(data["cutoff"], modes.CUTOFF)
        self.assertEqual(data["floor"], long.FLOOR)
        self.assertEqual(set(data["runs"]), {key for key, _, _ in long.trials()})
        for key, cfg, enabled in long.trials():
            with self.subTest(key=key):
                run = data["runs"][key]
                first = (prior["single"][key.removesuffix("_single")] if key.endswith("_single")
                         else prior["runs"][key])
                self.assertEqual(run["config"], asdict(cfg))
                self.assertEqual(run["config"], {**first["config"], "periods": float(long.TIMES[-1])})
                self.assertEqual(run["enabled"], enabled)
                for field in ("U0", "dt"):
                    self.assertEqual(run["audit"][field], first["audit"][field])
                q = self.record(run, long.COLUMNS, long.TIMES)
                self.assertTrue(((q["inner"] >= 0) & (q["inner"] <= q["region"])).all())
                self.assertTrue((q["gap"] >= 0).all())
                self.assertTrue((2*q["weaker"] <= q["region"]+1.e-13).all())
                self.assertEqual(bool(q["pivot"].any()), enabled)
                np.testing.assert_allclose(run["rows"][0][:7], first["rows"][-1][:7],
                                           atol=2.e-13, rtol=0)
                spectra = np.array(run["spectrum"])
                self.assertEqual(spectra.shape, (len(long.ENDS), len(modes.TIMES), len(long.SPECTRUM)))
                np.testing.assert_allclose(spectra[0, :, :len(modes.COLUMNS)], first["spectrum"],
                                           atol=2.e-13, rtol=0)
                for end, window in zip(long.ENDS, spectra, strict=True):
                    np.testing.assert_allclose(window[:, 0], end+modes.TIMES-modes.TIMES[-1],
                                               atol=.501*run["audit"]["dt"], rtol=0)
                    self.assertTrue(np.isfinite(window).all() and (window[:, 1:] >= 0).all())
                    self.assertTrue((window[:, 2:5] <= window[:, 1:2]).all())
                    self.assertTrue((window[:, 6] <= window[:, 5]).all())
                    index = long.TIMES.tolist().index(end)
                    self.assertLessEqual(window[-1, 1], q["dipoles"][index])
                    self.assertAlmostEqual(window[-1, 5]+window[-1, 7], q["em"][index], places=13)
                    self.assertAlmostEqual(window[-1, 8], q["pivot"][index], places=13)

                # A rounded log pixel has at most half a quantisation interval
                # of log error. Account for that interval even in dark corners.
                raw = gzip.decompress(base64.b64decode(run["movie"], validate=True))
                size = data["size"]
                pixels = np.frombuffer(raw, np.uint8).reshape(len(long.TIMES), size, size)
                step = math.log1p(1/long.FLOOR)/255
                image = long.FLOOR*np.expm1(pixels*step)
                bound = (q["region"]+size**2*long.FLOOR)*math.expm1(step/2)
                self.assertTrue((np.abs(image.sum((1, 2))-q["region"]) <= bound).all())
                # The square in projection contains the inner cube plus
                # foreground and background contributions along y.
                middle = slice(size//4, -size//4)
                self.assertTrue((image[:, middle, middle].sum((1, 2))+bound >= q["inner"]).all())
