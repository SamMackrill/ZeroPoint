"""Does the polarisation calculated in strength.py supply the free wave's missing magnetism?

Use the usual QED expansion through two loops as an explicit *additional*
model. Report the pair term separately, without counting it twice. All
anomalies here are dimensionless, a = |g|/2 - 1. See moment.md for sources.

    python -m sim.williamson_fleming.moment
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np

from . import strength
from .both import tidy

OUT = Path(__file__).with_name("output") / "moment.json"
ALPHA = 1/137.035999206                 # rubidium recoil, Morel et al. 2020
READ = .00115965218059                  # Fan et al. 2023, independent of the recoil measurement
HADRONIC = (1.861e-12, .007e-12)        # Keshavarzi et al. 2020, leading vacuum polarisation
SAME = 119/36 - math.pi**2/3           # equal-mass loop, Passera (hep-ph/0606174)
ZETA3 = 1.2020569031595943
SECOND = 197/144 + math.pi**2/12 + 3*ZETA3/4 - math.pi**2*math.log(2)/2


def contribution(name, nodes=64, inner=4000):
    """One insertion of the space-like polarisation, with x=1-t² to resolve the endpoint.

    closer returns the inverse coupling. Its drop is Delta alpha / alpha,
    so there are two powers of the independently measured alpha outside.
    """
    z, weights = np.polynomial.legendre.leggauss(nodes)
    t = (1+z)/2
    kicks = strength.MEV*(1-t*t)/t
    drop = [1/strength.ALPHA-strength.closer(k, name, inner) for k in kicks]
    return float(ALPHA**2/math.pi * np.dot(weights*t**3, drop))


def make(nodes=64, inner=4000):
    electron, light, all_pairs = (contribution(k, nodes, inner) for k in ("electrons", "light", "all"))
    scale = ALPHA/math.pi
    return tidy(dict(read=READ, inverse=1/ALPHA, first=scale/2, electron=electron,
                     other=light-electron, heavy=all_pairs-light, published=HADRONIC,
                     rest=scale**2*(SECOND-SAME)), 13)


def check(data):
    if not isinstance(data, dict):
        raise ValueError("invalid magnetic moment data")
    expected = make()
    for key, ref in expected.items():
        value = data.get(key)
        if isinstance(ref, list):
            if value != ref:
                raise ValueError("changed comparison data")
        elif type(value) not in (int, float) or not math.isclose(value, ref, rel_tol=1e-6):
            raise ValueError(f"wrong magnetic contribution: {key}")


if __name__ == "__main__":
    results = make()
    check(results)
    print(results)
    OUT.write_text(json.dumps(results, separators=(",", ":"), allow_nan=False)+"\n", encoding="utf-8")
