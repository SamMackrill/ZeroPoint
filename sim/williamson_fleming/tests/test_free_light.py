import json
import math
import unittest
from dataclasses import asdict

import torch

from sim.williamson_fleming import free_light as fl, full_aether as fa
from sim.williamson_fleming import free_light_runs as runs


class SearchTests(unittest.TestCase):
    def setUp(self):
        self.sim = fa.Aether(fa.Run(n=24, length=1., bare=True, law="barrier"))
        self.start = [x.to(torch.complex128) for x in fl.seed(self.sim)]

    def test_faint_limit_is_the_small_wave_operator(self):
        """For tiny light dV/dP = P, and the climb can never pass the ceiling."""
        P = [1e-4*x/max(float(y.abs().max()) for y in self.start) for x in self.start]
        G, V, _ = fl.force(self.sim, P)
        for g, p in zip(G, P):
            self.assertLess(float((g-p).abs().max()), 1e-10)
        x = fl.norm(fl.curls(self.sim, G))/fl.norm(P)
        self.assertLess(fa.W0/math.tau*math.sqrt(x), fa.band_top(.06))

    def test_climb_raises_the_alignment_energy_at_fixed_action(self):
        P, history = fl.find(self.sim, self.start, .2, iterations=60, hold=20, stretch=1.)
        V = [h[1] for h in history if h[0] > 20]
        self.assertTrue(all(b >= a*(1-1e-10) for a, b in zip(V, V[1:])))


class ArchiveTests(unittest.TestCase):
    def test_archive_and_the_claim(self):
        data = json.loads(runs.OUT.read_text(encoding="utf-8"))
        declared = {name: json.loads(json.dumps(asdict(q))) for name, q in runs.cases()}
        self.assertEqual({k: r["config"] for k, r in data["runs"].items()}, declared)
        half = data["columns"].index("half")
        widest = lambda k: max(row[half] for row in data["runs"][k]["rows"])
        for grid in ("coarse", "room"):
            for k in ("hold", "push"):
                self.assertLess(widest(f"{grid}/{k}"), .6)
            self.assertGreater(widest(f"{grid}/nolimit"), 1.2)
        for name, r in data["runs"].items():
            self.assertIsNone(r["failed"], name)
            self.assertGreater(r["f"], data["top"])


if __name__ == "__main__":
    unittest.main()
