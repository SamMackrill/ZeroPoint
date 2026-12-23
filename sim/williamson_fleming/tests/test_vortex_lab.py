import base64
from dataclasses import replace
import gzip
import json
import unittest

import numpy as np

from sim.williamson_fleming.vortex_lab import (
    RADII, SIDE, TARGET, capture, check_cached, pack_frames, radial_measurements, runs, settings,
)


class VortexLabTests(unittest.TestCase):
    def test_recordings_share_grid_spacing_and_start_of_absorption(self):
        cases = list(runs())
        self.assertEqual(len({(c.size, c.match_maxwell, c.absorber) for c in cases}), 8)
        for cfg in cases:
            self.assertAlmostEqual(cfg.box / cfg.n, 0.06)
            self.assertAlmostEqual(cfg.box / 2 - cfg.absorber, 0.75)

    def test_capture_matches_native_core_sums_and_clock(self):
        cfg = replace(next(runs()), periods=0.5, n=24, box=1.44, absorber=0.15)
        data = capture(cfg)
        t, core, total, rms = data["metrics"].T
        self.assertEqual(t[0], 0)
        self.assertLessEqual(abs(t[-1] - cfg.periods), 0.005)
        self.assertTrue(np.all(np.diff(t) > 0))
        self.assertAlmostEqual(data["release"], TARGET, delta=1e-5)
        radial = radial_measurements(data["frames"], cfg.box / cfg.n, data["release"])
        np.testing.assert_allclose(radial[RADII == cfg.core][0], np.stack([core, rms], axis=1), atol=1e-6)
        self.assertTrue(np.all(np.diff(radial[:, :, 0], axis=0) >= -1e-10))
        self.assertTrue(np.all(radial[-1, :, 0] <= total + 1e-6))

    def test_a_recording_made_with_other_settings_is_refused(self):
        cfg = next(runs())
        saved = dict(settings=np.array(json.dumps(settings(cfg))))
        check_cached(saved, cfg, "run0.npz")
        for data, asked in ((saved, replace(cfg, size=.13)), (saved, replace(cfg, match_maxwell=False)), ({}, cfg)):
            with self.assertRaises(ValueError):
                check_cached(data, asked, "run0.npz")

    def test_signed_channels_and_frame_layout(self):
        stride = SIDE**3 + 3 * SIDE**2
        frames = np.zeros((2, stride))
        frames[0, 0] = 160
        frames[1, SIDE**3] = -32
        frames[1, -2:] = [1.5, -1.5]
        raw = gzip.decompress(base64.b64decode(pack_frames(frames)))
        samples = np.frombuffer(raw, dtype=np.int8).reshape(2, stride)
        self.assertEqual(samples[0, 0], 80)
        self.assertEqual(samples[1, SIDE**3], -127)
        np.testing.assert_array_equal(samples[1, -2:], [127, -127])
