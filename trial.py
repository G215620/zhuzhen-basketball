"""Deterministic paired perturbation test on EPFL Basketball Seq.1."""
from director import FF, FPS, run, ROOT
import numpy as np
import subprocess as sp
import json
import wave

# Output time is relative to source 0.8s. The two cameras suffer different faults.
FAULTS=[('A',0.,2.4),('B',3.,5.6),('A',6.,8.2),('B',8.6,10.)]


def prepare():
    rng=np.random.default_rng(827)
    out=ROOT/'trial_inputs'
    out.mkdir(exist_ok=True)
    # Short, irregular synthetic taps. No audio on the original cameras.
    t=np.arange(48000*11)/48000
    sound=np.zeros_like(t)
    for pos in rng.uniform(.2,10.7,47):
        w=(t>=pos)&(t<pos+.06)
        sound[w]+=rng.normal(size=w.sum())*np.exp(-70*(t[w]-pos))*.045
    for i,cam in enumerate('AB'):
        audio=out/(cam+'.wav')
        with wave.open(str(audio),'wb') as f:
            f.setparams((1,2,48000,0,'NONE',''))
            f.writeframes(((sound+rng.normal(0,.0006,len(t))).clip(-1,1)*32767).astype('<i2').tobytes())
        skip=.8 if i==0 else 0
        bad='+'.join(f'between(t,{a+.8},{b+.8})' for c,a,b in FAULTS if c==cam)
        # Use interior crop to avoid black edges. Smooth follow plus high frequency jitter.
        filt=("scale=640:512,crop=550:440:"
              f"'45+14*sin(t*1.6)+26*sin(t*41)*({bad})':"
              f"'36+8*cos(t)+21*cos(t*51)*({bad})',setsar=1")
        sp.run([FF,'-v','error','-y','-i',str(ROOT/'media'/f'c{i}.avi'),'-i',str(audio),
                '-ss',str(skip),'-t',str(10.8-skip),'-vf',filt,'-c:v','libx264',
                '-pix_fmt','yuv420p','-crf','17','-c:a','aac',str(out/(cam+'.mp4'))],check=True)
    return out


def measure(report):
    samples=report['samples']
    labels=[(s,c) for s in samples for c,a,b in FAULTS if a<=s['t']<b]
    summary={'sync_error_ms':round(abs(report['sync']['offset']-.8)*1000,3),
             'affected_samples':len(labels),
             'picked_damaged':sum(s['pick']==c for s,c in labels),
             'always_A_damaged':sum(c=='A' for s,c in labels),
             'always_B_damaged':sum(c=='B' for s,c in labels),
             'switches':len(report['cuts'])-1,
             'median_shake_bad':float(np.median([s['shake_'+c.lower()] for s,c in labels])),
             'median_shake_other':float(np.median([s['shake_'+('b' if c=='A' else 'a')] for s,c in labels]))}
    return summary


if __name__=='__main__':
    folder=prepare()
    out=ROOT/'results'/'trial'
    r=run(folder/'A.mp4',folder/'B.mp4',out,10,title='逐帧 · 交替晃动测试',
          note='EPFL 同场双机位，人工加入平移、交替抖动与合成节拍音轨，B 比 A 多出 0.8 秒前导。')
    summary=measure(r)
    print(summary)
    (out/'metrics.json').write_text(json.dumps(summary,indent=2),encoding='utf8')
