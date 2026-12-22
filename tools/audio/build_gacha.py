"""ネタ作り(ガチャ)の効果音の候補を作る。【提案・未承認】(どの音を使うかは未決)。出典とライセンスは audio/CREDITS.md。

使い方: python3 -I tools/audio/build_gacha.py <素材のフォルダ> <書き出し先> [場面…]   (要 ffmpeg・fluidsynth・numpy)
書き出すもの: <場面>_<組>.wav .mp3 .json(名前・長さ・鳴り始めの秒)。組は a=ソシャゲ風 b=番組風 c=寄席風 d=ピコピコ風。
素材のフォルダに置くもの:
  sfx-kit/                     git clone https://github.com/wyzowl/sfx-kit
  FluidR3_GM.sf2               Debian・Ubuntu の fluid-soundfont-gm に入っている
  bdrum_fff_1.wav              https://github.com/sgossner/VSCO-2-CE の VSCO 1 Percussion/drums/bass/
  Claves1_Hit_v2_rr1_Mid.wav   https://github.com/sgossner/VCSL の Idiophones/Struck Idiophones/Claves/
  explosion1.wav               Kenney(PyPI の arcade 3.3.3 の resources/assets/sounds/ に入っている)
場面の時刻は js/gacha.js に合わせてある(秒)。
"""
import functools
import glob
import hashlib
import json
import os
import struct
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np

if len(sys.argv) < 3:
    sys.exit(__doc__)
SR = 44100
SRC, OUT = (os.path.join(p, '') for p in sys.argv[1:3])
REPO = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '')
SF2, TMP = SRC + 'FluidR3_GM.sf2', OUT + '_tmp/'
os.makedirs(TMP, exist_ok=True)

# ========== 道具: 素材を読む・楽器を鳴らす・切る・重ねる・響かせる・大きさをそろえる ==========
db=lambda v:10**(v/20)
sec=lambda x:len(x)/SR
def rd(p):
    o=subprocess.run(['ffmpeg','-v','error','-i',p,'-ac','2','-ar',str(SR),'-f','f32le','-'],capture_output=True); assert not o.stderr,o.stderr
    return np.frombuffer(o.stdout,np.float32).reshape(-1,2).astype(np.float64)
def vlq(n):
    b=[n&127]; n>>=7
    while n: b.append(n&127|128); n>>=7
    return bytes(b[::-1])
def sf(prog,notes,bank=0,tail=1500,drum=False,ev=()):
    """楽器の音。notes=[(ミリ秒,音の高さ,強さ,長さミリ秒)]。ev=[(ミリ秒,MIDIの命令)]。頭が0ミリ秒"""
    c=9 if drum else 0; E=[(0,0,bytes([0xB0|c,0,bank])),(0,1,bytes([0xC0|c,prog]))]
    for t,k,v,l in notes: E+=[(int(t),3,bytes([0x90|c,int(k),max(1,min(127,int(v)))])),(int(t+l),2,bytes([0x80|c,int(k),0]))]
    E+=[(int(t),2,bytes([m[0]|c])+bytes(m[1:])) for t,m in ev]; E.sort(key=lambda e:e[:2])
    d=b'\x00\xff\x51\x03'+(1000000).to_bytes(3,'big'); t=0
    for a,_,m in E: d+=vlq(a-t)+m; t=a
    d+=vlq(tail)+b'\xff\x2f\x00'; mid=b'MThd'+struct.pack('>IHHH',6,0,1,1000)+b'MTrk'+struct.pack('>I',len(d))+d
    h=TMP+hashlib.md5(mid).hexdigest()
    if not os.path.exists(h+'.wav'):
        open(h+'.mid','wb').write(mid); r=subprocess.run(['fluidsynth','-ni','-q','-g','0.5','-R','0','-C','0','-r',str(SR),'-O','s24','-F',h+'.tmp.wav',SF2,h+'.mid'],capture_output=True,text=True)
        assert os.path.exists(h+'.tmp.wav'),r.stderr; os.rename(h+'.tmp.wav',h+'.wav')
    x=rd(h+'.wav')[:int((t+tail)*SR/1000)]; n=min(len(x),int(.12*SR)); x[len(x)-n:]*=np.linspace(1,0,n)[:,None]; return x   # 終わりは必ず静かに消す
dr=lambda notes,kit=0,tail=1500: sf(kit,notes,drum=True,tail=tail)
bend=lambda v:(0xE0,int(8192+v*8191)&127,int(8192+v*8191)>>7)   # -1〜1(ふつうは上下2半音)
def new(s): return np.zeros((int(s*SR),2))
def add(bus,x,t=0,g=0,pan=0,w=1):
    """busのt秒の所へ重ねる。g=デシベル pan=-1〜1 w=広がり"""
    m=x.mean(1,keepdims=True); x=(m+(x-m)*w)*db(g)*np.array([min(1,1-pan),min(1,1+pan)]); i=int(round(t*SR)); a=max(0,-i); n=min(len(x)-a,len(bus)-max(0,i))
    if n>0: bus[max(0,i):max(0,i)+n]+=x[a:a+n]
    return bus
def cut(x,a=0,b=None,fi=.002,fo=.01):
    x=x[int(a*SR):None if b is None else int(b*SR)].copy(); i=min(len(x),max(1,int(fi*SR))); o=min(len(x),max(1,int(fo*SR)))
    x[:i]*=np.linspace(0,1,i)[:,None]; x[-o:]*=np.linspace(1,0,o)[:,None]**1.5; return x
def env(x,*p):
    """音量の動き。p=(秒,デシベル)の並び"""
    t=np.arange(len(x))/SR; return x*db(np.interp(t,[a for a,_ in p],[b for _,b in p]))[:,None]
def fft(x,H,pad=.3):
    n=len(x)+int(pad*SR); N=1<<int(np.ceil(np.log2(n))); w=2*np.pi*np.fft.rfftfreq(N); return np.fft.irfft(np.fft.rfft(x,N,axis=0)*H(w)[:,None],N,axis=0)[:len(x)]
def bq(kind,f,q=.707,g=0):
    w=2*np.pi*f/SR; c,s=np.cos(w),np.sin(w); a=s/(2*q); A=10**(g/40)
    if kind=='hp': b0,b1,b2,a0,a1,a2=(1+c)/2,-(1+c),(1+c)/2,1+a,-2*c,1-a
    elif kind=='lp': b0,b1,b2,a0,a1,a2=(1-c)/2,1-c,(1-c)/2,1+a,-2*c,1-a
    elif kind=='pk': b0,b1,b2,a0,a1,a2=1+a*A,-2*c,1-a*A,1+a/A,-2*c,1-a/A
    elif kind in('hs','ls'):
        r=2*np.sqrt(A)*a; k=1 if kind=='hs' else -1
        b0,b1,b2=A*((A+1)+k*(A-1)*c+r),-2*k*A*((A-1)+k*(A+1)*c),A*((A+1)+k*(A-1)*c-r); a0,a1,a2=(A+1)-k*(A-1)*c+r,2*k*((A-1)-k*(A+1)*c),(A+1)-k*(A-1)*c-r
    return lambda W:(b0+b1*np.exp(-1j*W)+b2*np.exp(-2j*W))/(a0+a1*np.exp(-1j*W)+a2*np.exp(-2j*W))
def eq(x,*f):
    """f=('hp',周波数)('lp',周波数)('pk',周波数,Q,デシベル)('hs',周波数,Q,デシベル)…"""
    def H(w):
        h=1
        for k in f: h=h*bq(*k)(w)
        return h
    return fft(x,H)
