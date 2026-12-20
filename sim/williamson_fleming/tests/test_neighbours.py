"""Conservation, handedness and diagnostic checks for Phase 2f."""
from dataclasses import replace
import json
import unittest

import numpy as np
import torch

from sim.williamson_fleming import wave_check
from sim.williamson_fleming.neighbour_bonds import CELL_LAWS, adjoint, link, native_response, response
from sim.williamson_fleming.run_neighbours import (
    BALANCED, EQUAL_BONDS, FIELDS, PICKS, WINDING_CASES, HostSim, compact, equal_bond_strength, experiments, launch,
    observe, opening_acceleration, rotation, summary,
)
from sim.williamson_fleming.power_balance import face_flux
from sim.williamson_fleming.solver_3d import _edges_to_centres, _yee_curl_B, _yee_curl_E
from sim.williamson_fleming.transport import cases
from sim.williamson_fleming.trapped_states import TrapSim, match_initial_energy
from sim.williamson_fleming.vortex_lab import OUT, TARGET, loop_recordings
from sim.williamson_fleming.winding import CycleTracers, NUM_MARKERS, PHASES, START, STEPS

torch.set_num_threads(1)
LAWS = ("edge", *CELL_LAWS, "native")
BASE = replace(cases()["matched56"], n=20, box=1.8, absorber=0., coupling=.25, dtype="float64")


