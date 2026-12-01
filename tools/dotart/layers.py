# -*- coding: utf-8 -*-
"""レイヤー方式のポーズ合成(2026-11 改訂)。

旧 part.py/rig.py は「腕を外した胴 + 原画から切った腕 + 隙間を埋める数式の袖(下塗り)」の3つを重ねていた。
同じ袖に形が2つあるため、回すと両者がずれて輪郭が二重になった。本モジュールの原則:

  1. 部品は1つの形だけを持つ。下塗りは作らない。
  2. 動く部品(腕)と他部品の境目の輪郭は、元絵から一旦消し、合成後に規則で1回だけ引く。
     動かない境目(頭と胴など)とシルエットの輪郭は元絵のまま使う。
  3. 拳は丸いミトン(ART_RULES §1-3)なので回さない。平行移動だけ。ハイライトの向きが保たれる。
  4. 袖の影は体の内側に付いている。回すと挙手でも真横でも下側に来るので、そのまま回す(当て直さない)。
"""
import numpy as np
from collections import deque
import seg
from seg import CW, CH, XO, K, HAIR, HAIRHI, SK, SKS, CHEEK, WH, WHS, SUIT, SUITSH, TIE, TIESH, SHOE, SHOESH, EYE

NONE, HEAD, BODY, ARM_L, ARM_R = 0, 1, 2, 3, 4
# 重なり順(奥 -> 手前): 胴 < 頭 < 動かした腕。動かさない腕は元絵のまま(頭と重ならない)
SLEEVE = (SUIT, SUITSH, SHOESH)                      # SHOESH は袖の皺(暗茶)にも使われる

N4 = ((1, 0), (-1, 0), (0, 1), (0, -1))
def nb4(m):
    o = np.zeros_like(m); o[1:] |= m[:-1]; o[:-1] |= m[1:]; o[:, 1:] |= m[:, :-1]; o[:, :-1] |= m[:, 1:]; return o

class Sources(list):
    """検査の基準にする元絵の一覧。true = 本物の元絵(立ち姿・挙手原画)だけ。
    回した腕を単体で描いたもの(solo)は二重線の基準には使えるが、トゲ・浮いたドットの基準にしてはいけない
    (検査対象から作ったものを基準にすると、その欠陥まで「元からある形」として許してしまう)"""
    def __init__(self, *a):
        super().__init__(*a); self.true = list(self)

def flood(C, seed, ok, block=None):
    m = np.zeros(C.shape, bool)
    if C[seed[1], seed[0]] not in ok: return m
    dq = deque([seed]); m[seed[1], seed[0]] = True
    while dq:
        x, y = dq.popleft()
        for dx, dy in N4:
            nx, ny = x+dx, y+dy
            if 0 <= nx < CW and 0 <= ny < CH and not m[ny, nx] and C[ny, nx] in ok and (block is None or not block[ny, nx]):
                m[ny, nx] = True; dq.append((nx, ny))
    return m

def nearest_fill(C, target, src):
    """target のドットを、src の中で最も近いドットのラベルで埋める(多源BFS)"""
    out = C.copy(); lab = np.where(src, C, -2); dq = deque(zip(*np.where(src)))
    seen = src.copy()
    while dq:
        y, x = dq.popleft()
        for dy, dx in N4:
            ny, nx = y+dy, x+dx
            if 0 <= ny < CH and 0 <= nx < CW and not seen[ny, nx] and (target[ny, nx] or src[ny, nx]):
                seen[ny, nx] = True; lab[ny, nx] = lab[y, x]; dq.append((ny, nx))
    out[target] = lab[target]
    out[target & (out == -2)] = K          # 周りが線だけで塗りに届かない穴(太い線の中の隙間)は線で埋める
    return out

