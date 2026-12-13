import numpy as np, subprocess, sys, cv2
from PIL import Image, ImageDraw, ImageFont, ImageFilter
SRC, MOT, OUT = sys.argv[1:4]; PREVIEW = [int(x) for x in sys.argv[4].split(",")] if len(sys.argv)>4 and sys.argv[4] else None
W,H,FPS = 720,1280,30; SW,SH = 360,640
m = np.load(MOT, allow_pickle=True).item(); pk = m['pk']; N = len(m['dy'])
F = lambda w,s: ImageFont.truetype(f"/usr/share/fonts/opentype/inter/Inter-{w}.otf", s)
STEP_LEN = 0.5
SEG = [
 (0,11,"Batu lepas & kerikil",-18,4,"Langkah pendek & cepat · lihat 3 m ke depan",(232,140,60)),
 (11,17,"Lempengan batu",-12,3,"Tapak rata di batu · awas batu licin",(170,180,190)),
 (17,27,"Tanah tergerus & undakan",-22,4,"Turun menyamping · pegang tebing",(205,120,80)),
 (27,33,"Parit berbatu teduh",-15,3,"Cahaya redup · ada pendaki lain",(110,150,210)),
 (33,40,"Jalur kerikil",-16,3,"Kerikil lepas · badan di atas kaki",(220,190,110)),
 (40,45,"Undakan batu besar",-25,5,"Tangan siap · 3 titik tumpu",(225,80,80)),
 (45,99,"Jalan batu tersusun",-10,2,"Stabil · buka langkah",(120,200,140)),
]
seg_at = lambda t: next(s for s in SEG if s[0]<=t<s[1])
steps = np.zeros(N+5,int)
for p in pk: steps[p:] += 1
dist = steps*STEP_LEN
grade = np.array([seg_at(i/FPS)[3] for i in range(N+5)])/100
elev = np.concatenate([[0],np.cumsum(np.diff(dist)*grade[1:])])
cs=[];prev=None
for i in range(N+5):
    lo=max(0,i-180); n=((pk>lo)&(pk<=i)).sum(); span=(i-lo)/FPS
    c = n/span*60 if span>1.5 else None
    if c is not None: prev = c if prev is None else prev*0.92+c*0.08
    cs.append(prev if c is not None else None)
total_d = dist[N-1]; emin = elev[:N].min()
pkset = set(pk.tolist())

def score_map(g):
    gf=g.astype(np.float32)
    mu=cv2.blur(gf,(11,11)); sd=np.sqrt(np.maximum(cv2.blur(gf*gf,(11,11))-mu*mu,0))
    ed=cv2.blur((cv2.Canny(g,60,140)>0).astype(np.float32),(15,15))
    bright=np.clip((mu-40)/60,0,1)            # deep shadow / holes penalised
    s = 1 - np.clip(sd/40,0,1)*0.6 - np.clip(ed*4,0,1)*0.6 + bright*0.3
    return cv2.GaussianBlur(s,(0,0),4)

def foot(d,cx,cy,s,col,flip):
    sx=-1 if flip else 1
    d.ellipse((cx-s*0.3,cy-s*0.15,cx+s*0.3,cy+s*0.75),fill=col)
    for dx,dy,r in [(-0.2,-0.38,0.11),(0.0,-0.47,0.1),(0.17,-0.42,0.085),(0.3,-0.3,0.07)]:
        x=cx+sx*dx*s; y=cy+dy*s; d.ellipse((x-r*s,y-r*s,x+r*s,y+r*s),fill=col)

def glass(img,box,r=18,a=120):
    x0,y0,x1,y1=box; reg=img.crop(box).filter(ImageFilter.GaussianBlur(10))
    mask=Image.new("L",reg.size,0); ImageDraw.Draw(mask).rounded_rectangle((0,0,x1-x0,y1-y0),r,fill=255)
    img.paste(reg,(x0,y0),mask)
    ov=Image.new("RGBA",(x1-x0,y1-y0),(0,0,0,0)); ImageDraw.Draw(ov).rounded_rectangle((0,0,x1-x0-1,y1-y0-1),r,fill=(10,12,16,a))
    img.alpha_composite(ov,(x0,y0))

