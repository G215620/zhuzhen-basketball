"""Matched, annotated frames only. No ground truth is passed to the models."""
from director import ROOT, frames, Detector, FPS, cv, np, json
from models.basketball import BasketballDetector
from collections import defaultdict
from balltrack import Tracker
import math
import hashlib


def labeled_frames(stream, rows, name):
    missing=set(rows)
    for i,im in enumerate(stream):
        if i in missing:
            missing.remove(i)
            yield im,rows[i]
    if missing:
        raise ValueError(f'{name} 缺少 {len(missing)} 个标注帧，首个为 {min(missing)}')


def dataset():
    labels=json.loads((ROOT/'evaluation/labels.json').read_text(encoding='utf8'))
    groups=defaultdict(dict)
    for row in labels:
        group=groups[row['video']]
        i=round(FPS*row['t'])
        if i in group:
            raise ValueError(f"重复标注 {row['video']} 帧 {i}")
        group[i]=row
    for file,rows in groups.items():
        yield from labeled_frames(frames(ROOT/'media'/file,0,(max(rows)+1)/FPS),rows,file)
    extra=ROOT/'media/extra'
    if (extra/'labels.json').exists():
        meta=json.loads((extra/'labels.json').read_text(encoding='utf8'))
        path=extra/meta['video']
        with path.open('rb') as f:
            if hashlib.file_digest(f,'sha256').hexdigest()!=meta['sha256']:
                raise ValueError(f'标注与素材不匹配 {path.name}')
        points={i:(x,y) for i,x,y in meta['points']}
        if len(points)!=len(meta['points']) or not points or min(points)<0:
            raise ValueError('附加样本标注无效或重复')
        cap=cv.VideoCapture(str(path))
        try:
            for i in range(max(points)+1):
                ok,fr=cap.read()
                if not ok: raise ValueError('Incomplete '+meta['video'])
                if i in points:
                    x,y=points[i]
                    yield cv.resize(fr,(640,360)),dict(video=meta['video'],t=i/meta['fps'],x=x*640/meta['width'],y=y*360/meta['height'],state='visible')
        finally:
            cap.release()
    else:
        print('未找到附加标注，仅评测 evaluation/labels.json')


def predict(boxes):
    balls=[o for o in boxes if o[0]==32]
    if balls:
        _,x,y,w,h,conf=max(balls,key=lambda o:o[-1])
        return [x+w/2,y+h/2,conf]


def stats(rows,key,radius):
    tp=fp=fn=unknown=tn=0
    for row in rows:
        p=row[key]
        if row['state']=='unknown':
            unknown+=1
        elif row['state']=='absent':
            fp+=int(p is not None)
            tn+=int(p is None)
        elif p and math.dist(p[:2],(row['x'],row['y']))<=radius:
            tp+=1
        else:
            fn+=1
            fp+=int(p is not None)
    return dict(tp=tp,fp=fp,fn=fn,tn=tn,unknown=unknown,valid=len(rows)-unknown,
                f1=round(2*tp/max(1,2*tp+fp+fn),3),
                recall=round(tp/max(1,tp+fn),3),precision=round(tp/max(1,tp+fp),3))


def tracks(video,model):
    is_extra=video=='one_score_one_miss.mp4'
    if is_extra:
        cap=cv.VideoCapture(str(ROOT/'media/extra'/video))
        def read():
            while True:
                ok,im=cap.read()
                if not ok: break
                yield cv.resize(im,(640,360))
            cap.release()
        stream=read()
    else:
        stream=frames(ROOT/'media'/video,0,10)
    step=6 if is_extra else 5
    tracker=Tracker(step=step)
    for i,im in enumerate(stream):
        tracker.push(i,im,model(im) if i%step==0 else [])
    return {round(i/(30 if is_extra else 25),4):pt for i,pt in tracker.points().items()}


def main():
    models={'baseline':Detector(),'basket':BasketballDetector()}
    results=[]
    for img,label in dataset():
        results.append({**label,**{k:predict(model(img)) for k,model in models.items()}})
    all_tracks={name:tracks(name,models['basket']) for name in sorted({r['video'] for r in results})}
    for row in results:
        row['tracked']=all_tracks[row['video']].get(round(row['t'],4))
    report={'frames':results,'metrics':{},'engines':{k:m.net.name for k,m in models.items()}}
    for name in ['all']+sorted({r['video'] for r in results}):
        rows=[r for r in results if name in ('all',r['video'])]
        table={k:{str(rad):stats(rows,k,rad) for rad in (8,15)} for k in [*models,'tracked']}
        report['metrics'][name]=table
        print(name,{k:e['15'] for k,e in table.items()})
    path=ROOT/'evaluation/benchmark.json'
    path.write_text(json.dumps(report,ensure_ascii=False,indent=1),encoding='utf8')


if __name__=='__main__':
    main()
