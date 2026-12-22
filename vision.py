"""Offline two-camera analysis. Frame coordinates use a 640x360 canvas."""
from inference import Engine
from pathlib import Path
import cv2 as cv
import numpy as np

cv.setNumThreads(4)
MODEL = Path(__file__).with_name("yolox.onnx")
DIGEST = 'c5c2d13e59ae883e6af3b45daea64af4833a4951c92d116ec270d9ddbe998063'


class Detector:
    def __init__(self, backend=None):
        self.net = Engine(MODEL,DIGEST,backend)
        self.grid = np.vstack([np.indices((640//s, 640//s))[::-1].reshape(2,-1).T
                               for s in (8,16,32)])
        self.stride = np.repeat([8,16,32],[6400,1600,400])[:,None]

    def __call__(self, frame):
        img = cv.copyMakeBorder(frame,0,280,0,0,cv.BORDER_CONSTANT,value=(114,)*3)
        z = self.net(cv.dnn.blobFromImage(img,swapRB=True))[0]
        wh = np.exp(z[:,2:4])*self.stride
        xy = (z[:,:2]+self.grid)*self.stride - wh/2
        result = []
        for label,threshold in [(0,.37),(32,.20)]:
            conf = z[:,4]*z[:,5+label]
            idx = np.flatnonzero(conf>threshold)
            boxes = np.column_stack([xy[idx],wh[idx]]).round().astype(int)
            for j in np.ravel(cv.dnn.NMSBoxes(boxes.tolist(),conf[idx].tolist(),threshold,.5)):
                x,y,w,h = map(int, boxes[j])
                if y>=360 or x>=640 or (label==0 and h<38):
                    continue
                result.append((label,x,y,w,h,round(float(conf[idx[j]]),3)))
        return result


def flow(prev, gray, boxes):
    mask = np.full_like(gray,255)
    for _,x,y,w,h,_ in boxes:
        cv.rectangle(mask,(x,y),(x+w,y+h),0,-1)
    p = cv.goodFeaturesToTrack(prev,160,.012,10,mask=mask)
    if p is None or len(p)<10:
        return None
    q,ok,_ = cv.calcOpticalFlowPyrLK(prev,gray,p,None,winSize=(21,21),maxLevel=3)
    use = ok.ravel()>0
    if use.sum()<10:
        return None
    m,valid = cv.estimateAffinePartial2D(p[use],q[use],method=cv.RANSAC,ransacReprojThreshold=2.5)
    if m is None or valid.mean()<.45 or valid.sum()<8:
        return None
    center = np.array([320,180])
    return np.r_[m[:,:2]@center+m[:,2]-center,180*np.arctan2(m[1,0],m[0,0])]


def link_people(records, moves, step):
    """Local tracks only. Compensate camera translation before matching boxes."""
    active={}
    last_id=0
    for k,r in enumerate(records):
        dets={j:np.array([x+w/2,y+h/2,w,h]) for j,(c,x,y,w,h,_) in enumerate(r['boxes']) if c==0}
        delta=sum((u[:2] for u in moves[max(0,(k-1)*step+1):k*step+1] if u is not None),np.zeros(2))
        costs=[]
        for uid,(box,velocity,age) in active.items():
            box[:2]+=delta+velocity
            for j,new in dets.items():
                distance=np.linalg.norm((new-box)[:2])/max(40,new[3],box[3])
                size=abs(np.log(new[3]/max(box[3],1)))
                costs.append((distance+size*.4+.08*age,uid,j))
        matches={}
        for cost,uid,j in sorted(costs):
            if cost<.55 and j not in matches and uid not in matches.values():
                matches[j]=uid
        updated={u:(box,v,age+1) for u,(box,v,age) in active.items() if age<2}
        for j,new in dets.items():
            if j in matches:
                uid=matches[j]
                pred,v,age=active[uid]
                vel=v+.55*(new-pred)[:2]/(age+1)
            else:
                last_id+=1
                uid=matches[j]=last_id
                vel=np.zeros(2)
            updated[uid]=(new,vel,0)
        r['ids']=[matches.get(j) for j in range(len(r['boxes']))]
        active=updated


def analyze(frames, model, step, basketball=False):
    from balltrack import Tracker
    tracker=Tracker(step=step) if basketball else None
    gray = None
    boxes, moves, clarity, detections = [], [], [], []
    for i,fr in enumerate(frames):
        cur = cv.cvtColor(fr,cv.COLOR_BGR2GRAY)
        moves.append(flow(gray,cur,boxes) if gray is not None else np.zeros(3))
        gray = cur
        clarity.append(np.log1p(cv.Laplacian(cur,cv.CV_32F).var()))
        if i%step==0:
            boxes = model(fr)
            detections.append(boxes)
        if tracker:
            tracker.push(i,fr,boxes if i%step==0 else [])
    points=tracker.points() if tracker else {}
    records=[]
    for k,objects in enumerate(detections):
        i = k*step
        seg = moves[i:i+step]
        jitter=[]
        for j,v in enumerate(seg,i):
            # High frequency residual, separate smooth pans from abrupt shake.
            local=[x for x in moves[max(0,j-4):j+5] if x is not None]
            jitter.append(16 if v is None else np.linalg.norm(v-np.median(local,axis=0)))
        shake = float(np.mean(jitter))
        sharp = float(np.clip((np.median(clarity[i:i+step])-2)/4,0,1))
        people = [o for o in objects if o[0]==0]
        ball = any(o[0]==32 for o in objects)
        coverage = sum(min(o[4]/120,1)*o[5] for o in people)
        point=points.get(i)
        confirmed=bool(point and tracker.options[i][2] in tracker.supported)
        bonus=10*int(confirmed if basketball else ball)
        score = 44*np.exp(-shake/5)+24*sharp+22*min(coverage/3,1)+bonus
        records.append(dict(score=round(float(score),2),shake=round(shake,2),frames=len(seg),
                            sharp=round(sharp,3),people=len(people),ball=ball,
                            point=point,confirmed=confirmed,bonus=bonus,
                            lost=sum(x is None for x in seg),boxes=objects))
    link_people(records,moves,step)
    return records


def direct(scores,minimum=5,penalty=28,partial_tail=False):
    """Linear DP. A partial final interval cannot count as a full step."""
    n = len(scores)
    prefix = np.vstack([np.zeros(2),np.cumsum(scores,axis=0)])
    best = np.full((n+1,2),-np.inf)
    prev = np.zeros((n+1,2),int)
    gain = [-np.inf,-np.inf]
    start = [0,0]
    for end in range(1,n+1):
        best[end] = prefix[end]
        for cam in range(2):
            # Earlier eligible cuts remain eligible. Only one new start per step.
            j=end-minimum
            if j>=minimum and not (partial_tail and end==n):
                value=best[j,1-cam]-prefix[j,cam]-penalty
                if value>gain[cam]:
                    gain[cam],start[cam]=value,j
            if gain[cam]>0:
                best[end,cam],prev[end,cam]=prefix[end,cam]+gain[cam],start[cam]
    end,cam=n,int(best[n].argmax())
    plan = [0]*n
    while end:
        first=prev[end,cam]
        plan[first:end]=[cam]*(end-first)
        end,cam=first,1-cam
    return plan
