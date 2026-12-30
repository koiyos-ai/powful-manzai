"""タイトル画面(title.html)の音を作る(2026-12-30 ユーザー決定「Bで確定」= 決勝の生中継。オーケストラと金管)。曲はこのスクリプトに書いた自作。

使い方: python3 tools/audio/build_title.py <素材のフォルダ> [書き出し先]   (素材は build_gacha.py と同じ。要 ffmpeg・fluidsynth・numpy。書き出し先を省くと audio/title/)
書き出すもの: song.mp3 = はじまり(0〜5.35秒)+くり返し1回分。start.mp3 = 札をタップした音。実行すると表示される「くり返し」の秒を、js/title-sound.js の LOOP に写す。
mp3 の頭には0.15秒の前置きがあり、0.05秒の所に目印の音が入っている(機種による頭のずれを直すため。鳴らさない)。
0秒=せり上がりの動きの始まり。時刻は title.html に合わせてある。動きを変えたら、ここも直して作り直す。
選ばれなかった案(A 祭り囃子・C ファンクブラス)の作り方は、コミット a2f9bb0 にある。
"""
import os
import sys
if len(sys.argv) < 2:
    sys.exit(__doc__)
HERE = os.path.dirname(os.path.abspath(__file__))
if len(sys.argv) < 3:
    sys.argv.append(os.path.join(HERE, '..', '..', 'audio', 'title'))
import importlib.util
sp=importlib.util.spec_from_file_location('bg',os.path.join(HERE,'build_gacha.py')); G=importlib.util.module_from_spec(sp); sp.loader.exec_module(G); globals().update({k:v for k,v in vars(G).items() if not k.startswith('__')})
from concurrent.futures import ProcessPoolExecutor
RISE,CUTT,HIRA,TAKE,L1,DON=.25,3.05,3.65,4.05,5.15,5.35      # title.html の時刻(秒)
N={'C':0,'D':2,'E':4,'F':5,'G':7,'A':9,'B':11}
def key(s): return 12*(int(s[-1])+1)+N[s[0]]+s.count('#')-s[1:-1].count('b')
def tune(txt,bpm,t0=0,v=104,tr=0,leg=.92):
    """'A4:3 r:2'(16分音符で数える)→ 音の並び。拍の頭を少し強く"""
    u=60000/bpm/4; p=0; o=[]
    for bar,line in enumerate(txt.strip().split('|')):
        s=0
        for w in line.split():
            k,l=w.split(':'); l=float(l)
            if k!='r': o.append((t0+p*u,key(k)+tr,v+(8 if p%8==0 else 0),l*u*leg))
            p+=l; s+=l
        assert s==16,(bar+1,s,line)
    return o
CH={'':(0,4,7),'m':(0,3,7),'m7':(0,3,7,10),'7':(0,4,7,10),'s':(0,5,7)}
def chords(txt):
    o=[]
    for w in txt.split():
        r=w[:2] if len(w)>1 and w[1] in'#b' else w[0]; o.append((N[r[0]]+(r[1:]=='#')-(r[1:]=='b'),CH[w[len(r):]]))
    return o
def pad(ch,bpm,lo,v,t0=0,leg=.98):          # 和音をのばす。lo より上で、いちばん低い形
    b=240000/bpm; return [(t0+i*b,lo+(r+x-lo)%12,v,b*leg) for i,(r,c) in enumerate(ch) for x in c]
def line(ch,bpm,lo,pat,t0=0):                 # 低音。pat=[(16分の位置,根音からの半音,強さ,長さ)]
    u=60000/bpm/4; return [(t0+(i*16+p)*u,lo+(r-lo)%12+x,v,l*u) for i,(r,c) in enumerate(ch) for p,x,v,l in pat]
def beat(P,bars,bpm,k,v=110):                 # P='x..X'(1文字=16分)。X=強く
    u=60000/bpm/4; return [((b*16+i)*u,k,{'X':v,'x':v-22,'o':v-42}[c],110) for b in range(bars) for i,c in enumerate(P[b%len(P)] if isinstance(P,list) else P) if c!='.']