class Figure:
    """1キャラ分の部品。元絵(base)のドットラベルから作る"""
    def __init__(self, base, center_x=XO + 79.5, hi=None, frame=None):
        self.base = base; self.cx = center_x; self.hi = hi; self.frame = frame
        op = base >= 0; isk = base == K
        P = np.zeros(base.shape, int)
        yy, xx = np.mgrid[0:CH, 0:CW]
        # --- 塗りドットの所属をラベルと位置で決める
        # 頭は首より上だけ(靴の暗い部分も「髪・目」と判定されるため、位置で限定しないと靴が頭になる)
        head_lab = (np.isin(base, (HAIR, HAIRHI, CHEEK, EYE)) & (yy < 112)) | (np.isin(base, (WH, WHS)) & (yy < 100)) | (np.isin(base, (SK, SKS)) & (yy < 112))
        P[op & ~isk & head_lab] = HEAD
        P[op & ~isk & (P == 0)] = BODY
        # --- 腕: 原画では脇の下より上に腕と胴の境目が描かれていない(正面図では二の腕の付け根が肩と一体)。
        #     脇の下より下は継ぎ目の線で分かれるので塗りつぶしで取り、上は継ぎ目線を同じ傾きで延長して分ける。
        self.arm = {}
        wall = isk | (base == SHOESH)
        for side, part in (('L', ARM_L), ('R', ARM_R)):
            sgn = -1 if side == 'L' else 1
            out = (xx - center_x) * sgn                                   # 体の外側へ正
            # 拳 = 体の一番外側にある肌から、輪郭で囲まれた一続きの領域(位置やラベルで拾うと靴の光沢などが混ざる)
            cand = op & np.isin(base, (SK, SKS)) & (yy >= 128) & (yy < 165)
            ys, xs = np.where(cand); i = np.argmax(out[ys, xs])
            fist = flood(base, (int(xs[i]), int(ys[i])), (SK, SKS, WH))
            cuff = op & np.isin(base, (WH, WHS)) & (yy >= 128) & (yy < 150) & (out > 15) & ~fist
            ys, xs = np.where(cuff); top = (int(xs[np.argmin(ys)]), int(ys.min()))
            seed = next((top[0], y) for y in range(top[1]-1, top[1]-12, -1) if base[y, top[0]] in (SUIT, SUITSH))
            ya = None
            for cut in range(100, 130):                                   # 脇の下 = 袖が胴から分かれる最初の高さ
                blk = wall | (yy < cut)
                sl = flood(base, seed, (SUIT, SUITSH), blk)
                if not (sl & (np.abs(xx - center_x) < 15)).any(): ya = cut; break
            if ya is None: raise RuntimeError('脇の下が見つからない(%s)' % side)
            sleeve = sl | (nb4(sl) & (base == SHOESH))
            # 継ぎ目(袖の内側の境界)を行ごとに取り、脇の下より上へ直線で延長する
            # 脇の下の直下は継ぎ目の線が途切れていて、上着の細い帯まで袖の塗りつぶしに入り込む(左脇で実際に起きた)。
            # 継ぎ目の位置は、線が確かな脇の下5行目以降から求め、その線より内側は胴に戻す
            inner = {}
            for y in range(ya + 5, ya + 20):
                r = np.where(sleeve[y])[0]
                if len(r): inner[y] = (r.max() + 1) if side == 'L' else (r.min() - 1)
            ky = np.array(sorted(inner)); kx = np.array([inner[y] for y in ky])
            slope, icpt = np.polyfit(ky, kx, 1)
            upper = np.zeros_like(sleeve)
            for y in range(0, ya):
                ix = slope * y + icpt
                upper[y] = (xx[y] <= ix) if side == 'L' else (xx[y] >= ix)
            upper &= op & ~isk & (yy >= 100) & ~np.isin(base, (SK, SKS, HAIR, HAIRHI, CHEEK, EYE))
            upper &= ~np.isin(base, (WH, WHS, TIE, TIESH))                 # 襟・ネクタイは胴
            line = slope * yy + icpt
            outer_side = (xx <= line) if side == 'L' else (xx >= line)
            sleeve &= outer_side | (yy >= ya + 5)                           # 脇の下直下の帯は継ぎ目線の内側なら胴
            m = sleeve | upper | cuff | (fist & ~isk)
            P[m] = part
            ys, xs = np.where(fist & np.isin(base, (SK, SKS))); fc = np.array([(xs.min()+xs.max())/2, (ys.min()+ys.max())/2])
            self.arm[side] = dict(part=part, fist_c=fc, sleeve=sleeve | upper, armpit=ya, seam=(slope, icpt), fist_fill=fist & ~isk)
        # --- 輪郭ドットの所属 = 最も近い塗りドットの所属
        Pk = P.copy(); dq = deque(zip(*np.where(P > 0))); seen = P > 0
        while dq:
            y, x = dq.popleft()
            for dy, dx in N4:
                ny, nx = y+dy, x+dx
                if 0 <= ny < CH and 0 <= nx < CW and not seen[ny, nx] and op[ny, nx]:
                    seen[ny, nx] = True; Pk[ny, nx] = Pk[y, x]; dq.append((ny, nx))
        self.P = Pk
        # --- 腕と他部品の境目の輪郭を消す(合成後に引き直す)。シルエットの輪郭は残す
        L = base.copy(); self.seam = {}
        for side in ('L', 'R'):
            pa = self.arm[side]['part']; mine = Pk == pa
            other = Pk == BODY                         # 頭との境目(あご)は頭の輪郭なので消さない
            seam = isk & ((mine & nb4(other)) | (other & nb4(mine)))
            # 2ドット厚の継ぎ目: 内側にもう1層(相手側に接する輪郭の、さらに内側の輪郭)
            seam |= isk & nb4(seam) & ~nb4(~op) & (mine | other) & (nb4(mine & ~isk) | nb4(other & ~isk))
            self.seam[side] = seam
            for owner in (pa, None):
                own = mine if owner == pa else other
                t = seam & own
                L = nearest_fill(L, t, own & ~isk & ~seam)
        self.L = L
        # --- 拳(輪郭込み)を、回さず貼り直すために取っておく
        for side in ('L', 'R'):
            a = self.arm[side]; fc = a['fist_c']
            # 拳 = 輪郭で囲まれたひとつながりの肌(塗りつぶしで取ったもの)。「中心から14ドット以内の肌色と白」で
            # 拾うと、拳にかぶる袖口の白まで拳に入り、拳を別の場所へ移したとき袖口の切れ端が付いてきた
            skin = a['fist_fill']
            ring = (Pk == a['part']) & (L == K) & nb4(nb4(skin)) & ~nb4(np.isin(L, (WH, WHS)) & ~skin)
            a['fist'] = (skin | ring)
            a['fist_lab'] = np.where(a['fist'], L, -1)

    def pivot(self, side):
        """肩の回転中心: 袖の上端の中心から少し下(袖の太さの半分)"""
        sl = self.arm[side]['sleeve']; ys, xs = np.where(sl)
        y0 = ys.min(); w = np.where(sl[y0 + 8])[0]
        return np.array([(w.min() + w.max()) / 2, y0 + 4.5]), (w.max() - w.min() + 1)

