"""Roblox Story Shorts: story JSON in, finished vertical video out. Every step is cached; run the same command again to resume.
  run.py doctor                 check the installation (setup.py repairs it)
  run.py benchmark              test this computer and remember the fastest reliable settings
  run.py selftest               make and check a tiny video
  run.py update                 install the newest published version (--check only looks)
  run.py idea [n]               fresh story ingredients that were not used before
  run.py check  STORY.json      validate, voice, fix blocked cameras, contact sheet (about a minute)
  run.py make   STORY.json      everything: check, render, sound, quality control
Options: --out DIR  --fps N  --width N"""
import sys, os, json, time, argparse, subprocess, hashlib, random, re, shutil
from pathlib import Path
SKILL = Path(__file__).resolve().parent; sys.path.insert(0, str(SKILL/'engine'))
DATA = Path(os.environ.get('RSS_DATA') or Path.home()/'.roblox-story-shorts')
HIST = DATA/'history.json'; CONF = DATA/'config.json'
CFG = json.loads(CONF.read_text('utf8')) if CONF.exists() else {}
os.environ['PATH'] = os.pathsep.join(CFG.get('path', [])+[os.environ.get('PATH', '')]+([] if os.name == 'nt' else ['/opt/homebrew/bin', '/usr/local/bin']))

def history(): return json.loads(HIST.read_text('utf8')) if HIST.exists() else []

def ideas(n):
    P = json.loads((SKILL/'presets/ideas.json').read_text('utf8')); used = {tuple(h.get('seed', [])) for h in history()}; out = []; r = random.Random()
    while len(out) < n:
        s = [r.choice(P[k]) for k in ('rule', 'narrator', 'wound', 'twist', 'ending')]
        if tuple(s) not in used: out.append(s)
    for i, s in enumerate(out): print(f'{i+1}. RULE: {s[0]} | NARRATOR: {s[1]} | WOUND: {s[2]} | TWIST: {s[3]} | ENDING: {s[4]}')
    print('USED TITLES:', '; '.join(h['title'] for h in history()[-40:]) or 'none')

def load(path):
    import sets, cast, show, sound
    raw = re.sub(r'([\[,:]\s*-?)\.(\d)', r'\g<1>0.\2', Path(path).read_text('utf-8-sig'))
    try: S = json.loads(raw)
    except json.JSONDecodeError as e: sys.exit(f'STORY HAS ERRORS\nJSON line {e.lineno}, column {e.colno}: {e.msg}: ...{raw[max(0, e.pos-50):e.pos+20]!r}')
    bad = []; C = cast.load_cast(S.get('cast')); prev = {}
    if not S.get('title'): bad.append('title is missing')
    for i, l in enumerate(S['lines']):
        n = l['say'].count('|')+1; q = l.get('shots', [])
        if n != len(q): bad.append(f'line {i}: {n} parts (split by |) but {len(q)} shots')
        if l.get('by') and l['by'] not in C: bad.append(f'line {i}: unknown speaker {l["by"]}')
        if l.get('mood') and l['mood'] not in list(sound.MOODS)+['none']: bad.append(f'line {i}: unknown mood {l["mood"]}')
        for j, s in enumerate(q):
            w = f'line {i} shot {j}: '
            named = 'set' in s
            for k in ('set', 'light'):
                if k in s: prev[k] = s[k];
                elif k in prev and not (k == 'light' and named): s[k] = prev[k]
            if named and 'light' not in s: prev.pop('light', None)
            if s.get('set') not in sets.SETS: bad.append(w+f'unknown set {s.get("set")}')
            if s.get('light') and s['light'] not in sets.LIGHTS: bad.append(w+f'unknown light {s["light"]}')
            for a in s.get('cast', []):
                a = a if isinstance(a, list) else [a.get('who'), a.get('pos'), 0, a.get('pose', 'idle'), a.get('face', 'neutral')]
                if a[0] not in C: bad.append(w+f'unknown character {a[0]}')
                if len(a) > 4 and a[4] not in cast.EXPR: bad.append(w+f'unknown face {a[4]}')
                if len(a) > 3:
                    try: cast.pose(a[3], 0, 0, 0)
                    except ValueError as e: bad.append(w+str(e))
            for o in s.get('props', []):
                o = o if isinstance(o, list) else [o.get('name')]
                if o[0] not in sets.PROPS: bad.append(w+f'unknown prop {o[0]}')
            for f in ([s['fx']] if isinstance(s.get('fx'), str) else s.get('fx', [])):
                if f not in sets.EFFECTS: bad.append(w+f'unknown fx {f}')
            for f in ([s['sfx']] if isinstance(s.get('sfx'), str) else s.get('sfx', [])):
                if (f if isinstance(f, str) else f[0]) not in sound.FX: bad.append(w+f'unknown sfx {f}')
            c = s.get('cam', {}); c = dict(shot=c) if isinstance(c, str) else c
            if c.get('shot', 'mid') not in show.COVER: bad.append(w+f'unknown cam shot {c["shot"]}')
            if c.get('move', 'in') not in show.MOVES: bad.append(w+f'unknown cam move {c["move"]}')
    if bad: print('\n'.join(bad)); sys.exit('STORY HAS ERRORS')
    return S

