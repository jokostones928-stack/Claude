import cv2, numpy as np, sys
from scipy.signal import butter, filtfilt, find_peaks
cap=cv2.VideoCapture(sys.argv[1]); prev=None; dy=[]; dx=[]
while True:
    ok,f=cap.read()
    if not ok: break
    g=cv2.cvtColor(cv2.resize(f,(180,320)),cv2.COLOR_BGR2GRAY).astype(np.float32)
    if prev is not None:
        (sx,sy),_=cv2.phaseCorrelate(prev,g); dx.append(sx); dy.append(sy)
    else: dx.append(0); dy.append(0)
    prev=g
dy=np.array(dy); dx=np.array(dx); fps=30
b,a=butter(2,[1.0/(fps/2),3.5/(fps/2)],'band')
sig=filtfilt(b,a,dy)
pk,_=find_peaks(sig,distance=int(fps*0.28),prominence=np.std(sig)*0.4)
print(len(dy),"frames; steps:",len(pk))
print("cadence spm:", len(pk)/(len(dy)/fps)*60)
np.save(sys.argv[2],{'dy':dy,'dx':dx,'sig':sig,'pk':pk},allow_pickle=True)
# spectral check
F=np.abs(np.fft.rfft(sig)); fr=np.fft.rfftfreq(len(sig),1/fps); print("dominant Hz",fr[np.argmax(F)], "->", fr[np.argmax(F)]*60,"per min")
