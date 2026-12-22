import unittest
from benchmark import labeled_frames, stats


class EvaluationTest(unittest.TestCase):
    def test_truncated(self):
        with self.assertRaisesRegex(ValueError, 'clip.*5'):
            list(labeled_frames(range(4), {2:'a',5:'b'}, 'clip'))

    def test_radius_and_missing(self):
        rows = [dict(state='visible',x=0,y=0,p=p) for p in ([8,0],[9,0],None)]
        rows += [dict(state='absent',p=[0,0]),dict(state='unknown',p=[0,0])]
        self.assertEqual(stats(rows,'p',8),
                         dict(tp=1,fp=2,fn=2,tn=0,valid=4,unknown=1,
                              precision=.333,recall=.333,f1=.333))
        self.assertEqual(stats(rows,'p',15)['f1'],.667)
