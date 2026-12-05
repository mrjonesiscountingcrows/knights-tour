import random, subprocess, sys, os, math
from PIL import Image, ImageDraw, ImageFont

W = 1080; S = 2; FPS = 30
BG = (17, 19, 22); INK = (236, 234, 230); MUT = (150, 157, 168)
LSQ = (46, 52, 61); DSQ = (30, 35, 42); ACC = (255, 95, 69)
F = '/usr/share/fonts/opentype/inter/'
def font(name, px): return ImageFont.truetype(F + name, px * S)
DISP = lambda px: font('InterDisplay-Bold.otf', px)
SEMI = lambda px: font('Inter-SemiBold.otf', px)
REG = lambda px: font('Inter-Regular.otf', px)
GLYPH = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 10)
FILES = 'abcdefghijkl'
K = [(-2,-1),(-2,1),(-1,-2),(-1,2),(1,-2),(1,2),(2,-1),(2,1)]

def mix(a, b, t): return tuple(round(a[i] + (b[i]-a[i]) * t) for i in range(3))

def neighbours(N):
    return [[(s//N+a)*N + s%N+b for a,b in K if 0<=s//N+a<N and 0<=s%N+b<N] for s in range(N*N)]

def solve(N, start, closed, limit=2_000_000):
    L = N*N; nb = neighbours(N); ctr = (N-1)/2
    dist = lambda s: (s//N-ctr)**2 + (s%N-ctr)**2
    vis = [0]*L; vis[start] = 1; path = [start]; nodes = 0
    def order(s):
        a = [x for x in nb[s] if not vis[x]]
        return sorted(a, key=lambda x: (sum(1 for y in nb[x] if not vis[y]), -dist(x)))
    cand = [order(start)]; ix = [0]
    while True:
        if len(path) == L:
            if not closed or start in nb[path[-1]]: return path
        elif not (closed and 1 < len(path) < L-1 and all(vis[y] for y in nb[start])):
            top = cand[-1]; i = ix[-1]
            if i < len(top):
                ix[-1] += 1; x = top[i]
                if vis[x]: continue
                vis[x] = 1; path.append(x); cand.append(order(x)); ix.append(0); nodes += 1
                if nodes > limit: return None
                continue
        if len(path) == 1: return None
        s = path.pop(); vis[s] = 0; cand.pop(); ix.pop()

def tour(N, closed, rng):
    while True:
        st = rng.randrange(N*N)
        if N % 2 and (st//N + st%N) % 2: continue
        p = solve(N, st, closed)
        if p: return p

def name(N, s): return FILES[s%N] + str(N - s//N)

def ctext(d, xy, txt, f, fill, anchor='mm'): d.text((xy[0]*S, xy[1]*S), txt, font=f, fill=fill, anchor=anchor)

def knight(d, cx, cy, r):
    d.ellipse([(cx-r)*S, (cy-r)*S, (cx+r)*S, (cy+r)*S], fill=INK)
    g = GLYPH.font_variant(size=int(r*1.45*S))
    d.text((cx*S, (cy+r*0.04)*S), '♞', font=g, fill=BG, anchor='mm')

def smooth(t): t = max(0, min(1, t)); return t*t*(3-2*t)

def fade(img, t, dur, fin=.25, fout=.3):
    a = min(1, t/fin, (dur-t)/fout)
    return img if a >= 1 else Image.blend(Image.new('RGB', img.size, BG), img, max(0, a))

# ---------- board scene ----------
BX, BY, BS = 140, 170, 800

def board_frame(N, path, closed, t, anim, dur, caption):
    L = N*N; c = BS/N
    img = Image.new('RGB', (W*S, W*S), BG); d = ImageDraw.Draw(img)
    f = min(1, t/anim) * (L-1)
    i = int(f); fr = smooth(f - i) if i < L-1 else 0
    done = t >= anim
    order = {s: k for k, s in enumerate(path[:i+1])}
    # header
    ctext(d, (BX, 95), f'{N} × {N}', DISP(64), INK, 'ls')
    ctext(d, (BX+BS, 95), caption, REG(26), MUT, 'rs')
    # squares
    for s in range(L):
        r, q = divmod(s, N)
        base = LSQ if (r+q) % 2 == 0 else DSQ
        if s in order:
            k = order[s]/(L-1); col = mix(base, ACC, .16 + .7*k)
        else: col = base
        x0, y0 = BX + q*c, BY + r*c
        d.rectangle([x0*S, y0*S, (x0+c)*S+1, (y0+c)*S+1], fill=col)
    # start marker
    r0, q0 = divmod(path[0], N); m = c*.07
    d.rounded_rectangle([(BX+q0*c+m)*S, (BY+r0*c+m)*S, (BX+(q0+1)*c-m)*S, (BY+(r0+1)*c-m)*S], radius=c*.1*S, outline=ACC, width=max(4, int(c*.06*S)))
    # path layer
    lay = Image.new('RGBA', img.size, (0,0,0,0)); ld = ImageDraw.Draw(lay)
    ctr = lambda s: (BX + (s%N+.5)*c, BY + (s//N+.5)*c)
    pts = [ctr(s) for s in path[:i+1]]
    if i < L-1:
        a, b = ctr(path[i]), ctr(path[i+1]); kx, ky = a[0]+(b[0]-a[0])*fr, a[1]+(b[1]-a[1])*fr
        pts.append((kx, ky))
    else: kx, ky = pts[-1]
    lw = max(3, int(c*.055*S))
    if len(pts) > 1: ld.line([(x*S, y*S) for x, y in pts], fill=INK+(150,), width=lw, joint='curve')
    for x, y in pts[:-1]:
        rr = c*.06; ld.ellipse([(x-rr)*S, (y-rr)*S, (x+rr)*S, (y+rr)*S], fill=INK+(190,))
    if closed and done:
        ca = smooth((t-anim)/.35)
        a, b = ctr(path[-1]), ctr(path[0])
        ex, ey = a[0]+(b[0]-a[0])*ca, a[1]+(b[1]-a[1])*ca
        ld.line([(a[0]*S, a[1]*S), (ex*S, ey*S)], fill=ACC+(255,), width=int(lw*1.6))
    img = Image.alpha_composite(img.convert('RGBA'), lay).convert('RGB'); d = ImageDraw.Draw(img)
    knight(d, kx, ky, c*.36)
    # footer
    shown = min(L, i+1 + (1 if fr > .5 else 0))
    ctext(d, (BX, 1022), f'move {shown} of {L}', SEMI(30), INK, 'ls')
    if done:
        msg = 'closed tour: it loops back' if closed else 'every square, exactly once'
        a = smooth((t-anim)/.3)
        ctext(d, (BX+BS, 1022), msg, SEMI(30), mix(BG, ACC, a), 'rs')
    return img.resize((W, W), Image.LANCZOS)

# ---------- title & end ----------
def title_frame(t, dur):
    img = Image.new('RGB', (W*S, W*S), BG); d = ImageDraw.Draw(img)
    ctext(d, (W/2, 200), "The Knight’s Tour", DISP(92), INK)
    ctext(d, (W/2, 290), 'Can a knight visit every square', REG(36), MUT)
    ctext(d, (W/2, 340), 'of a chessboard exactly once?', REG(36), MUT)
    N, c = 5, 96; ox, oy = W/2 - 2.5*c, 420
    for s in range(25):
        r, q = divmod(s, N)
        d.rectangle([(ox+q*c)*S, (oy+r*c)*S, (ox+(q+1)*c)*S, (oy+(r+1)*c)*S], fill=LSQ if (r+q) % 2 == 0 else DSQ)
    cx, cy = ox+2.5*c, oy+2.5*c
    for k, (a, b) in enumerate([(-2,-1),(-1,-2),(1,-2),(2,-1),(2,1),(1,2),(-1,2),(-2,1)]):
        p = smooth((t - .5 - k*.13)/.25)
        if p <= 0: continue
        x, y = cx + b*c, cy + a*c; rr = c*.2*p
        d.ellipse([(x-rr)*S, (y-rr)*S, (x+rr)*S, (y+rr)*S], outline=ACC, width=8)
    knight(d, cx, cy, c*.38)
    a = smooth((t-1.6)/.4)
    ctext(d, (W/2, 970), 'It moves in an L — 8 possible jumps', SEMI(32), mix(BG, INK, a))
    return img.resize((W, W), Image.LANCZOS)

def end_frame(t, dur):
    img = Image.new('RGB', (W*S, W*S), BG); d = ImageDraw.Draw(img)
    a1, a2, a3 = (smooth((t-x)/.4) for x in (0, .6, 1.4))
    ctext(d, (W/2, 300), 'The trick, from 1823:', SEMI(36), mix(BG, ACC, a1))
    for k, ln in enumerate(['Always jump to the square', 'with the fewest', 'onward moves.']):
        ctext(d, (W/2, 410 + k*92), ln, DISP(76), mix(BG, INK, a1))
    ctext(d, (W/2, 720), 'Warnsdorff’s rule. One line of logic,', REG(34), mix(BG, MUT, a2))
    ctext(d, (W/2, 768), 'take forever into one that finishes in a blink.', REG(34), mix(BG, MUT, a2))
    ctext(d, (W/2, 880), 'An 8 × 8 board has over 13 trillion closed tours.', SEMI(32), mix(BG, INK, a3))
    return img.resize((W, W), Image.LANCZOS)

# ---------- plan ----------
rng = random.Random(int(os.environ.get('SEED', '11')))
scenes = [('title', None, 2.8)]
for N, closed, anim, hold in [(5,0,2.0,.7),(6,0,2.4,.7),(8,0,3.2,.8),(8,1,3.2,1.1),(10,0,3.2,.8),(12,1,3.8,1.2)]:
    p = tour(N, closed, rng)
    sq = f'{N*N} squares · start {name(N, p[0])}'
    scenes.append(('board', (N, p, closed, anim, sq), anim + hold))
scenes.append(('end', None, 4.0))

def frame(kind, args, t, dur):
    if kind == 'title': im = title_frame(t, dur)
    elif kind == 'end': im = end_frame(t, dur)
    else:
        N, p, closed, anim, sq = args; im = board_frame(N, p, closed, t, anim, dur, sq)
    return fade(im, t, dur)

if __name__ == '__main__':
    out = 'out'; os.makedirs(out, exist_ok=True)
    if sys.argv[1:2] == ['stills']:
        for idx, tt in [(0, 2.6), (3, 2.0), (4, 4.0), (6, 2.5), (6, 4.7), (7, 3.5)]:
            k, a, dur = scenes[idx]; frame(k, a, tt, dur).save(f'{out}/still_{idx}_{tt}.jpg', quality=92)
        sys.exit()
    files = []
    only = [int(x) for x in sys.argv[2:]] if sys.argv[1:2] == ['only'] else None
    for n, (k, a, dur) in enumerate(scenes):
        fin = f'{out}/s{n}.mp4'
        if only is not None and n not in only: files.append(fin); continue
        tmp, fin = f'{out}/s{n}.tmp.mp4', f'{out}/s{n}.mp4'
        ff = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{W}', '-r', str(FPS), '-i', '-',
                               '-c:v', 'libx264', '-crf', '18', '-preset', 'veryfast', '-pix_fmt', 'yuv420p', '-r', str(FPS), tmp], stdin=subprocess.PIPE)
        for f_ in range(round(dur*FPS)): ff.stdin.write(frame(k, a, f_/FPS, dur).tobytes())
        ff.stdin.close()
        if ff.wait() == 0: os.replace(tmp, fin); files.append(fin)
        print('scene', n, 'done', flush=True)
    with open(f'{out}/list.txt', 'w') as fh: fh.writelines(f"file '{os.path.basename(x)}'\n" for x in files)
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'concat', '-safe', '0', '-i', f'{out}/list.txt', '-c', 'copy', '-movflags', '+faststart', f'{out}/final.tmp.mp4'], check=True)
    os.replace(f'{out}/final.tmp.mp4', 'Knights Tour.mp4'); print('ok')
