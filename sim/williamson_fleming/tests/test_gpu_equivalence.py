"""Numerical equivalence tests comparing OpenCL GPU solvers against the PyTorch CPU reference."""
from __future__ import annotations

import os
import unittest

import torch

from sim.williamson_fleming.gpu_backend import _select_candidate, gpu_available, recommended_workers
from sim.williamson_fleming.pair_ensemble import EnsembleSim
from sim.williamson_fleming.solver_3d import PI, Sim3DConfig, run_3d_simulation
from sim.williamson_fleming.trapped_states import TrapConfig, TrapSim, run_trap


class TestGPUBackendSelection(unittest.TestCase):
    def test_select_candidate_filters_by_precision_before_ranking(self):
        cands = [
            (32, 16_000_000_000, 1, "FP32-Only-Fast", False),
            (16, 8_000_000_000, 2, "FP64-Capable", True),
        ]
        self.assertEqual(_select_candidate(cands, "float32")[3], "FP32-Only-Fast")
        self.assertEqual(_select_candidate(cands, "float64")[3], "FP64-Capable")
        self.assertIsNone(_select_candidate([cands[0]], "float64"))

    def test_recommended_workers_does_not_raise_without_gpu_under_forced_mode(self):
        from unittest.mock import patch
        with patch("sim.williamson_fleming.gpu_backend._discover_gpu_candidates", return_value=(None, [])):
            res = _with_device("gpu", lambda: recommended_workers(cpu_default=7, gpu_workers=3))
        self.assertEqual(res, 7)


def _with_device(mode: str, fn):
    prev = os.environ.get("WF_DEVICE")
    os.environ["WF_DEVICE"] = mode
    try:
        return fn()
    finally:
        if prev is None:
            os.environ.pop("WF_DEVICE", None)
        else:
            os.environ["WF_DEVICE"] = prev


def _max_diff(xs: list[torch.Tensor], ys: list[torch.Tensor]) -> float:
    return max(float((a - b).abs().max()) for a, b in zip(xs, ys))


