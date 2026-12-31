import json,math,os,io,urllib.request,numpy as np,base64,collections,datetime
from PIL import Image
EV=[('17401204266','Coast to Coast Ultra 50K','Parangtritis, Yogyakarta','#ff8a3d'),
    ('18248903095','Gunung Gede Trail Run','Gede-Pangrango, Jawa Barat','#3dd68c'),
    ('18349286378','Binloop Ultra 60K','Bintaro, Tangerang Selatan','#ffd23d'),
    ('19185583733','Mantra116 · Welirang 38K','Arjuno-Welirang, Jawa Timur','#ff4d6d'),
    ('20048968628','Merbabu Trail Run · DNF','Gunung Merbabu, Jawa Tengah','#7c8cff')]
A={a['id']:a for a in json.load(open('all.json'))}
def tile(z,x,y):
    p=f'tiles/{z}_{x}_{y}.png'
    if not os.path.exists(p):
        urllib.request.urlretrieve(f'https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{z}/{x}/{y}.png',p)
    a=np.asarray(Image.open(p).convert('RGB')).astype(np.float64)
    return a[...,0]*256+a[...,1]+a[...,2]/256-32768
def px(lat,lon,z):
    n=2**z; x=(lon+180)/360*n; r=np.radians(lat); y=(1-np.arcsinh(np.tan(r))/math.pi)/2*n; return x*256,y*256
out=[]
for aid,title,place,col in EV:
    s=json.load(open(f's_{aid}.json')); L=np.array(s['location']); a=A[aid]['summary']
    lat0,lon0=L[:,0].mean(),L[:,1].mean(); mx=111320*math.cos(math.radians(lat0)); my=110540
    X=(L[:,1]-lon0)*mx; Y=-(L[:,0]-lat0)*my
    half=max(X.max()-X.min(),Y.max()-Y.min())/2*1.35+400
    cx,cy=(X.max()+X.min())/2,(Y.max()+Y.min())/2
    z=14 if half<3000 else 13
    N=220
    gx=np.linspace(cx-half,cx+half,N); gy=np.linspace(cy-half,cy+half,N)
    GX,GY=np.meshgrid(gx,gy); glon=lon0+GX/mx; glat=lat0-GY/my
    PX,PY=px(glat,glon,z)
    tx0,ty0=int(PX.min()//256),int(PY.min()//256); tx1,ty1=int(PX.max()//256),int(PY.max()//256)
    M=np.zeros(((ty1-ty0+1)*256,(tx1-tx0+1)*256))
    for ty in range(ty0,ty1+1):
        for tx in range(tx0,tx1+1): M[(ty-ty0)*256:(ty-ty0+1)*256,(tx-tx0)*256:(tx-tx0+1)*256]=tile(z,tx,ty)
    u=PX-tx0*256; v=PY-ty0*256; u0=np.floor(u).astype(int); v0=np.floor(v).astype(int); fu=u-u0; fv=v-v0
    u0=np.clip(u0,0,M.shape[1]-2); v0=np.clip(v0,0,M.shape[0]-2)
    H=(M[v0,u0]*(1-fu)*(1-fv)+M[v0,u0+1]*fu*(1-fv)+M[v0+1,u0]*(1-fu)*fv+M[v0+1,u0+1]*fu*fv)
    H=np.maximum(H,-5)
    hmin,hmax=float(H.min()),float(H.max())
    q=np.round((H-hmin)/(hmax-hmin+1e-6)*65535).astype('<u2')
    t=np.array(s['time']); hr=s.get('heart_rate',[0]*len(t))
    route=[[round(float(X[i]-cx),1),round(float(Y[i]-cy),1),s['altitude'][i],hr[i],int(t[i]),round(s['distance'][i])] for i in range(len(t))]
    out.append(dict(id=aid,title=title,place=place,color=col,date=A[aid]['start_local'][:10],
        dist=round(a['distance']/1000,1),gain=round(a['elevation_gain']),moving=a['moving_time'],elapsed=a['elapsed_time'],
        re=a.get('relative_effort'),prs=a['pr_count'],cal=a.get('total_calories'),
        grid=dict(n=N,size=round(2*half),hmin=round(hmin,1),hmax=round(hmax,1),h=base64.b64encode(q.tobytes()).decode()),route=route))
    print(title,z,round(2*half),'m',hmin,hmax,len(route))
# year
acts=list(A.values())
def km(L): return round(sum(x['summary']['distance'] for x in L)/1000,1)
sp=collections.defaultdict(list)
for x in acts: sp[x['sport_type']].append(x)
sports=[dict(k=k,n=len(v),km=km(v),h=round(sum(x['summary']['moving_time'] for x in v)/3600,1),gain=round(sum(x['summary']['elevation_gain'] for x in v))) for k,v in sp.items()]
sports.sort(key=lambda d:-d['h'])
month=[[0,0,0] for _ in range(12)]
for x in acts:
    m=int(x['start_local'][5:7])-1
    if x['sport_type'] in('Run','TrailRun'): month[m][0]+=x['summary']['distance']/1000; month[m][1]+=x['summary']['elevation_gain']
    month[m][2]+=x['summary']['moving_time']/3600
month=[[round(a,1),round(b),round(c,1)] for a,b,c in month]
days=collections.defaultdict(float)
for x in acts: days[x['start_local'][:10]]+=x['summary']['moving_time']/60
runs=[x for x in acts if x['sport_type'] in('Run','TrailRun')]
year=dict(n=len(acts),days=len(days),hours=round(sum(x['summary']['moving_time'] for x in acts)/3600),
  km=km(acts),runkm=km(runs),runs=len(runs),gain=round(sum(x['summary']['elevation_gain'] for x in acts)),
  rungain=round(sum(x['summary']['elevation_gain'] for x in runs)),
  cal=round(sum(x['summary'].get('total_calories') or 0 for x in acts)),prs=sum(x['summary']['pr_count'] for x in acts),
  kudos=sum(x['summary']['kudos_count'] for x in acts),sports=sports,month=month,
  daymin={k:round(v) for k,v in days.items()})
json.dump(dict(year=year,events=out),open('data.json','w'),separators=(',',':'))
print(json.dumps({k:v for k,v in year.items() if k not in('daymin','month','sports')})); print(sports); print(month)
print(os.path.getsize('data.json'))
