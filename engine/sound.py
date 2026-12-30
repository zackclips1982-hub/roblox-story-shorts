"""Sound effects and music, all synthesized here (no samples, no licences)."""
import numpy as np
from scipy.signal import butter, sosfilt
R = 48000; TAU = 2*np.pi
def _t(d): return np.arange(int(d*R))/R
def _n(d, s=0): return np.random.default_rng(s).normal(size=int(d*R))
def _f(x, lo=None, hi=None): return sosfilt(butter(2, [lo, hi] if lo and hi else (lo or hi), 'band' if lo and hi else 'high' if lo else 'low', fs=R, output='sos'), x)
def _sweep(t, a, b, k=1.): d = t[-1]; f = a*(b/a)**((t/d)**k); return np.sin(TAU*np.cumsum(f)/R)
def _ring(d, parts, dec): t = _t(d); return sum(a*np.sin(TAU*f*t)*np.exp(-t*dec*(1+i*.5)) for i, (f, a) in enumerate(parts))
def fx_whoosh(): t = _t(.38); e = np.sin(np.pi*t/.38)**2; return (_f(_n(.38), 300, 1800)*(1-t/.38)+_f(_n(.38, 1), 1200, 6000)*t/.38)*e*.55
def fx_pop(): t = _t(.13); return _sweep(t, 330, 980)*np.exp(-t*30)*.55
def fx_click(): t = _t(.05); return _f(_n(.05), 1800)*np.exp(-t*140)*.6
def fx_ding(): return _ring(1.2, [(1318, .4), (2637, .2), (3951, .08)], 4)
def fx_bell(): return _ring(2.4, [(523, .4), (1046, .22), (1318, .16), (2093, .08)], 1.6)
def fx_bong(): return _ring(3., [(131, .5), (262, .25), (330, .2), (524, .1)], 1.2)
def fx_knock():
    o = np.zeros(int(.75*R)); k = _t(.12); h = (np.sin(TAU*165*k)*.7+_f(_n(.12), 200, 1300)*.4)*np.exp(-k*42)
    for s in (0, .2, .4): i = int(s*R); o[i:i+len(h)] += h
    return o*.9
def fx_thud(): t = _t(.4); return (_sweep(t, 125, 42)*.9+_f(_n(.4), hi=420)*.5)*np.exp(-t*11)*.8
def fx_boom(): t = _t(1.5); return (_sweep(t, 78, 30)*.9+_f(_n(1.5), hi=160)*1.2)*np.exp(-t*2.8)*.8
def fx_slam(): t = _t(.45); return (_sweep(t, 180, 50)*.8+_f(_n(.45), 150, 2600)*.7)*np.exp(-t*15)*.9
def fx_crunch():
    t = _t(.42); r = np.random.default_rng(4); e = np.zeros_like(t)
    for s in r.uniform(0, .22, 13): i = int(s*R); e[i:] += np.exp(-(t[:len(t)-i])*75)*r.uniform(.3, 1)
    return _f(_n(.42, 2), 500, 5200)*e*.6
def fx_creak(): t = _t(.9); f = 190+90*np.sin(t*5)+30*np.sin(t*23); p = np.cumsum(f)/R; return _f((p % 1 < .12)*1.-.12, 350, 2400)*np.sin(np.pi*t/.9)*.5
def fx_squeak(): t = _t(.24); return np.sin(TAU*np.cumsum(1500+650*np.sin(np.pi*t/.24))/R)*np.sin(np.pi*t/.24)*.25
def fx_step(): t = _t(.1); return (_f(_n(.1), hi=850)*.8+np.sin(TAU*95*t)*.4)*np.exp(-t*48)*.55
def fx_steps():
    o = np.zeros(int(1.1*R)); h = fx_step()
    for i in range(4): j = int(i*.26*R); o[j:j+len(h)] += h*(1-.12*(i % 2))
    return o
def fx_boing(): t = _t(.55); return np.sin(TAU*np.cumsum(210+170*np.exp(-t*4)*np.sin(t*62))/R)*np.exp(-t*6)*.45
def fx_sparkle():
    o = np.zeros(int(1.1*R))
    for i, f in enumerate((1568, 1976, 2349, 3136, 3951)): x = _ring(.6, [(f, .2)], 8); j = int(i*.07*R); o[j:j+len(x)] += x
    return o
def fx_buzz(): t = _t(.5); return _f(np.sign(np.sin(TAU*118*t))*.4+_n(.5)*.12, 200, 4200)*(.6+.4*np.sign(np.sin(TAU*17*t)))*.35
def fx_heart():
    o = np.zeros(int(.95*R)); t = _t(.2); h = _sweep(t, 72, 42)*np.exp(-t*15)
    for s, g in ((0, 1), (.28, .7)): i = int(s*R); o[i:i+len(h)] += h*g
    return o