def timeline(S, work):
    import voice
    text = [re.sub(r'\s+', ' ', l['say'].replace('|', ' ')).strip() for l in S['lines']]
    audio, at, words, hits = voice.narrate([[t, l.get('pause')] for t, l in zip(text, S['lines'])], DATA/'voice-cache')
    shots, ev, moods, W = [], [], [], []; tint = {}
    for l in S['lines']:
        if l.get('by') and l.get('color'): tint.setdefault(l['by'], l['color'])
    for l in S['lines']:
        if l.get('by') and l['by'] not in tint: tint[l['by']] = next((c for c in ('pink', 'blue', 'yellow', 'green', 'purple', 'orange') if c not in tint.values()), 'pink')
    for i, l in enumerate(S['lines']):
        w = [x for x in words if x[3] == i]; col = l.get('color') or tint.get(l.get('by'), 'white'); k = 0
        W += [[a, b, t, col] for a, b, t, _ in w]
        if l.get('mood'): moods.append([max(0, at[i]-.1) if moods else 0., l['mood']])
        for part, s in zip(l['say'].split('|'), l['shots']):
            s = json.loads(json.dumps(s)); t = 0. if not shots else max(shots[-1]['t']+.3, (w[k][0] if k else at[i])-.05); s['t'] = round(t, 3); k = min(len(w)-1, k+len(part.split()))
            if l.get('by'):
                for q, a in enumerate(s.get('cast', [])):
                    if (a[0] if isinstance(a, list) else a['who']) == l['by']:
                        if isinstance(a, list): a += [0, 'idle', 'neutral'][len(a)-2:] if len(a) < 5 else []; s['cast'][q] = a[:5]+[{'talk': True, **(a[5] if len(a) > 5 else {})}]
                        else: a.setdefault('talk', True)
            for f in ([s['sfx']] if isinstance(s.get('sfx'), str) else s.get('sfx', [])): ev.append([t+(f[1] if not isinstance(f, str) and len(f) > 1 else 0), f if isinstance(f, str) else f[0], f[2] if not isinstance(f, str) and len(f) > 2 else 1.])
            c = s.get('cam');
            if isinstance(c, dict) and c.get('move') == 'whip' and not s.get('sfx'): ev.append([t, 'whoosh', .7])
            shots.append(s)
    return audio, words, W, shots, ev, moods or [[0., S.get('mood', 'warm')]], hits

