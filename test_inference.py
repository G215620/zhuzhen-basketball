import unittest
import os
import time
import numpy as np
from unittest.mock import patch
from director import Detector, ROOT, frames
from models.basketball import BasketballDetector


class BackendTest(unittest.TestCase):
    def test_reference(self):
        if not (ROOT/"media/video2.mp4").exists():
            self.skipTest("Optional research video absent")
        sample=list(frames(ROOT/'media/video2.mp4',0,.04))[0]
        for cls in [Detector, BasketballDetector]:
            if cls==BasketballDetector and not (ROOT/'models/yolox_s_basketball_800.onnx').exists():
                continue
            ref=cls('cpu')
            auto=cls()
            boxes=ref(sample)
            other=auto(sample)
            self.assertGreater(len(boxes),0)
            self.assertEqual(len(boxes),len(other))
            np.testing.assert_allclose(boxes,other,atol=.01)
            for detector in [ref,auto]:
                t=time.perf_counter()
                for i in range(8):
                    detector(sample)
                print(cls.__name__,detector.net.name,len(boxes),round((time.perf_counter()-t)*125,2),'ms')

    def test_bad_result_falls_back(self):
        try:
            import onnxruntime
        except ImportError:
            self.skipTest('ORT unavailable')
        if not (ROOT/"media/video2.mp4").exists():
            self.skipTest("Optional research video absent")
        f=list(frames(ROOT/'media/video2.mp4',0,.04))[0]
        detector=Detector('cpu')
        detector.net.name='dml:simulated'
        with patch.object(detector.net.session,'run',return_value=[np.zeros((1,8400,85))]):
            self.assertGreater(len(detector(f)),0)
        self.assertEqual(detector.net.name,'ort-cpu')


if __name__=='__main__':
    unittest.main()
