import numpy as np, subprocess, sys
from ultralytics import YOLO
V,MODEL,OUT=sys.argv[1:4]; W,H=720,1280
m=YOLO(MODEL)
p=subprocess.Popen(["ffmpeg","-v","error","-i",V,"-vf",f"scale={W}:{H}","-f","rawvideo","-pix_fmt","bgr24","-"],stdout=subprocess.PIPE)
K=[];B=[]
while True:
    b=p.stdout.read(W*H*3)
    if len(b)<W*H*3: break
    f=np.frombuffer(b,np.uint8).reshape(H,W,3)
    r=m(f,verbose=False,imgsz=960)[0]
    if r.keypoints is not None and len(r.boxes):
        bx=r.boxes.xyxy.cpu().numpy(); cf=r.boxes.conf.cpu().numpy(); area=(bx[:,2]-bx[:,0])*(bx[:,3]-bx[:,1])*cf
        j=int(np.argmax(area)); K.append(r.keypoints.data.cpu().numpy()[j]); B.append(np.r_[bx[j],cf[j]])
    else: K.append(np.full((17,3),np.nan)); B.append(np.full(5,np.nan))
np.savez(OUT,K=np.array(K),B=np.array(B)); print(len(K),'frames, no person',int(np.isnan(np.array(B)[:,0]).sum()))
