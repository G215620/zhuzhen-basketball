import unittest
from director import cv, np
from balltrack import Tracker
from vision import analyze


class TrackingTest(unittest.TestCase):
    def test_director_bonus(self):
        def run(seeds):
            images=[]
            for i in range(11):
                frame=np.zeros((90,160,3),np.uint8)
                cv.circle(frame,(55+i,40),8,(30,120,230),-1)
                images.append(frame)
            calls=iter(range(0,11,5))
            def detect(_):
                i=next(calls)
                return [(32,47+i,32,16,16,.9)] if i in seeds else []
            return analyze(images,detect,5,basketball=True)
        alone=run([0])
        self.assertTrue(alone[0]['ball'])
        self.assertEqual(sum(r['bonus'] for r in alone),0)
        paired=run([0,10])
        self.assertEqual([r['bonus'] for r in paired],[10,10,10])
        self.assertFalse(paired[1]['ball'])
        self.assertEqual(paired[1]['point'][-1],'track')

    def trace(self, seeds, cut=False):
        tracker = Tracker()
        for i in range(13):
            frame = np.full((90,160,3), 32 if cut and i>=6 else 0, np.uint8)
            cv.circle(frame,(55+i,40),8,(30,120,230),-1)
            tracker.push(i,frame,[(32,47+i,32,16,16,.9)] if i in seeds else [])
        return tracker.points()

    def test_isolated_detection(self):
        points=self.trace([6])
        self.assertEqual(sorted(points),list(range(2,11)))
        self.assertEqual(points[6][-1],'det')

    def test_two_anchors(self):
        points=self.trace([0,12])
        self.assertEqual(len(points),13)
        self.assertEqual(points[6][-1],'track')

    def test_cut(self):
        points=self.trace([0,12],cut=True)
        self.assertNotIn(6,points)
        self.assertNotIn(5,points)
