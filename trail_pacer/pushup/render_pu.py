import numpy as np, subprocess, sys, cv2
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from scipy.signal import savgol_filter
SRC,OUT=sys.argv[1:3]; PREVIEW=[int(x) for x in sys.argv[3].split(",")] if len(sys.argv)>3 and sys.argv[3] else None
W,H,FPS=720,1280,30
d=np.load('pose.npz'); K=d['K']; N=len(K); R=np.load('reps.npy')  # t0,bot,t1,down,up,range,elbow_min
F=lambda w,s: ImageFont.truetype(f"/usr/share/fonts/opentype/inter/Inter-{w}.otf",s)
def ang(a,b,c):
    v1=a-b; v2=c-b; return np.degrees(np.arccos(np.clip((v1*v2).sum(-1)/(np.linalg.norm(v1,axis=-1)*np.linalg.norm(v2,axis=-1)+1e-6),-1,1)))
idx=np.arange(N)
sy=np.nanmean(K[:,5:7,1],1); g=~np.isnan(sy); sy=np.interp(idx,idx[g],sy[g]); ss=savgol_filter(sy,9,2)
el=ang(K[:,5,:2],K[:,7,:2],K[:,9,:2]); ecf=np.minimum.reduce([K[:,5,2],K[:,7,2],K[:,9,2]])
eli=el.copy(); eli[ecf<0.4]=np.nan; g=~np.isnan(eli); els=savgol_filter(np.interp(idx,idx[g],eli[g]),7,2)
# depth 0 (top) .. 100 (bottom) using each rep's own top/bottom
depth=np.zeros(N); t_first,t_last=int(R[0,0]),int(R[-1,2])
for t0,b,t1,*_ in R:
    t0,b,t1=int(t0),int(b),int(t1)
    for i in range(t0,t1+1):
        ref_top=ss[t0] if i<=b else ss[t1]
        depth[i]=np.clip((ss[i]-ref_top)/max(ss[b]-ref_top,1)*100,0,100)
reps_done=np.zeros(N,int)
for t0,b,t1,*_ in R: reps_done[int(t1):]+=1
base_up=np.mean(R[:3,4]); base_cycle=np.mean(R[:3,2]-R[:3,0])
def phase(i):
    if i<t_first: return "Siap"
    if i>t_last: return "Selesai"
    for t0,b,t1,*_ in R:
        if t0<=i<=t1:
            if abs(i-b)<=3: return "Bawah"
            if i<=t0+2 or i>=t1-2: return "Atas"
            return "Turun" if i<b else "Naik"
    return "Atas"
def last_rep(i):
    done=[r for r in R if r[2]<=i]; return done[-1] if done else None
GOOD=(80,230,140); WARN=(255,200,60); ACC=(255,70,60); LIME=(205,255,70); BLUE=(110,170,255); RED=(255,90,80)
f_tag=F("Bold",14); f_sm=F("Medium",15); f_big=F("Bold",64); f_mid=F("Bold",28); f_lab=F("SemiBold",13); f_ph=F("Bold",26); f_ang=F("Bold",17); f_ct=F("Bold",21); f_cl=F("Bold",12)
def glass(img,box,r=16,a=120):
    x0,y0,x1,y1=[int(v) for v in box]; reg=img.crop((x0,y0,x1,y1)).filter(ImageFilter.GaussianBlur(10))
    mask=Image.new("L",reg.size,0); ImageDraw.Draw(mask).rounded_rectangle((0,0,x1-x0,y1-y0),r,fill=255); img.paste(reg,(x0,y0),mask)
    ov=Image.new("RGBA",(x1-x0,y1-y0),(0,0,0,0)); ImageDraw.Draw(ov).rounded_rectangle((0,0,x1-x0-1,y1-y0-1),r,fill=(8,10,14,a)); img.alpha_composite(ov,(x0,y0))
shallow=[k for k,r in enumerate(R,1) if r[6]>80]
COACH=[]
for k,(t0,b,t1,dn,up,rg,em) in enumerate(R,1):
    if k==1: COACH.append((t1/FPS,t1/FPS+2.2,GOOD,"Rep pertama, siku %d°. Mantap!"%em))
    if k==10: COACH.append((t1/FPS,t1/FPS+2.4,BLUE,"10 rep! Setengah jalan, gas SiksoKonco!"))
    if k in shallow: COACH.append((t1/FPS,t1/FPS+2.4,WARN,"Siku cuma %d°, turun lebih dalam!"%em))
    if k==len(R)-2: COACH.append((t1/FPS-0.2,t1/FPS+1.8,RED,"Jangan berhenti, mau DNF push-up?"))
    if k==len(R): COACH.append((t1/FPS,t1/FPS+2.5,GOOD,"%d rep! Tempo stabil, mantap!"%len(R)))
