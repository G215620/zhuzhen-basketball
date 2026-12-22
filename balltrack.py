"""Short local, bidirectional ball tracks anchored at neural detections.
Coordinates are on the same 640x360 canvas as the source detector.
"""
from collections import deque
from math import dist
import cv2 as cv
import numpy as np


class Path:
    def __init__(self,i,frame,box):
        _,x,y,w,h,c=box
        self.pos=np.array([x+w/2,y+h/2])
        self.v=np.zeros(2)
        self.r=int(np.clip(round((w+h)/4),4,18))
        self.seed=i
        self.conf=c
        self.color=self.patch(frame,self.pos)

    def patch(self,frame,pos):
        x,y=np.round(pos).astype(int)
        s=max(2,int(self.r*.5))
        return np.mean(frame[max(0,y-s):y+s+1,max(0,x-s):x+s+1],axis=(0,1))

    def advance(self,i,frame):
        radius=self.r
        pred=self.pos+self.v
        x,y=np.rint(pred).astype(int)
        search=int(max(15,radius*1.65)) if abs(self.seed-i)>1 else 30
        size=search+radius*2
        l,t=max(0,x-size),max(0,y-size)
        roi=frame[t:y+size+1,l:x+size+1]
        if min(roi.shape[:2])<2*radius+2: return
        # Similarity to the locally observed ball, penalizing weak separation from its surround.
        rgb=roi.astype(np.float32)
        dist=np.sum((rgb-self.color.astype(np.float32))**2,axis=2)
        likeness=np.exp(-dist/(2*38**2))
        inner=cv.boxFilter(likeness,-1,(radius+2,radius+2))
        outer=cv.boxFilter(likeness,-1,(3*radius,3*radius))
        yy,xx=np.ogrid[t:t+roi.shape[0],l:l+roi.shape[1]]
        d2=(xx-pred[0])**2+(yy-pred[1])**2
        rank=inner-.72*outer-.34*d2/search**2
        rank[d2>search**2]=-1
        a,b=np.unravel_index(np.argmax(rank),rank.shape)
        sim=float(inner[a,b])
        contrast=sim-float(outer[a,b])
        if sim<.30 or contrast<.095 or rank[a,b]<.20: return
        new=np.array([l+b,t+a],dtype=float)
        speed=new-self.pos
        self.v=self.v*.28+speed*.72
        self.pos=new
        self.color=.86*self.color+.14*self.patch(frame,new)
        quality=.50*sim+.28*contrast+.22*self.conf
        return [int(new[0]),int(new[1]),round(quality,3)]


class Tracker:
    def __init__(self,max_gap=48,step=5):
        self.step=step
        self.history=deque(maxlen=max_gap)
        self.max_gap=max_gap
        self.active=[]
        self.options={}
        self.supported=set()
        self.last_gray=None

    def follow(self,path,i,frame):
        if abs(path.seed-i)>self.max_gap: return False
        pt=path.advance(i,frame)
        if pt is None: return False
        w=pt[2]-.006*abs(path.seed-i)
        other=self.options.get(i)
        # Paths from two distinct observations must meet in the same image.
        if other and other[2]!=path.seed and min(w,other[0])>.26:
            if dist(pt[:2],other[1][:2])<=path.r:
                self.supported.update((path.seed,other[2]))
        if w>self.options.get(i,(-1,))[0]:
            self.options[i]=(w,pt,path.seed)
        return True

    def push(self,i,frame,boxes):
        thumb=cv.resize(cv.cvtColor(frame,cv.COLOR_BGR2GRAY),(64,36))
        if self.last_gray is not None and np.mean(cv.absdiff(thumb,self.last_gray))>30:
            self.history.clear()
            self.active.clear()
        self.last_gray=thumb
        self.active=[p for p in self.active if self.follow(p,i,frame)]
        balls=[o for o in boxes if o[0]==32 and min(o[3:5])>=5 and max(o[3:5])<=52]
        if balls:
            box=max(balls,key=lambda b:b[-1])
            _,x,y,w,h,c=box
            old=self.options.get(i)
            if old and old[0]>.26 and dist(old[1][:2],(x+w/2,y+h/2))<=max(w,h)/2:
                self.supported.update((old[2],i))
            self.options[i]=(1.,[x+w/2,y+h/2,c],i)
            path=Path(i,frame,box)
            for j,img in reversed(self.history):
                if not self.follow(path,j,img): break
            self.active.append(Path(i,frame,box))
        self.history.append((i,frame))

    def points(self):
        result={}
        for i,(w,pt,seed) in self.options.items():
            if i==seed or (w>.26 and (seed in self.supported or abs(i-seed)<self.step)):
                result[i]=[*pt,'det' if seed==i else 'track']
        return result