class BondTests(unittest.TestCase):
    def test_open_edge_spring_detects_alternation_but_leaves_closed_pairs_free(self):
        q = torch.ones((8, 8, 8), dtype=torch.float64)
        q[:, ::2, :] = -1
        p = [q, 0*q, 0*q]
        self.assertEqual(response(p, "active")[0].max(), 0)
        # Both ends have w=1/2, and neighbouring rows differ by 2.
        np.testing.assert_allclose(native_response(p)[0], 1)
        q.zero_()
        q[3, 3, 3] = 1.
        energy, gradient, _ = native_response(p)
        self.assertEqual(energy.max(), 0)
        self.assertEqual(torch.stack(gradient).abs().max(), 0)

    def test_open_edge_and_cell_springs_agree_for_smooth_fields_under_refinement(self):
        differences = []
        for n in (8, 16, 32):
            axis = (torch.arange(n, dtype=torch.float64)+.5)*(2*np.pi/n)
            p = [x.sin().contiguous() for x in torch.meshgrid(axis, axis, axis, indexing="ij")]
            edge = native_response(p)[0].mean()
            cell = response(p, "active")[0].mean()
            differences.append(abs(float(edge/cell-1)))
        self.assertLess(differences[2], differences[1]/3)
        self.assertLess(differences[1], differences[0]/3)

    def test_unequal_aligned_openings_cost_nothing_only_for_angle(self):
        a = torch.tensor([2., 0., 0.], dtype=torch.float64)
        b = torch.tensor([0., 1., 0.], dtype=torch.float64)
        for other in (a/4, 0*a):
            cost, da, db = link(a, other, "angle")
            self.assertEqual(cost, 0)
            self.assertEqual(float(da.abs().sum()+db.abs().sum()), 0)
        self.assertGreater(link(a, a/4, "active")[0], 0)
        cost, da, db = link(a, b, "angle")
        self.assertGreater(link(a, -a/2, "angle")[0], cost)
        self.assertGreater(cost, 0)
        ta, tb = torch.linalg.cross(a, -da), torch.linalg.cross(b, -db)
        np.testing.assert_allclose(ta, -tb)
        self.assertGreater(ta[2], 0)

    def test_link_derivatives_and_power_balance_in_every_cell(self):
        p, v = torch.randn(2, 3, 7, 7, 7, dtype=torch.float64, generator=torch.Generator().manual_seed(7))
        for law in CELL_LAWS:
            with self.subTest(law=law):
                cost, grad, flux = response(p, law, v)
                self.assertGreaterEqual(float(cost.min()), 0)
                eps = 1e-5
                rate = (response(p+eps*v, law)[0]-response(p-eps*v, law)[0])/(2*eps)
                work = -2*_edges_to_centres(*(a*b for a, b in zip(v, adjoint(grad)))).sum(-1)
                div = sum(j-torch.roll(j, 1, d) for d, j in enumerate(flux))
                np.testing.assert_allclose(rate+work+div, 0., atol=3e-9)

    def test_crop_and_native_total_include_all_bonds(self):
        gen = torch.Generator().manual_seed(11)
        region = slice(2, BASE.n-3)
        for law in LAWS:
            with self.subTest(law=law):
                sim = TrapSim(replace(BASE, bond=law))
                sim.p, sim.v = [list(torch.randn(3, *sim.core.shape, generator=gen, dtype=torch.float64))
                                for _ in range(2)]
                full = sim.transport_fields()
                small = sim.transport_fields(region)
                for key, values in small.items():
                    np.testing.assert_allclose(values, full[key][region, region, region], atol=1.e-13)
                density = full["osc"]+full["em"]+full["spring"]
                np.testing.assert_allclose(density, sim.yee_energy_density(), atol=1e-12)
                self.assertAlmostEqual(float(density.sum()*sim.h**3)/sim.energy(), 1., delta=1e-12)
                np.testing.assert_allclose(sim.centred(region)["S"], small["S_em"]+small["S_pair"],
                                           atol=1.e-12)

    def test_closed_box_error_falls_quadratically(self):
        for law in LAWS:
            with self.subTest(law=law):
                peaks = []
                for refinement in (1, 2):
                    sim, start = launch(replace(BASE, bond=law, step_fraction=1/refinement))
                    errors = []
                    for _ in range(12):
                        for _ in range(5*refinement):
                            sim.step()
                        errors.append(abs(sim.energy()/start-1))
                    peaks.append(max(errors))
                self.assertLess(peaks[0], 2e-4)
                self.assertAlmostEqual(peaks[0]/peaks[1], 4, delta=.08)

    def test_full_local_energy_continuity_on_unresolved_fields(self):
        class CPU(TrapSim):
            _use_trap_gpu = False

        for law in LAWS:
            with self.subTest(law=law):
                cfg = replace(BASE, bond=law, variance_penalty=.1 if law in CELL_LAWS else 0.)
                sim = CPU(cfg)
                x = torch.randn(4, 3, *sim.core.shape, dtype=torch.float64,
                                generator=torch.Generator().manual_seed(91))
                sim.p, sim.v, sim.D, sim.B = map(list, x)
                flux = face_flux(sim)
                np.testing.assert_allclose(face_flux(sim, slice(3, 17)), flux[2:17, 2:17, 2:17])
                div = sum(flux[..., i]-np.roll(flux[..., i], 1, i) for i in range(3))/sim.h
                sim._accelerate(1.)
                dx = torch.stack([x[1], torch.stack(sim.v)-x[1], torch.stack(_yee_curl_B(*sim.B, sim.ih)),
                                  -torch.stack(_yee_curl_E(*sim.E(), sim.ih))])

                def density(eps):
                    sim.p, sim.v, sim.D, sim.B = map(list, x+eps*dx)
                    return sim.yee_energy_density()

                rate = (density(1e-6)-density(-1e-6))/(2e-6)
                np.testing.assert_allclose(rate+div, 0., atol=3e-8)

    def test_variance_term_recovers_edge_spring_and_detects_alternating_rows(self):
        edge = TrapSim(BASE)
        centred = TrapSim(replace(BASE, bond="centred"))
        corrected = TrapSim(replace(BASE, bond="centred", variance_penalty=1.))
        for sim in (edge, centred, corrected):
            x = torch.ones_like(sim.p[0])
            x[:, ::2] *= -1
            sim.p = [x, 0*x, 0*x]
        self.assertEqual(centred.transport_fields()["spring"].max(), 0.)
        self.assertGreater(corrected.transport_fields()["spring"].min(), 0.)
        for _ in range(10):
            edge.step()
            corrected.step()
        self.assertAlmostEqual(edge.energy(), corrected.energy(), delta=1e-11)
        for a, b in zip(edge.v, corrected.v):
            np.testing.assert_allclose(a, b, atol=1e-12)
        for key in ("S_pair", "spring"):
            np.testing.assert_allclose(edge.transport_fields()[key], corrected.transport_fields()[key], atol=1e-12)

    def test_reversing_launch_swaps_both_directions(self):
        for law in LAWS:
            with self.subTest(law=law):
                rows = []
                for reverse in (False, True):
                    sim, release = launch(replace(BASE, bond=law), reverse)
                    for _ in range(32):
                        sim.step()
                    rows.append(np.array(observe(sim, release, slice(3, 17))))
                a, b = rows
                # Radial quadrature uses a fixed Fibonacci sphere, not mirror pairs.
                np.testing.assert_allclose(a[:5], b[:5], atol=1e-9)
                np.testing.assert_allclose(a[7:], b[[8, 7, 9, 10, 12, 11, 13]]*[1, 1, 1, -1, 1, 1, 1],
                                           atol=1e-9)
                self.assertGreater(a[7], a[8])

    def test_local_spin_and_alignment(self):
        mask = np.ones((2, 2, 2), dtype=bool)
        p, v = np.zeros((*mask.shape, 3)), np.zeros((*mask.shape, 3))
        p[..., 0], v[..., 1] = 1, 1
        self.assertEqual(rotation(p, v, mask), (8, 0, 1))
        v[np.indices(mask.shape).sum(0) % 2 == 1] *= -1
        self.assertEqual(rotation(p, v, mask), (4, 4, -1))
        self.assertEqual(rotation(p, 0*v, mask), (0, 0, 0))

    def test_unsupported_combinations_fail_early(self):
        for options in (dict(bond="unknown"), dict(charge=.2), dict(pairs=3), dict(direction="carry"),
                        dict(step_fraction=0), dict(step_fraction=1.1), dict(coupling=-1), dict(variance_penalty=-1)):
            with self.assertRaises(ValueError):
                TrapSim(replace(replace(BASE, bond="angle"), **options))


