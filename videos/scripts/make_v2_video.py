import json, math, os, subprocess, sys
from PIL import Image, ImageDraw, ImageFont

W = 1080; S = 2; FPS = 30
BG = (17, 19, 22); INK = (236, 234, 230); MUT = (150, 157, 168)
LSQ = (46, 52, 61); DSQ = (30, 35, 42); ACC = (255, 95, 69); BLU = (107, 156, 240)
BLK = (6, 7, 10); XC = (120, 128, 140); GRID = (42, 47, 55)
F = '/usr/share/fonts/opentype/inter/'
def font(name, px): return ImageFont.truetype(F + name, int(px * S))
DISP = lambda px: font('InterDisplay-Bold.otf', px)
SEMI = lambda px: font('Inter-SemiBold.otf', px)
REG = lambda px: font('Inter-Regular.otf', px)
GLYPH = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 10)
FILES = 'abcdefgh'; N = 8; L = 64
D = json.load(open('data.json'))

def mix(a, b, t): return tuple(round(a[i] + (b[i]-a[i]) * t) for i in range(3))
def smooth(t): t = max(0, min(1, t)); return t*t*(3-2*t)
def nm(s): return FILES[s % N] + str(N - s // N)
def fmt(n): return f'{int(round(n)):,}'
def ctext(d, xy, txt, f, fill, anchor='mm'): d.text((xy[0]*S, xy[1]*S), txt, font=f, fill=fill, anchor=anchor)
def canvas():
    img = Image.new('RGB', (W*S, W*S), BG); return img, ImageDraw.Draw(img)
def done(img): return img.resize((W, W), Image.LANCZOS)
def fade(img, t, dur, fin=.25, fout=.3):
    a = min(1, t/fin, (dur-t)/fout)
    return img if a >= 1 else Image.blend(Image.new('RGB', img.size, BG), img, max(0, a))

def knight(d, cx, cy, r):
    d.ellipse([(cx-r)*S, (cy-r)*S, (cx+r)*S, (cy+r)*S], fill=INK)
    d.text((cx*S, (cy+r*.04)*S), '♞', font=GLYPH.font_variant(size=int(r*1.45*S)), fill=BG, anchor='mm')

def draw_board(d, img, ox, oy, size, path_now, blocks, block_t=None, start=None, path_total=None, kpos=None, dim=0):
    """Draws squares, roadblocks, visited heat, path and knight. Returns the image (path is composited)."""
    c = size / N; T = path_total or (L - len(blocks))
    order = {s: k for k, s in enumerate(path_now)}
    for s in range(L):
        r, q = divmod(s, N); base = LSQ if (r+q) % 2 == 0 else DSQ
        col = mix(base, ACC, .16 + .7*order[s]/max(1, T-1)) if s in order else base
        if dim: col = mix(col, BG, dim)
        x0, y0 = ox+q*c, oy+r*c
        d.rectangle([x0*S, y0*S, (x0+c)*S+1, (y0+c)*S+1], fill=col)
    for i, s in enumerate(blocks):
        p = 1 if block_t is None else smooth((block_t - i*.18) / .3)
        if p <= 0: continue
        r, q = divmod(s, N); cx, cy = ox+(q+.5)*c, oy+(r+.5)*c; h = c/2*(0.6+.4*p)*min(1, p*1.5)
        d.rectangle([(cx-h)*S, (cy-h)*S, (cx+h)*S, (cy+h)*S], fill=BLK)
        m = h*.42; w = max(4, int(c*.07*S))
        d.line([((cx-m)*S, (cy-m)*S), ((cx+m)*S, (cy+m)*S)], fill=XC, width=w)
        d.line([((cx+m)*S, (cy-m)*S), ((cx-m)*S, (cy+m)*S)], fill=XC, width=w)
    if start is not None:
        r0, q0 = divmod(start, N); m = c*.07
        d.rounded_rectangle([(ox+q0*c+m)*S, (oy+r0*c+m)*S, (ox+(q0+1)*c-m)*S, (oy+(r0+1)*c-m)*S], radius=c*.1*S, outline=ACC, width=int(c*.06*S))
    ctr = lambda s: (ox+(s % N+.5)*c, oy+(s//N+.5)*c)
    pts = [ctr(s) for s in path_now]
    if kpos: pts.append(kpos)
    if len(pts) > 1:
        lay = Image.new('RGBA', img.size, (0, 0, 0, 0)); ld = ImageDraw.Draw(lay)
        ld.line([(x*S, y*S) for x, y in pts], fill=INK+(150,), width=max(3, int(c*.05*S)), joint='curve')
        for x, y in pts[:len(path_now)]:
            rr = c*.06; ld.ellipse([(x-rr)*S, (y-rr)*S, (x+rr)*S, (y+rr)*S], fill=INK+(190,))
        img = Image.alpha_composite(img.convert('RGBA'), lay).convert('RGB')
    d = ImageDraw.Draw(img)
    if pts: knight(d, *pts[-1], c*.36)
    return img, d

BX, BY, BS = 140, 170, 800
def header(d, title, cap):
    ctext(d, (BX, 95), title, DISP(60), INK, 'ls'); ctext(d, (BX+BS, 95), cap, REG(26), MUT, 'rs')
def footer(d, left, right=None, rcol=MUT, lcol=INK):
    ctext(d, (BX, 1022), left, SEMI(30), lcol, 'ls')
    if right: ctext(d, (BX+BS, 1022), right, SEMI(30), rcol, 'rs')

# ---------- scenes ----------
def s_title(t, dur):
    img, d = canvas()
    ctext(d, (W/2, 150), 'The Knight’s Tour, part 2', SEMI(32), ACC)
    ctext(d, (W/2, 235), 'What if some roads close?', DISP(78), INK)
    ctext(d, (W/2, 320), 'Visit every open square exactly once,', REG(34), MUT)
    ctext(d, (W/2, 366), 'like a delivery route with closures.', REG(34), MUT)
    blocks = D['hard']['blocks'] + D['imp']['blocks'][:2]
    img, d = draw_board(d, img, W/2-260, 430, 520, [], blocks, block_t=t-.7)
    return done(img)

def s_tour(sc, title, cap, anim, okmsg):
    path = sc['path']; blocks = sc.get('blocks', []); T = len(path)
    def f(t, dur):
        img, d = canvas(); header(d, title, cap)
        fr_ = min(1, t/anim) * (T-1); i = int(fr_); fr = smooth(fr_-i) if i < T-1 else 0
        c = BS/N; ctr = lambda s: (BX+(s % N+.5)*c, BY+(s//N+.5)*c)
        kp = None
        if i < T-1:
            a, b = ctr(path[i]), ctr(path[i+1]); kp = (a[0]+(b[0]-a[0])*fr, a[1]+(b[1]-a[1])*fr)
        img, d = draw_board(d, img, BX, BY, BS, path[:i+1], blocks, block_t=t*2.5+.3 if blocks else None, start=path[0], kpos=kp)
        tried = min(sc['nodes'], round(sc['nodes'] * min(1, t/anim)))
        a = smooth((t-anim)/.3)
        footer(d, f'moves tried: {fmt(tried)}', okmsg if t >= anim else None, mix(BG, ACC, a))
        return done(img)
    return f

def s_hard(anim):
    h = D['hard']; ev = h['ev']; E = len(ev); ratio = h['nodes'] / h['base']
    # precompute stack snapshots cheaply per frame
    def f(t, dur, _cache={'i': 0, 'stack': [h['start']], 'tried': 0, 'bt': 0}):
        cch = _cache
        target = E if t >= anim else int(E * (t/anim)**1.6)
        if target < cch['i']: cch.update(i=0, stack=[h['start']], tried=0, bt=0)
        while cch['i'] < target:
            e = ev[cch['i']]; cch['i'] += 1
            if cch['i'] == 1: continue
            if e >= 0: cch['stack'].append(e); cch['tried'] += 1
            else: cch['stack'].pop(); cch['bt'] += 1
        img, d = canvas(); header(d, f'{len(h["blocks"])} roadblocks', 'a harder layout · start ' + nm(h['start']))
        img, d = draw_board(d, img, BX, BY, BS, cch['stack'], h['blocks'], start=h['start'], path_total=L-len(h['blocks']))
        if t < anim:
            footer(d, f'moves tried: {fmt(cch["tried"])}', f'backtracks: {fmt(cch["bt"])}', MUT)
        else:
            a = smooth((t-anim)/.3)
            footer(d, f'moves tried: {fmt(h["nodes"])}', f'{fmt(ratio)}× more than with none', mix(BG, ACC, a))
        return done(img)
    return f

def s_imp(t, dur):
    im = D['imp']
    img, d = canvas(); header(d, '3 roadblocks', 'all on light squares')
    dim = .55*smooth((t-1.1)/.4)
    img, d = draw_board(d, img, BX, BY, BS, [im['start']], im['blocks'], block_t=t*1.6, start=im['start'], dim=dim)
    a = smooth((t-1.2)/.35)
    if a > 0:
        cx, cy = BX+BS/2, BY+BS*.72; w, h = 330, 100
        d.rounded_rectangle([(cx-w)*S, (cy-h)*S, (cx+w)*S, (cy+h)*S], radius=24*S, fill=mix(BG, (10, 11, 14), a))
        ctext(d, (cx, cy-30), 'No route exists', DISP(64), mix(BG, ACC, a))
        b = smooth((t-1.6)/.35)
        ctext(d, (cx, cy+38), 'A knight alternates colours, so the', REG(26), mix(BG, MUT, b))
        ctext(d, (cx, cy+72), 'two counts must be within one.', REG(26), mix(BG, MUT, b))
    b = smooth((t-1.6)/.35)
    footer(d, f'{im["li"]} light vs {im["dk"]} dark squares open', None, MUT, mix(BG, INK, b))
    return done(img)

def s_chart(t, dur):
    rows = D['exp']; ntot = 25*len(rows)
    img, d = canvas()
    ctext(d, (BX, 120), f'{ntot} random layouts, 8 × 8 board', DISP(52), INK, 'ls')
    ctext(d, (BX, 170), 'Moves tried per search, by number of roadblocks', REG(28), MUT, 'ls')
    # legend
    for k, (lab, col) in enumerate([('Typical search (median)', BLU), ('Slowest 10%', ACC)]):
        x = BX + k*390
        d.rounded_rectangle([x*S, 222*S, (x+30)*S, 228*S], radius=3*S, fill=col)
        ctext(d, (x+42, 236), lab, SEMI(26), INK, 'ls')
    ml, mt, pw, ph = BX+70, 300, BS-70-130, 560
    lo, hi = 1, 6
    X = lambda k: ml + k/8*pw
    Y = lambda v: mt + ph - (math.log10(max(v, 10)) - lo)/(hi-lo)*ph
    for e in range(lo, hi+1):
        y = Y(10**e); d.line([(ml*S, y*S), ((ml+pw)*S, y*S)], fill=GRID, width=2)
        ctext(d, (ml-14, y), {1: '10', 2: '100', 3: '1k', 4: '10k', 5: '100k', 6: '1M'}[e], REG(22), MUT, 'rm')
    for k in range(9): ctext(d, (X(k), mt+ph+30), str(k), REG(22), MUT)
    ctext(d, (ml+pw/2, mt+ph+70), 'roadblocks', REG(22), MUT)
    prog = smooth((t-.4)/2.6) * 8
    lay = Image.new('RGBA', img.size, (0, 0, 0, 0)); ld = ImageDraw.Draw(lay)
    for key, col in [('p90', ACC), ('med', BLU)]:
        pts = []
        for r in rows:
            if r['k'] <= prog: pts.append((X(r['k']), Y(r[key])))
        k0 = int(prog)
        if k0 < 8 and prog > k0:
            a, b = rows[k0], rows[k0+1]; f_ = prog - k0
            pts.append((X(k0)+(X(k0+1)-X(k0))*f_, Y(a[key])+(Y(b[key])-Y(a[key]))*f_))
        if len(pts) > 1: ld.line([(x*S, y*S) for x, y in pts], fill=col+(255,), width=5*S//2, joint='curve')
        for r in rows:
            if r['k'] <= prog:
                x, y = X(r['k']), Y(r[key]); rr = 7
                ld.ellipse([(x-rr-2)*S, (y-rr-2)*S, (x+rr+2)*S, (y+rr+2)*S], fill=BG+(255,))
                ld.ellipse([(x-rr)*S, (y-rr)*S, (x+rr)*S, (y+rr)*S], fill=col+(255,))
    img = Image.alpha_composite(img.convert('RGBA'), lay).convert('RGB'); d = ImageDraw.Draw(img)
    a = smooth((t-3.1)/.4)
    if a > 0:
        last = rows[-1]
        ctext(d, (X(8)+18, Y(last['p90'])), 'search cap', SEMI(22), mix(BG, ACC, a), 'lm')
        ctext(d, (X(8)+18, Y(last['med'])), fmt(last['med']), SEMI(22), mix(BG, BLU, a), 'lm')
        ctext(d, (X(0)+10, Y(rows[0]['med'])-26), '63', SEMI(22), mix(BG, INK, a), 'lm')
    b = smooth((t-3.6)/.4)
    ctext(d, (BX, 1022), 'Each search stops at 1,000,000 moves. 25 layouts per level.', REG(24), mix(BG, MUT, b), 'ls')
    return done(img)

def s_end(t, dur):
    img, d = canvas()
    k2 = D['exp'][2]
    a1, a2, a3 = (smooth((t-x)/.4) for x in (0, .5, 1.3))
    ctext(d, (W/2, 330), 'What the trials showed', SEMI(34), mix(BG, ACC, a1))
    ctext(d, (W/2, 440), 'Most roadblocks', DISP(80), mix(BG, INK, a1))
    ctext(d, (W/2, 535), 'cost almost nothing.', DISP(80), mix(BG, INK, a1))
    ctext(d, (W/2, 650), 'A few blow the search up.', DISP(60), mix(BG, ACC, a2))
    ctext(d, (W/2, 790), 'With just 2 roadblocks, the slowest 10% of searches', REG(32), mix(BG, MUT, a3))
    ctext(d, (W/2, 838), f'went from 63 moves to the 1,000,000-move cap.', REG(32), mix(BG, MUT, a3))
    return done(img)

h = D['hard']
SCENES = [
    (s_title, 3.0),
    (s_tour(D['base'], 'No roadblocks', '8 × 8 · start ' + nm(D['base']['start']), 2.3, 'route found'), 3.1),
    (s_tour(D['easy'], '3 roadblocks', 'same start · ' + nm(D['easy']['start']), 2.5, 'routes right around them'), 3.5),
    (s_hard(4.0), 5.3),
    (s_imp, 3.6),
    (s_chart, 6.0),
    (s_end, 4.2),
]

if __name__ == '__main__':
    os.makedirs('out', exist_ok=True)
    if sys.argv[1:2] == ['stills']:
        for idx, tt in [(0, 2.6), (2, 3.2), (3, 2.5), (3, 4.8), (4, 3.2), (5, 5.5), (6, 3.8)]:
            fn, dur = SCENES[idx]; fade(fn(tt, dur), tt, dur).save(f'out/still_{idx}_{tt}.jpg', quality=92)
        sys.exit()
    files = []
    for n, (fn, dur) in enumerate(SCENES):
        tmp, fin = f'out/s{n}.tmp.mp4', f'out/s{n}.mp4'
        ff = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{W}', '-r', str(FPS), '-i', '-',
                               '-c:v', 'libx264', '-crf', '18', '-preset', 'veryfast', '-pix_fmt', 'yuv420p', tmp], stdin=subprocess.PIPE)
        for k in range(round(dur*FPS)): ff.stdin.write(fade(fn(k/FPS, dur), k/FPS, dur).tobytes())
        ff.stdin.close()
        if ff.wait() == 0: os.replace(tmp, fin); files.append(fin)
        print('scene', n, flush=True)
    with open('out/list.txt', 'w') as fh: fh.writelines(f"file '{os.path.basename(x)}'\n" for x in files)
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'concat', '-safe', '0', '-i', 'out/list.txt', '-c', 'copy', '-movflags', '+faststart', 'out/final.tmp.mp4'], check=True)
    os.replace('out/final.tmp.mp4', 'Knights Tour Roadblocks.mp4'); print('ok')
