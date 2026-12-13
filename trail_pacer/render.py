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
from scipy.signal import butter, filtfilt, find_peaks
Hs=np.load('homog.npy'); FL=np.load('flows.npy',allow_pickle=True); FE=np.load('feet.npy')
NF=len(Hs)
# steps: running-band camera bounce
bb,aa=butter(2,[1.6/15,3.8/15],'band'); sg=filtfilt(bb,aa,m['dy'])
pk,_=find_peaks(sg,distance=8,prominence=np.std(sg)*0.3)
steps=np.zeros(NF+5,int)
for p in pk: steps[p:]+=1
cs=[]
for i in range(NF+5):
    lo=max(0,i-150); n=((pk>lo)&(pk<=i)).sum(); span=(i-lo)/FPS
    cs.append(n/span*60 if span>2 else None)
cs=[None if c is None else c for c in cs]
csm=np.array([np.nan if c is None else c for c in cs]); 
# ground speed from camera geometry (h=1.3 m, pitch 75 deg at bottom edge, 62 deg vertical FOV)
def gd(y): phi=np.radians(75-(1-y/640)*62); return 1.3/np.tan(np.clip(phi,np.radians(3),None))
v=np.full(NF,np.nan)
for i,f in enumerate(FL):
    if f is None or len(f)<10: continue
    sel=f[:,1]>640*0.45
    if sel.sum()>=6: v[i]=np.median(gd(f[sel,1])-gd(f[sel,3]))*FPS
idx=np.arange(NF); ok=~np.isnan(v); v=np.interp(idx,idx[ok],v[ok]); v=np.clip(v,0,5)
vs=np.convolve(np.pad(v,60,mode='edge'),np.ones(121)/121,'valid')   # 4 s centred mean
dist=np.concatenate([[0],np.cumsum(v[1:]/FPS)]); dist=np.concatenate([dist,[dist[-1]]*5])
grade=np.array([seg_at(i/FPS)[3] for i in range(NF+5)])/100
elev=np.concatenate([[0],np.cumsum(np.diff(dist)*grade[1:])])
total_d=dist[NF-1]; emin=elev[:NF].min(); N=NF
# footholds: where the foot actually landed, propagated back through ground homographies
red=FE[0]
FH=[]
for k,p in enumerate(pk):
    x=360/2+(-35 if k%2==0 else 35); y=640*0.93
    tr={p:(x,y)}; q=np.array([[[x,y]]],np.float32)
    for j in range(p,max(0,p-75),-1):
        try: q=cv2.perspectiveTransform(q,np.linalg.inv(Hs[j]))
        except Exception: break
        if not (0.18*640<q[0,0,1]<700 and -20<q[0,0,0]<380): break
        tr[j-1]=tuple(q[0,0])
    q=np.array([[[x,y]]],np.float32)
    for j in range(p+1,min(NF,p+8)):
        q=cv2.perspectiveTransform(q,Hs[j]); tr[j]=tuple(q[0,0])
    FH.append(dict(id=k,side=k%2,land=p,tr=tr,first=min(tr)))
print('steps',len(pk),'dist',round(total_d,1),'avg speed',round(total_d/(NF/FPS),2))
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

