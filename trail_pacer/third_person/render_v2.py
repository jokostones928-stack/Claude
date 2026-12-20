import numpy as np, subprocess, sys, cv2
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from ultralytics import YOLO
SRC,OUT,SEGM=sys.argv[1:4]; PREVIEW=[int(x) for x in sys.argv[4].split(",")] if len(sys.argv)>4 and sys.argv[4] else None
W,H,FPS=720,1280,30; IW,IH=576,1024; SC=W/IW
d=np.load('pose.npz'); K=d['K']; B=d['B']; Hs=d['Hs']; N=len(K)
st=np.load('steps2.npz'); pk=st['pk']; valid=st['valid']
seg=YOLO(SEGM)
F=lambda w,s: ImageFont.truetype(f"/usr/share/fonts/opentype/inter/Inter-{w}.otf",s)
STEP_LEN=0.57   # median descent step length from the runner's own Strava GPS (same run)
SEG=[(0,5.0,"Single track tanah",-10,2,"Ritme stabil · langkah ringan",(232,160,90)),
     (5.0,8.0,"Lorong vegetasi rendah",-15,3,"Awas ranting · kepala rendah",(120,200,140)),
     (8.0,12.5,"Turunan curam tanah gembur",-25,4,"Badan condong maju · langkah pendek",(225,130,70)),
     (12.5,99,"Drop curam",-30,5,"Turunkan pusat badan · tangan siap",(225,80,80))]
seg_at=lambda t: next(s for s in SEG if s[0]<=t<s[1])
# steps / cadence / speed / distance / elevation
steps=np.zeros(N+5,int)
for p in pk: steps[p:]+=1
def cad(i):
    lo=max(0,i-90); n=((pk>lo)&(pk<=i)).sum(); span=(i-lo)/FPS
    return n/span*60 if span>1.8 else None
cs=[cad(i) for i in range(N+5)]
spd=np.array([((c or 149)/60)*STEP_LEN for c in cs])
dist=np.concatenate([[0],np.cumsum(spd[1:]/FPS)])
grade=np.array([seg_at(i/FPS)[3] for i in range(N+5)])/100
elev=np.concatenate([[0],np.cumsum(np.diff(dist)*grade[1:])])
total_d=dist[N-1]; emin=elev[:N].min()
# footholds: landing ankle at each valid step, propagated through ground homographies
S_=np.diag([2,2,1.0]); Si=np.linalg.inv(S_); Hf=[S_@h@Si for h in Hs]
FH=[]
for k,(p,v) in enumerate(zip(pk,valid)):
    if not v: continue
    a=K[p,15] if K[p,15,1]<K[p,16,1] else K[p,16]
    bh=B[p,3]-B[p,1]; x,y=a[0],a[1]+0.03*bh
    tr={p:(x,y)}; q=np.array([[[x,y]]],np.float32)
    for j in range(p,max(0,p-16),-1):
        try: q=cv2.perspectiveTransform(q,np.linalg.inv(Hf[j]))
        except Exception: break
        if not (-30<q[0,0,0]<IW+30 and 0.2*IH<q[0,0,1]<IH+30): break
        bb=B[j-1]
        if not np.isnan(bb[0]):
            cxr=(bb[0]+bb[2])/2; bw=bb[2]-bb[0]
            if abs(q[0,0,0]-cxr)>0.75*bw or q[0,0,1]<bb[1]+0.6*(bb[3]-bb[1]): break
        tr[j-1]=tuple(q[0,0])
    q=np.array([[[x,y]]],np.float32)
    for j in range(p+1,min(N,p+10)):
        q=cv2.perspectiveTransform(q,Hf[j]); tr[j]=tuple(q[0,0])
    FH.append(dict(id=k,side=k%2,land=p,tr=tr,first=min(tr)))
def score_map(g):
    gf=g.astype(np.float32); mu=cv2.blur(gf,(11,11)); sd=np.sqrt(np.maximum(cv2.blur(gf*gf,(11,11))-mu*mu,0))
    ed=cv2.blur((cv2.Canny(g,60,140)>0).astype(np.float32),(15,15)); bright=np.clip((mu-40)/60,0,1)
    return cv2.GaussianBlur(1-np.clip(sd/40,0,1)*0.6-np.clip(ed*4,0,1)*0.6+bright*0.3,(0,0),4)
