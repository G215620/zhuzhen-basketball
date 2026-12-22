"""Bounded translation correction; applies independently within each shot."""
from director import frames, encoder, mux
from vision import flow
import cv2 as cv
import numpy as np
import json
from pathlib import Path
import argparse


def residual(data):
    """Smooth the cumulative path within a continuous segment."""
    path=np.cumsum(data,axis=0)
    width=9
    kernel=np.exp(-.5*(np.arange(-width,width+1)/4)**2)
    kernel/=kernel.sum()
    padded=np.pad(path,((width,width),(0,0)),mode='edge')
    smooth=np.column_stack([np.convolve(x,kernel,mode='valid') for x in padded.T])
    return smooth-path


def compensate(motion,limit=(29,24)):
    starts=[0]+[i for i,v in enumerate(motion) if i and (v is None or np.linalg.norm(v)>94)]
    result=[]
    for i,j in zip(starts,starts[1:]+[len(motion)]):
        segment=np.array([[0.,0.]]+[x[:2] for x in motion[i+1:j]])
        result.extend(np.clip(residual(segment),-np.array(limit),limit))
    return np.array(result)


def stabilize(src,out,seconds=10):
    out=Path(out)
    out.mkdir(exist_ok=True,parents=True)
    if Path(src).resolve() in [(out/k).resolve() for k in ('stabilized.mp4','compare.mp4')]:
        raise ValueError('Use a different output folder')
    before=[]
    prev=None
    for fr in frames(src,0,seconds):
        gray=cv.cvtColor(fr,cv.COLOR_BGR2GRAY)
        before.append(flow(prev,gray,[]) if prev is not None else np.zeros(3))
        prev=gray
    if not before: raise ValueError('Empty input')
    corrections=compensate(before)
    # Don't crop already stable footage for subpixel corrections.
    changes=[np.linalg.norm(x[:2]-y[:2]) for x,y in zip(before[1:],before) if x is not None and y is not None]
    zoom=1.17 if changes and np.percentile(changes,90)>1.5 else 1.
    enc=encoder(out/'stabilized.mp4',640,360)
    comp=encoder(out/'compare.mp4',1280,360)
    after=[]
    prev=None
    try:
        for fr,(dx,dy) in zip(frames(src,0,seconds),corrections):
            # reserve 24px top/bottom crop to avoid revealing missing edges
            transform=cv.getRotationMatrix2D((320,180),0,zoom)
            transform[:,2]+=[dx*zoom,dy*zoom]
            fix=cv.warpAffine(fr,transform,(640,360)) if zoom>1 else fr
            gray=cv.cvtColor(fix,cv.COLOR_BGR2GRAY)
            after.append(flow(prev,gray,[]) if prev is not None else np.zeros(3))
            prev=gray
            enc.stdin.write(fix.tobytes())
            pair=np.hstack([fr,fix])
            for x,label in [(12,'INPUT'),(652,'STABILIZED  /  1.17x' if zoom>1 else 'STABLE  /  BYPASS')]:
                cv.putText(pair,label,(x,28),cv.FONT_HERSHEY_SIMPLEX,.62,(230,245,187),2,cv.LINE_AA)
            comp.stdin.write(pair.tobytes())
    finally:
        enc.stdin.close()
        comp.stdin.close()
        codes=[p.wait() for p in (enc,comp)]
    if any(codes): raise RuntimeError('Encode failed')
    for name in ('stabilized.mp4','compare.mp4'):
        mux(out/name,src,0,len(after))
    # Adjacent frame displacement change; compare pre-encode paths at the same scale.
    good=[i for i in range(2,len(after)) if all(seq[j] is not None for seq in (before,after) for j in (i,i-1))]
    stats=dict(frames=len(after),valid_pairs=len(good),zoom=zoom,input=Path(src).name)
    for name,seq,z in [('before',before,1),('after',after,zoom)]:
        values=[np.linalg.norm(seq[i][:2]-seq[i-1][:2])/z for i in good]
        stats[name+'_rms_px']=round(float(np.sqrt(np.mean(np.square(values)))),3) if values else None
    (out/'stability.json').write_text(json.dumps(stats,indent=2),encoding='utf8')
    print(stats)
    return stats


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('src')
    p.add_argument('out')
    p.add_argument('--seconds',type=float,default=10)
    stabilize(**vars(p.parse_args()))
