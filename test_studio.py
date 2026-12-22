import json
import tempfile
import unittest
from pathlib import Path

from studio.jobs import Job, result, ROOT
from tools.prepare_data import clean, partition


class StudioTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name)
        self.a = self.path/"中文 A.mp4"
        self.b = self.path/"B.mp4"
        self.a.touch()
        self.b.touch()

    def test_same_camera(self):
        with self.assertRaises(ValueError):
            Job(0, self.a, self.a, 10).command(self.path)

    def test_offset(self):
        for val in ["nan", "Inf", "abc", "-86400"]:
            with self.assertRaises(ValueError):
                Job(0, self.a, self.b, 10, val).command(self.path)
        cmd = Job(0, self.a, self.b, 10, "-1.25").command(self.path)
        self.assertIn("--basketball", cmd)
        self.assertEqual(cmd[-1], "-1.25")
        self.assertIn(str(self.a),cmd)

    def test_single_does_not_need_b(self):
        for mode in [1,2]:
            command = Job(mode,self.a,self.path/"missing.mp4",10,"nan").command(self.path)
            self.assertNotIn("--offset", command)
            self.assertNotIn("--basketball", command)

    def test_empty_export(self):
        (self.path/"shots.json").write_text('{"candidates":[]}')
        self.assertIsNone(result(self.path)[1])

    def test_clip_boxes(self):
        self.assertEqual(clean("1 .99 .45 .08 .4")[1],"clipped")
        self.assertIsNone(clean("1 .5 .5 0 .1")[0])
        with self.assertRaises(ValueError):
            clean("4 .4 nan .3 .3")

    def test_group_is_stable(self):
        keys = [f"a-vs-b-{i:04d}_{j}.jpg" for i in range(60) for j in (3,10)]
        groups = partition(keys)
        self.assertEqual(groups, partition(reversed(keys)))
        self.assertEqual(len(groups),60)
        self.assertEqual(list(groups.values()).count("test"),6)

    def test_events_have_provenance(self):
        clips = json.loads((ROOT/"assets/footage.json").read_text(encoding="utf8"))
        events = json.loads((ROOT/"assets/events.json").read_text(encoding="utf8"))
        self.assertEqual(set(e["file"] for e in clips), set(e["file"] for e in events))
        for e in events:
            self.assertLessEqual(e["start"], e["frame"])
            self.assertLessEqual(e["frame"], e["end"])
            self.assertFalse(e["verified_by_human"])