def sat(x,d=2):                              # ひずませて倍音を足す(低い音をスマホでも聞こえるようにする)
    p=np.abs(x).max()+1e-9; return np.tanh(x/p*d)/np.tanh(d)*p
def pitch(x,s):                              # 速さごと高さを変える(半音)
    r=2**(s/12)
    if r>1: x=fft(x,lambda w:1/(1+(w/(np.pi/r*.92))**16))
    p=np.arange(0,len(x)-3,r); i=p.astype(int); f=(p-i)[:,None]; g=lambda k:x[np.clip(i+k,0,len(x)-1)]; a,b,c,d=g(-1),g(0),g(1),g(2)
    return b+.5*f*(c-a+f*(2*a-5*b+4*c-d+f*(3*(b-c)+d-a)))
_ir={}
def ir(rt,lp=7000,seed=3):
    k=(rt,lp,seed)
    if k not in _ir:
        n=int(rt*1.3*SR); r=np.random.RandomState(seed); t=np.arange(n)/SR; h=r.randn(n,2)*(10**(-3*t/rt))[:,None]; h2=fft(h,lambda w:1/np.sqrt(1+(w*SR/2/np.pi/lp)**4)); d=fft(h,lambda w:1/np.sqrt(1+(w*SR/2/np.pi/(lp/4))**4)); m=np.clip(t/rt*1.4,0,1)[:,None]; h=h2*(1-m)+d*m
        h[:int(.004*SR)]*=np.linspace(0,1,int(.004*SR))[:,None]; _ir[k]=h/np.sqrt((h**2).sum(0))
    return _ir[k]
def verb(x,rt=1.2,wet=-12,pre=.012,lp=7000,tail=None,hp=180):
    """響き。wet=響きの大きさ(デシベル) tail=後ろに足す秒"""
    t=rt if tail is None else tail; y=np.vstack([x,np.zeros((int(t*SR),2))]); h=ir(rt,lp); N=1<<int(np.ceil(np.log2(len(y)+len(h)))); z=np.fft.irfft(np.fft.rfft(eq(y,('hp',hp)),N,axis=0)*np.fft.rfft(h,N,axis=0),N,axis=0)[:len(y)]
    p=int(pre*SR); z=np.vstack([np.zeros((p,2)),z])[:len(y)]; return y+z*db(wet)