def benchmark():
    """Renders the same shot with every encoder that works and keeps the fastest. Picture quality settings never change."""
    import show, tempfile
    shots = [dict(t=0., set='street', light='day', cam=dict(shot='full', yaw=10), cast=[['kid', [0, 0, 0], 0, 'wave', 'smile'], ['girl', [2.8, 0, -1], -10, 'idle', 'happy'], ['mayor', [-2.8, 0, -1], 10, 'talk', 'smile']]), dict(t=.4, set='street', light='night', cam=dict(shot='close', yaw=-12), cast=[['kid', [0, 0, 0], 0, 'run', 'scared']])]
    V = show.Show(shots, [[0., .8, 'benchmark', 'white']], .8, 1080, 1920, 60); t = time.time(); V.frame(0); V.R.still(); V.frame(.5); V.R.still(); one = (time.time()-t)/2; speed = {}
    soft = any(k in V.R.name.lower() for k in ('llvmpipe', 'softpipe', 'swiftshader', 'software', 'basic render'))
    E = show.encoder(every=True)
    if soft: speed = {E[-1][0]: 1/max(one, .001)}
    else:
        for e in E:
            with tempfile.TemporaryDirectory() as d:
                try: _, made, sec = show.render(V, d, e, log=lambda *a, **k: 0); speed[e[0]] = made/sec
                except (RuntimeError, OSError): pass
    best = max(speed, key=lambda k: speed[k]*(1 if k == 'libx264' else 1.15));  # near a tie the graphics chip encodes, the processor stays free
    fps = 60 if speed[best] >= 5 else 30
    CFG.update(gpu=V.R.name, software_rendering=soft, encoder=best, fps=fps, render_fps=round(speed[best], 1), encoders={k: round(v, 1) for k, v in speed.items()}); DATA.mkdir(parents=True, exist_ok=True); CONF.write_text(json.dumps(CFG, indent=1), 'utf8')
    print(f'      {V.R.name}: ' + ', '.join(f'{k} {v:.1f} frames/s' for k, v in speed.items()) + f'\n      chosen: {best}, 1080x1920, {fps} fps; an 80 s video renders in about {80*fps/speed[best]/60:.0f} min', flush=True)
    if soft: print('      WARNING: no graphics chip is used here, rendering will be very slow. Install a graphics driver if this computer has one.')

def update(check):
    """Newest GitHub release: download, unpack, run its own setup.py. Videos, history and models stay."""
    import urllib.request, zipfile, io, ssl
    try: import certifi; ctx = ssl.create_default_context(cafile=certifi.where())
    except ImportError: ctx = None
    ask = lambda u: urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'roblox-story-shorts'}), context=ctx, timeout=60)
    I = json.loads((SKILL/'version.json').read_text('utf8')); num = lambda v: [int(x) for x in re.findall(r'\d+', v)]
    try:
        with ask(f'https://github.com/{I["repo"]}/releases/latest') as p: tag = p.geturl().rsplit('/', 1)[-1]  # the page forwards to the newest version
    except OSError as e: sys.exit(f'UPDATE FAILED: GitHub could not be reached ({e}). Nothing was changed; try again later.')
    if not re.fullmatch(r'v[\d.]+', tag): print('no release found'); return
    if num(tag) <= num(I['version']): print(f'up to date ({I["version"]})'); return
    print(f'{I["version"]} installed, {tag} available', flush=True)
    if check: return
    d = DATA/'update'; shutil.rmtree(d, ignore_errors=True); zipfile.ZipFile(io.BytesIO(ask(f'https://github.com/{I["repo"]}/archive/refs/tags/{tag}.zip').read())).extractall(d)
    sys.exit(subprocess.run([sys.executable, str(next(d.glob('*/setup.py')))]).returncode)

def fix_cameras(V, log=print):
    """Tests the main face of every shot against the depth buffer and turns the camera when something hides it."""
    import numpy as np
    fixed, left, marks = [], [], []; ends = V.st[1:]+[V.end]
    for i, s in enumerate(V.shots):
        t0, d = s['t'], ends[i]-s['t']; ts = (t0+min(.12, d*.2), t0+d*.55, t0+d*.92); c = s.get('cam', {}); c = dict(shot=c) if isinstance(c, str) else c; free = s.get('hide') or c.get('shot') == 'insert' or c.get('back')
        def score():
            n = 0
            for t in ts:
                V.frame(t)
                if not V.subj or free: return 9
                n += all(V.R.visible(V.info[j][0]+(V.info[j][0]-V.R.eye)*0, .66*V.info[j][2])[0] for j in V.subj)
            return n
        a = score()
        if a < 3:
            best = (a, c); y, p = c.get('yaw', 12), c.get('pitch', 4)
            for dy, dp, k in ((-22, 0, 1), (22, 0, 1), (0, 12, 1), (-40, 4, 1), (40, 4, 1), (0, 22, 1.1), (-25, 14, 1.15), (25, 14, 1.15), (0, 4, 1.35), (-55, 10, .85), (55, 10, .85)):
                s['cam'] = {**c, 'yaw': y+dy, 'pitch': p+dp, **({'cover': c['cover']*k} if 'cover' in c else {'fov': c.get('fov', 38)*k})}; q = score()
                if q > best[0]: best = (q, s['cam'])
                if q == 3: break
            s['cam'] = best[1]; (fixed if best[0] == 3 else left).append(i)
        marks.append(t0+d*.5)
    log(f'cameras: {len(V.shots)} shots, {len(fixed)} moved, still hidden: {left or "none"}')
    return left, marks

