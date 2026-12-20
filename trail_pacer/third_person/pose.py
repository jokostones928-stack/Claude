import numpy as np, subprocess, sys, cv2
from ultralytics import YOLO
V,MODEL,OUT=sys.argv[1:4]; W,H=576,1024
m=YOLO(MODEL)
p=subprocess.Popen(["ffmpeg","-v","error","-i",V,"-vf",f"scale={W}:{H}","-f","rawvideo","-pix_fmt","bgr24","-"],stdout=subprocess.PIPE)
K=[];B=[];NP=[];Hs=[np.eye(3)];prev=None;i=0
while True:
    b=p.stdout.read(W*H*3)
    if len(b)<W*H*3: break
    f=np.frombuffer(b,np.uint8).reshape(H,W,3)
    r=m(f,verbose=False,imgsz=1024)[0]
    if r.keypoints is not None and len(r.boxes):
        bx=r.boxes.xyxy.cpu().numpy(); cf=r.boxes.conf.cpu().numpy()
        area=(bx[:,2]-bx[:,0])*(bx[:,3]-bx[:,1])*cf
        j=int(np.argmax(area)); K.append(r.keypoints.data.cpu().numpy()[j]); B.append(np.r_[bx[j],cf[j]]); NP.append(len(bx))
    else: K.append(np.full((17,3),np.nan)); B.append(np.full(5,np.nan)); NP.append(0)
    g=cv2.cvtColor(cv2.resize(f,(288,512)),cv2.COLOR_BGR2GRAY)
    if prev is not None:
        msk=np.zeros_like(prev); msk[int(512*0.55):,:]=255
        # exclude runner box from ground features
        if not np.isnan(B[-1][0]):
            x0,y0,x1,y1=(B[-1][:4]/2).astype(int); msk[max(0,y0-10):y1+10,max(0,x0-10):x1+10]=0
        f0=cv2.goodFeaturesToTrack(prev,400,0.01,5,mask=msk); Hm=None
        if f0 is not None and len(f0)>12:
            f1,st,_=cv2.calcOpticalFlowPyrLK(prev,g,f0,None,winSize=(21,21),maxLevel=4); ok=st.ravel()==1
            if ok.sum()>12: Hm,_=cv2.findHomography(f0[ok],f1[ok],cv2.RANSAC,2.5)
        Hs.append(Hm if Hm is not None else np.eye(3))
    prev=g; i+=1
np.savez(OUT,K=np.array(K),B=np.array(B),NP=np.array(NP),Hs=np.array(Hs))
print(i,"frames; frames w/o person",int((np.array(NP)==0).sum()),"max persons",max(NP))
