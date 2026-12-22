import unittest
from director import ROOT, FF, estimate, mux
import tempfile
from pathlib import Path
import subprocess
import re
from vision import direct,link_people
from stabilize import compensate
import numpy as np
import json
import cv2 as cv


class TestDirector(unittest.TestCase):
    def test_audio_tail(self):
        with tempfile.TemporaryDirectory() as folder:
            video=Path(folder)/'画面.mp4'
            audio=Path(folder)/'短音.wav'
            silent=Path(folder)/'无声.mp4'
            base=[FF,'-v','error','-f','lavfi','-i']
            subprocess.run(base+['color=s=64x64:r=25:d=2',str(video)],check=True)
            silent.write_bytes(video.read_bytes())
            subprocess.run(base+['sine=duration=1:sample_rate=48000',str(audio)],check=True)
            mux(video,audio,0,50)
            data=subprocess.check_output([FF,'-v','error','-i',str(video),'-vn','-ar','8000',
                                          '-ac','1','-f','s16le','-'])
            samples=np.frombuffer(data,dtype='<i2')
            self.assertAlmostEqual(len(samples)/8000,2,delta=.04)
            self.assertGreater(abs(samples[:7000]).max(),100)
            self.assertLess(abs(samples[10000:]).max(),10)
            mux(video,silent,0,50)
            info=subprocess.run([FF,'-hide_banner','-i',str(video)],capture_output=True)
            self.assertNotIn(b'Audio:',info.stderr)
            self.assertIn(b'Video:',info.stderr)

    def test_partial_tail(self):
        for frames in (46,49,50,51):
            scores=[[90,50]]*5+[[30,80]]*((frames-25+4)//5)
            plan=direct(scores,partial_tail=bool(frames%5))
            self.assertEqual(plan.count(0) if frames>=50 else len(set(plan)),
                             5 if frames>=50 else 1)

    def test_optimality(self):
        from itertools import product,groupby
        rng=np.random.default_rng(9)
        for n in range(1,10):
            scores=rng.integers(0,100,(n,2))
            def utility(plan):
                return sum(scores[i,c] for i,c in enumerate(plan))-28*sum(
                    a!=b for a,b in zip(plan,plan[1:]))
            for partial in (True,False):
                valid=[]
                for plan in product(range(2),repeat=n):
                    lengths=[len(list(group)) for _,group in groupby(plan)]
                    lengths[-1]-=partial
                    if len(lengths)==1 or min(lengths)>=2:
                        valid.append(utility(plan))
                self.assertEqual(utility(direct(scores,minimum=2,partial_tail=partial)),max(valid))

    def test_switch(self):
        self.assertEqual(direct([[90,50]]*7+[[30,80]]*6),[0]*7+[1]*6)
        self.assertEqual(direct([[90,50]]*7+[[30,80]]+[[90,50]]*6),[0]*14)
        self.assertEqual(direct([[0,1]]*2),[1,1])

    def test_identity(self):
        rs=[{'boxes':[(0,x,50,38,80,.9)]} for x in (0,80,160)]
        link_people(rs,[np.array([80.,0,0])]*3,1)
        self.assertEqual([r['ids'] for r in rs],[[1],[1],[1]])

    def test_loss(self):
        v=[np.array([2.,0.,0.])]*7
        path=compensate(v+[None]*6+v)
        self.assertTrue(np.isfinite(path).all())
        self.assertLess(np.abs(path).max(),5)

    def test_reject_unrelated(self):
        if not (ROOT/'media/video3.mp4').exists():
            self.skipTest('Missing samples')
        self.assertFalse(estimate(ROOT/'media/video2.mp4',ROOT/'media/video3.mp4',FF)['reliable'])

    def test_deliverables(self):
        if not (ROOT/'results/trial/report.json').exists():
            self.skipTest('Generate trial results first')
        for variant,expected in [('epfl',0),('trial',.8),('mixed',-1.48)]:
            out=ROOT/'results'/variant
            if not (out/'report.json').exists():
                self.skipTest('Generate '+variant+' first')
            r=json.loads((out/'report.json').read_text(encoding='utf8'))
            self.assertAlmostEqual(r['sync']['offset'],expected,delta=.04)
            self.assertEqual(r['cuts'][0]['start'],0)
            self.assertEqual(r['cuts'][-1]['end'],r['duration'])
            for x,y in zip(r['cuts'],r['cuts'][1:]):
                self.assertEqual(x['end'],y['start'])
            for name in ('director','review'):
                v=cv.VideoCapture(str(out/(name+'.mp4')))
                meta=subprocess.run([FF,'-hide_banner','-i',str(out/(name+'.mp4'))],
                                    capture_output=True).stderr.decode(errors='replace')
                h,m,s=re.search(r'Duration: (\d+):(\d+):([\d.]+)',meta).groups()
                self.assertAlmostEqual(int(h)*3600+int(m)*60+float(s),r['duration'],delta=.05)
                n=0
                while v.read()[0]: n+=1
                self.assertEqual(n,round(r['duration']*25))
                v.release()


if __name__=='__main__':
    unittest.main()