def rotate_labels(lab, pivot, deg, ss=8, axis=None, sl=1.0, sw=1.0):
    """ラベル図を pivot まわりに回す。ss倍に拡大して回し、ブロック多数決で戻す(輪郭Kは34%で採用)"""
    if abs(deg) < 1e-6: return lab.copy()
    h, w = lab.shape
    yy, xx = np.mgrid[0:h*ss, 0:w*ss]
    px, py = (xx + 0.5) / ss, (yy + 0.5) / ss
    a = np.radians(-deg)                     # 逆写像: 回転を戻してから、腕の軸方向 sl・太さ方向 sw の拡大を戻す
    rx = (px - pivot[0]) * np.cos(a) - (py - pivot[1]) * np.sin(a)
    ry = (px - pivot[0]) * np.sin(a) + (py - pivot[1]) * np.cos(a)
    if axis is not None and (sl != 1.0 or sw != 1.0):
        u = np.asarray(axis, float) / np.hypot(*axis); n = np.array([-u[1], u[0]])
        cu, cn = rx * u[0] + ry * u[1], rx * n[0] + ry * n[1]
        cu, cn = cu / sl, cn / sw
        rx, ry = cu * u[0] + cn * n[0], cu * u[1] + cn * n[1]
    sx, sy = pivot[0] + rx, pivot[1] + ry
    ix, iy = np.floor(sx).astype(int), np.floor(sy).astype(int)
    ok = (ix >= 0) & (ix < w) & (iy >= 0) & (iy < h)
    big = np.full((h*ss, w*ss), -1); big[ok] = lab[iy[ok], ix[ok]]
    blk = big.reshape(h, ss, w, ss).transpose(0, 2, 1, 3).reshape(h, w, ss*ss) + 1
    out = np.full((h, w), -1)
    for y in range(h):
        for x in range(w):
            c = np.bincount(blk[y, x], minlength=17)
            if c[0] > ss*ss*0.5: continue
            if c[1] >= ss*ss*0.34: out[y, x] = K; continue
            c[0] = 0; out[y, x] = c.argmax() - 1
    return out

