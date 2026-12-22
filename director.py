"""逐帧 | Two-camera short clip prototype."""
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent
if sys.prefix == sys.base_prefix and (ROOT / '.deps').is_dir():
    sys.path.insert(0, str(ROOT / '.deps'))
import argparse
import json
import subprocess as sp
import time
import itertools
import imageio_ffmpeg
import numpy as np
import cv2 as cv
from sync_audio import estimate
from vision import Detector, analyze, direct
from viewer import generate

FF = imageio_ffmpeg.get_ffmpeg_exe()
FPS,STEP=25,5


def frames(path, start, seconds):
    cmd = [FF,'-nostdin','-v','error','-i',str(path),'-ss',str(start),'-t',str(seconds),
           '-an','-vf','fps=25,scale=640:360:force_original_aspect_ratio=decrease,pad=640:360:(ow-iw)/2:(oh-ih)/2',
           '-pix_fmt','bgr24','-f','rawvideo','-']
    with sp.Popen(cmd,stdout=sp.PIPE) as proc:
        while True:
            data = proc.stdout.read(640*360*3)
            if not data:
                break
            yield np.frombuffer(data,np.uint8).reshape(360,640,3)
        if proc.wait():
            raise RuntimeError(f'Decode failed: {path}')


def encoder(out, width,height):
    args=[FF,'-v','error','-y','-f','rawvideo','-pix_fmt','bgr24','-s',f'{width}x{height}',
          '-r',str(FPS),'-i','-']
    return sp.Popen(args+['-c:v','libx264','-preset','veryfast','-crf','18',
                          '-pix_fmt','yuv420p','-movflags','+faststart',str(out)],stdin=sp.PIPE)


def mux(path,audio,start,count):
    """Bound audio to the exact number of video frames, even for sparse audio."""
    dest=path.with_suffix('.mux.mp4')
    sp.run([FF,'-v','error','-nostdin','-y','-i',str(path),'-ss',str(start),'-i',str(audio),
            '-map','0:v:0','-map','1:a:0?','-c:v','copy','-c:a','aac',
            '-af','apad','-t',str(count/FPS),
            '-movflags','+faststart',str(dest)],check=True)
    dest.replace(path)


def stamp(im, text, x,y, size=.6,color=(235,235,235)):
    cv.putText(im,text,(x,y),cv.FONT_HERSHEY_SIMPLEX,size,color,1,cv.LINE_AA)


def panel(frame,r,cam,selected,t):
    color = [(209,238,105),(255,172,179)][cam]
    p = np.full((448,640,3),(22,18,14),np.uint8)
    p[44:404]=frame
    for uid,(label,x,y,w,h,conf) in zip(r['ids'],r['boxes']):
        if label==33: continue
        cv.rectangle(p[44:404],(x,y),(x+w,y+h),color if label==0 else (0,177,255),1 if label==0 else 3)
        if uid:
            stamp(p,'AB'[cam]+str(uid),max(x,2),max(56,y+42),.38,color)
    if r['confirmed']:
        x,y=r['point'][:2]
        cv.circle(p[44:404],(round(x),round(y)),13,(0,245,255),2,cv.LINE_AA)
    stamp(p,('A','B')[cam]+'   /   '+('ON AIR' if selected else 'STANDBY'),18,29,.66,color)
    stamp(p,'QUALITY   %5.1f'%r['score'],426,29,.62)
    stamp(p,'Shake  %.1f     Person  %d     Ball  %s'%(r['shake'],r['people'],'yes' if r['ball'] else '-'),18,432,.56)
    stamp(p,'%05.2f s'%t,522,432,.58,color)
    if selected:
        cv.rectangle(p,(1,1),(638,446),color,3)
    return p