def draw_coach(img,t,i):
    for st,en,tone,txt in COACH:
        if not (st<=t<en): continue
        k=(t-st)*FPS; ke=(en-t)*FPS; a=min(1,k/6,ke/6); off=int((1-min(1,k/6))*-40)
        tw=ImageDraw.Draw(img).textlength(txt,font=f_ct); x0,y0=16+off,214; x1,y1=int(x0+tw+86),270
        glass(img,(max(0,x0),y0,x1,y1),r=28,a=int(150*a))
        ov=Image.new("RGBA",img.size,(0,0,0,0)); dd=ImageDraw.Draw(ov); cx,cy=x0+30,(y0+y1)//2
        dd.ellipse((cx-18,cy-18,cx+18,cy+18),fill=tone+(int(230*a),))
        for b in range(4):
            h=4+8*abs(np.sin(i*0.55+b*1.3)); bx=cx-9+b*6; dd.rounded_rectangle((bx,cy-h,bx+3,cy+h),1,fill=(20,20,24,int(255*a)))
        dd.text((x0+58,y0+5),"COACH · SIKSOKONCO",font=f_cl,fill=tone+(int(255*a),)); dd.text((x0+58,y0+21),txt,font=f_ct,fill=(255,255,255,int(255*a)))
        img.alpha_composite(ov)
# smoothed keypoints for skeleton
Ks=K.copy()
for j in range(17):
    for c in (0,1):
        v=K[:,j,c].copy(); ok=K[:,j,2]>0.35; 
        if ok.sum()>10: Ks[:,j,c]=np.where(ok,savgol_filter(np.interp(idx,idx[ok],v[ok]),5,2),np.nan)
        else: Ks[:,j,c]=np.nan
