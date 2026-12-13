import numpy as np, subprocess, sys, cv2
from scipy.signal import welch, find_peaks, butter, filtfilt
V=sys.argv[1]; W,H=180,320
p=subprocess.Popen(["ffmpeg","-v","error","-i",V,"-vf",f"scale={W}:{H}","-f","rawvideo","-pix_fmt","rgb24","-"],stdout=subprocess.PIPE)
red=[];dark=[]
while True:
    b=p.stdout.read(W*H*3)
    if len(b)<W*H*3: break
    f=np.frombuffer(b,np.uint8).reshape(H,W,3)[int(H*0.6):].astype(int)
    hsv=cv2.cvtColor(f.astype(np.uint8),cv2.COLOR_RGB2HSV)
    r=((hsv[...,0]<8)|(hsv[...,0]>170))&(hsv[...,1]>120)&(hsv[...,2]>120)
    k=(hsv[...,2]<45)&(hsv[...,1]<80)
    red.append(r.mean()); dark.append(k.mean())
red=np.array(red); dark=np.array(dark); fps=30
np.save('feet.npy',np.stack([red,dark]))
for nm,x in [('red',red),('dark',dark)]:
    x=x-np.convolve(x,np.ones(45)/45,'same')
    f,P=welch(x,fs=fps,nperseg=256); s=(f>0.6)&(f<4)
    print(nm,'top Hz',np.round(f[s][np.argsort(P[s])[-4:][::-1]],2))
# red shoe events: peaks
b,a=butter(2,[0.8/15,3.5/15],'band'); rf=filtfilt(b,a,red)
pk,_=find_peaks(rf,distance=9,prominence=np.std(rf)*0.5)
print("red-shoe events",len(pk),"=> stride/min",len(pk)/(len(red)/fps)*60)
print("intervals s",np.round(np.diff(pk)[:40]/fps,2))