def run(a,b,out,seconds=12,offset=None,title='逐帧 · 双机位比赛复盘',note='',start=0,basketball=False):
    if not 1<=seconds<=120 or start<0:
        raise ValueError('请使用 1–120 秒片段和非负起始位置')
    out=Path(out)
    if any(Path(x).resolve() in [(out/name).resolve() for name in ('director.mp4','review.mp4')] for x in [a,b]):
        raise ValueError('输入文件与输出重名')
    t0=time.perf_counter()
    sync=estimate(a,b,FF) if offset is None else dict(offset=offset,reason='manual',reliable=None)
    if sync['reliable'] is False:
        raise ValueError(f'音频同步不可靠 {sync}，请确认共同事件并指定 --offset B秒数减A秒数')
    d=sync['offset']
    begins=[start+max(0,-d),start+max(0,d)]
    def read(k,length=seconds):
        return frames([a,b][k],begins[k],length)
    if basketball:
        from models.basketball import BasketballDetector
        model=BasketballDetector()
        note+=' 篮球专项模式，黄圈表示有多帧检测支持的轨迹采样点。'
    else:
        model=Detector()
    streams=[]
    for k in range(2):
        streams.append(analyze(read(k),model,STEP,basketball))
        print('Analyzed','AB'[k],len(streams[k]),flush=True)
    pairs=list(zip(*streams))
    if not pairs: raise ValueError('没有可解码的重叠片段，请检查起点和时差')
    scores=np.array([[x['score'] for x in pair] for pair in pairs])
    tail=min(r['frames'] for r in pairs[-1])
    scores[-1]*=tail/STEP
    plan=direct(scores,partial_tail=tail<STEP)
    samples=[]
    for j,(row,pick) in enumerate(zip(pairs,plan)):
        item={'t':j*STEP/FPS,'pick':'AB'[pick],'frames':min(r['frames'] for r in row)}
        for key,r in zip('ab',row):
            item[key]=r['score']
            for field in ['shake','people','ball','sharp','lost','boxes','ids','point','confirmed','bonus']:
                item[field+'_'+key]=r[field]
        samples.append(item)
    out.mkdir(exist_ok=True,parents=True)
    enc=[encoder(out/'director.mp4',640,360),encoder(out/'review.mp4',1280,448)]
    count=0
    try:
        duration=((len(pairs)-1)*STEP+tail)/FPS
        for i,row in enumerate(zip(read(0,duration),read(1,duration))):
            j=i//STEP
            pick=plan[j]
            comp=np.hstack([panel(frame,pairs[j][k],k,pick==k,i/FPS) for k,frame in enumerate(row)])
            enc[0].stdin.write(row[pick].tobytes())
            enc[1].stdin.write(comp.tobytes())
            count+=1
    finally:
        for p in enc:
            p.stdin.close()
        codes=[p.wait() for p in enc]
    if any(codes): raise RuntimeError('编码失败')
    if count!=(len(pairs)-1)*STEP+tail: raise RuntimeError('两次解码帧数不一致')
    for name in ('director.mp4','review.mp4'):
        mux(out/name,a,begins[0],count)
    cuts=[]
    pos=0
    for cam,seq in itertools.groupby(plan):
        end=pos+len(list(seq))
        cuts.append(dict(start=pos*STEP/FPS,end=min(end*STEP,count)/FPS,pick='AB'[cam]))
        pos=end
    report=dict(title=title,note=note+' 每 0.2 秒检测一次，框为采样位置。人物包括非球员，球类检测不代表进球。',duration=count/FPS,
                mode='basketball' if basketball else 'general',backend=model.net.name,
                sync=sync,samples=samples,cuts=cuts,seconds_used=round(time.perf_counter()-t0,2),
                input_names=[Path(p).name for p in (a,b)],starts=begins)
    (out/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=1),encoding='utf8')
    generate(out,report)
    print({k:v for k,v in report.items() if k!='samples'},flush=True)
    return report


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    for arg in ('a','b','out'): parser.add_argument(arg)
    parser.add_argument('--seconds',type=float,default=12)
    parser.add_argument('--start',type=float,default=0)
    parser.add_argument('--offset',type=float,help='tB - tA in seconds')
    parser.add_argument('--note',default='')
    parser.add_argument('--basketball',action='store_true',help='使用篮球专项模型，仅为多帧支持的球迹加分')
    run(**vars(parser.parse_args()))
