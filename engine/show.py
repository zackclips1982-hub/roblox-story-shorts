"""Turns a shot list into frames, and frames into cached video parts."""
import math, os, json, hashlib, subprocess, time, bisect, functools, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
import gfx, cast, sets
from gfx import Renderer, Batch, T
HERE = Path(__file__).resolve().parent
COVER = dict(insert=1.8, face=2.9, close=4.1, mid=5.8, full=8.2, wide=12.5, huge=24.)
MOVES = 'in out left right up down still whip orbit rise shake'.split()
CAPTION = dict(white='#ffffff', pink='#ff7f9c', yellow='#ffd54a', blue='#7cc4ff', green='#8ff0a0', purple='#c9a2ff', orange='#ffad5c')

@functools.lru_cache(2048)
def caption(w, word, col):
    s = int(w*.0815); f = sets.font(s)
    while f.getlength(word) > w*.86: s -= 2; f = sets.font(s)
    e = max(2, round(w*.0085)); W, H = int(f.getlength(word))+e*8, int(s*1.7)
    sh = Image.new('L', (W, H)); ImageDraw.Draw(sh).text((W/2, H/2+e*.7), word, font=f, fill=255, anchor='mm', stroke_width=e, stroke_fill=255)
    im = Image.new('RGBA', (W, H)); ImageDraw.Draw(im).text((W/2, H/2), word, font=f, fill=CAPTION[col], anchor='mm', stroke_width=e, stroke_fill='#0c090a')
    a = np.asarray(im).astype('f4'); al = a[..., 3:]/255; s2 = np.asarray(sh)[..., None].astype('f4')/255*.55
    return a[..., :3]*al, (1-al)*(1-s2)