f_s=F("SemiBold",18); f_b=F("Bold",22); f_xs=F("Medium",13); f_t=F("Medium",15)
GOOD=(80,230,140); WARN=(255,200,60); ACC=(255,94,58)
dec = subprocess.Popen(["ffmpeg","-v","error","-i",SRC,"-f","rawvideo","-pix_fmt","rgb24","-"],stdout=subprocess.PIPE)
enc = None if PREVIEW else subprocess.Popen(["ffmpeg","-v","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}","-r",str(FPS),"-i","-",
    "-i",SRC,"-map","0:v","-map","1:a","-c:v","libx264","-preset","medium","-crf","20","-pix_fmt","yuv420p","-c:a","copy","-shortest","-movflags","+faststart",OUT],stdin=subprocess.PIPE)
SC=[]; GOODT=float(sys.argv[5]) if len(sys.argv)>5 else 0.5; CNT=[]; markers=[]; prevg=None; side=0; sid=0
for i in range(N):
    raw=dec.stdout.read(W*H*3)
    if len(raw)<W*H*3: break
    fr=np.frombuffer(raw,np.uint8).reshape(H,W,3)
    g=cv2.cvtColor(cv2.resize(fr,(SW,SH)),cv2.COLOR_RGB2GRAY)
    # move markers with the ground plane: homography from features in the lower 2/3
    if prevg is not None and markers:
        msk=np.zeros_like(prevg); msk[int(SH*0.3):,:]=255
        f0=cv2.goodFeaturesToTrack(prevg,400,0.01,6,mask=msk)
        Hm=None
        if f0 is not None and len(f0)>12:
            f1,st,_=cv2.calcOpticalFlowPyrLK(prevg,g,f0,None,winSize=(21,21),maxLevel=4)
            okk=st.ravel()==1
            if okk.sum()>12:
                Hm,inl=cv2.findHomography(f0[okk],f1[okk],cv2.RANSAC,3.0)
        keep=[]
        for mk in markers:
            mk['age']+=1
            if Hm is not None:
                q=cv2.perspectiveTransform(np.array([[[mk['x']/2,mk['y']/2]]],np.float32),Hm)[0,0]
                if np.hypot(*(q-[mk['x']/2,mk['y']/2]))<60: mk['x'],mk['y']=q[0]*2,q[1]*2
            if mk['y']<H+40 and mk['age']<FPS*5 and -40<mk['x']<W+40: keep.append(mk)
        markers=keep
    # spawn a new foothold on each detected step
    if i in pkset or (i==0):
        sm=score_map(g); y0,y1=int(SH*0.27),int(SH*0.38)
        xa,xb=(int(SW*0.2),int(SW*0.5)) if side==0 else (int(SW*0.5),int(SW*0.8))
        band=sm[y0:y1,xa:xb]; yy,xx=np.unravel_index(np.argmax(band),band.shape)
        sc=band[yy,xx]
        cx,cy=xa+xx,y0+yy; SC.append(sc)
        markers.append(dict(x=cx*2,y=cy*2,side=side,age=0,good=sc>GOODT,id=sid)); sid+=1; side^=1
    prevg=g
    CNT.append(len(markers))
    if PREVIEW and i not in PREVIEW: continue
    t=i/FPS; s=seg_at(t)
    img=Image.fromarray(fr).convert("RGBA")
    # ---- on-path layer
    ov=Image.new("RGBA",(W,H),(0,0,0,0)); d=ImageDraw.Draw(ov)
    vis=sorted(markers,key=lambda mk:mk['id'])
    pts=[(mk['x'],mk['y']) for mk in vis]
    for (xa_,ya_),(xb_,yb_) in zip(pts[:-1],pts[1:]):   # dotted guide line
        n=int(np.hypot(xb_-xa_,yb_-ya_)//14)
        for k in range(1,n):
            if k%2: continue
            x=xa_+(xb_-xa_)*k/n; y=ya_+(yb_-ya_)*k/n; d.ellipse((x-2,y-2,x+2,y+2),fill=(255,255,255,190))
    up=[mk for mk in vis if mk['y']<H*0.78 and 60<mk['x']<W-160]; NEXT=max(up,key=lambda mk:mk['y']) if up else None
    for mk in vis:
        x,y=mk['x'],mk['y']; r=16+44*np.clip((y/H-0.25)/0.7,0,1)
        a=int(230*min(1,mk['age']/6)*(1 if y<H*0.85 else max(0,(H-y)/(H*0.15))))
        col=(GOOD if mk['good'] else WARN)
        d.ellipse((x-r*1.5,y-r*0.65,x+r*1.5,y+r*0.65),fill=col+(int(a*0.22),))
        d.ellipse((x-r*1.5,y-r*0.65,x+r*1.5,y+r*0.65),outline=col+(a,),width=max(3,int(r/8)))
        foot(d,x,y-r*0.15,r*0.9,(255,255,255,int(a*0.9)),mk['side']==1)
        if mk is NEXT: d.text((x+r*1.6,y-10),'pijakan berikut',font=f_t,fill=(255,255,255,a))
    img.alpha_composite(ov)
    # ---- slim top bar
    glass(img,(16,40,704,98)); d=ImageDraw.Draw(img)
    d.ellipse((32,62,44,74),fill=ACC if (i//15)%2==0 else (120,40,30))
    c=cs[i]; ptxt="--:--"
    if c: sec=1000/(c/60*STEP_LEN); ptxt=f"{int(sec//60)}:{int(sec%60):02d}"
    x=54
    for val,lab in [(f"{steps[i]}","langkah"),(f"{c:.0f}" if c else "--","spm"),(ptxt,"/km est."),(f"{s[3]}%","tanjakan est.")]:
        d.text((x,55),val,font=f_b,fill="white"); x+=d.textlength(val,font=f_b)+5
        d.text((x,61),lab,font=f_t,fill=(210,210,210)); x+=d.textlength(lab,font=f_t)+20
    # terrain pill under it
    tw=d.textlength(s[2],font=f_s)+d.textlength(s[5],font=f_t)+120
    glass(img,(16,106,int(16+tw),146),r=20,a=110); d=ImageDraw.Draw(img)
    d.ellipse((30,119,44,133),fill=s[6]); d.text((52,115),s[2],font=f_s,fill="white")
    xx=52+d.textlength(s[2],font=f_s)+10
    for k in range(5): d.rounded_rectangle((xx+k*12,121,xx+k*12+8,131),2,fill=s[6] if k<s[4] else (255,255,255,70))
    d.text((xx+72,118),s[5],font=f_t,fill=(230,230,230))
    # ---- slim bottom strip: profile + elev
    y0=H-92; glass(img,(16,y0,704,H-28),a=110); d=ImageDraw.Draw(img)
    d.text((30,y0+10),f"Elev {elev[i]:+.1f} m · {dist[i]:.0f} m",font=f_s,fill="white")
    d.ellipse((30,y0+42,40,y0+52),fill=GOOD); d.text((46,y0+39),"pijakan aman",font=f_xs,fill=(220,220,220))
    d.ellipse((140,y0+42,150,y0+52),fill=WARN); d.text((156,y0+39),"hati-hati",font=f_xs,fill=(220,220,220))
    px0,px1,py0,py1=470,690,y0+12,y0+52
    P=lambda j:(px0+dist[j]/total_d*(px1-px0), py0+elev[j]/emin*(py1-py0))
    idx=np.linspace(0,N-1,120).astype(int)
    for a_,b_ in zip(idx[:-1],idx[1:]):
        (xa_,ya_),(xb_,yb_)=P(a_),P(b_); d.line((xa_,ya_,xb_,yb_),fill=seg_at(a_/FPS)[6]+((255,) if a_<=i else (90,)),width=3)
    mx,my=P(i); d.ellipse((mx-5,my-5,mx+5,my+5),fill="white")
    d.text((230,y0+39),"· estimasi dari video, tanpa GPS",font=f_xs,fill=(180,180,180))
    out=img.convert("RGB")
    if PREVIEW: out.save(f"{OUT}_{i}.jpg",quality=85)
    else: enc.stdin.write(out.tobytes())
if enc: enc.stdin.close(); enc.wait()
dec.kill(); print("done")
