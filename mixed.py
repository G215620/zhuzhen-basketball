"""Same-source stress test: independent crops, blur, jitter, and a 25/30 fps pair."""
from director import ROOT, FF, run
import subprocess as sp
import json

def mixed():
    src=ROOT/'media/video2.mp4'
    folder=ROOT/'trial_inputs'
    folder.mkdir(exist_ok=True)
    a,b=[folder/x for x in ('pan_a.mp4','pan_b.mp4')]
    # A has small shake early and focus loss late; B has a simulated abrupt reframe and blur.
    for path,skip,vf in [(a,0,"crop=1152:648:'64+10*sin(t*50)*lt(t,3.4)':'36+7*cos(t*31)*lt(t,3.4)',gblur=sigma=5:enable='between(t,7.3,9.4)'"),
                         (b,1.48,"crop=1024:576:'if(lt(t,4),30,230)':72,gblur=sigma=6:enable='between(t,3.9,6.5)',fps=30")]:
        sp.run([FF,'-y','-v','error','-i',str(src),'-ss',str(skip),'-vf',vf+',scale=768:432',
                '-af','volume=0.6','-c:a','aac','-c:v','libx264','-crf','18',str(path)],check=True)
    dest=ROOT/'results/mixed'
    r=run(a,b,dest,7.8,title='逐帧 · 横移与模糊测试',
          note='同一段转播画面派生两路，模拟不同裁切、短时抖动、失焦和突然重新取景。25 / 30 fps，B 晚录 1.48 秒。')
    # Exclude windows intersecting boundaries.
    windows=[('A',0,1.92),('B',2.42,5.02),('A',5.82,7.8)]
    vals=[(s,c) for s in r['samples'] for c,start,end in windows if start<=s['t'] and s['t']+.2<=end+.0001]
    stats={'affected_samples':len(vals),'picked_damaged':sum(s['pick']==c for s,c in vals),
           'always_A_damaged':sum(c=='A' for s,c in vals),'always_B_damaged':sum(c=='B' for s,c in vals),
           'sync_error_ms':round(abs(r['sync']['offset']+1.48)*1000,3)}
    print(stats)
    (dest/'metrics.json').write_text(json.dumps(stats,indent=2),encoding='utf8')

if __name__=='__main__':
    mixed()