def foot(d,cx,cy,s,col,flip):
    sx=-1 if flip else 1
    d.ellipse((cx-s*0.3,cy-s*0.15,cx+s*0.3,cy+s*0.75),fill=col)
    for dx,dy,r in [(-0.2,-0.38,0.11),(0.0,-0.47,0.1),(0.17,-0.42,0.085),(0.3,-0.3,0.07)]:
        x=cx+sx*dx*s; y=cy+dy*s; d.ellipse((x-r*s,y-r*s,x+r*s,y+r*s),fill=col)
def glass(img,box,r=18,a=120):
    x0,y0,x1,y1=[int(v) for v in box]; reg=img.crop((x0,y0,x1,y1)).filter(ImageFilter.GaussianBlur(10))
    mask=Image.new("L",reg.size,0); ImageDraw.Draw(mask).rounded_rectangle((0,0,x1-x0,y1-y0),r,fill=255)
    img.paste(reg,(x0,y0),mask)
    ov=Image.new("RGBA",(x1-x0,y1-y0),(0,0,0,0)); ImageDraw.Draw(ov).rounded_rectangle((0,0,x1-x0-1,y1-y0-1),r,fill=(10,12,16,a))
    img.alpha_composite(ov,(x0,y0))
f_s=F("SemiBold",18); f_b=F("Bold",22); f_xs=F("Medium",13); f_t=F("Medium",15); f_cl=F("Bold",12); f_ct=F("Bold",22); f_tag=F("Bold",16)
GOOD=(80,230,140); WARN=(255,200,60); ACC=(255,94,58); BLUE=(110,170,255); RED=(255,90,80)
def P_(t):
    sec=1000/max(spd[min(N-1,int(t*FPS))],0.3); return f"{int(sec//60)}:{int(sec%60):02d}"
C_=lambda t: f"{cs[int(t*FPS)]:.0f}"
COACH=[(0.3,3.0,BLUE,lambda:"Bojong Koneng, gas SiksoKonco!"),
       (3.3,5.9,GOOD,lambda:f"Cadence {C_(4.5)} spm, ritme mantap!"),
       (6.1,8.3,WARN,lambda:"Awas ranting, kepala rendah!"),
       (8.6,11.2,WARN,lambda:"Turunan curam! Langkah pendek"),
       (11.4,13.4,GOOD,lambda:f"Pace {P_(12)} — keep the pace!"),
       (13.6,16.2,RED, lambda:"Pakai tangan boleh, asal jangan DNF!")]
def draw_coach(img,t,i):
    for st_,en,tone,fn in COACH:
        if not (st_<=t<en): continue
        txt=fn(); k=(t-st_)*FPS; ke=(en-t)*FPS; a=min(1,k/7,ke/7); off=int((1-min(1,k/7))*-40)
        tw=ImageDraw.Draw(img).textlength(txt,font=f_ct); x0,y0=16+off,158; x1,y1=int(x0+tw+92),218
        glass(img,(max(0,x0),y0,x1,y1),r=30,a=int(150*a))
        ov=Image.new("RGBA",img.size,(0,0,0,0)); d=ImageDraw.Draw(ov); cx,cy=x0+32,(y0+y1)//2
        d.ellipse((cx-19,cy-19,cx+19,cy+19),fill=tone+(int(230*a),))
        for b in range(4):
            h=4+9*abs(np.sin(i*0.55+b*1.3)); bx=cx-9+b*6; d.rounded_rectangle((bx,cy-h,bx+3,cy+h),1,fill=(20,20,24,int(255*a)))
        d.text((x0+62,y0+6),"COACH · SIKSOKONCO",font=f_cl,fill=tone+(int(255*a),))
        d.text((x0+62,y0+22),txt,font=f_ct,fill=(255,255,255,int(255*a))); img.alpha_composite(ov)
