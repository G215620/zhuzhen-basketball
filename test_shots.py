import unittest
from shots import candidates


class ShotTest(unittest.TestCase):
    def setUp(self):
        self.rows=[dict(confirmed=True,point=[x,y],boxes=[])
                   for x,y in [(10,40),(55,60),(94,91)]]
        self.rows[1]['boxes']=[(33,85,94,30,12,.8)]

    def test_bounds_and_duplicate(self):
        events=candidates(self.rows*2,1.2)
        self.assertEqual(len(events),1)
        self.assertEqual([events[0][k] for k in ('start','time','end')],[0,.4,1.2])
        self.assertNotIn('result',events[0])

    def test_insufficient_evidence(self):
        self.rows[1]['confirmed']=False
        self.assertFalse(candidates(self.rows,2))
        self.rows[1]['confirmed']=True
        self.rows[0]['point']=[10,135]
        self.assertFalse(candidates(self.rows,2))
        self.rows[0]['point']=[10,40]
        self.rows[1]['boxes']=[]
        self.assertFalse(candidates(self.rows,2))