class WaveTests(unittest.TestCase):
    def test_continuum_dispersion_and_activation_derivative(self):
        cfg = replace(cases()["matched56"], box=1., coupling=.08, bond="active")
        for amplitude in (.4, 1., 2.):
            ref = wave_check.continuum(cfg, amplitude)
            k, omega, e = (ref[key] for key in ("k", "omega", "electric_ratio"))
            self.assertAlmostEqual(omega**2*(1+cfg.share*e), k*k*e)
            q = amplitude**2
            eps = 1.e-5

            def energy_factor(x):
                return x*(x/(1+x))**2

            derivative = (energy_factor(q+eps)-energy_factor(q-eps))/(2*eps)
            w0_sq = (2*np.pi*cfg.f0)**2
            restoring = w0_sq*(1-cfg.zeta+cfg.zeta/(1+q)) + (cfg.coupling*k)**2*derivative
            self.assertAlmostEqual(omega**2, restoring-w0_sq*(1-cfg.share)*e)

    def test_wave_evolves_at_the_recorded_speed(self):
        case = cases()["matched56"]
        for law in wave_check.LAWS:
            row = wave_check.measure(case, law, 8)
            self.assertLess(abs(row["energy_drift"]), 1.e-6)
            self.assertAlmostEqual(row["phase_speed"], .446, delta=.001)
            self.assertAlmostEqual(row["energy_speed"], .115, delta=.002)
            self.assertAlmostEqual(row["centred_speed"], row["energy_speed"], delta=1.e-9)

    def test_archived_wave_errors_fall_under_refinement(self):
        wave = json.loads((OUT/"neighbours.json").read_text(encoding="utf-8"))["wave"]
        self.assertEqual(set(wave["results"]), set(wave_check.LAWS))
        for law, rows in wave["results"].items():
            config = replace(cases()["matched56"], box=wave["box"], coupling=wave["coupling"], bond=law)
            ref = wave_check.continuum(config, wave["amplitude"])
            for field in ("energy_speed", "phase_speed"):
                self.assertAlmostEqual(ref[field], wave["reference"][field])
                errors = np.asarray([abs(row[field]/ref[field]-1) for row in rows])
                self.assertEqual(tuple(row["n"] for row in rows), wave_check.SIZES)
                self.assertTrue(np.all(errors[1:] < errors[:-1]/2.5))
                np.testing.assert_allclose(errors[-3:-1]/errors[-2:], 4, atol=.3)
                self.assertLess(errors[-1], .0013)
            self.assertLess(rows[-1]["polarisation_error"], .0011)


