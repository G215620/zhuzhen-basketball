import unittest
from muvs import summarize


class AnnotationTest(unittest.TestCase):
    def test_skip_gaps_and_boundaries(self):
        rows=[dict(period=p,fragment_number=i,camera_selected=c)
              for p,i,c in [(1,2,'a'),(1,1,'b'),(1,3,'a'),(1,5,'b'),(2,6,'a')]]
        self.assertEqual(summarize(rows),dict(periods=2,fragments=5,adjacent=2,
                                              unchanged=1,changes=1))
        with self.assertRaises(ValueError):
            summarize(rows+rows)