dec=subprocess.Popen(["ffmpeg","-v","error","-i",SRC,"-vf",f"scale={W}:{H}","-f","rawvideo","-pix_fmt","rgb24","-"],stdout=subprocess.PIPE)
enc=None if PREVIEW else subprocess.Popen(["ffmpeg","-v","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}","-r",str(FPS),"-i","-","-i",SRC,"-map","0:v","-map","1:a","-c:v","libx264","-preset","medium","-crf","19","-pix_fmt","yuv420p","-c:a","aac","-b:a","128k","-shortest","-movflags","+faststart",OUT],stdin=subprocess.PIPE)
BONES=[(5,7),(7,9),(6,8),(8,10),(5,6),(5,11),(6,12),(11,12)]
for i in range(N):
    raw=dec.stdout.read(W*H*3)
    if len(raw)<W*H*3: break
    if PREVIEW and i not in PREVIEW: continue
    t=i/FPS; img=Image.fromarray(np.frombuffer(raw,np.uint8).reshape(H,W,3)).convert("RGBA")
    active=t_first-10<=i<=t_last+10
    # skeleton
    if active:
        ov=Image.new("RGBA",(W,H),(0,0,0,0)); dd=ImageDraw.Draw(ov)
        for a_,b_ in BONES:
            if K[i,a_,2]>0.35 and K[i,b_,2]>0.35 and not np.isnan(Ks[i,a_,0]) and not np.isnan(Ks[i,b_,0]):
                dd.line((tuple(Ks[i,a_,:2]),tuple(Ks[i,b_,:2])),fill=LIME+(230,),width=4)
        for j in (5,6,7,8,9,10,11,12):
            if K[i,j,2]>0.35 and not np.isnan(Ks[i,j,0]):
                x,y=Ks[i,j,:2]; dd.ellipse((x-6,y-6,x+6,y+6),fill=(255,255,255,240),outline=LIME+(255,),width=2)
        if ecf[i]>0.4 and not np.isnan(Ks[i,7,0]):
            x,y=Ks[i,7,:2]; txt=f"{els[i]:.0f}°"; col=GOOD if els[i]<=90 else (255,255,255)
            tw=dd.textlength(txt,font=f_ang); lx=x+14 if x+26+tw<W-8 else x-26-tw
            dd.rounded_rectangle((lx,y-14,lx+12+tw,y+14),8,fill=(8,10,14,170)); dd.text((lx+6,y-11),txt,font=f_ang,fill=col+(255,))
        img.alpha_composite(ov)
    # top bar
    glass(img,(16,40,704,82),r=14,a=140); d=ImageDraw.Draw(img)
    d.rounded_rectangle((28,50,74,72),5,fill=ACC if (i//15)%2==0 else (150,40,35)); d.text((35,52),"LIVE",font=f_tag,fill="white")
    d.text((86,51),"Push-up telemetry",font=f_sm,fill="white"); tt=f"00:{t:04.1f}"; d.text((704-16-d.textlength(tt,font=f_sm),51),tt,font=f_sm,fill=(220,220,220))
    # rep counter + phase
    lr=last_rep(i); pulse=lr is not None and i-int(lr[2])<8
    glass(img,(16,92,236,204),r=18,a=130); d=ImageDraw.Draw(img)
    d.text((32,96),f"{reps_done[i]}",font=f_big,fill=GOOD if pulse else "white")
    d.text((36+d.textlength(f"{reps_done[i]}",font=f_big),150),"reps",font=f_sm,fill=(210,210,210))
    d.text((34,180),f"target ≥ 90° · {len(shallow)} rep dangkal" if i>t_last else "siku ≤ 90° = rep sah",font=f_lab,fill=(190,190,190))
    ph=phase(i); pcol={"Turun":BLUE,"Naik":GOOD,"Bawah":WARN,"Atas":(255,255,255)}.get(ph,(200,200,200))
    tw=d.textlength(ph,font=f_ph); glass(img,(704-tw-44,92,704,140),r=18,a=130); d=ImageDraw.Draw(img); d.text((704-tw-26,99),ph,font=f_ph,fill=pcol)
    draw_coach(img,t,i)
    # bottom panel
    y0=H-300; glass(img,(16,y0,704,H-28),r=20,a=150); d=ImageDraw.Draw(img)
    cyc=f"{(lr[2]-lr[0])/FPS:.1f}s" if lr is not None else "--"
    loss=f"{(lr[4]/base_up-1)*100:+.0f}%" if lr is not None else "--"
    lm=f"{lr[6]:.0f}°" if lr is not None else "--"
    cols=[("SIKU",f"{els[i]:.0f}°" if active else "--"),("KEDALAMAN",f"{depth[i]:.0f}%" if active else "--"),("TEMPO REP",cyc),("SPEED LOSS",loss)]
    for k,(lab,val) in enumerate(cols):
        x=34+k*168; d.text((x,y0+16),lab,font=f_lab,fill=(190,190,190)); d.text((x,y0+34),val,font=f_mid,fill=(255,255,255))
    d.text((34,y0+76),f"rep terakhir: siku {lm} di bawah",font=f_lab,fill=(170,170,170))
    # live chart: depth (lime) & elbow (blue), last 6 s
    cx0,cx1,cy0,cy1=34,686,y0+104,H-48; span=6*FPS; a0=max(0,i-span)
    d.line((cx0,cy1,cx1,cy1),fill=(255,255,255,60),width=1)
    y90=cy0+(1-(90-40)/140)*(cy1-cy0); 
    for xx in range(cx0,cx1,12): d.line((xx,y90,xx+6,y90),fill=(255,255,255,70),width=1)
    d.text((cx1-48,y90-16),"90°",font=f_lab,fill=(200,200,200))
    def X(j): return cx0+(j-(i-span))/span*(cx1-cx0)
    if i>a0+2:
        pd=[(X(j),cy1-depth[j]/100*(cy1-cy0)) for j in range(a0,i+1)]
        pe=[(X(j),cy0+(1-(np.clip(els[j],40,180)-40)/140)*(cy1-cy0)) for j in range(a0,i+1)]
        d.line(pe,fill=BLUE+(230,),width=3); d.line(pd,fill=LIME+(255,),width=3)
        d.ellipse((pd[-1][0]-5,pd[-1][1]-5,pd[-1][0]+5,pd[-1][1]+5),fill=LIME)
    for t0,b,t1,*_ in R:
        if a0<=t1<=i: d.line((X(t1),cy0,X(t1),cy1),fill=(80,230,140,90),width=1)
    d.text((cx0,cy0-2),"kedalaman",font=f_lab,fill=LIME); d.text((cx0+86,cy0-2),"siku",font=f_lab,fill=BLUE)
    out=img.convert("RGB")
    if PREVIEW: out.save(f"{OUT}_{i}.jpg",quality=85)
    else: enc.stdin.write(out.tobytes())
if enc: enc.stdin.close(); enc.wait()
dec.kill(); print("done reps",len(R),"shallow",shallow)
