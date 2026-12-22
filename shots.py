"""Find review candidates from supported ball paths near a detected rim."""
import argparse
import json
import subprocess
from pathlib import Path


def candidates(records, duration, step=.2):
    events=[]
    for i,r in enumerate(records):
        if i<2 or not r['confirmed']:
            continue
        t=round(i*step,3)
        if events and t-events[-1]['time']<1.5:
            continue
        # Require a continuous approach, never jump over an unsupported sample.
        window=records[i-2:i+1]
        if not all(s['confirmed'] for s in window):
            continue
        x,y=r['point'][:2]
        px,py=window[0]['point'][:2]
        for box in r['boxes']+window[1]['boxes']:
            label,left,top,w,h,confidence=box
            if label!=33 or w<8:
                continue
            cx,cy=left+w/2,top+h/2
            if (abs(x-cx)<=w and abs(y-cy)<=w and y-py>=w*.6
                    and py<cy-w and abs(px-cx)>abs(x-cx)):
                events.append(dict(time=t,start=round(max(0,t-1.8),3),
                                   end=round(min(duration,t+1.2),3),
                                   ball=[x,y],rim=[cx,cy],rim_confidence=confidence))
                break
    return events


def export(source,out,seconds=12):
    from director import FF, FPS, STEP, frames, analyze
    from models.basketball import BasketballDetector
    if not 1<=seconds<=120:
        raise ValueError('请指定 1–120 秒')
    folder=Path(out)
    model=BasketballDetector()
    records=analyze(frames(source,0,seconds),model,STEP,True)
    if not records:
        raise ValueError('没有可解码的画面')
    duration=sum(r['frames'] for r in records)/FPS
    events=candidates(records,duration,STEP/FPS)
    folder.mkdir(parents=True,exist_ok=True)
    report=folder/'shots.json'
    if report.exists() or any(folder.glob('shot_*.mp4')):
        raise FileExistsError('已有候选结果，请选择新的输出目录')
    for i,event in enumerate(events,1):
        name=f'shot_{i:02d}.mp4'
        subprocess.run([FF,'-nostdin','-v','error','-n','-ss',str(event['start']),
                        '-i',str(source),'-t',str(event['end']-event['start']),
                        '-map','0:v:0','-map','0:a:0?','-c:v','libx264','-pix_fmt','yuv420p',
                        '-c:a','aac','-movflags','+faststart',str(folder/name)],check=True)
        event['file']=name
    data=dict(source=Path(source).name,duration=duration,backend=model.net.name,
              samples=len(records),supported=sum(r['confirmed'] for r in records),
              rim_samples=sum(any(o[0]==33 for o in r['boxes']) for r in records),
              candidates=events)
    report.write_text(json.dumps(data,indent=2,ensure_ascii=False),encoding='utf8')
    print(f'投篮候选 {len(events)} 段，结果需人工复核。')
    return data


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source')
    parser.add_argument('out')
    parser.add_argument('--seconds',type=float,default=12)
    export(**vars(parser.parse_args()))
