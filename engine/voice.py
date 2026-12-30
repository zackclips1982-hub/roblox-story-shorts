"""Kokoro narration (am_adam, raised and fast), cached per line, with word times."""
import os, re, json, hashlib, subprocess, difflib
from pathlib import Path
import numpy as np, soundfile as sf
SKILL = Path(__file__).resolve().parent.parent
DATA = Path(os.environ.get('RSS_DATA') or Path.home()/'.roblox-story-shorts')
RATE = 48000
PRESET = json.loads((SKILL/'presets/voice.json').read_text())
_k = _w = None

def kokoro():
    global _k
    if _k is None:
        import onnxruntime as ort; from kokoro_onnx import Kokoro
        so = ort.SessionOptions(); so.intra_op_num_threads = max(2, min(8, (os.cpu_count() or 4)//2))
        _k = Kokoro.from_session(ort.InferenceSession(str(DATA/'models/kokoro-v1.0.onnx'), so, providers=['CPUExecutionProvider']), str(SKILL/'assets/voices.npz'))
    return _k

def raw(text, p=PRESET):
    x, sr = kokoro().create(text, voice=p['voice'], speed=p['kokoro_speed'], lang='en-us'); assert sr == 24000
    return np.asarray(x, 'f4')

def shape(x, p=PRESET):
    up = 2**(p['pitch_semitones']/12)
    eq = ''.join(f",equalizer=f={f}:t=o:w={w}:g={g}" for f, w, g in p['eq'])
    af = f"asetrate={int(24000*up)},aresample={RATE},atempo={p['speed']/p['kokoro_speed']/up:.5f},highpass=f=80{eq},acompressor=threshold={p['comp_db']}dB:ratio=3:attack=5:release=80"
    y = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-f', 'f32le', '-ar', '24000', '-ac', '1', '-i', 'pipe:0', '-af', af, '-ar', str(RATE), '-f', 'f32le', 'pipe:1'], input=x.tobytes(), capture_output=True, check=True).stdout, 'f4').copy()
    on = np.flatnonzero(np.abs(y) > .008*np.abs(y).max()*2)
    y = y[max(0, on[0]-600):on[-1]+1800]; loud = y[np.abs(y) > .02*np.abs(y).max()]
    y *= p['level']/np.sqrt((loud**2).mean()); y = np.tanh(y*1.05)/1.05
    n = 200; y[:n] *= np.linspace(0, 1, n); y[-n:] *= np.linspace(1, 0, n)
    return y

norm = lambda w: re.sub('[^a-z0-9]', '', w.lower())
def hear(y, text):
    """[word, start, end] as Whisper hears them."""
    global _w
    if _w is None:
        from faster_whisper import WhisperModel
        _w = WhisperModel('base.en', device='cpu', compute_type='int8', cpu_threads=4, download_root=str(DATA/'models'))
    a = np.interp(np.arange(0, len(y), RATE/16000), np.arange(len(y)), y).astype('f4')
    seg, _ = _w.transcribe(a, language='en', beam_size=1, word_timestamps=True, condition_on_previous_text=False, initial_prompt=text[:200])
    return [(norm(w.word), float(w.start), float(w.end)) for s in seg for w in s.words if norm(w.word)]

def align(got, y, text):
    """Word start times matched to the script; unmatched words are interpolated by length."""
    want = text.split(); dur = len(y)/RATE; t = {0: 0., len(want): dur}; hit = 0
    for i, j, n in difflib.SequenceMatcher(None, [norm(w) for w in want], [g[0] for g in got], autojunk=False).get_matching_blocks():
        for q in range(n):
            hit += 1
            if i+q and got[j+q][1] < dur-.03: t[i+q] = got[j+q][1]
    cum = np.cumsum([0]+[len(norm(w))+1.5+(3 if w[-1] in '.,?!' else 0) for w in want]); ks = sorted(t)
    s = np.interp(cum, cum[ks], np.maximum.accumulate([t[k] for k in ks]))
    for i in range(1, len(s)): s[i] = max(s[i], s[i-1]+.05)
    return [[round(float(s[i]), 3), round(float(min(s[i+1], dur+.05)), 3), w] for i, w in enumerate(want)], hit

def align_all(Y, texts):
    """Whisper always works through 30 s, so several lines are heard at once: about five times faster than line by line."""
    out, i, gap = [], 0, int(.7*RATE)
    while i < len(Y):
        j, n = i, 0
        while j < len(Y) and (j == i or n+len(Y[j]) < 27*RATE): n += len(Y[j])+gap; j += 1
        parts, pos, at = [], 0, []
        for y in Y[i:j]: at.append(pos/RATE); parts += [y, np.zeros(gap, 'f4')]; pos += len(y)+gap
        got = hear(np.concatenate(parts), ' '.join(texts[i:j]))
        for y, tx, a in zip(Y[i:j], texts[i:j], at):
            e = a+len(y)/RATE; w, h = align([(g, max(0, s-a), f-a) for g, s, f in got if a-.2 <= (s+f)/2 < e+.3], y, tx)
            if h < .7*len(tx.split()): w, h = max((w, h), align(hear(y, tx), y, tx), key=lambda r: r[1])
            out.append((w, h))
        i = j
    return out

def narrate(lines, cache, gap=None, log=print):
    """lines: list of text, or [text, pause after in seconds]. Returns audio, line start times, words [start, end, word, line], matched count."""
    cache = Path(cache); cache.mkdir(parents=True, exist_ok=True); parts, at, words, pos, hits = [], [], [], int(.05*RATE), 0
    parts.append(np.zeros(pos, 'f4'))
    lines = [(l, None) if isinstance(l, str) else l for l in lines]; sound = {k: v for k, v in PRESET.items() if k not in ('gap', 'words_per_second')}
    key = lambda text: cache/(hashlib.sha256(json.dumps([text, sound, 6]).encode()).hexdigest()[:16]+'.npz')
    todo = list(dict.fromkeys(t for t, _ in lines if not key(t).exists()))
    for i in range(0, len(todo), 12):  # saved in groups, so a stopped run continues here
        g = todo[i:i+12]; Y = [shape(raw(t)) for t in g]
        for t, y, (w, h) in zip(g, Y, align_all(Y, g)): k = key(t); np.savez(k.with_suffix('.tmp.npz'), y=y, w=json.dumps(w), h=h); os.replace(k.with_suffix('.tmp.npz'), k)
        log(f'voice {i+len(g)}/{len(todo)}', flush=True)
    Z = [np.load(key(t)) for t, _ in lines]
    if gap is None:  # pauses are set so that the whole narration lands on the wanted pace
        free = sum(p is None for _, p in lines); spoken = sum(len(z['y']) for z in Z)/RATE+sum(p or 0 for _, p in lines)
        gap = float(np.clip((sum(len(t.split()) for t, _ in lines)/PRESET['words_per_second']-spoken)/max(1, free), PRESET['gap'][0], PRESET['gap'][1]))
    for n, ((text, pause), z) in enumerate(zip(lines, Z)):
        y = z['y']; at.append(pos/RATE); hits += int(z['h'])
        words += [[round(s+pos/RATE, 3), round(e+pos/RATE, 3), w, n] for s, e, w in json.loads(str(z['w']))]
        q = np.zeros(int((gap if pause is None else pause)*RATE), 'f4'); parts += [y, q]; pos += len(y)+len(q)
    return np.concatenate(parts), at, words, hits