@unittest.skipUnless(gpu_available("float64"), "OpenCL FP64 GPU required for equivalence tests")
class TestGPUEquivalence(unittest.TestCase):
    def test_blocked_replay_preserves_gpu_state_and_time(self):
        cfg = TrapConfig(n=12, box=1.8, absorber=0., coupling=.08, bond="active")
        a, b = _with_device("gpu", lambda: (TrapSim(cfg), TrapSim(cfg)))
        a.advance(0)
        self.assertEqual(a.t, 0.)
        a.advance(2051)
        for _ in range(2051):
            b.step()
        self.assertEqual(a.t, b.t)
        for name in ("p", "v", "D", "B"):
            self.assertEqual(_max_diff(getattr(a, name), getattr(b, name)), 0.)
        with self.assertRaises(ValueError):
            a.advance(-1)

    def test_trap_sim_linear_nonlinear_coupling_charge(self):
        cases = [
            dict(n=16, zeta=0.0, amplitude=1.0, f_seed=0.67, dtype="float64"),
            dict(n=16, zeta=0.85, amplitude=5.0, f_seed=0.35, dtype="float64"),
            dict(n=16, zeta=-3.0, amplitude=2.0, f_seed=1.0, dtype="float64"),
            dict(n=16, zeta=0.85, amplitude=3.0, f_seed=0.45, coupling=0.3, dtype="float64"),
            *(dict(n=16, zeta=0.85, amplitude=3.0, f_seed=0.45, coupling=0.3, bond=law, dtype="float64")
              for law in ("centred", "active", "angle", "native")),
            dict(n=16, zeta=0., coupling=.3, bond="native", dtype="float64"),
            dict(n=16, zeta=0.85, coupling=0.2, bond="active", variance_penalty=0.25, dtype="float64"),
            dict(n=16, zeta=0.85, amplitude=2.0, f_seed=0.45, charge=0.3, relax=1.0, dtype="float64"),
        ]
        for kw in cases:
            def _run_one():
                sim = TrapSim(TrapConfig(**kw))
                for _ in range(30):
                    sim.step()
                return sim

            gpu_sim = _with_device("gpu", _run_one)
            cpu_sim = _with_device("cpu", _run_one)
            self.assertIsNotNone(gpu_sim._gpu)
            self.assertIsNone(cpu_sim._gpu)
            self.assertLess(_max_diff(gpu_sim.p, cpu_sim.p), 1e-11, msg=str(kw))
            self.assertLess(_max_diff(gpu_sim.B, cpu_sim.B), 1e-11, msg=str(kw))
            self.assertAlmostEqual(gpu_sim.energy(), cpu_sim.energy(), delta=1e-10, msg=str(kw))

    def test_trap_sim_renewal_deterministic_directions(self):
        for direction in ("carry", "induced", "counter"):
            kw = dict(n=16, zeta=0.85, amplitude=6.0, f_seed=0.5, direction=direction, dtype="float64")

            def _run_one():
                sim = TrapSim(TrapConfig(**kw))
                for _ in range(40):
                    sim.step()
                return sim

            gpu_sim = _with_device("gpu", _run_one)
            cpu_sim = _with_device("cpu", _run_one)
            # Zero-amplitude symmetry planes can flip a zero-crossing sign by 1 ULP of FMA rounding;
            # verify field trajectories and energies match tightly.
            self.assertAlmostEqual(gpu_sim.events, cpu_sim.events, delta=max(5, int(0.01 * cpu_sim.events)), msg=direction)
            self.assertLess(_max_diff(gpu_sim.p, cpu_sim.p), 1e-11 if direction == "carry" else 1e-4, msg=direction)
            self.assertAlmostEqual(gpu_sim.energy(), cpu_sim.energy(), delta=1e-10 if direction == "carry" else 1e-6, msg=direction)

    def test_run_trap_cropped_region_matches_cpu(self):
        cfg = TrapConfig(seed="vortex1", n=24, zeta=0.85, amplitude=8.0, f_seed=0.28, periods=1.0, dtype="float64")
        rg = _with_device("gpu", lambda: run_trap(cfg))
        rc = _with_device("cpu", lambda: run_trap(cfg))
        for key in ("core_energy_start", "core_energy_end", "f_own", "em_share", "turns_per_own_period", "Omega_Jz_over_U"):
            self.assertAlmostEqual(rg[key], rc[key], delta=1e-9, msg=key)

    def test_ensemble_sim_matches_cpu(self):
        for death, life in (("gate", 0.0), ("gate", 0.6), ("closure", 0.6), ("vanish", 0.6)):
            kw = dict(n=14, zeta=0.85, amplitude=6.0, f_seed=0.5, pairs=4, lifetime=life, death=death, half_cycle=2.27, dtype="float64")

            def _run_one():
                sim = EnsembleSim(TrapConfig(**kw))
                for _ in range(35):
                    sim.step()
                return sim

            gpu_sim = _with_device("gpu", _run_one)
            cpu_sim = _with_device("cpu", _run_one)
            self.assertIsNotNone(gpu_sim._gpu)
            self.assertIsNone(cpu_sim._gpu)
            self.assertAlmostEqual(gpu_sim.deaths, cpu_sim.deaths, delta=2 if death == "closure" else 0, msg=f"{death}/{life}")
            self.assertLess(_max_diff(gpu_sim.p, cpu_sim.p), 1e-6 if death == "closure" else 1e-11, msg=f"{death}/{life}")
            self.assertAlmostEqual(gpu_sim.energy(), cpu_sim.energy(), delta=1e-10, msg=f"{death}/{life}")

    def test_solver_3d_matches_cpu(self):
        cfgs = [
            Sim3DConfig(experiment="test_a_curl", n=16, box_length=1.8, absorber_width=0.35, share=0.5, omega0=10*PI, zeta=0.5, rule="none", periods=0.2, n_snapshots=5, dtype="float64"),
            Sim3DConfig(experiment="ranada_knot", n=16, box_length=1.8, absorber_width=0.0, share=0.5, omega0=10*PI, zeta=0.5, rule="em_induced", lifetime=0.1, periods=0.2, n_snapshots=5, dtype="float64"),
            Sim3DConfig(experiment="ranada_knot", n=16, box_length=1.8, absorber_width=0.0, share=0.5, omega0=10*PI, zeta=0.5, rule="r2_conserve", lifetime=0.1, periods=0.2, n_snapshots=5, dtype="float64"),
            Sim3DConfig(experiment="b17_pivot", n=16, box_length=1.8, absorber_width=0.35, b17_pivot=True, periods=0.2, n_snapshots=5, dtype="float64"),
        ]
        for cfg in cfgs:
            rg = _with_device("gpu", lambda: run_3d_simulation(cfg))
            rc = _with_device("cpu", lambda: run_3d_simulation(cfg))
            self.assertAlmostEqual(rg["U_end_ratio"], rc["U_end_ratio"], delta=1e-10, msg=f"{cfg.experiment}/{cfg.rule}")
            self.assertAlmostEqual(rg["U_interior_ratio"], rc["U_interior_ratio"], delta=1e-10, msg=f"{cfg.experiment}/{cfg.rule}")
            self.assertAlmostEqual(rg["delta_U"], rc["delta_U"], delta=1e-10, msg=f"{cfg.experiment}/{cfg.rule}")

    def test_partial_field_setters_and_noncontiguous_uploads(self):
        cfg_t = TrapConfig(n=12, zeta=0.85, amplitude=4.0, f_seed=0.45, dtype="float64")
        sg = _with_device("gpu", lambda: TrapSim(cfg_t))
        sc = _with_device("cpu", lambda: TrapSim(cfg_t))
        for _ in range(5):
            sg.step()
            sc.step()
        # Replace only D with a non-contiguous (transposed) tensor list without reading B first
        new_D = [torch.arange(12**3, dtype=torch.float64).reshape(12, 12, 12).transpose(0, 2) * (0.01 * (i + 1)) for i in range(3)]
        sg.D = new_D
        sc.D = [x.clone() for x in new_D]
        self.assertLess(_max_diff(sg.B, sc.B), 1e-12)
        self.assertAlmostEqual(sg.energy(), sc.energy(), delta=1e-10)
        sg.step()
        sc.step()
        self.assertLess(_max_diff(sg.p, sc.p), 1e-11)

        cfg_e = TrapConfig(n=10, zeta=0.85, amplitude=4.0, f_seed=0.45, pairs=2, lifetime=0.6, death="gate", half_cycle=2.27, dtype="float64")
        eg = _with_device("gpu", lambda: EnsembleSim(cfg_e))
        ec = _with_device("cpu", lambda: EnsembleSim(cfg_e))
        for _ in range(5):
            eg.step()
            ec.step()
        new_q = [torch.arange(2 * 10**3, dtype=torch.float64).reshape(2, 10, 10, 10).transpose(1, 3) * (0.01 * (i + 1)) for i in range(3)]
        eg.q = new_q
        ec.q = [x.clone() for x in new_q]
        self.assertLess(_max_diff(eg.B, ec.B), 1e-12)
        self.assertLess(_max_diff(eg.u, ec.u), 1e-10)
        self.assertAlmostEqual(eg.energy(), ec.energy(), delta=1e-10)

        # Disabling expiry via age = None must work cleanly on GPU
        eg.age = None
        ec.age = None
        d0 = eg.deaths
        for _ in range(5):
            eg.step()
            ec.step()
        self.assertEqual(eg.deaths, d0)
        self.assertLess(_max_diff(eg.p, ec.p), 1e-11)

    def test_custom_energy_override_inspecting_fields_on_renewal_and_vanish(self):
        class InspectTrap(TrapSim):
            def energy(self, raw=False):
                _ = self.p[0].sum()
                return super().energy(raw) + 100.0

        cfg_t = TrapConfig(n=12, zeta=0.85, amplitude=6.0, f_seed=0.5, direction="induced", dtype="float64")
        tg = _with_device("gpu", lambda: InspectTrap(cfg_t))
        tc = _with_device("cpu", lambda: InspectTrap(cfg_t))
        for _ in range(15):
            tg.step()
            tc.step()
        self.assertGreater(tg.events, 0)
        self.assertAlmostEqual(tg.renewal_work, tc.renewal_work, delta=1e-8)

        class InspectEnsemble(EnsembleSim):
            def energy(self, raw=False):
                _ = self.q[0].sum()
                return super().energy(raw) + 100.0

        for death in ("gate", "vanish"):
            cfg_e = TrapConfig(n=10, zeta=0.85, amplitude=6.0, f_seed=0.5, pairs=2, lifetime=0.1, death=death, half_cycle=2.27, dtype="float64")
            eg = _with_device("gpu", lambda: InspectEnsemble(cfg_e))
            ec = _with_device("cpu", lambda: InspectEnsemble(cfg_e))
            for _ in range(10):
                eg.step()
                ec.step()
            self.assertGreater(eg.deaths, 0, msg=death)
            self.assertAlmostEqual(eg.renewal_work, ec.renewal_work, delta=1e-8, msg=death)
            self.assertAlmostEqual(eg.lost, ec.lost, delta=1e-8, msg=death)

    def test_same_step_kick_precedes_em_induced_renewal(self):
        cfg = Sim3DConfig(
            experiment="test_a_curl", n=16, box_length=1.8, absorber_width=0.0,
            share=0.5, omega0=4.0, zeta=0.5, groups=40, detune_spread=0.0,
            lifetime=0.15625, periods=0.03, n_snapshots=5,
            kick_time=0.0, kick_fraction=0.05, rule="em_induced", dtype="float64",
        )
        rg = _with_device("gpu", lambda: run_3d_simulation(cfg))
        rc = _with_device("cpu", lambda: run_3d_simulation(cfg))
        self.assertAlmostEqual(rg["U_end_ratio"], rc["U_end_ratio"], delta=1e-11)
        self.assertAlmostEqual(rg["W_renew_pos_ratio"], rc["W_renew_pos_ratio"], delta=1e-11)
        self.assertAlmostEqual(rg["W_renew_neg_ratio"], rc["W_renew_neg_ratio"], delta=1e-11)

    def test_empty_probe_mask_on_gpu(self):
        for pairs in (1, 2):
            cfg = TrapConfig(n=4, box=2.4, core=0.9, periods=0.6, pairs=pairs, dtype="float32")
            sim = _with_device("gpu", lambda: EnsembleSim(cfg) if pairs > 1 else TrapSim(cfg))
            self.assertEqual(int(sim.probe.sum()), 0)
            sim._gpu.init_probes(sim.probe, 10)
            sim._gpu.gather_probe(0)
            arr = sim._gpu.read_probes(1)
            self.assertEqual(arr.shape, (1, 0))


if __name__ == "__main__":
    unittest.main()
