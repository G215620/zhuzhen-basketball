"""Select, verify and index the local paired MP4 corpus. No cloud dependencies."""
from build_pairs import BASE,CACHE,RAW,FPS,N,cv,np,Path,json,hashlib
from pair_events import read_events, in_clip
import csv
import shutil

def inspect(path):
    cap=cv.VideoCapture(str(path))
    count=0
    thumbs=[]
    assert cap.isOpened() and abs(cap.get(5)-FPS)<.001,path
    while True:
        ok, frame=cap.read()
        if not ok:break
        if count in (50,125,200):
            thumbs.append(cv.resize(frame,(216,162),interpolation=cv.INTER_AREA))
        count+=1
    cap.release()
    assert count==N,(path,count)
    return np.hstack(thumbs)


def run():
    annotations=read_events(RAW)
    events=[]
    data=[]
    used=set()
    thumbs=[]
    index=[]
    (BASE/'audit').mkdir(parents=True,exist_ok=True)
    for folder in sorted(CACHE.glob('*_*')):
        if not folder.is_dir():continue
        meta=[json.loads(p.read_text()) for p in sorted(folder.glob('c*.json'))]
        if len(meta)!=2:continue
        a,b=meta
        assert a['cam']!=b['cam'] and a['start']==b['start']
        assert all(x['source'].startswith('match5') for x in meta) or a['source'].split('_')[1]==b['source'].split('_')[1]
        game=folder.name.startswith("AP_")
        if game and (min(x['median'] for x in meta)<.32 or max(x['median'] for x in meta)<1.1):
            continue
        skew=np.abs(np.array(a['times_ms'])-np.array(b['times_ms']))
        if np.max(skew)>110 or np.percentile(skew,95)>65: continue
        name=folder.name
        event='APIDIS' if game else 'EPFL'
        if game:
            t=name[3:];clock=t[:2]+':'+t[2:4]+':'+t[4:]
        else:
            clock='00:%02d:%02d'%divmod(a['start'],60)
        dest=BASE/('01_APIDIS' if game else '02_EPFL')/name
        dest.mkdir(exist_ok=True,parents=True)
        images=[]
        for side,m in zip('AB',meta):
            src=folder/('c%d.mp4'%m['cam'])
            target=dest/(side+'.mp4')
            if not target.exists():
                shutil.copyfile(src,target)
            h=hashlib.sha256(target.read_bytes()).hexdigest()
            assert h==m['sha256'] and h not in used
            used.add(h)
            images.append(inspect(target))
        if np.abs(images[0].astype('int16')-images[1]).mean()<5:raise ValueError('identical')
        row=dict(pair_id=name,event=event,time=clock,cam_A=a['cam'],cam_B=b['cam'],
                 A=(dest/'A.mp4').relative_to(BASE).as_posix(),B=(dest/'B.mp4').relative_to(BASE).as_posix(),
                 start_offset_s=0,fps=FPS,frames=N,seconds=N//FPS,
                 p95_ms=round(float(np.percentile(skew,95)),1),max_ms=int(skew.max()),
                 source_A=a['source'],source_B=b['source'],sha_A=a['sha256'],sha_B=b['sha256'])
        actions=in_clip(annotations,name,clock,row["seconds"]) if game else []
        events.extend(actions)
        row["tags"]=" · ".join(dict.fromkeys(e["label"] for e in actions))
        data.append(row)
        (BASE/'audit'/(name+'.json')).write_text(json.dumps(dict(**row,cameras=meta),indent=2))
        shot=np.vstack(images)
        cv.putText(shot,name,(6,22),0,.65,(60,225,255),2)
        thumbs.append(cv.resize(shot,(405,204)))
        index.append([name,event,clock,a['cam'],b['cam'],row['A'],row['B'],row['p95_ms'],row['tags'],
                      [[x['second'],x['label'],x['score']] for x in actions]])
    if not data:
        raise ValueError("No full pairs found in court-pairs-source/work")
    with (BASE/'events.csv').open('w',newline='',encoding='utf-8-sig') as f:
        w=csv.DictWriter(f, fieldnames=["pair_id","quarter","second","action","label","score"])
        w.writeheader()
        w.writerows(events)
    print("Actions",len(events),"shots",sum(e["action"]=="Throw" for e in events))
    with (BASE/'pairs.csv').open('w',newline='',encoding='utf-8-sig') as f:
        w=csv.DictWriter(f,fieldnames=list(data[0]))
        w.writeheader()
        w.writerows(data)
    (BASE/'pairs.json').write_text(json.dumps(data,indent=1),encoding='utf8')
    for i in range(0,len(thumbs),15):
        block=thumbs[i:i+15]
        while len(block)%3:block.append(np.zeros_like(block[0]))
        sheet=np.vstack([np.hstack(block[j:j+3]) for j in range(0,len(block),3)])
        cv.imencode('.jpg',sheet)[1].tofile(str(BASE/'audit'/f'check{i//15}.jpg'))
    page=Path(__file__).with_name('pairs.html')
    if page.exists():
        shutil.copyfile(BASE.parents[1]/'assets/mark.svg',BASE/'mark.svg')
        (BASE/'index.html').write_text(page.read_text(encoding='utf8').replace('__PAIRS__',json.dumps(index)),encoding='utf8')
    count=sum(r['event']=='APIDIS' for r in data)
    print('AP',count,'EP',len(data)-count,'pairs',len(data),'mp4',len(used),'worst p95',max(x['p95_ms'] for x in data),'max',max(x['max_ms'] for x in data))
    print('per clip: 250 frames, 25 fps, offset=0')
    print('AP group ids:',[r['pair_id'] for r in data if r['event']=='APIDIS'])

if __name__=='__main__':
    run()