def sheet(V, marks, path, cols=10):
    import numpy as np; from PIL import Image
    ims = []
    for i, t in enumerate(marks): wi = V.frame(t); im = V.R.still().copy(); V.paint(im, wi); im[:6, :max(6, int(im.shape[1]*(i % 10+1)/10))] = (255, 210, 60); ims.append(im)
    ims += [np.zeros_like(ims[0])]*(-len(ims) % cols); Image.fromarray(np.vstack([np.hstack(ims[i:i+cols]) for i in range(0, len(ims), cols)])).save(path, quality=88)

def quality(out, V, words, hits, dur, frames, work):
    import numpy as np
    p = json.loads(subprocess.run(['ffprobe', '-v', 'error', '-count_packets', '-show_entries', 'stream=codec_type,width,height,nb_read_packets,duration', '-of', 'json', str(out)], capture_output=True, text=True, check=True).stdout)['streams']; v = next(x for x in p if x['codec_type'] == 'video'); a = next(x for x in p if x['codec_type'] == 'audio')
    r = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', str(out), '-vf', 'scale=180:-2,blackdetect=d=0.2:pix_th=0.06,freezedetect=n=-62dB:d=0.7', '-af', 'silencedetect=n=-45dB:d=1.2,ebur128=peak=true', '-f', 'null', '-'], capture_output=True, text=True, errors='replace').stderr
    L = float(re.findall(r'I:\s+(-?[\d.]+) LUFS', r)[-1]); pk = float(re.findall(r'Peak:\s+(-?[\d.]+) dBFS', r)[-1]); wps = len(words)/(words[-1][1]-words[0][0])
    T = {'frames complete': int(v['nb_read_packets']) == frames, 'size 9:16': v['width']*16 == v['height']*9, 'sound and picture same length': abs(float(a['duration'])-float(v['duration'])) < .12, 'no black gaps': 'black_start' not in r, 'no frozen picture': 'freeze_start' not in r, 'no dead silence': 'silence_start' not in r,
         'loudness -14 LUFS': abs(L+14) < 1.2, 'no clipping': pk <= -.5, 'speech understood': hits/len(words) > .85, 'pace 3.3-4.8 words/s': 3.3 <= wps <= 4.8, 'length 40-179 s': 40 <= dur < 179}
    return dict(passed=all(T.values()), checks=T, loudness=L, peak=pk, words=len(words), words_per_second=round(wps, 2), speech_match=round(hits/len(words), 3), seconds=round(dur, 2), shots=len(V.shots), mean_shot=round(dur/len(V.shots), 2))