phone=lambda x:eq(x,('hp',420,.8),('hp',240,.7),('lp',12000))     # スマホの小さなスピーカーで鳴る分だけ
kw=lambda x:eq(x,('hp',38,.5),('hs',1500,.707,4))                 # 耳の感じ方に近い重み
def win(x,w=.1):
    k=int(w*SR); c=np.vstack([np.zeros((1,2)),np.cumsum(x**2,0)]); n=max(1,len(x)-k); i=np.arange(0,n,max(1,k//8)); j=np.minimum(i+k,len(x)); return 10*np.log10(((c[j]-c[i])/k).sum(1)+1e-12)
loud=lambda x,w=.1:win(kw(phone(x)),w).max()
def limit(x,top=-1.5,w=.004):
    k=int(w*SR)|1; a=np.abs(x).max(1); p=np.pad(a,(k,k)); m=np.lib.stride_tricks.sliding_window_view(p,2*k+1).max(1); g=np.minimum(1,db(top)/np.maximum(m,1e-9)); g=np.convolve(np.pad(g,(k//2,k//2),'edge'),np.ones(k)/k,'valid'); return x*g[:,None]
def trim(x,th=-60):
    a=np.abs(x).max(1); i=np.nonzero(a>a.max()*db(th))[0]; return x[:i[-1]+1] if len(i) else x

# ========== 素材 ==========
# SFX=SFX Kit by Wyzowl  VSC=VSCO 2 CE・VCSL  KEN=Kenney  BOWL=おりん(audio/gaya)  sf・dr=FluidR3 GM(楽器)  chip・hiss・sweep=計算だけで作る音
KIT = {s['id']: s for s in json.load(open(SRC + 'sfx-kit/sounds.json', encoding='utf-8'))['sounds']}
SFX = functools.lru_cache(None)(lambda n: rd(SRC + 'sfx-kit/' + KIT[n]['file']))
KEN = VSC = functools.lru_cache(None)(lambda n: rd(SRC + n + '.wav'))
BOWL = functools.lru_cache(None)(lambda: rd(REPO + 'audio/gaya/shin_bell.mp3'))
SH=functools.lru_cache(None)(lambda n,semi=2:pitch(SFX('shimmer-'+n),semi))     # きらめきはハ長調で作られているので、ニ長調(+2半音)に合わせる
TUNE={'impact-heavy-hard':-1.44,'boom-hit-strong':-1.5,'cinematic-slam-big':-1.67,'impact-deep-hard':1.4,'foley-card-touch':-2}   # 音程のある衝撃音を、レ・ファ#・シに合わせる
HI=functools.lru_cache(None)(lambda n,d=0:pitch(SFX(n),TUNE[n]+d)); RIN=functools.lru_cache(None)(lambda s=0:pitch(BOWL(),1.15+s))      # RIN=おりん(ラ)
sync=lambda n:KIT[n]['sync']['at']                    # その音の「山」の時刻
nl=lambda x,v:x*db(v-loud(x))                # スマホで聞こえる大きさを v にする
nf=lambda x,v:x*db(v-win(kw(x)).max())       # 全体の大きさを v にする(低い音用)
def plus(*a):                                 # 長さのちがう音を足す。a=(音,デシベル)
    y=np.zeros((max(len(x) for x,_ in a),2))
    for x,g in a: y[:len(x)]+=x*db(g)
    return y
def lay(bus,x,t=0,v=-20,pan=0,w=1): return add(bus,nl(x,v),t,0,pan,w)
def layf(bus,x,t=0,v=-20,pan=0,w=1): return add(bus,nf(x,v),t,0,pan,w)
def upto(bus,n,t,v,pan=0,semi=0,stop=True):   # 山がt秒に来るように置く
    x=SFX(n); s=sync(n)
    if semi: x=pitch(x,semi); s/=2**(semi/12)
    if stop: x=cut(x,0,s,.002,.012)
    return lay(bus,x,t-s,v,pan)
R=np.random.RandomState
DMAJ=[0,2,4,5,7,9,11]; PENTA=[0,2,4,7,9]
def scale(lo,hi,steps,root=62): return [k for k in range(lo,hi+1) if (k-root)%12 in steps]
def gliss(ks,T,pw=.85,v0=55,v1=110,ln=500,t0=0): n=len(ks); return [(t0+T*1000*(i/max(1,n-1))**pw,k,v0+(v1-v0)*i/n,ln) for i,k in enumerate(ks)]
chord=lambda ks,t,ln,v=100,st=0:[(t*1000+i*st,k,v,ln*1000) for i,k in enumerate(ks)]
RUN=[74,76,78,81,83,86,88,90,93,95]           # 10枚の音: レから上がっていくレミファ#ラシ
KNOCK=[0,.05]+[.3,.4,.5,.6]+[.7+.05*i for i in range(8)]; KAMP=[.45,.3]+[min(1,.3+n*.07) for n in range(12)]   # ガタガタの時刻(場面の400ミリ秒が0)

# ---------- 合成音 ----------
def chip(notes,T,over=4):
    """昔のゲーム機の音。notes=[(秒,高さ or 関数,長さ,音量,減り方の秒,形)] 形: .125/.25/.5=四角 'tri'=三角"""
    s4=SR*over; y=np.zeros(int(T*s4))
    for t,k,l,a,dc,sh in notes:
        n=int(l*s4); u=np.arange(n)/s4; f=440*2**(((k(u) if callable(k) else np.full(n,float(k)))-69)/12); ph=np.cumsum(f)/s4%1
        w=(np.where(ph<sh,1.,-1.)+(1-2*sh)) if sh!='tri' else np.round((np.abs(ph*4-2)-1)*8)/8*1.6
        e=np.round(15*np.exp(-np.floor(u*60)/60/dc))/15 if dc else np.ones(n); e*=np.clip((l-u)/.004,0,1)*np.clip(u/.0008,0,1); i=int(t*s4); m=min(n,len(y)-i); y[i:i+m]+=(w*e*a)[:m]
    Y=np.fft.rfft(y); n=len(y)//over; z=np.fft.irfft(Y[:n//2+1]*np.clip((n//2-np.arange(n//2+1))/(n*.02),0,1),n)/over; return np.repeat(z[:,None],2,1)
def hiss(notes,T,seed=5):
    """ざらざらした雑音。notes=[(秒,速さHz or 関数,長さ,音量,減り方の秒)]"""
    y=np.zeros(int(T*SR)); r=R(seed)
    for t,f,l,a,dc in notes:
        n=int(l*SR); u=np.arange(n)/SR; F=f(u) if callable(f) else np.full(n,float(f)); q=np.floor(np.cumsum(F)/SR).astype(int); v=np.where(r.rand(q[-1]+2)>.5,1.,-1.)[q]
        e=np.round(15*np.exp(-np.floor(u*60)/60/dc))/15 if dc else np.ones(n); e*=np.clip((l-u)/.004,0,1); i=int(t*SR); m=min(n,len(y)-i); y[i:i+m]+=(v*e*a)[:m]
    return np.repeat(y[:,None],2,1)
def sweep(T,f0,f1,up=.6,seed=2):
    """キュイン: 音の高さが一気に上がる"""
    s4=SR*4; n=int(T*s4); u=np.arange(n)/s4; f=f0*(f1/f0)**np.clip(u/(T*up),0,1)**1.4*(1+.012*np.sin(2*np.pi*22*u)*(u>T*up)); y=np.zeros((n,2)); r=R(seed)
    for i in range(6):
        ph=(np.cumsum(f*(1+(r.rand()-.5)*.012))/s4+r.rand())%1; y[:,i%2]+=ph*2-1; y[:,1-i%2]+=(ph*2-1)*.5
    y*=(np.clip(u/.01,0,1)*np.clip((T-u)/(T*.35),0,1)**1.5)[:,None]; Y=np.fft.rfft(y,axis=0); m=n//4; return eq(np.fft.irfft(Y[:m//2+1],m,axis=0),('hp',300),('lp',7500))
# ---------- 和の音 ----------
@functools.lru_cache(None)
def taiko(k=48,v=110,big=1):
    """大きな太鼓: 皮の当たる音と、胴の低い音を重ねる(低い音だけだとスマホで聞こえない)"""
    b=new(1.6); add(b,nf(sf(116,[(0,k,v,900)],tail=1200),-14)); add(b,nf(cut(pitch(VSC('bdrum_fff_1'),(k-46)*.6),.078,1.3,.001,.4),-15 if big else -20)); s=sat(b,3.2); add(s,nl(eq(sf(117,[(0,k+4,v,500)],tail=700),('hp',150)),-25)); add(s,nl(cut(dr([(0,28,v,200)]),0,.09,.001,.05),-31)); return env(s,(0,0),(.5,-3),(1.5,-20))
@functools.lru_cache(None)
def shime(v=110,p=0):
    """小さく高い太鼓(テン)"""
    b=new(.5); add(b,nl(pitch(dr([(0,61,v,300)],tail=500),5+p),-20)); add(b,nl(pitch(dr([(0,65,v,300)],tail=500),2+p),-26)); return cut(b,0,.4,.001,.2)
def hyoshi(v=110):
    """拍子木(チョン): 2本がわずかにずれて当たる"""
    b=new(.4); add(b,nl(pitch(VSC('Claves1_Hit_v2_rr1_Mid')[int(.0085*SR):],-3)[:int(.35*SR)],-20)); add(b,nl(pitch(dr([(0,75,v,200)],tail=400),-5),-23),.007); return b
def moku(v=1,f=395):
    """木魚(ポク)"""
    n=int(.26*SR); u=np.arange(n)/SR; y=np.sin(2*np.pi*np.cumsum(f*(1+.16*np.exp(-u/.012)))/SR)*np.exp(-u/.042)+.35*np.sin(2*np.pi*f*2.42*u)*np.exp(-u/.016); y=np.repeat(y[:,None],2,1); b=new(.3); add(b,nl(y,-20)); add(b,nl(cut(pitch(dr([(0,77,100,100)],tail=300),-6),0,.12),-25)); return b*v
@functools.lru_cache(None)
def gong(s=-9): return cut(pitch(dr([(0,52,120,2500)],tail=3000),s),0,3,.001,.8)
def roll(T,hit,t0,dt0,dt1,v0,v1,seed=1):
    """連打。hit(強さ,何打目)→音。間隔は dt0→dt1、大きさは v0→v1(デシベル)"""
    b=new(T+.6); t=t0; i=0; r=R(seed)
    while t<T-.004:
        q=(t-t0)/(T-t0); add(b,hit(i),t+r.uniform(-.002,.002),v0+(v1-v0)*q+r.uniform(-1,1)-(1.2 if i%2 else 0),pan=(-.18 if i%2 else .18)); t+=dt0+(dt1-dt0)*q; i+=1
    return b
def snare(T,t0=0,v0=-14,v1=0,dt=.031): S=[cut(dr([(0,k,v,150)],48,400),0,.3) for k,v in ((38,112),(40,104),(38,98))]; return roll(T,lambda i:S[i%3],t0,dt,dt,v0,v1)
def ends(b,T,f=.012): return cut(b,0,T,.001,f)
C={}                                          # 場面 → 組 → (名前, 作り方)
def cue(name,**k): C[name]=k

# ---------- 考える(0〜0.7秒) ----------
def think_a(): b=new(.72); lay(b,cut(SFX('writing-pen-write'),0,.7,.002,.05),0,-24); return b
def think_b():
    b=new(.74); x=SFX('time-clock'); a,c=cut(x,0,.2,.001,.08),cut(x,1.0,1.2,.001,.08)
    for i in range(3): lay(b,a if i%2==0 else c,i*.234,-24+(i%2)*-1.5)
    add(b,nl(sf(45,[(0,50,85,120),(234,56,80,120),(468,53,85,120)],tail=250),-27)); return cut(b,0,.74,.001,.12)
def think_c():
    b=new(.9)
    for i in range(4): add(b,moku(1,395 if i<3 else 372),i*.205,-i*.6)
    return verb(b,.35,-16,tail=.1)
def think_d(): return chip([(i*.1,k,.075,.5,.06,.25) for i,k in enumerate([74,69,78,71,76,69,81])],.72)
cue('think',a=('ペンの音',think_a),b=('時計のチクタク',think_b),c=('木魚のポクポク',think_c),d=('ピポパポ',think_d))

# ---------- ガタガタ(場面の0.4秒から2.0秒まで。2.0秒のズドンでぴたっと止まる) ----------
def knocks(b,v,glass=True):
    W,g=[pitch(SFX('foley-wood-touch'),k-68.05) for k in (64,69,62,66,59,71)],SFX('foley-glass-touch')
    for i,(t,a) in enumerate(zip(KNOCK,KAMP)): add(b,nl(W[i*5%6],v),t,20*np.log10(a),pan=(-.25 if i%2 else .25)); glass and i%2 and add(b,nl(g,v-9),t+.012,20*np.log10(a),pan=.35)
    return b
def gata_a():
    b=knocks(new(1.6),-23); layf(b,env(sat(cut(SFX('bass-rumble-medium'),0,1.3,.05,.02),5),(0,-13),(.8,-4),(1.3,0)),.3,-17); upto(b,'riser-1s-strong',1.6,-17.5); return ends(b,1.6)
def gata_b():
    b=new(1.6); r=pitch(dr([(0,37,100,100)],48,300),0); [add(b,nl(r,-26),t) for t in (0,.05)]; add(b,nl(snare(1.3),-19),.3); layf(b,roll(1.3,lambda i:cut(sf(47,[(0,38,105,300)],tail=500),0,.4),0,.062,.05,-14,0),.3,-20); return ends(b,1.6,.006)
def gata_c():
    b=new(1.6); T=[(t,a) for t,a in zip(KNOCK,KAMP)]+[(1.1+.05*i,1.05+.03*i) for i in range(10)]
    for i,(t,a) in enumerate(T): add(b,nl(taiko(55 if i%2 else 52,112,0),-20),t,20*np.log10(a)-1,pan=(-.15 if i%2 else .15)); i>1 and i%2==0 and add(b,nl(shime(),-29),t,20*np.log10(a))
    return ends(b,1.6)
def gata_d():
    n=[(t,3000+i*260,.045,.5*a,.03) for i,(t,a) in enumerate(zip(KNOCK,KAMP))]; m=[(t,38+(i if i>1 else 0),.045,.55*a,.05,'tri') for i,(t,a) in enumerate(zip(KNOCK,KAMP))]
    m+=[(t,50+i+(12 if i%2 else 0),.045,.28*a,.05,.25) for i,(t,a) in enumerate(zip(KNOCK,KAMP)) if i>1]+[(1.1+i*.031,62+i*1.5,.03,.40+.022*i,None,.125) for i in range(16)]; return ends(hiss(n,1.6)+chip(m,1.6),1.6,.004)
cue('gata',a=('地鳴り',gata_a),b=('ドラムロール',gata_b),c=('太鼓のドロドロ',gata_c),d=('ビリビリ',gata_d))

# ---------- ズドン・ひらめき(2.0秒) ----------
def don_a():
    b=new(2.4); layf(b,sat(HI('cinematic-slam-big'),3),0,-13); lay(b,HI('impact-heavy-hard'),0,-17); lay(b,eq(HI('boom-hit-strong'),('hp',90)),0,-20); lay(b,SH('short-bright'),.012,-21); lay(b,sf(9,[(0,86,110,500),(38,93,100,500),(76,98,95,700)],tail=700),.02,-21); lay(b,cut(dr([(0,55,95,900)]),0,.9,.001,.5),0,-24); return cut(verb(b,1.3,-13,tail=.1),0,2.2,.0005,1.1)
def don_b():
    b=new(2.0); lay(b,sf(55,[(0,62,118,500),(0,50,110,500)],tail=800),0,-16); layf(b,sat(sf(116,[(0,48,120,600)],8,900),2.5),0,-15); lay(b,cut(dr([(0,49,118,1500)],tail=1500),0,1.5,.001,.7),0,-19); lay(b,dr([(0,38,120,200)],16,500),0,-20); lay(b,sf(11,[(70,81,118,90),(165,86,122,900)],tail=700)+sf(9,[(70,93,90,90),(165,98,100,900)],tail=700)*.6,0,-19); return cut(verb(b,1.1,-14,tail=.1),0,2.0,.0005,.9)
def don_c():
    b=new(2.2); add(b,nl(taiko(45,124),-15)); lay(b,hyoshi(),0,-19); add(b,nl(cut(RIN(),0,2.0,.001,.6),-19),.03); return cut(verb(b,.9,-15,tail=.3),0,2.3,.0005,.8)
def don_d():
    b=new(1.6); lay(b,KEN('explosion1'),0,-16); lay(b,chip([(0,lambda u:50-90*u,.16,.9,None,'tri')],.2),0,-18); lay(b,chip([(.06,86,.075,.5,None,.25),(.135,93,.55,.5,.2,.25)],.8),0,-18); return cut(b,0,1.5,.0005,.3)
cue('don',a=('ドーン+シャラン',don_a),b=('ジャン!+ピコーン',don_b),c=('ドン!+チーン',don_c),d=('ドカン+ピコーン',don_d))

# ---------- 光が広がる(2.65秒から。まっ白になる1.4秒後が山、そのあと1回のカードが着くまで残る) ----------
def glow_a():
    b=new(2.9); lay(b,sf(46,gliss(scale(62,98,DMAJ),1.32,.8,50,112,700),tail=1200),.04,-22); lay(b,SH('long-bright'),.05,-27); lay(b,SH('long-sparkle'),.6,-26); lay(b,env(sf(49,chord([57,62,64,69,74],0,2.7,95)+chord([81,86],1.35,1.35,80),tail=300),(0,-22),(1.4,0),(2.3,-1),(2.8,-12)),0,-22); upto(b,'riser-2s-soft',1.4,-26,stop=False); return cut(verb(b,1.6,-12,tail=.1),0,2.8,.02,.55)
def glow_b():
    b=new(2.9); lay(b,cut(dr([(0,84,118,2400)],tail=2600),0,2.4,.003,.5),.42,-19); lay(b,env(sf(44,chord([62,66,69,74,78],0,2.7,100),tail=300),(0,-24),(1.4,0),(2.3,0),(2.8,-12)),0,-22); lay(b,sf(46,gliss(scale(69,98,DMAJ),1.0,.85,50,100,500),tail=900),.4,-26); return cut(verb(b,1.4,-14,tail=.1),0,2.8,.02,.55)
def glow_c():
    k=scale(62,98,PENTA); b=new(2.9); lay(b,sf(107,gliss(k[:11],.62,.9,60,96,900)+gliss(k[4:],.72,.85,70,118,1100,680)+gliss(k[6:],.8,.9,58,84,900,1460),tail=900),0,-20); s=cut(dr([(0,83,110,300)],tail=500),0,.3,.001,.15)
    for i in range(23): add(b,nl(s,-30),.05+i*.1,(i*.75-2) if i<14 else 8-(i-14)*.8)
    return cut(verb(b,1.2,-14,tail=.1),0,2.8,.003,.5)
def glow_d():
    n=[]; ch=[0,4,7,11]
    for i in range(44): n.append((i*.032,62+ch[i%4]+12*(i//12)+(i//4%3)*0,.03,.10+.007*i,None,.25 if i%2 else .125))
    n+=[(1.41+i*.032,[98,102,105,110][i%4],.03,.36*np.exp(-i/20),None,.125) for i in range(40)]; return cut(chip(n,2.8),0,2.7,.002,.4)
cue('glow',a=('ハープ+きらめき',glow_a),b=('ウィンドチャイム',glow_b),c=('琴+鈴',glow_c),d=('ピロリロ上昇',glow_d))

# ---------- 10回: 1枚ずつ着く音(0.65秒の切れはしを11個つなげた1本。0.15秒の所で着く。11個目は威力7・8の札に足すきらめき) ----------
SL,LD=.65,.15
def slices(fn):
    b=new(SL*11)
    for i in range(11): add(b,cut(fn(i),0,SL-.01,.001,.08),i*SL)
    return b
def swish(b,v): x=SFX('whoosh-fast-soft'); return lay(b,x,LD-sync('whoosh-fast-soft')-.02,v)
def deal_a(i):
    b=new(SL)
    if i==10: lay(b,SH('short-sparkle'),LD,-19); return lay(b,sf(9,[(0,98,100,300),(45,105,100,400)],tail=300),LD,-21)
    k=RUN[i]; swish(b,-30); lay(b,HI('foley-card-touch'),LD,-29); return lay(b,sf(8,[(0,k,112,350)],tail=250)+sf(9,[(0,k,80,350)],tail=250)*.35+sf(46,[(0,k-12,90,350)],tail=250)*.6,LD,-20)
def deal_b(i):
    b=new(SL)
    if i==10: lay(b,dr([(0,81,120,400)],tail=300),LD,-24); return lay(b,sf(11,[(0,93,110,120),(70,98,115,400)],tail=200),LD,-20)
    k=RUN[i]; swish(b,-31); return lay(b,sf(13,[(0,k,118,250)],tail=250)+sf(12,[(0,k-12,110,250)],tail=250)*.35,LD,-20)
def deal_c(i):
    b=new(SL)
    if i==10: lay(b,cut(RIN(5),0,.48,.001,.2),LD,-21); return lay(b,cut(dr([(0,83,110,200)],tail=300),0,.4,.001,.2),LD,-26)
    k=RUN[i]; lay(b,cut(hyoshi(),0,.12,.0005,.06),LD,-23); return lay(b,sf(106,[(0,[62,64,66,69,71,74,76,78,81,83][i],118,300)],tail=250),LD,-21)
def deal_d(i):
    if i==10: return chip([(LD+j*.035,k,.05,.4,None,.125) for j,k in enumerate([86,90,93,98,102,105,110])],SL)
    return chip([(LD,RUN[i],.035,.5,None,.25),(LD+.035,RUN[i]+12,.13,.42,.07,.25)],SL)
cue('deal',a=('シュッ+ベル',lambda:slices(deal_a)),b=('木琴',lambda:slices(deal_b)),c=('拍子木+三味線',lambda:slices(deal_c)),d=('ピッ',lambda:slices(deal_d)))

# ---------- 楽団(金管+弦+合唱) ----------
def band(P,tail=1000,choir=False,top=True):
    """P=[(秒,和音の音,長さ,強さ)]。いちばん上の音をトランペットでなぞる"""
    f=lambda ks,d=0:[(t*1000,k+d,v,l*1000) for t,c,l,v in P for k in ks(c)]
    y=nl(sf(61,f(lambda c:c),tail=tail),-20); y=y+nl(sf(57,f(lambda c:c[:2],-12),tail=tail),-25)+nl(sf(48,f(lambda c:c,12),tail=tail),-26)
    if top: y=y+nl(sf(56,f(lambda c:c[-1:]),tail=tail),-22)
    if choir: y=y+nl(sf(52,f(lambda c:c),tail=tail),-23)
    return y
Dm,Gm,Am=[62,66,69,74],[62,67,71,79],[64,69,73,76]; DHI=[66,69,74,81]
crowd=lambda T,f=.8:cut(plus((nl(SFX('celebration-applause-big'),-20),0),(nl(sf(126,[(0,60,110,4000),(140,67,100,4000)],tail=500),-20),-3)),0,T,.02,f)   # 大勢の拍手(パチパチの粒+奥のざわめき)
crash=lambda k=49,s=1.5,kit=0,v=118:cut(dr([(0,k,v,int(s*1000))],kit,int(s*1000)),0,s,.0008,s*.6)
timp=lambda k=38,v=118:sf(47,[(0,k,v,900)],tail=900)

# ---------- パーツ入手!(ふつう)。0秒=カードが着いた時、0.42秒=「パーツ入手!」の文字が出る時 ----------
def res_a():
    b=new(1.8); a=[(i*18,k,100,900) for i,k in enumerate([62,66,69,74,78,81,86])]; lay(b,sf(46,a,tail=900),0,-19); lay(b,sf(8,a[2:],tail=900),0,-21); lay(b,SFX('impact-medium-soft'),0,-25); lay(b,sf(8,chord([86,90,93],0,.9,110,12),tail=500)+sf(9,chord([86,90,93],0,.9,90,12),tail=500)*.5,.42,-19); lay(b,sf(49,chord([62,66,69,74],0,1.0,90),tail=500),.1,-26); lay(b,SH('short-soft'),.42,-25); return cut(verb(b,1.4,-13,tail=.4),0,2.1,.0005,.8)
def res_b():
    b=new(1.9); t=[0,.14,.28]; lay(b,band([(x,Am,.09,100) for x in t]+[(.42,Dm,.75,118)],800),0,-17); [lay(b,dr([(0,38,112,100)],48,300),x,-24) for x in t]; lay(b,crash(49,1.3),.42,-21); lay(b,timp(),.42,-26); return cut(verb(b,1.0,-14,tail=.3),0,1.9,.0005,.5)
def res_c():
    b=new(1.8); add(b,nl(taiko(50,105),-20)); add(b,nl(taiko(47,122),-17),.13); lay(b,sf(106,[(0,50,110,700),(8,57,112,700),(18,62,118,800)],tail=700),.13,-20); lay(b,hyoshi(),.42,-17); return cut(verb(b,.9,-14,tail=.3),0,1.7,.0005,.6)
def res_d():
    q=.105; m=[74,78,81,83]; n=[(i*q,k,.09,.5,.12,.25) for i,k in enumerate(m)]+[(i*q,k-8 if i%2 else k-5,.09,.25,.12,.5) for i,k in enumerate(m)]+[(.42,86,.62,.5,.3,.25),(.42,81,.62,.26,.3,.5),(.42,50,.4,.7,.25,'tri')]+[(i*q,38,.08,.7,.08,'tri') for i in (0,2)]; return cut(chip(n,1.1)+hiss([(.42,9000,.25,.12,.08)],1.1),0,1.05,.0005,.05)
cue('res',a=('シャラーン',res_a),b=('タタタターン',res_b),c=('ドドン・チョン',res_c),d=('テレレレッ',res_d))

# ---------- レア!(威力7・8) ----------
def rare_a():
    b=new(3); lay(b,band([(0,Am,.13,104),(.21,Am,.13,108),(.42,Dm,1.5,122)],1100,choir=True),0,-16); [lay(b,timp(45,100),t,-27) for t in (0,.21)]; lay(b,timp(38),.42,-23); lay(b,crash(57,2.2,48),.42,-20); lay(b,sf(46,gliss(scale(62,100,DMAJ),.7,.9,60,112,800),tail=900),.42,-20); lay(b,SH('long-bright'),.45,-23); lay(b,SFX('celebration-popper'),.42,-26); return cut(verb(b,1.7,-12,tail=.3),0,3.1,.0005,1.1)
def rare_b():
    b=new(3.2); P=[(0,Am,.09,104),(.14,Am,.09,104),(.28,Am,.09,108),(.42,Dm,.32,120),(.84,Gm,.09,108),(.98,Gm,.09,108),(1.12,Am,.09,112),(1.26,DHI,1.1,124)]; lay(b,band(P,900),0,-16.5)
    for t in (0,.14,.28,.84,.98,1.12): lay(b,dr([(0,38,112,100)],48,300),t,-24)
    lay(b,crash(49,.8),.42,-22); lay(b,crash(49,1.8),1.26,-20); lay(b,timp(),1.26,-24); lay(b,env(cut(SFX('celebration-applause-big'),.15,2.85,.02,.8),(0,-9),(.84,-1),(1.8,0),(2.7,-14)),.42,-22); return cut(verb(b,1.2,-14,tail=.2),0,3.2,.0005,.8)
def rare_c():
    b=new(3)
    for t,k,v,g in ((0,50,112,-19),(.21,53,100,-22),(.315,53,104,-21),(.42,45,126,-15)): add(b,nl(taiko(k,v),g),t)
    lay(b,sf(107,gliss(scale(62,98,PENTA),.62,.9,70,120,1300),tail=1200),.44,-18); s=cut(dr([(0,83,110,300)],tail=500),0,.3,.001,.15); [add(b,nl(s,-28-i),.5+i*.1) for i in range(8)]; lay(b,hyoshi(),1.26,-17); lay(b,taiko(47,120),1.26,-19); lay(b,sf(106,chord([50,57,62],0,.9,116,8),tail=600),1.26,-20); return cut(verb(b,1.2,-13,tail=.3),0,2.7,.0005,.8)
def rare_d():
    q=.105; n=[]
    for j,(ro,t0) in enumerate(((0,0),(5,.42),(7,.84))):
        for i,k in enumerate((74,78,81,86)): n+=[(t0+i*q,k+ro-(12 if ro else 0),.09,.5,.12,.25),(t0+i*q,k+ro-(12 if ro else 0)-5,.09,.24,.12,.5)]
        n+=[(t0,38+ro,.18,.7,.16,'tri'),(t0+.21,38+ro,.18,.7,.16,'tri')]
    n+=[(1.26,90,.85,.5,.4,.25),(1.26,86,.85,.28,.4,.5),(1.26,50,.6,.7,.35,'tri')]+[(1.30+i*.045,[98,102,105,110][i%4],.04,.16,.3,.125) for i in range(14)]; return cut(chip(n,2.2)+hiss([(t,9000,.12,.13,.05) for t in (.42,.84)]+[(1.26,9000,.4,.15,.13)],2.2),0,2.15,.0005,.1)
cue('rare',a=('ファンファーレ',rare_a),b=('ファンファーレ+拍手',rare_b),c=('ドドンがドン+琴',rare_c),d=('レベルアップ風',rare_d))

# ========== 威力9 ==========
# ---------- 大きなガタガタ(1.9〜2.8秒。50ミリ秒ごとに揺れる。まっ暗でぴたっと止まる) ----------
def quake(b,v,x):
    x=x if isinstance(x,list) else [x]; [add(b,nl(x[i*5%len(x)],v),i*.05,-9+i*.53,pan=(-.3 if i%2 else .3)) for i in range(18)]; return b
def gata9_a():
    b=quake(new(.9),-19,[pitch(SFX(n),d) for n,d in (('foley-wood-touch',-6),('impact-heavy-soft',4),('foley-wood-touch',-2),('impact-medium-firm',-3),('foley-wood-touch',-9),('foley-plastic-touch',-6))]); quake(b,-24,SFX('foley-glass-touch')); layf(b,env(sat(cut(SFX('cinematic-thunder-big'),0,.9,.001,.02),4),(0,-6),(.9,0)),0,-13); layf(b,sat(cut(SFX('bass-rumble-short'),0,.9,.02,.02),5),0,-17); upto(b,'riser-1s-strong',.9,-20)
    for i,(f,t) in enumerate(((520,0),(660,.3),(830,.6))): lay(b,sweep(.29,f,f*3.2),t,-20+i*1.5)
    return ends(b,.9,.006)
def gata9_b():
    b=new(.9); h=[cut(sf(47,[(0,k,122,400)],tail=600),0,.5) for k in (38,45)]; layf(b,roll(.9,lambda i:h[i%2],0,.055,.045,-17,0),0,-15); lay(b,roll(.9,lambda i:h[i%2],0,.055,.045,-17,0),0,-21); lay(b,snare(.9,0,-16,0,.027),0,-16); x=cut(sf(119,[(0,60,120,1400)],tail=100),.47,1.37); lay(b,x,0,-19); return ends(b,.9,.006)
def gata9_c():
    b=new(.9); quake(b,-16,taiko(50,122)); quake(b,-22,shime()); quake(b,-24,cut(hyoshi(),0,.1,.0005,.05)); lay(b,env(sf(106,[(i*50,62+(i//6)*2,100+i,60) for i in range(18)],tail=200),(0,-8),(.9,0)),0,-19); return ends(b,.9,.006)
def gata9_d():
    n=[(i*.05,2600+i*330,.045,.16+.04*i,.035) for i in range(18)]; m=[(i*.075,[81,75][i%2]+i//4*2,.07,.22+.026*i,None,.5) for i in range(12)]+[(i*.05,36+i,.045,.8,.06,'tri') for i in range(18)]+[(.45+i*.025,74+i*1.6,.024,.16+.012*i,None,.125) for i in range(18)]; return ends(hiss(n,.9)+chip(m,.9),.9,.004)
cue('gata9',a=('大地鳴り+キュイン',gata9_a),b=('ティンパニの連打',gata9_b),c=('太鼓の乱れ打ち',gata9_c),d=('警報',gata9_d))

# ---------- まっ暗(2.8秒から0.5秒。0.35秒の所で小さく光る。10回の途中の暗転でも鳴る) ----------
def dark_a():
    b=new(1.4); lay(b,plus((sf(9,[(0,98,112,900),(28,105,110,900)],tail=600),0),(sf(98,[(0,86,100,500)],tail=500),-8)),.34,-20); lay(b,SH('short-sparkle'),.34,-23); return cut(verb(b,1.4,-9,tail=.1),0,1.35,.001,.8)
def dark_b():
    b=new(1.1)
    for t,f,v in ((.04,62,-17),(.21,54,-19)):
        n=int(.2*SR); u=np.arange(n)/SR; y=np.sin(2*np.pi*np.cumsum(f*(1+1.6*np.exp(-u/.018)))/SR)*np.exp(-u/.055)*np.clip(u/.004,0,1); layf(b,sat(np.repeat(y[:,None],2,1),6),t,v)
    lay(b,dr([(0,81,100,500)],tail=500),.35,-27); return cut(verb(b,.8,-18,tail=.1),0,1.05,.001,.5)
def dark_c():
    b=new(1.4); lay(b,hyoshi(),.33,-17); return cut(verb(b,1.8,-9,tail=.1),0,1.35,.001,.8)
def dark_d(): return chip([(.33,98,.03,.35,None,.125),(.36,lambda u:105+.35*np.sin(2*np.pi*14*u),.5,.42,.16,.125)],.9)
cue('dark',a=('キラーン',dark_a),b=('心臓のドクン',dark_b),c=('拍子木のチョン',dark_c),d=('ピキーン',dark_d))

# ---------- 虹色のズドン(3.3秒。0.13秒後に2つ目の輪) ----------
Bb,Cc=[58,62,65,70,74],[60,64,67,72,76]
def don9_a():
    b=new(3.2); layf(b,sat(SFX('cinematic-drum-massive'),3.5),0,-11); layf(b,sat(SFX('cinematic-thunder-massive'),2.5),0,-15); lay(b,HI('impact-deep-hard'),0,-20); lay(b,HI('impact-heavy-hard',-1),0,-16); lay(b,sf(55,[(0,58,122,700),(0,70,112,700)],tail=900),0,-17); lay(b,crash(57,2.2,48),0,-19); lay(b,crash(49,1.6),.13,-20); layf(b,sat(HI('boom-hit-strong'),3),.13,-15); lay(b,SH('long-sparkle',-2),.13,-20); return cut(verb(b,2.2,-12,tail=.1),0,2.9,.0005,1.6)
def don9_b():
    b=new(2.4); lay(b,sf(55,[(0,58,124,120),(0,70,118,120),(130,58,124,900),(130,70,120,900),(130,46,118,900)],tail=900),0,-14); lay(b,crash(49,1.0),0,-20); lay(b,crash(57,2.2,48),.13,-17); layf(b,sat(sf(116,[(0,46,124,700)],8,900),3),.13,-13); lay(b,gong(-9),.13,-21); lay(b,band([(.13,Bb[:4],.7,120)],900),0,-19); return cut(verb(b,1.6,-13,tail=.5),0,2.7,.0005,1.1)
def don9_c():
    b=new(2.6); add(b,nl(taiko(45,124),-15)); add(b,nl(taiko(41,127),-13),.13); lay(b,gong(-11),.13,-16); lay(b,hyoshi(),0,-19); lay(b,hyoshi(),.13,-18); return cut(verb(b,1.8,-12,tail=.5),0,2.9,.0005,1.2)
def don9_d():
    e=[(0,lambda u:11000*np.exp(-u/.5)+700,1.6,.8,.42),(.13,lambda u:7000*np.exp(-u/.4)+500,1.3,.5,.4)]; m=[(0,lambda u:55-70*u,.25,1.,None,'tri'),(.13,lambda u:50-60*u,.3,1.,None,'tri'),(.04,lambda u:105-60*u,.6,.22,.35,.25)]+[(.16+i*.03,[82,86,89,94][i%4]+12*(i//12%2),.028,.2,None,.125) for i in range(24)]; return cut(hiss(e,2)+chip(m,2),0,1.9,.0005,1.1)
cue('don9',a=('大爆発',don9_a),b=('ジャジャーン!!',don9_b),c=('大太鼓+銅鑼',don9_c),d=('大ドカン',don9_d))

# ---------- 虹色の光(3.7〜5.5秒。1.8秒後が山) ----------
FMAJ=lambda lo,hi:scale(lo,hi,DMAJ,65)
def glow9_a():
    b=new(2.3); P=lambda p,v,**k:sf(p,chord(Bb,0,.92,v)+chord(Cc,.9,1.25,v+8),tail=300,**k); lay(b,env(P(52,104),(0,-10),(1.8,0),(2.3,-8)),0,-19); lay(b,env(P(49,100),(0,-12),(1.8,0),(2.3,-8)),0,-22); lay(b,sf(46,gliss(FMAJ(58,94),.8,.85,56,108,700)+gliss(FMAJ(64,100),.8,.85,66,118,700,900),tail=900),.03,-19.5); lay(b,SH('long-sparkle',-2),.1,-25); lay(b,SH('long-bright',0),.95,-25); upto(b,'riser-2s-strong',1.8,-23,stop=False); return cut(verb(b,2.0,-11,tail=.3),0,2.5,.02,.7)
def glow9_b():
    b=new(2.3); I=[(0,[58,62,65],.42,84),(.45,[60,65,70],.42,94),(.9,[60,64,67],.42,106),(1.35,[64,67,72],.6,118)]; lay(b,env(band(I,500),(0,-9),(1.8,0)),0,-18); lay(b,env(sf(44,chord([70,74,77],0,.9,100)+chord([72,76,79],.9,1.0,110),tail=300),(0,-10),(1.8,0)),0,-21); lay(b,snare(1.8,0,-16,0,.031),0,-21); lay(b,cut(dr([(0,84,118,2200)],tail=2300),0,2.2,.003,.4),.9,-21); return cut(verb(b,1.4,-13,tail=.2),0,2.4,.01,.6)
def glow9_c():
    b=new(2.4); k=scale(62,100,PENTA); n=[]
    for i in range(4): n+=gliss(k[i*2:i*2+10],.42,.9,64+i*8,98+i*9,900,i*450)
    lay(b,sf(107,n,tail=1200),0,-18); lay(b,roll(1.8,lambda i:taiko(52,112,0),0,.09,.05,-13,0),0,-20); s=cut(dr([(0,83,110,300)],tail=500),0,.3,.001,.15); [add(b,nl(s,-30),i*.1,i*.4) for i in range(18)]; f=[(i*75,[81,83][i%2],96+i,72) for i in range(24)]; lay(b,env(sf(72,f,tail=500),(0,-14),(1.8,0)),0,-23); return cut(verb(b,1.4,-13,tail=.2),0,2.5,.003,.7)
def glow9_d():
    n=[]; A=[[58,62,65,70],[60,64,67,72]]
    for i in range(60): c=A[0 if i<30 else 1]; n.append((i*.03,c[i%4]+12*(1+(i%30)//8),.028,.10+.006*i,None,.25 if i%2 else .125))
    n+=[(0,46,.88,.26,None,'tri'),(.9,48,.9,.34,None,'tri')]+[(1.8+i*.03,[96,100,103,108][i%4],.028,.36*np.exp(-i/7),None,.125) for i in range(20)]; return cut(chip(n,2.4),0,2.35,.002,.15)
cue('glow9',a=('天使の合唱+ハープ',glow9_a),b=('ブラスの盛り上がり',glow9_b),c=('琴+笛+太鼓',glow9_c),d=('ピロリロ転調',glow9_d))

# ---------- 光の柱からカードが降りてくる(1.3秒。1.3秒の所で着地) ----------
RNG=[(0,(0xB0,101,0)),(0,(0xB0,100,0)),(0,(0xB0,6,12))]   # 音の高さを1オクターブまで曲げられるようにする
slide=lambda prog,k,T,to,v=110,b=0:sf(prog,[(1,k,v,T*1000)],b,300,ev=RNG+[(1+T*1000*i/60,bend(to/12*(i/60)**1.3)) for i in range(61)])
def god_a():
    b=new(1.3); lay(b,env(sf(52,chord([57,62,64,69,76],0,.66,104)+chord([57,61,64,69,76],.65,.7,112),tail=100),(0,-6),(1.3,0)),0,-19); lay(b,sf(46,gliss(scale(64,98,DMAJ)[::-1],1.1,1.1,108,80,500),tail=300),.05,-20); lay(b,sf(9,gliss(scale(74,98,PENTA)[::-1],1.1,1.1,90,70,300),tail=200),.05,-27); upto(b,'reverse-whoosh-long-strong',1.3,-20); lay(b,roll(1.3,lambda i:cut(sf(47,[(0,45,112,300)],tail=500),0,.4),0,.065,.05,-18,0),0,-23); return cut(verb(b,1.8,-12,tail=0),0,1.3,.02,.012)
def god_b():
    b=new(1.3); lay(b,slide(78,98,1.2,-12),.03,-19.5); lay(b,snare(1.3,0,-14,0),0,-19); lay(b,cut(sf(119,[(0,60,120,1400)],tail=100),.07,1.37),0,-20); lay(b,env(sf(44,chord([57,61,64,69],0,1.3,104),tail=100),(0,-14),(1.3,0)),0,-22); return ends(b,1.3,.008)
def god_c():
    b=new(1.3); lay(b,slide(77,93,1.25,-12),.02,-18); lay(b,roll(1.3,lambda i:taiko(50,112),0,.1,.05,-13,0),0,-20); s=cut(dr([(0,83,110,300)],tail=500),0,.3,.001,.15); [add(b,nl(s,-29),i*.1) for i in range(13)]; return ends(verb(b,1.0,-14,tail=0),1.3,.008)
def god_d(): return ends(chip([(0,lambda u:105-30*(u/1.3)+1.2*np.sin(2*np.pi*11*u),1.3,.4,None,.25)]+[(i*.04,[69,73,76,81][i%4]+12*(2-i//11),.036,.2,None,.125) for i in range(32)]+[(i*.05,33,.045,.4+.015*i,.06,'tri') for i in range(26)],1.3),1.3,.004)
cue('god',a=('合唱+ハープが降りる',god_a),b=('ヒュー+ドラムロール',god_b),c=('笛のヒュ〜+ドロドロ',god_c),d=('ピュ〜',god_d))

# ---------- 激レア!!(0秒=着地、0.62秒=結果の画面) ----------
TUT=[(0,Dm,.24,120),(.31,Dm,.1,108),(.465,Dm,.1,112),(.62,Gm,.27,120),(.93,[64,69,73,81],.27,122),(1.24,[66,69,74,81,86],1.75,126)]
def hit9_a():
    b=new(4); lay(b,band(TUT,1300,choir=True),0,-14); layf(b,sat(SFX('cinematic-drum-massive'),3),0,-14); layf(b,sat(HI('impact-deep-hard'),2),1.24,-17); lay(b,crash(57,2.0,48),0,-17); lay(b,crash(57,2.6,48),1.24,-17); [lay(b,timp(k),t,-24) for t,k in ((0,38),(.31,38),(.465,38),(.62,43),(.93,45),(1.24,38))]; lay(b,sf(46,gliss(scale(62,100,DMAJ),.75,.9,64,116,800),tail=900),1.26,-18); lay(b,SH('long-bright'),1.3,-21); lay(b,SH('long-sparkle'),0,-23); return cut(verb(b,2.2,-12,tail=.4),0,4.2,.0005,1.5)
def hit9_b():
    b=new(4); lay(b,band(TUT,1200),0,-14); lay(b,sf(55,[(0,62,124,500),(1240,62,124,900)],tail=900),0,-19); lay(b,crash(49,1.4),0,-17); lay(b,crash(49,2.4),1.24,-17); lay(b,snare(1.24,.62,-10,0),0,-22); [lay(b,timp(k),t,-24) for t,k in ((0,38),(.62,43),(.93,45),(1.24,38))]; lay(b,SFX('celebration-popper'),0,-18); lay(b,SFX('celebration-popper'),.13,-21,.4); lay(b,env(crowd(4,1),(0,-14),(1.3,-1),(2.6,0),(4,-14)),.1,-18.5); return cut(verb(b,1.4,-14,tail=.2),0,4.1,.0005,1.2)
def hit9_c():
    b=new(3.8)
    for t,k,v,g in ((0,41,127,-14),(.31,47,120,-18),(.62,45,124,-16),(.93,50,112,-20),(1.085,53,108,-21),(1.24,50,120,-18),(1.55,41,127,-13)): add(b,nl(taiko(k,v),g),t)
    lay(b,gong(-10),0,-18); lay(b,gong(-10),1.55,-18); [add(b,nl(hyoshi(),-20-i*.15),2.0+1.5*(1-(1-i/13)**.55)) for i in range(13)]
    for t,c in ((0,[50,57,62]),(.62,[55,62,67]),(.93,[57,64,69]),(1.55,[50,57,62,74])): lay(b,sf(106,chord(c,0,.8,120,7),tail=500),t,-20)
    lay(b,sf(107,gliss(scale(62,98,PENTA),.6,.9,70,120,1200),tail=1100),1.57,-18); lay(b,shime(120),.93,-23); return cut(verb(b,1.4,-13,tail=.3),0,3.9,.0005,.9)
def hit9_d():
    n=[]
    for t,c,l,_ in TUT:
        for j,k in enumerate(c[-3:]): n.append((t,k+12,l+(.4 if l>1 else .02),(.45,.24,.24)[2-j],l*1.1,.25 if j==2 else .5))
        n.append((t,c[0]-24+(12 if c[0]<63 else 0),l+.02,.8,l,'tri'))
    n+=[(1.28+i*.04,[86,90,93,98,102,98,93,90][i%8]+12*(i//16%2),.036,.16*np.exp(-i/30),None,.125) for i in range(44)]; h=[(0,lambda u:9000*np.exp(-u/.3)+900,.9,.5,.22),(1.24,lambda u:10000*np.exp(-u/.5)+1200,1.2,.35,.3)]+[(.62+i*.0775,9000,.05,.14,.03) for i in range(8)]; return cut(chip(n,3.4)+hiss(h,3.4),0,3.35,.0005,.3)
cue('hit9',a=('大ファンファーレ+合唱',hit9_a),b=('ファンファーレ+クラッカーと拍手',hit9_b),c=('太鼓と銅鑼の大当たり',hit9_c),d=('8ビットのファンファーレ',hit9_d))

# ---------- 書き出し: 場面ごとに、スマホのスピーカーで聞こえる大きさをそろえる ----------
TG=dict(think=-28,gata=-21,don=-14,glow=-21,deal=-20.5,res=-17,rare=-15.5,gata9=-16.5,dark=-20,don9=-12.5,glow9=-18.5,god=-18.5,hit9=-13)
def out(k):
    c,s=k; x=C[c][s][1](); x=nl(x,TG[c]); f=win(kw(x)).max()
    for _ in range(8):                           # 低い音ばかりで、スマホで聞こえる分が足りないものは、低い音を少しずつ減らす
        if f<=TG[c]+6: break
        x=nl(eq(x,('ls',150,.7,-2.5)),TG[c]); f=win(kw(x)).max()
    p=20*np.log10(np.abs(x).max()); x=limit(x,-1.5); y=np.clip(x,-1,1); w=OUT+f'{c}_{s}.wav'
    subprocess.run(['ffmpeg','-v','error','-y','-f','f64le','-ar',str(SR),'-ac','2','-i','-','-c:a','pcm_s16le',w],input=y.tobytes(),check=True)
    subprocess.run(['ffmpeg','-v','error','-y','-i',w,'-c:a','libmp3lame','-b:a','128k','-map_metadata','-1',w[:-3]+'mp3'],check=True)
    a=np.abs(y).max(1); on=int(np.argmax(a>a.max()*.03))/SR; json.dump([C[c][s][0],round(sec(y),3),round(on,4)],open(w[:-3]+'json','w'),ensure_ascii=False)
    return f"{c:6}{s} {C[c][s][0]:<18} 長{sec(x):.2f} スマホ{loud(x):6.1f} 全体{win(kw(x)).max():6.1f} 頂(抑える前){p:5.1f}"
if __name__=='__main__':
    W=sys.argv[3:] or list(C)
    with ProcessPoolExecutor(4) as ex:
        for r in ex.map(out,[(c,s) for c in W for s in C[c]]): print(r,flush=True)