def P_(t): sec=1000/max(vs[min(NF-1,int(t*FPS))],0.3); return f"{int(sec//60)}:{int(sec%60):02d}"
BLUE=(110,170,255); RED=(255,90,80)
COACH=[ # start, end, tone, text (values filled from measured data)
 (0.5,3.6,BLUE, lambda: "Welirang 38K — gas terus SiksoKonco!"),
 (4.5,7.8,GOOD, lambda: f"Mantap! Pace {P_(5.5)} — keep the pace!"),
 (11.0,14.0,WARN,lambda: "Batu licin di depan, tapak rata!"),
 (14.6,17.6,WARN,lambda: f"Pace turun ke {P_(15.5)}… jangan kendor!"),
 (18.0,21.0,WARN,lambda: "Undakan! Turun menyamping"),
 (21.6,24.6,BLUE,lambda: "Ada pendaki, kasih jalan dulu ya"),
 (25.2,28.2,GOOD,lambda: "Jalur kosong, gas terus SiksoKonco!"),
 (30.8,34.6,RED, lambda: f"Pace {P_(32)} /km… mau DNF lagi di Welirang?"),
 (37.2,40.2,GOOD,lambda: f"Nah gitu! {P_(38.6)} — keep it up!"),
 (40.6,43.3,WARN,lambda: "Fokus! Batu besar, tangan siap"),
 (43.5,46.0,GOOD,lambda: f"{steps[int(43.5*FPS)]} langkah, {abs(elev[int(43.5*FPS)]):.0f} m turun. Mantap!"),
 (46.3,48.6,GOOD,lambda: "38K belum selesai. Jaga ritme, SiksoKonco!"),
]
f_cl=F("Bold",12); f_ct=F("Bold",22)
def draw_coach(img,t,i):
    for st,en,tone,fn in COACH:
        if not (st<=t<en): continue
        txt=fn(); k=(t-st)*FPS; ke=(en-t)*FPS
        a=min(1,k/7,ke/7); off=int((1-min(1,k/7))*-40)
        d0=ImageDraw.Draw(img); tw=d0.textlength(txt,font=f_ct)
        x0,y0=16+off,158; x1,y1=int(x0+tw+92),218
        glass(img,(max(0,x0),y0,x1,y1),r=30,a=int(150*a))
        ov=Image.new("RGBA",img.size,(0,0,0,0)); d=ImageDraw.Draw(ov)
        cx,cy=x0+32,(y0+y1)//2
        d.ellipse((cx-19,cy-19,cx+19,cy+19),fill=tone+(int(230*a),))
        for b in range(4):   # talking voice bars
            h=4+9*abs(np.sin(i*0.55+b*1.3)); bx=cx-9+b*6
            d.rounded_rectangle((bx,cy-h,bx+3,cy+h),1,fill=(20,20,24,int(255*a)))
        d.text((x0+62,y0+6),"COACH · SIKSOKONCO",font=f_cl,fill=tone+(int(255*a),))
        d.text((x0+62,y0+22),txt,font=f_ct,fill=(255,255,255,int(255*a)))
        img.alpha_composite(ov)
