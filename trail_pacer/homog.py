import numpy as np, subprocess, sys, cv2
V=sys.argv[1]; SW,SH=360,640
p=subprocess.Popen(["ffmpeg","-v","error","-i",V,"-vf",f"scale={SW}:{SH}","-f","rawvideo","-pix_fmt","gray","-"],stdout=subprocess.PIPE)
Hs=[np.eye(3)]; prev=None; flows=[]
while True:
    b=p.stdout.read(SW*SH)
    if len(b)<SW*SH: break
    g=np.frombuffer(b,np.uint8).reshape(SH,SW)
    if prev is not None:
        msk=np.zeros_like(prev); msk[int(SH*0.3):,:]=255
        f0=cv2.goodFeaturesToTrack(prev,500,0.01,6,mask=msk); Hm=None; fl=None
        if f0 is not None and len(f0)>12:
            f1,st,_=cv2.calcOpticalFlowPyrLK(prev,g,f0,None,winSize=(21,21),maxLevel=4)
            ok=st.ravel()==1
            if ok.sum()>12:
                Hm,inl=cv2.findHomography(f0[ok],f1[ok],cv2.RANSAC,2.5)
                if Hm is not None:
                    inl=inl.ravel()==1; fl=np.hstack([f0[ok][inl].reshape(-1,2),f1[ok][inl].reshape(-1,2)])
        Hs.append(Hm if Hm is not None else np.eye(3)); flows.append(fl)
    else: flows.append(None)
    prev=g
np.save('homog.npy',np.array(Hs)); np.save('flows.npy',np.array(flows,dtype=object),allow_pickle=True)
print(len(Hs))