def fx_riser(): t = _t(1.4); return (_f(_n(1.4), 500, 5000)*.35+_sweep(t, 110, 620)*.22)*(t/1.4)**2.2
def fx_sting(): t = _t(1.6); return sum(np.sin(TAU*f*t+np.sin(TAU*5*t)*.35) for f in (220, 233.1, 311.1, 329.6))*.14*np.exp(-t*1.7)*np.minimum(1, t*70)
def fx_wind(): t = _t(2.); return _f(_n(2.), 250, 900)*(.5+.5*np.sin(t*3.1))*np.sin(np.pi*t/2)*.5
def fx_splash(): t = _t(.7); return _f(_n(.7), 600, 7000)*np.exp(-t*7)*.5
def fx_page(): t = _t(.26); return _f(_n(.26), 1800, 9000)*np.sin(np.pi*t/.26)**.6*(.5+.5*np.sin(t*70))*.35
def fx_glass(): r = np.random.default_rng(9); o = np.zeros(int(.8*R)); [o.__setitem__(slice(int(s*R), int(s*R)+len(x)), o[int(s*R):int(s*R)+len(x)]+x) for s, x in ((s, _ring(.35, [(f, .16)], 16)) for s, f in zip(r.uniform(0, .3, 16), r.uniform(2200, 7800, 16)))]; return o
def fx_chomp(): return np.concatenate([fx_crunch()[:int(.2*R)], fx_crunch()[:int(.16*R)]*.7])
def fx_shine(): t = _t(.8); return _sweep(t, 1800, 4200)*np.sin(np.pi*t/.8)**2*.14
FX = {k[3:]: v for k, v in list(globals().items()) if k.startswith('fx_')}

MOODS = dict(calm=(84, (0, 3, 4, 3), (0, 4, 7), .8), funny=(118, (0, 5, 7, 5), (0, 4, 7), 1.), tense=(96, (0, 0, 1, 0), (0, 3, 7), .8), sad=(70, (9, 5, 0, 7), (0, 4, 7), .8), scary=(76, (0, 1, 0, 6), (0, 3, 6), .9), warm=(88, (0, 5, 9, 7), (0, 4, 7), .9))
def music(mood, d, seed=1):
    """Soft plucked loop with a pad. Quiet by design: it sits under the voice."""
    bpm, prog, chord, g = MOODS[mood]; beat = 60/bpm; o = np.zeros(int((d+2)*R)); rng = np.random.default_rng(seed); root = 45 if mood in ('tense', 'scary', 'sad') else 48; hz = lambda m: 440*2**((m-69)/12)
    n = 0; t0 = 0.
    while t0 < d:
        b = root+prog[n//8 % len(prog)]; minor = mood in ('tense', 'scary') or (mood in ('sad', 'warm') and prog[n//8 % len(prog)] == 9); ch = (0, 3, chord[2]) if minor else chord
        if n % 8 == 0:
            t = _t(min(beat*4.4, d+1.9-t0)); e = np.minimum(1, t*1.6)*np.minimum(1, (t[-1]-t)*1.6)
            p = sum(np.sin(TAU*hz(b+12+c)*t+i)+.4*np.sin(TAU*hz(b+c)*1.003*t) for i, c in enumerate(ch))*e*.05; i = int(t0*R); o[i:i+len(p)] += p
        if n % 4 == 0 and mood != 'calm': t = _t(.35); p = np.sin(TAU*hz(b-12)*t)*np.exp(-t*8)*.2; i = int(t0*R); o[i:i+len(p)] += p
        if rng.random() < dict(funny=.85, tense=.6, scary=.3).get(mood, .55):
            c = ch[(n*2+n//3) % 3]+12*(1+(n % 5 == 0)); t = _t(.7); f = hz(b+c+12); p = (np.sin(TAU*f*t)+.3*np.sin(TAU*2*f*t)*np.exp(-t*9))*np.exp(-t*6.5)*np.minimum(1, t*400)*.10; i = int(t0*R); o[i:i+len(p)] += p[:len(o)-i]
        t0 += beat/2; n += 1
    return _f(o[:int(d*R)], hi=5200)*g

def mix(voice, events, moods, d):
    """events: [time, name, gain]. moods: [start, mood]. Music ducks under the voice."""
    N = int(d*R); y = np.zeros(N); y[:min(N, len(voice))] = voice[:N]; cache = {}
    env = np.convolve(np.abs(y[::48]), np.ones(220)/220, 'same'); duck = np.interp(np.arange(N), np.arange(len(env))*48, 1-.55*np.clip(env/.06, 0, 1))
    m = np.zeros(N)
    for i, (s, k) in enumerate(moods):
        if k == 'none': continue
        e = moods[i+1][0] if i+1 < len(moods) else d; x = music(k, e-s+.4, i+1); f = int(.35*R); x[:f] *= np.linspace(0, 1, f); x[-f:] *= np.linspace(1, 0, f); a = int(s*R); q = min(len(x), N-a); m[a:a+q] += x[:q]
    y += m*duck*.34
    for t, k, g in events:
        if k not in FX: raise ValueError(f'unknown sound "{k}"')
        if k not in cache: cache[k] = FX[k]()
        x = cache[k]*g*.42; i = int(max(0, t)*R); q = min(len(x), N-i)
        if q > 0: y[i:i+q] += x[:q]
    f = int(.12*R); y[-f:] *= np.linspace(1, 0, f)
    return np.tanh(y*1.15)
