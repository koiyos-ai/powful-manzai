"""ひな壇ガヤの音(audio/gaya/)を、フリー音源(CC0)の原音から作る。出典とライセンスは audio/CREDITS.md。

使い方: python3 -I tools/audio/build_gaya.py <原音のフォルダ> [作り直す効果音の名前…]   (原音は <FreesoundのID>.mp3 の名前で置く。要 ffmpeg・numpy)
"""
import os
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

import numpy as np

SR = 44100
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'audio', 'gaya')
TEMPO = (100, 120, 140)
# BGM: 原音のID, 元のテンポ, 最初の拍の位置(秒), 使い始める小節, 小節数
BGM = {'funk': (567959, 120, .0040, 8, 8), 'pop': (512340, 125, .0262, 22, 8), 'game': (713035, 120, 0, 8, 16)}
# 効果音: 原音のID, 切り出す位置(秒), 長さ, 入りのぼかし, 消え始め, 低音を切る高さ(Hz), 大きさ(いちばん大きい0.4秒の実効値dB)
SE = {
    'laugh_room_1': (231258, .40, 2.4, .02, 1.3, 120, -15), 'laugh_room_2': (231258, 86.77, 2.4, .03, 1.4, 120, -15),
    'laugh_room_3': (231258, 63.40, 2.4, .03, 1.4, 120, -15),
    'laugh_hall_1': (269461, 63.75, 2.4, .03, 1.4, 120, -15), 'laugh_hall_2': (269461, 44.69, 2.4, .03, 1.4, 120, -15),
    'laugh_hall_3': (269461, 16.98, 2.4, .03, 1.4, 120, -15),
    'laugh_few_1': (138112, .45, 2.4, .02, 1.4, 120, -15),
    'shin_wind': (331892, 5.80, 2.2, .15, 1.5, 300, -21), 'shin_cricket': (69439, .05, 1.9, .01, 1.5, 300, -24),
    'shin_bell': (76888, None, 2.4, .001, 1.0, 120, -20),
}
# 高さは変えずに、この倍率で縮める(2026-12-24 ユーザー「スベリの、ヒューをもっと短く。半分くらいの長さでいい」)
FAST = {'shin_wind': 2}
# BGMの頭: 0.15秒の前置き。0.05秒の所に目印の音を入れ、ページ側はその位置から、mp3の読み方による頭のずれを測る(前置きは鳴らさない)
LEAD, MARK, TAIL, XF = .15, .05, .1, int(.02 * SR)


