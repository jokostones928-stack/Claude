import numpy as np, wave
SR=44100; DUR=46.0; N=int(SR*DUR); L=np.zeros(N); Rr=np.zeros(N)
BEAT=0.45; INTRO=3.5; RACE=7.2; END=INTRO+5*RACE  # 39.5
rng=np.random.default_rng(3)
def add(sig,t,pan=0.0,g=1.0):
    i=int(t*SR); n=min(len(sig),N-i)
    if n<=0: return
    L[i:i+n]+=sig[:n]*g*(1-max(0,pan)); Rr[i:i+n]+=sig[:n]*g*(1+min(0,pan))
def env(n,a=0.005,r=0.2):
    t=np.arange(n)/SR; return np.minimum(1,t/a)*np.exp(-t/r)
def kick():
    n=int(.45*SR); t=np.arange(n)/SR; f=48+120*np.exp(-t*28); ph=2*np.pi*np.cumsum(f)/SR
    return np.sin(ph)*np.exp(-t*7)*1.0+np.sin(ph*2)*np.exp(-t*30)*.15
def hat(open_=False):
    n=int((.25 if open_ else .06)*SR); x=rng.standard_normal(n); x=np.diff(np.concatenate([[0],x]))
    return x*env(n,.001,.09 if open_ else .018)*.12
def clap():
    n=int(.3*SR); x=rng.standard_normal(n); e=np.zeros(n)
    for d in (0,.011,.022): i=int(d*SR); e[i:]+=np.exp(-np.arange(n-i)/SR*45)
    e+=np.exp(-np.arange(n)/SR*12)*.4; x=np.convolve(x,np.ones(10)/10,"same"); return x*e*.30
def lp(x,a): 
    y=np.zeros_like(x); s=0.
    for i in range(len(x)): s+=a*(x[i]-s); y[i]=s
    return y
def saw(f,n):
    t=np.arange(n)/SR; return 2*((t*f)%1)-1
def note(m): return 440*2**((m-69)/12)
# progression per bar (Am F C G) -> roots
PROG=[(57,[57,60,64]),(53,[53,57,60]),(48,[48,52,55,60]),(55,[55,59,62])]
def pad(chord,dur,g=.06):
    n=int(dur*SR); t=np.arange(n)/SR; x=np.zeros(n)
    for m in chord:
        for det in (-.12,.12): x+=np.sin(2*np.pi*note(m+12)*(1+det/100)*t+rng.random()*6)
    a=np.minimum(1,t/.4)*np.minimum(1,(dur-t)/.4); return x*a*g
def bass(m,dur):
    n=int(dur*SR); x=saw(note(m-12),n)+.5*np.sin(2*np.pi*note(m-24)*np.arange(n)/SR)
    return lp(x,.06)*env(n,.004,dur*.8)*.32
def pluck(m,dur=.3):
    n=int(dur*SR); x=saw(note(m+12),n)*.6+np.sin(2*np.pi*note(m+24)*np.arange(n)/SR)*.4
    return lp(x,.18)*env(n,.002,.12)*.13
def impact():
    n=int(1.6*SR); t=np.arange(n)/SR; f=40+60*np.exp(-t*6)
    boom=np.sin(2*np.pi*np.cumsum(f)/SR)*np.exp(-t*2.2)*.6
    nz=lp(rng.standard_normal(n),.08)*np.exp(-t*3)*.25; return boom+nz
def riser(dur):
    n=int(dur*SR); t=np.arange(n)/SR; x=rng.standard_normal(n); a=(t/dur)**2
    y=np.zeros(n); s=0; 
    for i in range(n): c=.01+.35*a[i]; s+=c*(x[i]-s); y[i]=s
    return y*a*.35
# intro: pads + riser
add(pad(PROG[0][1],1.8,.05),0); add(pad(PROG[1][1],1.8,.05),1.75)
add(riser(INTRO),0,0,.9)
for k in range(4): add(pluck(PROG[0][1][k%3]+12,.4),0.45*k*2,(-.4,.4)[k%2],.6)
# main groove
nbars=int((END-INTRO)/(4*BEAT))
arp=[0,1,2,1,0,2,1,2]
for b in range(nbars):
    t0=INTRO+b*4*BEAT; root,ch=PROG[b%4]
    add(pad(ch,4*BEAT+.05,.035),t0)
    for q in range(4):
        tq=t0+q*BEAT
        add(kick(),tq,0,.9)
        if q in(1,3): add(clap(),tq,.05)
        add(hat(),tq+BEAT/2,.25); add(hat(),tq+BEAT*.25,-.25,.5); add(hat(),tq+BEAT*.75,-.25,.5)
        if q==3: add(hat(True),tq+BEAT/2,.2,.6)
        for e in (0,.5): add(bass(root if e==0 else root+ (12 if q%2 else 0),BEAT/2*.9),tq+e*BEAT)
    for s in range(16):
        m=ch[arp[s%8]%len(ch)]+(12 if s%8>=4 else 0)
        add(pluck(m),t0+s*BEAT/4,(-.35,.35)[s%2],.8 if b%4!=3 else 1)
# transitions: impacts on race starts, riser before
for k in range(5):
    add(impact(),INTRO+k*RACE,0,1.0)
    if k>0: add(riser(1.2),INTRO+k*RACE-1.2,0,.6)
# outro
add(impact(),END,0,1.1)
add(pad([57,60,64,69],6.5,.07),END)
for i,m in enumerate([69,72,76,81,76,72,69]): add(pluck(m,.8),END+.3+i*BEAT,(-.3,.3)[i%2],.7)
add(impact(),END+2.9,0,.6)
# master: soft clip + fades
M=np.stack([L,Rr],1); M/=np.abs(M).max()/1.6; M=np.tanh(M)*0.89
t=np.arange(N)/SR; fade=np.minimum(1,t/.3)*np.clip((DUR-t)/2.0,0,1); M*=fade[:,None]
w=wave.open('music.wav','wb'); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((M*32767).astype('<i2').tobytes()); w.close()
print('ok',DUR)
