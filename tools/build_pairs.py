"""Rebuild paired clips from local synchronized CVLab and APIDIS sources."""
import json
import re
import zipfile
import hashlib
import subprocess
import sys
from pathlib import Path
import cv2 as cv
import numpy as np
import imageio_ffmpeg

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT/'datasets/court-pairs'
SOURCE = BASE.parent/'court-pairs-source'
RAW = SOURCE/'raw'
CACHE = SOURCE/'work'
CACHE.mkdir(parents=True, exist_ok=True)
FPS, LENGTH = 25, 10
N = FPS * LENGTH
FF = imageio_ffmpeg.get_ffmpeg_exe()


def nearest(source, target):
    b = np.searchsorted(source, target).clip(0,len(source)-1)
    a = (b-1).clip(0)
    return np.where(abs(target-source[a]) <= abs(target-source[b]), a, b)


def apidis(cam, minute):
    name = f'camera{cam}_20080409T{minute}00+02.mjpeg'
    with zipfile.ZipFile(RAW/(name+'.zip')) as z:
        binary = z.read(name)
    header = (RAW/(name+'.idx')).read_bytes()
    idx = np.frombuffer(header[12:], '<u4').reshape(-1,6)
    if header[:4]!=b'LIFX' or np.any(idx[:,3]!=0):
        raise ValueError(name)
    sec = idx[:,0].astype(float)
    start = 1207759620 + (int(minute[:2])-18)*3600 + (int(minute[-2:])-47)*60
    times = sec - start + idx[:,1]/1e6
    if np.min(times)<-0.01 or np.max(times)>60.1 or np.any(np.diff(times)<0):
        raise ValueError(f"Unexpected clock {name} {times[0]} {times[-1]}")
    offsets = np.array([m.start() for m in re.finditer(b'\xff\xd8\xff\xe0', binary)])
    chosen = nearest(offsets, idx[:,2].astype('int64'))
    # Some published offsets are displaced. Require mutual nearest headers
    # and discard ambiguous assignments rather than sliding the timeline.
    ok = (abs(offsets[chosen]-idx[:,2]) < 48000)
    ok &= nearest(idx[:,2].astype('int64'), offsets)[chosen] == np.arange(len(idx))
    times = times[ok]
    chosen = chosen[ok]
    if not len(chosen):
        raise ValueError('no valid offsets')
    offsets = np.append(offsets, len(binary))
    def read(i):
        j = chosen[i]
        frame = cv.imdecode(np.frombuffer(binary,np.uint8,offset=offsets[j],count=offsets[j+1]-offsets[j]),
                            cv.IMREAD_REDUCED_COLOR_2)
        if frame is None or frame.shape[:2]!=(600,800):
            raise ValueError(f'{name} unreadable frame {j}')
        return frame
    return name, times, read


def motion(thumbs):
    delta = np.abs(np.diff(np.asarray(thumbs,dtype=np.int16),axis=0))
    activity = (delta > 23).mean(axis=(1,2))*100
    return round(float(np.mean(activity)),4),round(float(np.median(activity)),4)


def save(dst, frames, source, cam, times, start):
    out = dst / f'c{cam}.mp4'
    tmp = dst / f'c{cam}.tmp.mp4'
    h,w = frames[0].shape[:2]
    cmd = [FF,'-nostdin','-v','error','-y','-f','rawvideo','-pix_fmt','bgr24','-s',f'{w}x{h}',
           '-r','25','-i','-','-an','-c:v','libx264','-threads','3','-crf','18','-preset','veryfast',
           '-pix_fmt','yuv420p','-movflags','+faststart',str(tmp)]
    with subprocess.Popen(cmd,stdin=subprocess.PIPE) as p:
        for frame in frames:
            p.stdin.write(frame.tobytes())
        p.stdin.close()
        if p.wait():
            raise RuntimeError('encoding failed')
    tmp.replace(out)
    thumbs = [cv.cvtColor(cv.resize(f,(144,108),interpolation=cv.INTER_AREA),cv.COLOR_BGR2GRAY)
              for f in frames[::5]]
    score, median = motion(thumbs)
    meta = dict(cam=cam, source=source, start=start, size=[w,h], motion=score, median=median,
                sha256=hashlib.sha256(out.read_bytes()).hexdigest(), times_ms=np.round(times*1000).astype(int).tolist())
    out.with_suffix('.json').write_text(json.dumps(meta),encoding='utf8')
    print(dst.name,cam,score,median,flush=True)


def convert_apidis(cam,minute):
    source,times,read = apidis(cam,minute)
    for start in range(0,60,LENGTH):
        dst = CACHE/f'AP_{minute}{start:02}'
        if (dst/f'c{cam}.json').exists():
            continue
        target = start + np.arange(N)/FPS
        ix = nearest(times,target)
        if max(abs(times[ix]-target))>.095 or len(set(ix))<145:
            print('Skipped gap',cam,minute,start,flush=True)
            continue
        frames = []
        last = -1
        for j in ix:
            if j!=last:
                im = read(j)
                last = j
            frames.append(im)
        dst.mkdir(exist_ok=True)
        save(dst,frames,source,cam,times[ix],start)
        del frames


def convert_epfl():
    caps = [cv.VideoCapture(str(RAW/f'match5-c{i}.avi')) for i in range(4)]
    try:
        if any(not v.isOpened() or v.get(5)!=FPS for v in caps):
            raise RuntimeError('EPFL camera unavailable')
        for start in range(0,370,LENGTH):
            dst = CACHE/f'EP_{start:04}'
            picks = []
            for cam,v in enumerate(caps):
                seq = [v.read()[1] for i in range(N)]
                if any(f is None for f in seq):
                    raise ValueError('EPFL incomplete')
                score,med = motion([cv.cvtColor(cv.resize(f,(144,108)),cv.COLOR_BGR2GRAY) for f in seq[::5]])
                picks.append((med+.4*score,cam,seq))
            if start<20:
                continue  # Do not recycle frames from the original demo.
            dst.mkdir(exist_ok=True)
            for _,cam,frames in sorted(picks,reverse=True)[:2]:
                if not (dst/f'c{cam}.json').exists():
                    save(dst,frames,f'match5-c{cam}.avi',cam,start+np.arange(N)/FPS,start)
    finally:
        for v in caps:
            v.release()


if __name__=='__main__':
    cv.setNumThreads(1)
    if 'ep' in sys.argv:
        convert_epfl()
    if 'ap' in sys.argv:
        for path in sorted(RAW.glob('camera*.mjpeg.zip')):
            cam,minute = re.findall(r'camera(\d+)_20080409T(\d{4})00',path.name)[0]
            if (CACHE/f'done_{cam}_{minute}').exists():
                continue
            try:
                convert_apidis(int(cam),minute)
                (CACHE/f'done_{cam}_{minute}').touch()
            except Exception as exc:
                print("ERROR",cam,minute,exc,flush=True)