class Show:
    """shots: dicts with t (start seconds). words: [start, end, word, colour]."""
    def __init__(self, shots, words, end, w=1080, h=1920, fps=60, cast_extra=None, samples=4):
        self.shots, self.words, self.end, self.fps = shots, words, end, fps
        self.R = Renderer(w, h, samples); self.cast = cast.load_cast(cast_extra); self.st = [s['t'] for s in shots]; self.wt = [x[0] for x in words]; self.made = set()
    def set_for(self, s):
        L = s.get('light') or sets.DEFAULT_LIGHT.get(s['set'], 'day'); lit = L in ('night', 'horror', 'bedtime', 'sunset'); key = f"{s['set']}{lit}"
        if key not in self.made:
            b = Batch(); k = sets.Kit(self.R, b); fn = sets.SETS[s['set']]
            fn(k, lit) if 'lit' in fn.__code__.co_varnames[:fn.__code__.co_argcount] else fn(k)
            self.R.bake(key, b); self.made.add(key)
        return key, L
    def frame(self, t):
        i = max(0, bisect.bisect_right(self.st, t)-1); s = self.shots[i]; t1 = self.st[i+1] if i+1 < len(self.shots) else self.end
        dur = max(.05, t1-s['t']); lt = t-s['t']; u = min(1, lt/dur); key, L = self.set_for(s); env = dict(sets.LIGHTS[L]); b = Batch(); K = sets.Kit(self.R, b)
        wi = bisect.bisect_right(self.wt, t)-1; speaking = wi >= 0 and t < self.words[wi][1]
        info = []
        for n, a in enumerate(s.get('cast', [])):
            a = dict(zip(('who', 'pos', 'yaw', 'pose', 'face'), a))|(a[5] if len(a) > 5 else {}) if isinstance(a, list) else a
            p = np.array(a.get('pos', (0, 0, 0)), 'f8'); yaw = math.radians(a.get('yaw', 0))
            if 'to' in a:
                q = np.array(a['to'], 'f8'); e = u if a.get('linear', 1) else cast.ease(u)
                if 'yaw' not in a or a['yaw'] is None: yaw = math.atan2(q[0]-p[0], q[2]-p[2])
                p = p+(q-p)*e
            spec = dict(self.cast[a['who']]); spec.update(a.get('wear', {})); face = a.get('face', 'neutral'); ps = a.get('pose', 'idle')
            if 'then' in a and u > a.get('when', .5): face, ps = a['then'][0], (a['then'][1] if len(a['then']) > 1 else ps)
            if 'neck' in a: nk = a['neck']; spec['neck'] = nk if not isinstance(nk, list) else nk[0]+(nk[1]-nk[0])*cast.ease(u)
            sc = a.get('scale', 1.); sc = sc if not isinstance(sc, list) else sc[0]+(sc[1]-sc[0])*cast.ease(u)
            H, hands, hip = cast.actor(self.R, b, spec, p, yaw, ps, face, t, lt, bool(a.get('talk')) and speaking, k=n*1.9+len(a['who']), scale=sc, tall=a.get('tall', 1.))
            info.append((H[:3, 3], yaw, sc, hands, p, H))
        for o in s.get('props', []):
            o = dict(zip(('name', 'pos', 'yaw'), o))|(o[3] if len(o) > 3 else {}) if isinstance(o, list) else o
            y = math.radians(o.get('yaw', 0)); sc = o.get('scale', 1.); S = np.diag([sc, sc, sc, 1.])
            if 'hand' in o:
                j, side = o['hand'] if isinstance(o['hand'], list) else (o['hand'], 'ra'); I2 = info[j]
                if side == 'both': c = (I2[3]['la'][:3, 3]+I2[3]['ra'][:3, 3])/2
                else: c = I2[3][side][:3, 3]
                off = np.array(o.get('pos') or (0, 0, 0), 'f8'); ry = I2[1]; f = np.array([math.sin(ry), 0, math.cos(ry)]); r = np.array([f[2], 0, -f[0]]); c = c+r*off[0]+np.array([0, off[1], 0])+f*(off[2]+.5*I2[2])
                M = T(*c, math.radians(o.get('pitch', 0)), ry+y, math.radians(o.get('roll', 0)))@S
            else:
                p = np.array(o['pos'], 'f8')
                if 'to' in o: p = p+(np.array(o['to'], 'f8')-p)*(cast.ease(u) if o.get('ease') else u)
                if o.get('drop'): p[1] += max(0, o['drop']*(1-(lt/.35)**2))
                if o.get('hop'): p[1] += o['hop']*abs(math.sin(t*8))
                M = T(*p, math.radians(o.get('pitch', 0)), y+math.radians(o.get('turn', 0))*lt, math.radians(o.get('roll', 0)))@S
            sets.prop(K, o['name'], M, t, lt, o)
        c = s.get('cam', {}); c = dict(shot=c) if isinstance(c, str) else c; on = c.get('on', 0 if info else [0, 2.5, 0]); size = c.get('shot', 'mid'); cover = c.get('cover', COVER[size]); fov = c.get('fov', 38 if cover < 9 else 46)
        if isinstance(on, (int, str)) and not isinstance(on, bool) or (isinstance(on, list) and len(on) == 2):
            js = on if isinstance(on, list) else [on]; hs = [info[int(j)] for j in js]; sc = max(h[2] for h in hs); at = np.mean([h[0] for h in hs], 0); yaw = hs[0][1] if len(hs) == 1 else 0.; cover = cover*(sc if len(hs) == 1 else 1)
            at[1] -= dict(insert=.0, face=.30, close=.75, mid=1.45, full=2.3, wide=2.4, huge=2.)[size]*sc
            if len(hs) > 1: cover = max(cover*sc**.5, max(abs(hs[0][0]-hs[1][0])[[0, 2]])*2.45+3.2*sc); at[1] += .5*abs(hs[0][0]-hs[1][0])[1]
        else: at = np.array(on, 'f8'); yaw = 0.
        at = at+np.array(c.get('shift', (0, 0, 0)), 'f8'); yaw += math.radians(c.get('yaw', 12)); pit = math.radians(c.get('pitch', 4)); d = cover/(2*math.tan(math.radians(fov)/2)); mv = c.get('move', 'in'); g = c.get('amount', 1.)*1.6; roll = math.radians(c.get('roll', 0)); e = u-.5
        if mv == 'in': d *= 1-.10*g*u
        elif mv == 'out': d *= .92+.12*g*u
        elif mv in ('left', 'right'): q = e*.10*cover*g*(1 if mv == 'right' else -1); at = at+np.array([math.cos(yaw), 0, -math.sin(yaw)])*q
        elif mv in ('up', 'down'): at[1] += e*.16*cover*g*(1 if mv == 'up' else -1)
        elif mv == 'rise': pit += e*.35*g
        elif mv == 'orbit': yaw += e*.45*g; d *= 1-.05*u
        elif mv == 'whip': q = 1-cast.ease(lt/.22); yaw += q*.9*g; d *= 1-.05*u
        elif mv == 'shake': at = at+.035*cover*np.array([math.sin(t*61), math.sin(t*53), 0])*max(0, 1-lt/.6)*g
        elif mv != 'still': raise ValueError(f'unknown camera move "{mv}"')
        if mv in ('in', 'out', 'orbit') and i and lt < .16: d *= 1+.05*(1-lt/.16)**2
        fx = s.get('fx', []); fx = [fx] if isinstance(fx, str) else fx
        yaw += .006*math.sin(t*1.1); pit += .005*math.sin(t*1.45)
        if 'shake' in fx: q = max(0, 1-lt/.45); at = at+cover*.03*q*np.array([math.sin(t*71), math.sin(t*57), 0])
        eye = at+d*np.array([math.sin(yaw)*math.cos(pit), math.sin(pit), math.cos(yaw)*math.cos(pit)]); B = sets.BOUNDS.get(s['set'])
        eye[1] = max(eye[1], .25)
        if B: eye[0] = np.clip(eye[0], -B[0], B[0]); eye[1] = min(eye[1], B[1]); eye[2] = np.clip(eye[2], B[2], B[3])
        near = s.get('near', .4)*d; dn = math.asin(max(-1, min(1, (eye[1]-at[1])/max(d, .1))))+math.radians(fov)/2
        if dn > .02: near = min(near, .93*eye[1]/math.sin(dn)*math.cos(math.radians(fov)/2))
        lamps = list(sets.LAMPS.get((s['set'], L), []))+list(sets.LAMPS.get((s['set'], '*'), [])); lamps = [(tuple(l[0]), l[1], tuple(l[2])) for l in s.get('lamps', [])]+lamps; env['lamps'] = lamps
        env['reach'] = 7 if cover < 6 else 12
        if 'flicker' in fx and math.sin(t*31)+math.sin(t*47) > .55: env['key'] = tuple(x*.25 for x in env['key']); env['sky'] = tuple(x*.35 for x in env['sky'])
        for f in fx:
            if f not in ('flicker', 'shake', 'flash'): sets.effect(K, f, t, lt, s.get('fxat', tuple(at)))
        self.info = info; self.subj = [int(j) for j in (on if isinstance(on, list) else [on])] if info and not (isinstance(on, list) and len(on) == 3) else []
        foc = float(np.linalg.norm((np.mean([info[int(j)][0] for j in (on if isinstance(on, list) else [on])], 0) if info and not (isinstance(on, list) and len(on) == 3) else at)-eye))
        self.R.draw(key, b, dict(eye=eye, at=at, fov=fov, roll=roll, focus=foc, near=near, dof=s.get('dof', 1.5 if cover < 6 else .7)), env, t, flash=max(0, .8*(1-lt/.18)) if 'flash' in fx else 0.)
        return wi if speaking or (wi >= 0 and t-self.words[wi][1] < .12) else -1
    def paint(self, im, wi):
        """im is upright RGB. One word at a time, 67 % down the picture."""
        if wi < 0: return
        x = self.words[wi]; word = x[2].strip('.,!?;:"“”()—-…') + ('?' if x[2].endswith('?') else '!' if x[2].endswith('!') else '')
        if not word.strip('?!'): return
        rgb, k = caption(im.shape[1], word, x[3] if len(x) > 3 else 'white'); h, w = rgb.shape[:2]; y = int(im.shape[0]*.678)-h//2; q = (im.shape[1]-w)//2
        p = im[y:y+h, q:q+w]; p[:] = np.minimum(255, p*k+rgb)