def compose(fig, pose=None):
    """pose = {'L': dict(delta=度, pivot=(x,y), fist=(ラベル図, 中心), fist_off=(dx,dy), cap=半径), 'R': ...}
    delta は時計回りが正(左腕を上げるのは正、右腕は負)。省略した腕は元絵のまま"""
    pose = pose or {}
    yy, xx = np.mgrid[0:CH, 0:CW]
    C = np.full((CH, CW), -1); Pm = np.zeros((CH, CW), int)
    body = fig.P == BODY
    C[body] = fig.L[body]; Pm[body] = BODY
    moved = [sd for sd in ('L', 'R') if sd in pose]
    for sd in ('L', 'R'):                              # 動かさない腕の継ぎ目は元絵の線を使う
        if sd not in moved:
            m = fig.seam[sd] & body; C[m] = fig.base[m]
    cap_zone = np.zeros((CH, CW), bool); root_zone = np.zeros((CH, CW), bool); sources = Sources([fig.base])
    for sd in moved:
        # 腕を動かした側: 胴の脇には元絵の継ぎ目の線をそのまま残す(新しく線を引くと、元絵の内側の線と
        # 2ドット差で並び「二重線」になる。左脇で実際に起き、その帯を消して切れ込みを作っていた)
        # ただし拳の輪郭は残さない(拳は腕と一緒に動く。右の拳は上着の裾に接していて、その輪郭まで残っていた)
        nearfist = nb4(nb4(nb4(fig.arm[sd]['fist'])))
        m = fig.seam[sd] & ~nearfist & (C < 0); C[m] = fig.base[m]; Pm[m] = BODY
    for sd in moved:                                   # 腕の下に隠れていた胴(脇の線)。承認済みの挙手原画から取る
        und = pose[sd].get('under')
        if und is not None:
            m = (und >= 0) & (C < 0); C[m] = und[m]; Pm[m] = BODY
            sources.append(und); sources.true.append(und)
    for sd in ('L', 'R'):
        a = fig.arm[sd]; pa = a['part']
        if sd not in moved:
            m = fig.P == pa; C[m] = fig.base[m]; Pm[m] = pa; continue
        p = pose[sd]; d = p.get('delta', 0.0); kk = p.get('key')
        if kk is not None and abs(d) < 1e-6:               # 承認済み原画の腕をそのまま置く
            m = kk.lab >= 0
            C[m] = kk.lab[m]; Pm[m] = pa; root_zone |= kk.root; sources.append(kk.src); sources.true.append(kk.src); continue
        # 回す腕: 下げ腕(base)か、承認済み原画の腕(キー)
        if kk is not None: sources.true.append(kk.src)
        if kk is None:
            lab = np.where(fig.P == pa, fig.L, -1); fmask = a['fist']; fc = a['fist_c']
            piv = np.array(p.get('pivot', fig.pivot(sd)[0]), float)
        else:
            lab = kk.lab.copy(); fc = kk.fist_c
            fmask = kk.fist | ((kk.lab == K) & nb4(nb4(kk.fist)))
            piv = np.array(p['pivot'], float)
        fl = np.where(fmask, lab, -1); fc_src = fc
        if 'fist' in p: fl, fc_src = p['fist']
        lab[fmask] = -1                                        # 拳は回さない(丸いミトン)
        # 肩関節より体の内側(回すと胴に食い込む側)は落とし、丸い肩で置き換える
        u = (fc - piv) / np.hypot(*(fc - piv))
        lab[((xx - piv[0]) * u[0] + (yy - piv[1]) * u[1] < 0) & (lab >= 0)] = -1
        if kk is not None and kk.hi is not None and fig.frame is not None:
            # 原画解像度で回してからドットに打ち直す(細い帯=袖口がドット単位の回転で途切れるのを防ぐ)
            from PIL import Image
            s_, ox, oy = fig.frame; H, W = kk.hi.shape
            YY, XX = np.mgrid[0:H, 0:W]
            hl = kk.hi.copy()
            hl[((XX - ox - piv[0]*s_) * u[0] + (YY - oy - piv[1]*s_) * u[1] < 0) & (hl >= 0)] = -1
            im = Image.fromarray((hl + 1).astype(np.uint8), 'L')
            sl_, sw_ = p.get('sl', 1.0), p.get('sw', 1.0)
            n_ = np.array([-u[1], u[0]]); U = np.array([[u[0], n_[0]], [u[1], n_[1]]])
            a_ = np.radians(-d); Rinv = np.array([[np.cos(a_), -np.sin(a_)], [np.sin(a_), np.cos(a_)]])
            M = U @ np.diag([1/sl_, 1/sw_]) @ U.T @ Rinv           # 出力 -> 元の位置(逆写像)
            ph = np.array([ox + piv[0]*s_, oy + piv[1]*s_]); c_ = ph - M @ ph
            r_ = im.transform(im.size, Image.AFFINE, (M[0,0], M[0,1], c_[0], M[1,0], M[1,1], c_[1]), resample=Image.NEAREST)
            lab = seg.down(np.asarray(r_).astype(np.int32) - 1, fig.frame)
        else:
            lab = rotate_labels(lab, piv, d, axis=fc - piv, sl=p.get('sl', 1.0), sw=p.get('sw', 1.0))
        cap = np.hypot(xx - piv[0], yy - piv[1]) <= p.get('cap', 6.5)
        lab[cap & (lab < 0)] = SUIT
        cap_zone |= cap
        v = (fc - piv) * p.get('sl', 1.0); r = np.radians(d)
        nc = piv + np.array([v[0]*np.cos(r) - v[1]*np.sin(r), v[0]*np.sin(r) + v[1]*np.cos(r)]) + np.array(p.get('fist_off', (0, 0)))
        t = np.round(nc - np.array(fc_src)).astype(int)
        ys, xs = np.where(fl >= 0); ty, tx = ys + t[1], xs + t[0]
        ok = (ty >= 0) & (ty < CH) & (tx >= 0) & (tx < CW)
        lab[ty[ok], tx[ok]] = fl[ys[ok], xs[ok]]
        m = lab >= 0
        C[m] = lab[m]; Pm[m] = pa
        solo = lab.copy()                                    # 単体で描いた腕(検査の基準)
        import qc as _qc
        hs = _qc.holes(solo)
        if hs.any(): solo = nearest_fill(solo, hs, (solo >= 0) & (solo != K))
        so = solo >= 0
        e1 = so & (solo != K) & nb4(~so); e2 = so & (solo != K) & nb4(e1) & ~e1; solo[e1 | e2] = K
        sources.append(solo)
    head = (fig.P == HEAD) & ~np.isin(Pm, [fig.arm[sd]['part'] for sd in moved])
    # キー腕の原画で頭の一部だった所が、base の頭では透過になる場合がある -> 透過のまま(輪郭は下の規則で引く)
    C[head] = fig.L[head]; Pm[head] = HEAD
    # --- 合成で生まれた閉じた穴(肩の付け根を落とした跡など)は、周りの塗りで埋める
    import qc
    hol = qc.holes(C) & ~qc.holes(fig.base)
    if hol.any():
        src_ = (C >= 0) & (C != K)
        C = nearest_fill(C, hol, src_); Pm = nearest_fill(Pm, hol, src_ & (Pm > 0))
    # --- 輪郭を規則で1回だけ引く
    pre = C.copy()
    op = C >= 0
    edge1 = op & (C != K) & nb4(~op)                      # (1) 新しくできたシルエット -> 2ドット
    edge2 = op & (C != K) & nb4(edge1) & ~edge1
    C[edge1 | edge2] = K
    for sd in moved:                                      # (2) 動かした腕が胴の手前 -> 腕側に1ドット(肩の丸の中は継ぎ目なし)
        pa = fig.arm[sd]['part']
        front = (Pm == pa) & nb4(np.isin(Pm, (BODY, HEAD)) & op) & ~cap_zone & ~nb4(root_zone) & (C != K)
        C[front] = K
    C, Pm = resolve_slivers(C, Pm, pre, sources)
    # 元絵に無い1ドットのトゲを取る(残した継ぎ目の線が1ドット外へずれていた所などで生じる)
    allowed_sp = np.zeros(C.shape, bool)
    for S_ in sources.true: allowed_sp |= qc.spurs(S_)
    for _ in range(3):
        sp = qc.spurs(C) & ~allowed_sp
        if not sp.any(): break
        C[sp] = -1; Pm[sp] = 0
    hol = qc.holes(C) & ~qc.holes(fig.base)
    if hol.any():
        for pts in qc._components(hol, 1):
            m = np.zeros(C.shape, bool)
            for q in pts: m[q] = True
            ys, xs = np.where(m)
            thin = (m & ~nb4(~m)).sum() == 0 or min(np.ptp(ys), np.ptp(xs)) <= 1
            if thin: C[m] = K; Pm[m] = Pm[nb4(m) & (Pm > 0)].max() if (nb4(m) & (Pm > 0)).any() else 0
            else:
                src_ = (C >= 0) & (C != K)
                C = nearest_fill(C, m, src_); Pm = nearest_fill(Pm, m, src_ & (Pm > 0))
    return C, Pm, sources

