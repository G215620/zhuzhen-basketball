import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent/'.deps'))

import numpy as np

from sync_audio import RATE, _match, estimate


def get_ffmpeg():
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except (ImportError, RuntimeError):
        return os.getenv("FFMPEG") or shutil.which("ffmpeg")


class AudioSyncTest(unittest.TestCase):
    def setUp(self):
        self.rng = np.random.default_rng(419)
        self.reference = self.rng.normal(0, 0.13, 6 * RATE)

    def test_both_signs_with_noise_and_echo(self):
        x = self.reference
        shift = 11875
        y = x[shift:] * 0.6
        y += np.roll(y, 231) * 0.4 + self.rng.normal(0, 0.1, len(y))
        for a, b, s in [(x, y, -1), (y, x, 1)]:
            r = _match(a, b)
            self.assertTrue(r["reliable"], r)
            self.assertAlmostEqual(r["offset"], s * shift / RATE)
            json.dumps(r, allow_nan=False)

    def test_equal_length_loop(self):
        loop=np.tile(self.reference[:RATE],15)
        shift=2*RATE+1600
        for sigma in (0.,.01):
            a=loop[:6*RATE]+self.rng.normal(0,sigma,6*RATE)
            b=loop[shift:shift+6*RATE]+self.rng.normal(0,sigma,6*RATE)
            for x,y in ((a,b),(b,a)):
                result=_match(x,y)
                self.assertFalse(result['reliable'],result)
                self.assertEqual(result['offset'],0.)

    def test_reject(self):
        x = self.reference
        loop = x[:RATE]
        for a, b in [(x, np.zeros_like(x)), (x, x[:4000]),
                     (x, self.rng.normal(size=x.size)),
                     (np.tile(loop, 6), np.tile(loop, 3))]:
            result = _match(a, b)
            self.assertFalse(result["reliable"], result)
            self.assertEqual(result["offset"], 0.)

    def test_aac_video_and_missing_audio(self):
        ff = get_ffmpeg()
        if not ff:
            self.skipTest("ffmpeg not installed")
        with tempfile.TemporaryDirectory() as d:
            a, b, c = [Path(d) / f"{key}.mp4" for key in "abc"]
            base = [ff, "-v", "error", "-f", "lavfi", "-i", "color=s=64x64:r=25"]
            for path, data in [(a, self.reference), (b, self.reference[8137:])]:
                subprocess.run(base + ["-f", "f32le", "-ar", str(RATE),
                               "-ac", "1", "-i", "-", "-c:a", "aac",
                               "-shortest", str(path)], input=data.astype("<f4").tobytes(),
                               check=True)
            subprocess.run(base + ["-t", "2", str(c)], check=True)
            result = estimate(a, b, ff)
            self.assertTrue(result["reliable"], result)
            self.assertAlmostEqual(result["offset"], -8137 / RATE, delta=0.01)
            self.assertFalse(estimate(a, c, ff)["reliable"])


if __name__ == "__main__":
    unittest.main()