def encoder(prefer=None, every=False):
    """First H.264 encoder that really works on this machine (every=True: all that work)."""
    good = []
    opts = dict(h264_nvenc=['-preset', 'p5', '-rc', 'vbr', '-cq', '19', '-b:v', '0'], h264_qsv=['-preset', 'medium', '-global_quality', '19', '-look_ahead', '0'], h264_amf=['-quality', 'quality', '-rc', 'cqp', '-qp_i', '18', '-qp_p', '20'], h264_videotoolbox=['-q:v', '70', '-allow_sw', '0'], libx264=['-preset', 'veryfast', '-crf', '17', '-threads', '4'])
    for n in ([prefer] if prefer else [])+list(opts):
        r = subprocess.run(['ffmpeg', '-v', 'error', '-f', 'lavfi', '-i', 'color=red:s=1080x1920:r=60:d=0.1', '-c:v', n, *opts[n], '-pix_fmt', 'nv12' if n == 'h264_qsv' else 'yuv420p', '-f', 'null', '-'], capture_output=True)
        if r.returncode == 0:
            if not every: return n, opts[n]
            good.append((n, opts[n]))
    if good: return good
    raise RuntimeError('no working H.264 encoder')

def engine_key(): return hashlib.sha256(b''.join((HERE/f).read_bytes() for f in ('gfx.py', 'cast.py', 'sets.py', 'show.py'))+(HERE.parent/'presets/cast.json').read_bytes()).hexdigest()