def riser(T,f0=300,f1=6000,seed=5):           # シュワーッと上がる音
    n=int(T*SR); x=R(seed).randn(n,2); o=np.zeros((n,2)); K=16
    for i in range(K):
        a,b=i/K,(i+1)/K; w=np.clip(1-np.abs(np.arange(n)/n*K-(i+.5)),0,1)[:,None]; f=f0*(f1/f0)**((a+b)/2); o+=eq(x,('hp',f*.7,1.2),('lp',f*1.5,1.2))*w/np.sqrt(f)*20
    return o*(np.linspace(0,1,n)**1.8)[:,None]
def song(bpm,bars,intro,body,extra=1):
    """はじまり(0〜DON)+くり返し。くり返しは、はじめの響きが消えた1小節目の頭から"""
    bar=240/bpm; L=bars*bar; X=new(DON+L+bar+2.5); add(X,intro,0)
    b=body(bar); two=new(L+L/bars*extra+3); add(two,b); add(two,b,L); add(X,two[:int((L+bar+.05)*SR)],DON)
    return X,DON+bar,DON+bar+L
XF=int(.02*SR)
def seam(x,a,b):                              # くり返しの終わりを、始まりの手前の音へなめらかにつなぐ
    i,j=int(round(a*SR)),int(round(b*SR)); w=np.linspace(0,1,XF)[:,None]; y=x[:j].copy(); y[-XF:]=y[-XF:]*np.cos(w*np.pi/2)**2+x[i-XF:i]*np.sin(w*np.pi/2)**2; return y

# ---------- 曲(ニ長調・テンポ126・16小節をくり返す) ----------
def song_():
    bpm=126; ch=chords('D A Bm G D A Em A Bm G D A G D Em A')
    m1='''A4:3 D5:3 F#5:2 A5:8|G5:3 F#5:3 E5:2 C#5:4 E5:4|B4:3 D5:3 F#5:2 B5:6 A5:2|G5:4 A5:4 F#5:4 D5:4|A4:3 D5:3 F#5:2 A5:6 B5:2|C#6:4 B5:4 A5:4 E5:4|G5:4 F#5:4 E5:4 D5:4|E5:12 r:4'''
    m2='''F#5:8 D5:4 E5:4|F#5:4 G5:4 D5:8|A5:8 F#5:4 E5:4|A5:4 B5:4 E5:8|B5:6 A5:2 G5:4 F#5:4|A5:6 G5:2 F#5:4 D5:4|E5:4 F#5:4 G5:4 B5:4|A5:4 C#6:4 E6:6 r:2'''
    def body(bar):
        b=new(bar*16+3); H=bar*8000; u=60000/bpm/4
        a=tune(m1,bpm,0,112); lay(b,sf(56,a),0,-20); lay(b,sf(61,a+[(t,k-12,v-10,l) for t,k,v,l in a]),0,-20); lay(b,sf(60,[(t,k-12,v,l) for t,k,v,l in a]),0,-24)
        c=tune(m2,bpm,H,108); lay(b,sf(48,c+[(t,k+12,v-6,l) for t,k,v,l in c]),0,-19); lay(b,sf(60,[(t,k-12,v,l) for t,k,v,l in c]),0,-22,-.15); lay(b,sf(56,[(t,k,v,l) for t,k,v,l in c if t>=bar*12000]),0,-22)
        lay(b,sf(48,pad(ch,bpm,57,84)),0,-26); o=[((i*16+p*2)*u,62-12+(r+cc[[0,2,1,2,0,2,1,2][p]]-50)%12+12*(p in(3,7)),96 if p%2==0 else 78,u*1.5) for i,(r,cc) in enumerate(ch) for p in range(8)]; lay(b,sf(45,o),0,-28,.2); lay(b,sf(48,[(t,k,v,l) for t,k,v,l in o]),0,-26,.15)
        layf(b,sf(43,line(ch,bpm,34,[(0,0,110,3),(4,0,96,3),(8,0,106,3),(12,0,96,3)])),0,-21); lay(b,sf(58,line(ch,bpm,38,[(0,0,96,7),(8,0,90,7)])),0,-28)
        sn=beat(['X.oxx.o.X.oxx.x.','X.oxx.o.X.xxxxxx'],16,bpm,38,104); lay(b,dr(sn,48),0,-25); lay(b,dr(beat('X.......x.......',16,bpm,36,118),48),0,-26)
        for i in range(16): lay(b,timp(38+(ch[i][0]-2)%12-(12 if (ch[i][0]-2)%12>6 else 0)),i*bar,-26)
        for q in (0,8): lay(b,crash(49,2.2),q*bar,-20)
        for q in (4,12): lay(b,crash(57,1.6),q*bar,-24)
        lay(b,env(sf(47,[(j*62,45,92,80) for j in range(15)],tail=300),(0,-14),(.93,0)),bar*16-.95,-25)
        return verb(b,1.7,-14,tail=0)
    I=new(DON+3); lay(I,env(cut(sf(47,[(j*55,38,100,80) for j in range(52)],tail=100),0,2.8),(0,-22),(2.8,0)),RISE,-20); lay(I,snare(2.0,0,-20,0),1.05,-23)
    st=[(0,[50,57]),(700,[50,57,62]),(1400,[52,57,64]),(2100,[54,57,66,69])]; lay(I,env(sf(48,[(t,k,96,760) for t,c in st for k in c],tail=60),(0,-14),(2.8,0)),RISE,-20); lay(I,env(sf(60,[(1400,57,100,700),(2100,62,108,700)],tail=60),(0,-8),(2.8,0)),RISE,-23); lay(I,cut(riser(2.0),0,2.0),1.05,-28)
    lay(I,band([(0,[62,66,69,74],.5,122)],900),CUTT,-17); lay(I,crash(49,2.2),CUTT,-18); lay(I,timp(),CUTT,-22); lay(I,env(crowd(3.2,1),(0,-6),(.5,0),(3.1,-16)),CUTT+.05,-26)
    for tt,kk in ((HIRA,46),(TAKE,45)): lay(I,sf(61,[(0,kk,108,1000),(0,kk+7,100,1000)],tail=500)+sf(58,[(0,kk-12,108,1000)],tail=500),tt,-23); lay(I,timp(kk-12+2),tt,-24)
    lay(I,snare(.75,0,-16,0),4.4,-24); lay(I,timp(45),L1,-20); lay(I,sf(55,[(0,57,112,150)],tail=300),L1,-22); lay(I,sf(55,[(0,62,124,900),(0,50,118,900)],tail=1000),DON,-17); add(I,nl(taiko(43,126),-15),DON)
    return song(bpm,16,verb(I,1.8,-13,tail=.2),body)