DBG=[]; GOODT=float(sys.argv[5]) if len(sys.argv)>5 else 0.5; markers=[]; prevg=None; side=0; sid=0
for i in range(N):
    raw=dec.stdout.read(W*H*3)
    if len(raw)<W*H*3: break
    fr=np.frombuffer(raw,np.uint8).reshape(H,W,3)
    g=cv2.cvtColor(cv2.resize(fr,(SW,SH)),cv2.COLOR_RGB2GRAY)
    for fh in FH:
        if i in fh['tr'] and 'good' not in fh:
            x_,y_=fh['tr'][i]
            if y_>=640*0.5 or i==fh['land']:
                sm=score_map(g); xi,yi=int(np.clip(x_,0,359)),int(np.clip(y_,0,639))
                fh['sc']=sm[max(0,yi-6):yi+7,max(0,xi-10):xi+11].mean(); fh['good']=fh['sc']>GOODT
    markers=[dict(x=fh['tr'][i][0]*2,y=fh['tr'][i][1]*2,side=fh['side'],age=i-fh['first'],id=fh['id'],
                  good=fh.get('good',None),landed=i>=fh['land']) for fh in FH if i in fh['tr']]
    prevg=g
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
    up=[mk for mk in vis if not mk['landed'] and mk['y']<H*0.8 and 60<mk['x']<W-160]; NEXT=max(up,key=lambda mk:mk['y']) if up else None
    for mk in vis:
        x,y=mk['x'],mk['y']; r=16+44*np.clip((y/H-0.25)/0.7,0,1)
        a=int(235*min(1,mk['age']/6)*(0.45 if mk['landed'] else 1))
        col=(255,255,255) if mk['good'] is None else (GOOD if mk['good'] else WARN)
        d.ellipse((x-r*1.5,y-r*0.65,x+r*1.5,y+r*0.65),fill=col+(int(a*0.22),))
        d.ellipse((x-r*1.5,y-r*0.65,x+r*1.5,y+r*0.65),outline=col+(a,),width=max(3,int(r/8)))
        foot(d,x,y-r*0.15,r*0.9,(255,255,255,int(a*0.9)),mk['side']==1)
        if mk is NEXT: d.text((x+r*1.6,y-10),'pijakan berikut',font=f_t,fill=(255,255,255,a))
    img.alpha_composite(ov)
    # ---- slim top bar
    glass(img,(16,40,704,98)); d=ImageDraw.Draw(img)
    d.ellipse((32,62,44,74),fill=ACC if (i//15)%2==0 else (120,40,30))
    c=cs[i]; sec=1000/max(vs[i],0.3); ptxt=f"{int(sec//60)}:{int(sec%60):02d}" if t>=2.5 else "--:--"
    x=54
    for val,lab in [(f"{steps[i]}","langkah"),(f"{c:.0f}" if c else "--","spm"),(ptxt,"/km"),(f"{-s[3]}%","turunan est.")]:
        d.text((x,55),val,font=f_b,fill="white"); x+=d.textlength(val,font=f_b)+5
        d.text((x,61),lab,font=f_t,fill=(210,210,210)); x+=d.textlength(lab,font=f_t)+20
    # terrain pill under it
    tw=d.textlength(s[2],font=f_s)+d.textlength(s[5],font=f_t)+120
    glass(img,(16,106,int(16+tw),146),r=20,a=110); d=ImageDraw.Draw(img)
    d.ellipse((30,119,44,133),fill=s[6]); d.text((52,115),s[2],font=f_s,fill="white")
    xx=52+d.textlength(s[2],font=f_s)+10
    for k in range(5): d.rounded_rectangle((xx+k*12,121,xx+k*12+8,131),2,fill=s[6] if k<s[4] else (255,255,255,70))
    d.text((xx+72,118),s[5],font=f_t,fill=(230,230,230))
    draw_coach(img,t,i)
    # ---- slim bottom strip: profile + elev
    y0=H-92; glass(img,(16,y0,704,H-28),a=110); d=ImageDraw.Draw(img)
    d.text((30,y0+10),"WELIRANG 38K",font=f_s,fill=ACC); d.text((30+d.textlength("WELIRANG 38K  ",font=f_s),y0+10),f"Elev {elev[i]:+.1f} m · {dist[i]:.0f} m",font=f_s,fill="white")
    d.ellipse((30,y0+42,40,y0+52),fill=GOOD); d.text((46,y0+39),"pijakan aman",font=f_xs,fill=(220,220,220))
    d.ellipse((140,y0+42,150,y0+52),fill=WARN); d.text((156,y0+39),"hati-hati",font=f_xs,fill=(220,220,220))
    px0,px1,py0,py1=470,690,y0+12,y0+52
    P=lambda j:(px0+dist[j]/total_d*(px1-px0), py0+elev[j]/emin*(py1-py0))
    idx=np.linspace(0,N-1,120).astype(int)
    for a_,b_ in zip(idx[:-1],idx[1:]):
        (xa_,ya_),(xb_,yb_)=P(a_),P(b_); d.line((xa_,ya_,xb_,yb_),fill=seg_at(a_/FPS)[6]+((255,) if a_<=i else (90,)),width=3)
    mx,my=P(i); d.ellipse((mx-5,my-5,mx+5,my+5),fill="white")
    d.text((230,y0+39),"· pace & langkah diukur dari kamera · elevasi estimasi",font=f_xs,fill=(180,180,180))
    out=img.convert("RGB")
    if PREVIEW: out.save(f"{OUT}_{i}.jpg",quality=85)
    else: enc.stdin.write(out.tobytes())
if enc: enc.stdin.close(); enc.wait()
dec.kill(); sc=[fh['sc'] for fh in FH if 'sc' in fh]; print('score pct',np.percentile(sc,[30,40,50]),'caution',np.mean([not fh.get('good',True) for fh in FH])); print('done')