def render(show, folder, enc, first=0, last=None, log=print):
    """One cached file per shot: editing a shot re-renders only that shot. A crash resumes at the last finished shot."""
    folder = Path(folder); folder.mkdir(parents=True, exist_ok=True); fps = show.fps; N = round(show.end*fps); last = N if last is None else min(last, N); R = show.R; ek = engine_key(); files = []; made = 0; t0 = time.time()
    edges = [round(s['t']*fps) for s in show.shots]+[N]; edges[0] = 0
    for i, s in enumerate(show.shots):
        a, b = edges[i], edges[i+1]
        if b <= a or b <= first or a >= last: continue
        ws = [x for x in show.words if x[1] > a/fps-.2 and x[0] < b/fps]
        k = hashlib.sha256(json.dumps([ek, s, ws, a, b, fps, R.w, R.h, enc, {q: show.cast[q] for q in sorted({(c[0] if isinstance(c, list) else c['who']) for c in s.get('cast', [])})}], sort_keys=True).encode()).hexdigest()[:16]
        f = folder/f'{i:03d}-{k}.mp4'; files.append(f)
        if f.exists(): continue
        for old in folder.glob(f'{i:03d}-*.mp4'): old.unlink()
        tmp = f.with_suffix('.part'); pf = 'nv12' if enc[0] == 'h264_qsv' else 'yuv420p'
        p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{R.w}x{R.h}', '-r', str(fps), '-i', '-', '-vf', f'scale=out_color_matrix=bt709:out_range=tv,format={pf}', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-c:v', enc[0], *enc[1], '-g', str(fps*2), '-f', 'mp4', str(tmp)], stdin=subprocess.PIPE)
        q = []
        def out(d):
            im = np.frombuffer(d, 'u1').reshape(R.h, R.w, 3)[::-1].copy(); show.paint(im, q.pop(0)); p.stdin.write(im)
        try:
            for n in range(a, b):
                q.append(show.frame(n/fps)); d = R.push()
                if d is not None: out(d)
            while R.queue: out(R.pop())
        finally: p.stdin.close(); rc = p.wait()
        if rc: raise RuntimeError(f'encoding shot {i} failed')
        os.replace(tmp, f); made += b-a
        if i % 10 == 9 or i == len(show.shots)-1: log(f'shot {i+1}/{len(show.shots)}  {made} frames  {made/(time.time()-t0):.1f} fps', flush=True)
    return files, made, time.time()-t0
