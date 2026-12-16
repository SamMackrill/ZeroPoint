"""Numerical equivalence tests comparing OpenCL GPU solvers against the PyTorch CPU reference."""
from __future__ import annotations

import os
import unittest

import torch

from sim.williamson_fleming.gpu_backend import gpu_available
from sim.williamson_fleming.pair_ensemble import EnsembleSim
from sim.williamson_fleming.solver_3d import PI, Sim3DConfig, run_3d_simulation
from sim.williamson_fleming.trapped_states import TrapConfig, TrapSim, run_trap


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
    def test_trap_sim_linear_nonlinear_coupling_charge(self):
        cases = [
            dict(n=16, zeta=0.0, amplitude=1.0, f_seed=0.67, dtype="float64"),
            dict(n=16, zeta=0.85, amplitude=5.0, f_seed=0.35, dtype="float64"),
            dict(n=16, zeta=-3.0, amplitude=2.0, f_seed=1.0, dtype="float64"),
            dict(n=16, zeta=0.85, amplitude=3.0, f_seed=0.45, coupling=0.3, dtype="float64"),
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


if __name__ == "__main__":
    unittest.main()