class WindingTests(unittest.TestCase):
    def test_winding_tolerance_includes_both_endpoints(self):
        group = CycleTracers(np.tile([.2, 0., 0.], (6, 1)), .06, .45, 1.e-6)
        group.turns[:] = [1.9, 2.1, -1.9, -2.1, 1.899, 2.101]
        group.peak[:] = abs(group.turns)
        result = group.result()
        self.assertEqual((result["forward"], result["backward"], result["reached"]), (2, 2, 5))

    def test_rotating_current_distinguishes_two_turns_and_reversal(self):
        h = .06
        x, y, z = np.meshgrid(*[(np.arange(20)-9.5)*h]*3, indexing="ij")
        unit = np.stack([-2*np.pi*y, 2*np.pi*x, 0*z, np.ones_like(z)], -1)
        pos = np.array([[.2, 0, 0], [0, .25, .1], [-.21, .12, -.05]])
        for steps in (STEPS, STEPS//2):
            for speed, reverse in ((2, False), (-2, False), (1, False), (0, False), (4, True)):
                with self.subTest(steps=steps, speed=speed, reverse=reverse):
                    group = CycleTracers(pos, h, .45, 1.e-6)
                    field = unit * np.array([speed, speed, speed, 1])
                    for i in range(steps):
                        if reverse and i == steps//2:
                            field[..., :3] *= -1
                        group.step(field, field, 1/steps)
                    result = group.result()
                    self.assertEqual(result["resolved"], len(pos))
                    self.assertEqual(result["forward"], len(pos) if speed == 2 else 0)
                    self.assertEqual(result["backward"], len(pos) if speed == -2 else 0)
                    self.assertEqual(result["reached"], len(pos) if abs(speed) >= 2 else 0)
                    path = group.peak_path(np.linspace(0, 1, steps+1))
                    _, x, y, _ = np.asarray(path["points"]).T
                    phase = np.unwrap(np.arctan2(y, x))/(2*np.pi)
                    self.assertAlmostEqual(np.max(np.abs(phase-phase[0])), result["max_excursion"])
                    self.assertAlmostEqual(phase[-1]-phase[0], group.turns[path["marker"]])

    def test_unresolved_crossing_between_two_resolved_endpoints(self):
        field = np.zeros((20, 20, 20, 4))
        field[..., 0], field[..., 3] = -.4, 1
        group = CycleTracers(np.array([[.2, .01, 0.]]), .06, .45, 1.e-6)
        group.step(field, field, 1.)
        self.assertTrue(group.alive[0])
        self.assertEqual(group.result()["resolved"], 0)
        self.assertIsNone(group.result()["max_abs"])
        self.assertIsNone(group.peak_path([0., 1.]))

    def test_peak_replays_match_the_solver_clock_and_avoid_the_axis(self):
        data = json.loads((OUT/"neighbours.json").read_text(encoding="utf-8"))
        clips = loop_recordings(data)
        self.assertEqual(set(clips), set(WINDING_CASES))
        for name, clip in clips.items():
            with self.subTest(case=name):
                case = data["check"][name]
                cfg = {**data["base"], **case["changes"]}
                period = 1/case["frequency"]
                start = START+clip["cohort"]*(2+1/PHASES)*period
                t, x, y, z = np.array(clip["points"]).T
                self.assertTrue(0 <= clip["marker"] < NUM_MARKERS)
                np.testing.assert_allclose(t, start+np.linspace(0, period, clip["steps"]+1),
                                           rtol=0, atol=case["dt"]*.5001)
                self.assertLess(np.max(np.sqrt(x*x+y*y+z*z)), cfg["core"])
                # Minimum cylindrical radius along each segment, not only at the samples.
                p = x+1j*y
                d = np.diff(p)
                r = np.clip(-(p[:-1]*d.conj()).real/np.maximum(abs(d)**2, 1.e-30), 0, 1)
                self.assertGreater(min(abs(p[:-1]+r*d)), .5*cfg["box"]/cfg["n"])

        data["check"]["control88"]["winding"]["peak_path"]["points"][1][1] *= -1
        with self.assertRaisesRegex(ValueError, "control88"):
            loop_recordings(data)

    def test_archived_one_cycle_measurements(self):
        checks = json.loads((OUT/"neighbours.json").read_text(encoding="utf-8"))["check"]
        self.assertEqual({key for key, value in checks.items() if "winding" in value}, set(WINDING_CASES))
        for key in WINDING_CASES:
            case = checks[key]
            data = case["winding"]
            with self.subTest(key=key):
                self.assertEqual(data["frequency"], case["frequency"])
                self.assertEqual(len(data["cohorts"]), PHASES)
                self.assertEqual(data["steps"], [STEPS, STEPS//2])
                self.assertAlmostEqual(data["cohorts"][0]["core"], case["windows"][6]["core_end"], delta=1.e-6)
                for i, cohort in enumerate(data["cohorts"]):
                    expected = START+i*(2+1/PHASES)/case["frequency"]
                    self.assertAlmostEqual(cohort["start"], expected, delta=case["dt"]*.51)
                    self.assertAlmostEqual(cohort["end"]-cohort["start"], 1/case["frequency"], delta=case["dt"])
                    for name in ("centred", "faces"):
                        self.assertEqual(len(cohort[name]), 2)
                        for m in cohort[name]:
                            self.assertTrue(0 <= m["forward"]+m["backward"] <= m["reached"] <= m["resolved"] <= NUM_MARKERS)
                            if m["resolved"]:
                                self.assertTrue(0 <= m["median_abs"] <= m["max_abs"] <= m["max_excursion"])


class ScreeningTests(unittest.TestCase):
    def test_transport_weights_energy_and_distinguishes_reversals(self):
        # All energy flows in one direction at each instant. It changes sign
        # after the core has lost three quarters of its original energy.
        rows = np.zeros((161, len(FIELDS)))
        rows[:, 0] = np.arange(161)/2
        rows[:, 1:5] = 1
        rows[:80, 7] = 1
        rows[80:, 1] = .25
        rows[80:, 8] = 1
        record = dict(rows=rows.tolist(), interval=.5, reverse=False, config=dict(periods=80), frequency=.5)
        d = compact(record)["windows"][0]
        self.assertAlmostEqual(d["cancellation"], 0)
        self.assertAlmostEqual(d["transport"], (80-81/4)/161)
        self.assertAlmostEqual(d["turns_per_period"], -2/161)
        self.assertAlmostEqual(d["gross_per_period"], 2)
        self.assertAlmostEqual(d["unsigned_net_per_period"], 2)
        self.assertAlmostEqual(summary(dict(record, reverse=True))["transport"], -d["transport"])
        rows[-1, 1] = 0.
        self.assertNotIn("transport", summary(dict(record, rows=rows.tolist())))
        with self.assertRaises(ValueError):
            summary(record, window=160)

    def test_launch_balance_uses_each_actual_force(self):
        for name, (law, speed) in PICKS.items():
            case = replace(cases()["matched56"], bond=law, coupling=speed, f_seed=BALANCED[name])
            self.assertLess(abs(opening_acceleration(case)), 2.e-6)

    def test_edge_strength_matches_initial_bond_energy_on_each_grid(self):
        for n, expected in EQUAL_BONDS.items():
            with self.subTest(n=n):
                case = replace(cases()["matched56"], n=n, coupling=.08)
                self.assertAlmostEqual(equal_bond_strength(case), expected, delta=1.e-8)
                # Launch independently in the recorded precision. Match the
                # total bond energy, including links across the core boundary.
                shares = []
                for law, strength in (("active", .08), ("native", expected)):
                    sim = HostSim(replace(case, bond=law, coupling=strength))
                    energy = match_initial_energy(sim, TARGET)
                    self.assertAlmostEqual(energy/TARGET, 1., delta=1.e-6)
                    bonds = sim.transport_fields()["spring"]
                    shares.append(float(bonds.sum(dtype=np.float64)*sim.h**3/energy))
                self.assertGreater(shares[0], .1)
                self.assertAlmostEqual(*shares, delta=1.e-7)

    def test_archived_experiments_cover_specified_controls(self):
        data = json.loads((OUT/"neighbours.json").read_text(encoding="utf-8"))
        jobs = list(experiments())
        self.assertEqual(len(jobs), sum(len(data[k]) for k in ("screen", "weak", "check")))
        for stage, key, cfg, reverse in jobs:
            with self.subTest(key=key):
                r = data[stage][key]
                self.assertEqual({**data["base"], **r["changes"]}, vars(cfg))
                self.assertEqual(reverse, r["reverse"])
                self.assertAlmostEqual(r["release"]/TARGET, 1., delta=1e-6)
                self.assertTrue(-1.e-10 <= r["initial_core_bonds"] <= r["history"][0][1])
                self.assertLess(r["max_energy_error"], 1e-5)
                self.assertEqual(len(r["history"]), cfg.periods/10+1)
                self.assertEqual(len(r["windows"]), cfg.periods/80)
                for i, w in enumerate(r["windows"], 1):
                    t, core, total = r["history"][8*i][:3]
                    self.assertEqual(t, 80*i)
                    self.assertGreaterEqual(total, core-1e-7)
                    self.assertGreaterEqual(core, 0)
                    self.assertAlmostEqual(w["core_end"], core)
                    self.assertAlmostEqual(w["total_end"], total)
                    if "transport" in w:
                        self.assertLessEqual(abs(w["net"]), w["unsigned_net"]+1e-10)
                        self.assertLessEqual(w["unsigned_net"], w["gross"]+1e-10)
                        for field in ("forward", "spin_forward", "cancellation", "positive_time"):
                            self.assertTrue(-1e-8 <= w[field] <= 1+1e-8)
                    if stage == "check":
                        profile = r["profiles"][i]
                        self.assertAlmostEqual(sum(profile["shells"]), total, delta=1.e-5)
                        self.assertAlmostEqual(sum(profile["shells"][:3]), core, delta=1.e-5)
                        self.assertTrue(0 <= profile["core_kinetic_variance"] <= 1)
                if stage == "check":
                    self.assertGreater(r["frequency"], 0)
                    self.assertTrue(0 <= r["purity"] <= 1)
                    self.assertAlmostEqual(w["turns_per_period"]*r["frequency"], w["net"])

    def test_archived_closed_box_energy(self):
        data = json.loads((OUT/"neighbours.json").read_text(encoding="utf-8"))
        settings = {(d["bond"], d["strength"], d["variance_penalty"]) for d in data["closed"]}
        self.assertEqual(settings, {(law, strength, 0.) for law, strength in PICKS.values()} |
                         {(law, 1., 0.) for law in LAWS} |
                         {("native", .08, 0.), ("active", .08, .1), ("angle", .2, .1)})
        for test in data["closed"]:
            coarse, fine = test["results"]
            self.assertEqual(test["periods"], 80.)
            self.assertAlmostEqual(fine["dt"]*2, coarse["dt"])
            self.assertLess(coarse["peak"], .01)
            self.assertLess(fine["peak"], coarse["peak"])