def decode(f, ch, af='anull'):
    r = subprocess.run(['ffmpeg', '-v', 'error', '-i', f, '-af', af, '-ac', str(ch), '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True, check=True)
    return np.frombuffer(r.stdout, np.float32).reshape(-1, ch).astype(np.float64)


def pipe(x, args):
    return subprocess.run(['ffmpeg', '-hide_banner', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', str(x.shape[1]), '-i', '-'] + args,
                          input=x.astype(np.float32).tobytes(), capture_output=True, check=True)


def lufs(x):
    return float(re.findall(r'I:\s+(-?[\d.]+) LUFS', pipe(x, ['-af', 'ebur128', '-f', 'null', '-']).stderr.decode())[-1])


def cut(x, a, n):
    """a から n 個ぶんを、終わりが始まりへなめらかにつながる形で切り出す"""
    y = x[a:a + n].copy()
    w = np.linspace(0, 1, XF)[:, None]
    y[-XF:] = y[-XF:] * np.cos(w * np.pi / 2) ** 2 + x[a - XF:a] * np.sin(w * np.pi / 2) ** 2
    return y


def onset(x):
    d = np.abs(np.diff(x.mean(1), prepend=0))
    k = SR // 1000
    return np.convolve(d, np.ones(k) / k, 'same')[::k]


def stretch(x, r):
    """速さを r 倍にし(高さは変えない)、加工で生じた頭のずれを直す"""
    y = np.frombuffer(pipe(x, ['-af', f'rubberband=tempo={r:.8f}:transients=crisp', '-f', 'f32le', '-']).stdout, np.float32).reshape(-1, 2).astype(np.float64)
    a = onset(x)
    b = onset(y)
    t = np.arange(200, len(b) - 400)
    ref = np.interp(t * r, np.arange(len(a)), a)
    lag = max(range(-100, 101), key=lambda k: np.corrcoef(ref, b[t + k])[0, 1])
    return np.roll(y, -lag * (SR // 1000), axis=0), lag


def save(name, x, rate):
    f = os.path.join(OUT, name + '.mp3')
    assert np.abs(x).max() < 1, name
    pipe(x, ['-map_metadata', '-1', '-c:a', 'libmp3lame', '-b:a', rate, f])
    return f'{name:16s} {len(x) / SR:6.2f}秒 {os.path.getsize(f) // 1024:4d}KB 最大 {20 * np.log10(np.abs(x).max()):5.1f}dB'


def bgm(src, name, tempo):
    i, t0, s0, b0, n = BGM[name]
    x = decode(os.path.join(src, f'{i}.mp3'), 2)
    bar = 240 / t0 * SR
    y = cut(x, round(s0 * SR + b0 * bar), round(n * bar))
    lag = 0
    if tempo != t0:
        k, one = t0 / tempo, round(bar)
        z, lag = stretch(np.concatenate([y[-one:], y, y[:one]]), 1 / k)
        y = cut(z, round(one * k), round(n * 240 / tempo * SR))
    y *= 10 ** ((-20 - lufs(y)) / 20)
    pre = y[-round(LEAD * SR):] * (np.arange(round(LEAD * SR)) > (LEAD - .03) * SR)[:, None]
    pre += .9 * np.exp(-.5 * ((np.arange(len(pre)) - MARK * SR) / 7) ** 2)[:, None]
    return save(f'bgm_{name}_{tempo}', np.concatenate([pre, y, y[:round(TAIL * SR)]]), '96k') + f' ずれ直し {lag}ms'


def se(src, name):
    i, a, n, fi, fo, hp, db = SE[name]
    x = decode(os.path.join(src, f'{i}.mp3'), 1, f'highpass=f={hp}')
    if a is None:  # 最初に鳴る所から
        a = np.argmax(np.abs(x[:, 0]) > .1 * np.abs(x).max()) / SR - .003
    y = x[round(a * SR):round((a + n) * SR)].copy()
    t = np.arange(len(y)) / SR
    y *= (np.sin(np.clip(t / fi, 0, 1) * np.pi / 2) ** 2 * np.cos(np.clip((t - fo) / (len(y) / SR - fo), 0, 1) * np.pi / 2) ** 2)[:, None]
    if name in FAST:
        z = np.frombuffer(pipe(y, ['-af', f'rubberband=tempo={FAST[name]}', '-f', 'f32le', '-']).stdout, np.float32).reshape(-1, 1).astype(np.float64)
        y = z[:round(len(y) / FAST[name])].copy()
        e = round(.02 * SR)
        y[-e:] *= np.linspace(1, 0, e)[:, None]
    w = int(.4 * SR)
    p = np.convolve(y[:, 0] ** 2, np.ones(w) / w, 'valid').max() ** .5
    y *= 10 ** (db / 20) / p
    y = np.where(np.abs(y) > .7, np.sign(y) * (.7 + .28 * np.tanh((np.abs(y) - .7) / .28)), y)  # とがった山だけ丸める
    return save(name, y, '96k')


if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    s = sys.argv[1]
    if len(sys.argv) > 2:  # 効果音を名前で選んで作る
        print(*[se(s, n) for n in sys.argv[2:]], sep='\n')
        sys.exit()
    with ThreadPoolExecutor(4) as ex:
        for r in list(ex.map(lambda j: bgm(s, *j), [(n, t) for n in BGM for t in TEMPO])) + list(ex.map(lambda n: se(s, n), SE)):
            print(r)