def resolve_slivers(C, Pm, pre, sources):
    """合成で生まれた細い帯(新しく引いた線と元絵の線が2ドット以内で並ぶ)を解消する。
    - 同じ部品の中: 新しい線と帯を消し、元絵の線を輪郭にする(線は1本で共有する: _DOTSPEC の輪郭共有ルール)
    - 手前の部品の線と、奥の部品の元絵の線に挟まれた奥の部品の帯: 帯を線に吸収する"""
    import qc
    newK = (C == K) & (pre != K)
    for _ in range(3):
        dl = qc.new_defects(C, sources)
        if not dl: break
        for pts in dl:
            strip = np.zeros(C.shape, bool)
            for q in pts: strip[q] = True
            adj = nb4(strip) & (C == K)
            if not (adj & newK).any(): continue
            parts = set(Pm[strip].tolist()); front = set(Pm[adj & newK].tolist())
            if parts <= front or (adj & ~newK & np.isin(Pm, list(parts))).any() and parts & front:
                E = strip.copy()
                for _ in range(2): E |= newK & nb4(E) & np.isin(Pm, list(parts))
                C[E] = -1; Pm[E] = 0
            else:
                C[strip] = K
        # 消した所の輪郭を整える: 透過に接する塗りは輪郭に
        op = C >= 0; e = op & (C != K) & nb4(~op); C[e] = K; newK |= e
    return C, Pm