# ---------- はじめる(札をタップした音) ----------
def start_(): b=new(1.6); lay(b,band([(0,[62,66,69,74],.09,112),(.13,[66,69,74,78],.7,124)],700),0,-16); lay(b,crash(49,1.3),.13,-20); lay(b,timp(),.13,-23); return cut(verb(b,1.2,-13,tail=.1),0,1.6,.0005,.6)

LEAD,MARK=.15,.05
def lufs(x):
    import re; r=subprocess.run(['ffmpeg','-hide_banner','-f','f64le','-ar',str(SR),'-ac','2','-i','-','-af','ebur128','-f','null','-'],input=x.tobytes(),capture_output=True); return float(re.findall(rb'I:\s+(-?[\d.]+) LUFS',r.stderr)[-1])
def enc(n,x,rate='128k'):
    y=new(LEAD); y[int(MARK*SR):int(MARK*SR)+20]=.5; y=np.vstack([y,x]); assert np.abs(y).max()<1,n
    subprocess.run(['ffmpeg','-v','error','-y','-f','f64le','-ar',str(SR),'-ac','2','-i','-','-c:a','libmp3lame','-b:a',rate,'-map_metadata','-1',OUT+n+'.mp3'],input=y.tobytes(),check=True)
def write(n):
    if n=='start': x=np.clip(limit(nl(start_(),-14)),-1,1); enc(n,x); return f'{n} {sec(x):.2f}秒'
    x,a,b=song_(); x=x*db(-17-lufs(x[int(a*SR):int(b*SR)].copy())); x=seam(limit(x,-1.5),a,b); x=np.vstack([x,x[int(round(a*SR)):int(round(a*SR))+int(.15*SR)]]); enc(n,np.clip(x,-1,1))
    return f'{n} くり返し {a:.4f}〜{b:.4f}秒'
if __name__=='__main__':
    with ProcessPoolExecutor(2) as ex:
        for r in ex.map(write,('song','start')): print(r,flush=True)