# smoothed runner head position for tag
hx=(B[:,0]+B[:,2])/2; hy=B[:,1]; idx=np.arange(N); g=~np.isnan(hx)
hxs=np.convolve(np.pad(np.interp(idx,idx[g],hx[g]),4,mode='edge'),np.ones(9)/9,'valid'); hys=np.convolve(np.pad(np.interp(idx,idx[g],hy[g]),4,mode='edge'),np.ones(9)/9,'valid')
GOODT=0.44
dec=subprocess.Popen(["ffmpeg","-v","error","-i",SRC,"-vf",f"scale={W}:{H}:flags=lanczos","-f","rawvideo","-pix_fmt","rgb24","-"],stdout=subprocess.PIPE)
enc=None if PREVIEW else subprocess.Popen(["ffmpeg","-v","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}","-r",str(FPS),"-i","-","-i",SRC,"-map","0:v","-map","1:a","-c:v","libx264","-preset","medium","-crf","19","-pix_fmt","yuv420p","-c:a","aac","-b:a","128k","-shortest","-movflags","+faststart",OUT],stdin=subprocess.PIPE)
for i in range(N):
    raw=dec.stdout.read(W*H*3)
    if len(raw)<W*H*3: break
    fr=np.frombuffer(raw,np.uint8).reshape(H,W,3)
    g_=None
    for fh in FH:
        if i in fh['tr'] and 'good' not in fh:
            x_,y_=fh['tr'][i]
            if y_>=IH*0.55 or i==fh['land']:
                if g_ is None: g_=score_map(cv2.cvtColor(cv2.resize(fr,(360,640)),cv2.COLOR_RGB2GRAY))
                xi,yi=int(np.clip(x_*360/IW,0,359)),int(np.clip(y_*640/IH,0,639))
                fh['good']=g_[max(0,yi-6):yi+7,max(0,xi-10):xi+11].mean()>GOODT
    if PREVIEW and i not in PREVIEW: continue
    t=i/FPS; s=seg_at(t)
    img=Image.fromarray(fr).convert("RGBA")
    marks=[dict(x=fh['tr'][i][0]*SC,y=fh['tr'][i][1]*SC,side=fh['side'],age=i-fh['first'],id=fh['id'],good=fh.get('good'),landed=i>=fh['land']) for fh in FH if i in fh['tr']]
    if marks:
        ov=Image.new("RGBA",(W,H),(0,0,0,0)); d=ImageDraw.Draw(ov)
        vis=sorted(marks,key=lambda m:m['id']); pts=[(m['x'],m['y']) for m in vis]
        for (xa,ya),(xb,yb) in zip(pts[:-1],pts[1:]):
            n=int(np.hypot(xb-xa,yb-ya)//14)
            for k in range(2,n,2):
                x=xa+(xb-xa)*k/n; y=ya+(yb-ya)*k/n; d.ellipse((x-2,y-2,x+2,y+2),fill=(255,255,255,190))
        up=[m for m in vis if not m['landed'] and 40<m['x']<W-170]; NEXT=min(up,key=lambda m:m['id']) if up else None
        for m in vis:
            x,y=m['x'],m['y']; r=12+30*np.clip((y/H-0.3)/0.65,0,1)
            a=int(235*min(1,m['age']/6)*(0.4 if m['landed'] else 1))
            col=(255,255,255) if m['good'] is None else (GOOD if m['good'] else WARN)
            d.ellipse((x-r*1.5,y-r*0.6,x+r*1.5,y+r*0.6),fill=col+(int(a*0.22),))
            d.ellipse((x-r*1.5,y-r*0.6,x+r*1.5,y+r*0.6),outline=col+(a,),width=max(3,int(r/8)))
            foot(d,x,y-r*0.12,r*0.85,(255,255,255,int(a*0.9)),m['side']==1)
        # keep the runner in front of the markers
        r=seg(cv2.cvtColor(fr,cv2.COLOR_RGB2BGR),verbose=False,classes=[0],imgsz=640)[0]
        if r.masks is not None and len(r.masks):
            ms=r.masks.data.cpu().numpy(); j=int(np.argmax(ms.reshape(len(ms),-1).sum(1)))
            mk=cv2.resize(ms[j],(W,H))>0.5; mk=cv2.dilate(mk.astype(np.uint8),np.ones((5,5),np.uint8))
            oa=np.array(ov); oa[mk>0,3]=0; ov=Image.fromarray(oa)
        img.alpha_composite(ov)
        if NEXT is not None:
            r=12+30*np.clip((NEXT['y']/H-0.3)/0.65,0,1); a=int(235*min(1,NEXT['age']/6))
            dl=ImageDraw.Draw(img); dl.text((NEXT['x']+r*1.6,NEXT['y']-10),'pijakan berikut',font=f_t,fill=(255,255,255,a))
    # runner tag
    if not np.isnan(B[min(i,N-1),0]) or True:
        tx,ty=hxs[i]*SC,hys[i]*SC-34
        if 230<ty<H-200:
            tag="SiksoKonco"; tw=ImageDraw.Draw(img).textlength(tag,font=f_tag)
            bx0=int(np.clip(tx-tw/2-14,8,W-tw-36)); glass(img,(bx0,int(ty-14),int(bx0+tw+28),int(ty+16)),r=15,a=140)
            d=ImageDraw.Draw(img); d.text((bx0+14,ty-11),tag,font=f_tag,fill="white")
            d.polygon([(tx-7,ty+16),(tx+7,ty+16),(tx,ty+24)],fill=(10,12,16,150))
    # top bar
    glass(img,(16,40,704,98)); d=ImageDraw.Draw(img)
    d.ellipse((32,62,44,74),fill=ACC if (i//15)%2==0 else (120,40,30))
    c=cs[i]; sec=1000/max(spd[i],0.3); ptxt=f"{int(sec//60)}:{int(sec%60):02d}" if c else "--:--"
    x=54
    for val,lab in [(f"{steps[i]}","langkah"),(f"{c:.0f}" if c else "--","spm"),(ptxt,"/km"),(f"{-s[3]}%","turunan est.")]:
        d.text((x,55),val,font=f_b,fill="white"); x+=d.textlength(val,font=f_b)+5
        d.text((x,61),lab,font=f_t,fill=(210,210,210)); x+=d.textlength(lab,font=f_t)+20
    tw=d.textlength(s[2],font=f_s)+d.textlength(s[5],font=f_t)+120
    glass(img,(16,106,int(16+tw),146),r=20,a=110); d=ImageDraw.Draw(img)
    d.ellipse((30,119,44,133),fill=s[6]); d.text((52,115),s[2],font=f_s,fill="white"); xx=52+d.textlength(s[2],font=f_s)+10
    for k in range(5): d.rounded_rectangle((xx+k*12,121,xx+k*12+8,131),2,fill=s[6] if k<s[4] else (255,255,255,70))
    d.text((xx+72,118),s[5],font=f_t,fill=(230,230,230))
    draw_coach(img,t,i)
    # bottom strip
    y0=H-92; glass(img,(16,y0,704,H-28),a=110); d=ImageDraw.Draw(img)
    d.text((30,y0+10),"BOJONG KONENG TRAIL",font=f_s,fill=ACC); d.text((30+d.textlength("BOJONG KONENG TRAIL  ",font=f_s),y0+11),"20 Des · 13,8 km · D+ 1.263 m",font=f_t,fill="white")
    d.ellipse((30,y0+42,40,y0+52),fill=GOOD); d.text((46,y0+39),"pijakan aman",font=f_xs,fill=(220,220,220))
    d.ellipse((140,y0+42,150,y0+52),fill=WARN); d.text((156,y0+39),"hati-hati",font=f_xs,fill=(220,220,220))
    d.text((230,y0+38),f"Elev {elev[i]:+.1f} m · {dist[i]:.0f} m",font=f_t,fill=(230,230,230))
    px0,px1,py0,py1=520,690,y0+34,y0+56
    P=lambda j:(px0+dist[j]/total_d*(px1-px0), py0+elev[j]/emin*(py1-py0))
    ix=np.linspace(0,N-1,80).astype(int)
    for a_,b_ in zip(ix[:-1],ix[1:]):
        (xa,ya),(xb,yb)=P(a_),P(b_); d.line((xa,ya,xb,yb),fill=seg_at(a_/FPS)[6]+((255,) if a_<=i else (90,)),width=3)
    mx,my=P(i); d.ellipse((mx-5,my-5,mx+5,my+5),fill="white")
    out=img.convert("RGB")
    if PREVIEW: out.save(f"{OUT}_{i}.jpg",quality=85)
    else: enc.stdin.write(out.tobytes())
if enc: enc.stdin.close(); enc.wait()
dec.kill(); print("done steps",steps[N-1],"dist",round(total_d,1),"elev",round(elev[N-1],1),"footholds",len(FH))
