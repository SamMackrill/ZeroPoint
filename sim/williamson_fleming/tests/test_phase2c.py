"""Tests for the Phase 2c central charge and same-sense neighbour coupling."""
import unittest

import torch

from sim.williamson_fleming.run_phase2c import pick_long, scoreable
from sim.williamson_fleming.trapped_states import TrapConfig, TrapSim

torch.set_num_threads(4)


def _norm(xs):
    return sum(float((x * x).sum()) for x in xs) ** 0.5


class TestCentralCharge(unittest.TestCase):
    def test_charge_cannot_change_waves_in_a_linear_medium(self):
        base = dict(n=24, zeta=0.0, amplitude=1.0, f_seed=0.67, dtype="float64")
        free, charged = TrapSim(TrapConfig(**base)), TrapSim(TrapConfig(**base, charge=0.3))
        for _ in range(int(2.0 / free.dt)):
            free.step()
            charged.step()
        diff = _norm([a - (b - e) for a, b, e in zip(free.p, charged.p, charged.p_eq)])
        self.assertLess(diff / _norm(free.p), 1e-3)
        self.assertAlmostEqual(charged.energy() / free.energy(), 1.0, delta=1e-3)

    def test_settled_state_stays_put(self):
        sim = TrapSim(TrapConfig(n=24, zeta=0.85, amplitude=0.0, charge=0.3, dtype="float64"))
        start = _norm(sim.p_eq)
        for _ in range(int(1.0 / sim.dt)):
            sim.step()
        self.assertLess(_norm([a - b for a, b in zip(sim.p, sim.p_eq)]) / start, 1e-3)
        self.assertLess(abs(sim.energy()), 1e-4 * sim.U_eq)

    def test_scaling_acts_on_the_departure_only(self):
        sim = TrapSim(TrapConfig(n=20, zeta=0.85, amplitude=3.0, charge=0.3, dtype="float64"))
        sim.scale(0.0)
        self.assertLess(abs(sim.energy()), 1e-9 * sim.U_eq)
        self.assertTrue(all(torch.equal(a, b) for a, b in zip(sim.p, sim.p_eq)))


class TestConservation(unittest.TestCase):
    def test_energy_is_conserved_in_a_closed_box(self):
        for kw in (dict(coupling=1.0), dict(coupling=3.0, zeta=0.0), dict(charge=0.3), dict(charge=0.3, coupling=0.3)):
            kw = {"zeta": 0.85, **kw}
            sim = TrapSim(TrapConfig(n=20, amplitude=3.0, absorber=0.0, dtype="float64", **kw))
            u0 = sim.energy()
            for _ in range(int(2.0 / sim.dt)):
                sim.step()
            # Velocity Verlet keeps a bounded offset that shrinks as dt^2; at c_d = 3 it is about 0.6%.
            self.assertLess(abs(sim.energy() / u0 - 1.0), 1e-2 if kw.get("coupling", 0.0) > 1.0 else 5e-3, msg=str(kw))

    def test_coupling_favours_neighbours_pointing_the_same_way(self):
        aligned = TrapSim(TrapConfig(n=16, zeta=0.0, amplitude=0.0, coupling=1.0, absorber=0.0, dtype="float64"))
        opposed = TrapSim(TrapConfig(n=16, zeta=0.0, amplitude=0.0, coupling=1.0, absorber=0.0, dtype="float64"))
        ones = torch.ones_like(aligned.p[0])
        sign = torch.ones_like(ones)
        sign[::2] = -1.0
        for sim, p in ((aligned, ones), (opposed, sign)):
            sim.p = [p, torch.zeros_like(p), torch.zeros_like(p)]
            sim.D = [x.clone() for x in sim.p]  # no field, so only the pairs' own energies differ
        self.assertGreater(opposed.energy(), aligned.energy() * 1.5)


class TestLongPicks(unittest.TestCase):
    def test_picks_use_a_charge_or_coupling_and_two_grids(self):
        def run(stage, kept, turns, charge=0.0, coupling=0.0):
            cfg = TrapConfig(charge=charge, coupling=coupling).__dict__
            return {"stage": stage, "label": "x", "config": dict(cfg), "core_energy_end": kept, "turns_per_own_period": turns}

        scan = [run("charge", 0.9, 0.5), run("charge", 0.5, 0.1, charge=0.3), run("charge", 0.1, 1.0, charge=0.3),
                run("coupling", 0.6, 0.2, coupling=0.1)]
        picks = pick_long(scan)
        main = [p for p in picks if p[0] != "long-control"]
        self.assertEqual(len(main), 4)
        self.assertEqual({p[2]["n"] for p in main}, {40, 56})
        self.assertTrue(all(p[2]["charge"] > 0.0 or p[2]["coupling"] > 0.0 for p in main))

    def test_picks_skip_a_charge_in_a_non_convex_medium(self):
        cfg = dict(TrapConfig(charge=0.3, zeta=0.97).__dict__)
        scan = [{"stage": "charge", "label": "x", "config": cfg, "core_energy_end": 0.9, "turns_per_own_period": 1.0}]
        self.assertFalse(scoreable(cfg))
        self.assertTrue(scoreable(dict(cfg, charge=0.0)))
        self.assertEqual([p for p in pick_long(scan) if p[0] != "long-control"], [])


if __name__ == "__main__":
    unittest.main()