def finish(files, audio, out, work):
    import soundfile as sf
    sf.write(work/'mix.wav', audio, 48000); (work/'parts.txt').write_text('\n'.join(f"file '{f.resolve().as_posix()}'" for f in files), 'utf8')
    m = json.loads(re.search(r'\{[^{}]*"input_i"[^{}]*\}', subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', str(work/'mix.wav'), '-af', 'loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json', '-f', 'null', '-'], capture_output=True, text=True, errors='replace').stderr).group(0))
    ln = f"loudnorm=I=-14:TP=-1.5:LRA=11:measured_I={m['input_i']}:measured_TP={m['input_tp']}:measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:offset={m['target_offset']}"
    tmp = work/'final.part.mp4'; subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', str(work/'parts.txt'), '-i', str(work/'mix.wav'), '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-af', ln, '-ar', '48000', '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', str(tmp)], check=True); os.replace(tmp, out)

def main():
    A = argparse.ArgumentParser(); A.add_argument('cmd', choices=['doctor', 'idea', 'check', 'make', 'benchmark', 'selftest', 'update']); A.add_argument('arg', nargs='?'); A.add_argument('--out'); A.add_argument('--fps', type=int, default=CFG.get('fps', 60)); A.add_argument('--check', action='store_true'); A.add_argument('--width', type=int, default=1080); a = A.parse_args(); t0 = time.time()
    if a.cmd == 'idea': return ideas(int(a.arg or 3))
    if a.cmd == 'update': return update(a.check)
    if a.cmd == 'benchmark': return benchmark()
    import show, sound
    test = a.cmd == 'selftest'
    if test: a.cmd, a.arg, a.out, a.width, a.fps = 'make', str(SKILL/'examples/self-test.json'), str(DATA/'selftest'), 360, 60 if not CFG.get('software_rendering') else 10; shutil.rmtree(a.out, ignore_errors=True)
    if a.cmd == 'doctor':
        enc = show.encoder(CFG.get('encoder')); R = show.Renderer(180, 320); import voice; voice.kokoro(); assert (DATA/'models/kokoro-v1.0.onnx').exists(); print('OK  GPU:', R.name, ' encoder:', enc[0], ' data:', DATA); return
    S = load(a.arg); slug = re.sub(r'[^a-z0-9]+', '-', S['title'].lower()).strip('-')[:50]; out = Path(a.out or Path(CFG.get('home') or Path.home()/'RobloxStoryShorts')/'Shorts')/slug; work = out/'work'; work.mkdir(parents=True, exist_ok=True); shutil.copy2(a.arg, out/'story.json') if Path(a.arg).resolve() != (out/'story.json').resolve() else None; T = {}
    audio, words, W, shots, ev, moods, hits = timeline(S, work); T['voice'] = round(time.time()-t0, 1); dur = round((len(audio)/48000+.25)*a.fps)/a.fps; print(f'voice ready: {dur:.1f} s, {len(words)} words, {len(shots)} shots', flush=True)
    key = hashlib.sha256((show.engine_key()+json.dumps([shots, S.get('cast'), dur])).encode()).hexdigest(); pf = work/'plan.json'; plan = json.loads(pf.read_text('utf8')) if pf.exists() else {}
    if plan.get('key') != key:
        t = time.time(); V = show.Show(shots, W, dur, 288, 512, a.fps, S.get('cast'), samples=2); left, marks = fix_cameras(V); sheet(V, marks, out/'sheet.jpg'); plan = dict(key=key, shots=V.shots, hidden=left); pf.write_text(json.dumps(plan), 'utf8'); V.R.g.release(); T['cameras'] = round(time.time()-t, 1)
    if a.cmd == 'check': print('sheet:', out/'sheet.jpg', ' hidden faces in shots:', plan['hidden'] or 'none'); return
    V = show.Show(plan['shots'], W, dur, a.width, a.width*16//9, a.fps, S.get('cast')); enc = show.encoder(CFG.get('encoder')); print('GPU', V.R.name, 'encoder', enc[0], flush=True)
    files, made, sec = show.render(V, work/'parts', enc); T['render'] = round(sec, 1); T['render_fps'] = round(made/max(sec, .01), 1)
    t = time.time(); mp4 = out/f'{slug}.mp4'; finish(files, sound.mix(audio, ev, moods, dur), mp4, work); T['sound'] = round(time.time()-t, 1); t = time.time()
    q = quality(mp4, V, words, hits, dur, round(dur*a.fps), work)
    if test: q['checks'] = {k: v for k, v in q['checks'].items() if not k.startswith(('length', 'pace', 'no frozen'))}; q['passed'] = all(q['checks'].values())
    q['hidden_faces'] = plan['hidden']; T['quality'] = round(time.time()-t, 1); T['total'] = round(time.time()-t0, 1); q['seconds_spent'] = T; (out/'quality.json').write_text(json.dumps(q, indent=1), 'utf8')
    if q['passed'] and not test:
        h = [x for x in history() if x['title'] != S['title']]+[dict(title=S['title'], premise=S.get('premise', ''), seed=S.get('seed', []), made=time.strftime('%Y-%m-%d'))]; DATA.mkdir(exist_ok=True, parents=True); HIST.write_text(json.dumps(h, indent=1), 'utf8')
    print('PASSED' if q['passed'] else 'FAILED: '+', '.join(k for k, v in q['checks'].items() if not v)); print(json.dumps({k: v for k, v in q.items() if k != 'checks'})); print('VIDEO', mp4.resolve())
if __name__ == '__main__': main()