def extract_fist(lab, center):
    """別の原画(挙手原画など)から拳を輪郭ごと取り出す。戻り値=(ラベル図, 中心)"""
    c = (int(round(center[0])), int(round(center[1])))
    skin = flood(lab, c, (SK, SKS, WH))
    ring = (lab == K) & nb4(nb4(skin))
    ys, xs = np.where(skin & np.isin(lab, (SK, SKS)))
    return np.where(skin | ring, lab, -1), np.array([(xs.min()+xs.max())/2, (ys.min()+ys.max())/2])

class ArmKey:
    """承認済みの原画(挙手など)から、その姿勢の腕を部品として取り出す。回さずにその角度で使う。
    原画は base と同じ枠でラベル化しておくこと(seg.down(labels_hi(path), fig の frame))。"""
    def __init__(self, fig, ref, side, fist_seed, sleeve_seed, hi=None, drop_face_lines=False):
        op = ref >= 0; isk = ref == K
        yy, xx = np.mgrid[0:CH, 0:CW]
        sgn = -1 if side == 'L' else 1
        cand = op & (fig.P != BODY) & ((xx - fig.cx) * sgn > 0)       # 胴(base)の外 = 腕の候補
        blk = ~cand | isk
        fist = flood(ref, fist_seed, (SK, SKS, WH), blk)
        sleeve = flood(ref, sleeve_seed, (SUIT, SUITSH, SHOESH), blk)
        cuff = np.zeros_like(fist)
        for y, x in zip(*np.where(cand & np.isin(ref, (WH, WHS)) & nb4(nb4(nb4(sleeve))) & nb4(nb4(nb4(fist))) & ~fist)):
            if not cuff[y, x]: cuff |= flood(ref, (int(x), int(y)), (WH, WHS), blk)
        fill = fist | sleeve | cuff
        ring = cand & isk & nb4(nb4(fill))
        if drop_face_lines:
            # 別キャラの頭に重ねるとき: 原画の顔・耳に接する線は原画のキャラの輪郭なので持ち出さない(腕の縁は合成時に引く)
            face = op & np.isin(ref, (SK, SKS, CHEEK, HAIR, HAIRHI)) & ~fist & (yy < 112)
            ring &= ~nb4(face)
        self.side = side; self.mask = fill | ring; self.src = ref
        self.lab = np.where(self.mask, ref, -1)
        # 原画で腕と胴が線なしでつながっている所(肩の付け根)。ここには合成時も線を引かない
        self.root = fill & nb4(op & ~isk & ~self.mask & (fig.P == BODY))
        self.hi = None
        if hi is not None:                                  # ドットの腕マスクを原画解像度へ写す
            s_, ox, oy = fig.frame; H, W = hi.shape
            YY, XX = np.mgrid[0:H, 0:W]
            dx = np.clip(((XX - ox) / s_).astype(int), 0, CW-1); dy = np.clip(((YY - oy) / s_).astype(int), 0, CH-1)
            fskin = fist[dy, dx] & np.isin(hi, (SK, SKS, WH))      # 拳の肌だけ消す。拳の輪郭・袖口は残す
            self.hi = np.where(self.mask[dy, dx] & ~fskin, hi, -1)
        ys, xs = np.where(fist & np.isin(ref, (SK, SKS)))
        self.fist = fist; self.fist_c = np.array([(xs.min()+xs.max())/2, (ys.min()+ys.max())/2])

    def mirrored(self, cx, frame=None):
        """体の中心で鏡像にした反対側の腕。形は鏡像でよいが光は鏡像にしない(拳のハイライトは右上のまま)"""
        k = ArmKey.__new__(ArmKey)
        def mir(a):
            o = np.full_like(a, -1 if a.dtype != bool else False); xs = np.arange(CW); src = np.round(2*cx - xs).astype(int)
            ok = (src >= 0) & (src < CW); o[:, xs[ok]] = a[:, src[ok]]; return o
        k.side = 'R' if self.side == 'L' else 'L'; k.hi = None
        if self.hi is not None and frame is not None:        # 原画解像度も同じ線で鏡像に
            s_, ox, oy = frame; H, W = self.hi.shape; Xc = ox + (cx + 0.5) * s_
            X = np.arange(W); src = np.round(2*Xc - X).astype(int); ok = (src >= 0) & (src < W)
            k.hi = np.full_like(self.hi, -1); k.hi[:, X[ok]] = self.hi[:, src[ok]]
        k.mask, k.lab, k.root, k.fist, k.src = mir(self.mask), mir(self.lab), mir(self.root), mir(self.fist), mir(self.src)
        k.fist_c = np.array([2*cx - self.fist_c[0], self.fist_c[1]])
        # 拳の内側(ハイライトと影)だけ、拳の中心で左右を入れ替え直す
        ys, xs = np.where(k.fist); ax = xs.min() + xs.max(); L2 = k.lab.copy()
        for y, x in zip(ys, xs):
            if 0 <= ax - x < CW and k.fist[y, ax - x]: L2[y, x] = k.lab[y, ax - x]
        k.lab = L2
        return k
