"""Blocky characters: faces drawn as ink decals, shard hair, clothes, poses."""
import math, json, functools
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
from gfx import T
from math import sin, cos, pi
SKILL = Path(__file__).resolve().parent.parent
INK = (18, 14, 16, 255)
# expression: eyes, brows, resting mouth, extras
EXPR = dict(neutral=('dot', '', 'flat', ''), smile=('dot', '', 'smile', ''), happy=('arc', '', 'grin', ''), laugh=('squint', '', 'laugh', ''), sad=('dot', 'sad', 'frown', ''), worried=('white', 'sad', 'wavy', ''),
            sweat=('dot', 'sad', 'wavy', 'sweat'), scared=('white', 'sad', 'teeth', 'sweat'), shock=('wide', 'up', 'o', ''), angry=('dot', 'angry', 'frown', ''), rage=('dot', 'angry', 'teeth', ''), smug=('half', 'up', 'smirk', ''),
            closed=('closed', '', 'flat', ''), sleep=('closed', '', 'smallsmile', ''), cry=('white', 'sad', 'frown', 'tears'), happycry=('arc', 'sad', 'smile', 'tears'), determined=('dot', 'angry', 'flat', ''), tired=('half', 'sad', 'flat', ''),
            fakesmile=('white', 'sad', 'smile', 'tears'), side=('side', '', 'flat', ''), awe=('wide', 'up', 'smallo', ''), evil=('dot', 'angry', 'smirk', ''))

def _curve(d, pts, w, fill=INK):
    d.line(pts, fill=fill, width=int(w), joint='curve')
    for x, y in (pts[0], pts[-1]): d.ellipse([x-w/2, y-w/2, x+w/2, y+w/2], fill=fill)

def draw_face(expr, talk, blink, opt=''):
    """talk 0 = resting mouth, 1 = small open, 2 = wide open."""
    def make(R):
        K = 2; im = Image.new('RGBA', (R*K, R*K), (0, 0, 0, 0)); d = ImageDraw.Draw(im); q = R*K/512
        eyes, brows, mouth, ex = EXPR[expr]
        if blink and eyes in ('dot', 'white', 'wide', 'side', 'half'): eyes = 'closed'
        E = lambda x, y, a, b, f: d.ellipse([(x-a)*q, (y-b)*q, (x+a)*q, (y+b)*q], fill=f)
        C = lambda p, w, f=INK: _curve(d, [(x*q, y*q) for x, y in p], w*q, f)
        arc = lambda x, y, a, b, s, e, w, f=INK: C([(x+a*cos(s+(e-s)*i/28), y+b*sin(s+(e-s)*i/28)) for i in range(29)], w, f)
        cx, ey, dx, my = 256, 250, 82, 352
        for s in (-1, 1):
            x = cx+s*dx
            if eyes == 'dot': E(x, ey, 23, 40, INK)
            elif eyes == 'side': E(x+13, ey, 22, 38, INK)
            elif eyes in ('white', 'wide'):
                a, b = (34, 46) if eyes == 'white' else (38, 56); E(x, ey, a, b, INK); E(x, ey, a-9, b-9, (250, 250, 250, 255)); z = 0 if eyes == 'white' else 1
                E(x, ey+(8 if z == 0 else 0), 12, 17, INK)
            elif eyes == 'half': E(x, ey, 25, 38, INK); d.rectangle([(x-30)*q, (ey-44)*q, (x+30)*q, (ey-8)*q], fill=(0, 0, 0, 0)); C([(x-32, ey-8), (x+32, ey-8)], 11)
            elif eyes == 'closed': arc(x, ey, 30, 16, 0, pi, 11)
            elif eyes == 'arc': arc(x, ey+14, 30, 34, pi, 2*pi, 13)
            elif eyes == 'squint': C([(x-s*26, ey-24), (x+s*-1*-22, ey), (x-s*26, ey+24)] if False else [(x+s*26, ey-24), (x-s*22, ey), (x+s*26, ey+24)], 13)
            if brows:
                io = {'sad': (-74, -48), 'angry': (-40, -68), 'up': (-84, -84)}[brows]; C([(x-s*30, ey+io[0]), (x+s*32, ey+io[1])], 13)
        red, white, dark = (226, 38, 44, 255), (252, 250, 244, 255), (60, 8, 14, 255)
        def openm(a, b, y=0, tongue=True, top=False):
            E(cx, my+y, a, b, INK); E(cx, my+y, a-10, b-10, dark)
            if tongue: E(cx, my+y+b*.35, (a-10)*.72, (b-10)*.56, red)
        if talk == 1: openm(34, 24)
        elif talk == 2:
            if mouth in ('smile', 'grin', 'laugh', 'smirk', 'smallsmile'):
                P = [(cx-62, my-28), (cx+62, my-28)]+[(cx+62*cos(pi*i/24), my-28+78*sin(pi*i/24)) for i in range(25)]; d.polygon([(x*q, y*q) for x, y in P], fill=dark); d.chord([(cx-36)*q, (my+2)*q, (cx+36)*q, (my+56)*q], 0, 360, fill=red); C(P[2:]+[P[0]], 12); C(P[:2], 12)
            else: openm(42, 46, 6)
        elif mouth == 'flat': C([(cx-46, my), (cx+46, my)], 13)
        elif mouth == 'smile': arc(cx, my-26, 56, 48, .12*pi, .88*pi, 13)
        elif mouth == 'smallsmile': arc(cx, my-14, 34, 24, .1*pi, .9*pi, 12)
        elif mouth == 'smirk': C([(cx-44, my+6), (cx-10, my+10), (cx+30, my-4), (cx+54, my-26)], 13)
        elif mouth == 'frown': arc(cx, my+34, 52, 46, 1.14*pi, 1.86*pi, 13)
        elif mouth == 'wavy': C([(cx-56+i*4, my+9*sin(i*.68)) for i in range(29)], 12)
        elif mouth in ('o', 'smallo'): openm(*((38, 52, 8) if mouth == 'o' else (24, 28, 0)))
        elif mouth in ('grin', 'laugh'):
            h = 74 if mouth == 'laugh' else 52; P = [(cx+66*cos(pi*i/24), my-28+h*sin(pi*i/24)) for i in range(25)]; d.polygon([(x*q, y*q) for x, y in P], fill=dark); E(cx, my-28+h*.68, 34, h*.26, red); C(P, 12); C([P[0], P[-1]], 12)
        elif mouth == 'teeth':
            d.rounded_rectangle([(cx-60)*q, (my-26)*q, (cx+60)*q, (my+26)*q], 20*q, fill=white, outline=INK, width=int(11*q)); C([(cx-54, my), (cx+54, my)], 6); [C([(cx+i*27, my-20), (cx+i*27, my+20)], 6) for i in (-1, 0, 1)]
        if ex == 'sweat': d.polygon([(x*q, y*q) for x, y in ((410, 170), (386, 214), (434, 214))], fill=(110, 200, 245, 255)); E(410, 222, 25, 25, (110, 200, 245, 255)); E(402, 218, 7, 9, white)
        if ex == 'tears':
            for s in (-1, 1): E(cx+s*(dx+8), ey+60, 11, 17, (150, 215, 250, 255)); E(cx+s*(dx+8), ey+100, 9, 15, (150, 215, 250, 255))
        if 'beard' in opt:
            rng = np.random.default_rng(3)
            for _ in range(420):
                a = rng.uniform(.02, .98)*pi; r = rng.uniform(1., 1.22); x, y = cx+118*r*cos(a), my-24+92*r*sin(a); C([(x, y), (x+rng.uniform(-4, 4), y+17)], 5, (40, 28, 24, 255))
        if 'blush' in opt:
            for s in (-1, 1): E(cx+s*132, ey+58, 30, 20, (238, 120, 110, 150))
        if 'old' in opt:
            for s in (-1, 1): arc(cx+s*dx, ey+46, 30, 12, .1*pi, .9*pi, 5, (120, 80, 60, 170))
        if 'glasses' in opt:
            for s in (-1, 1): arc(cx+s*dx, ey, 52, 54, 0, 2*pi, 11, (40, 40, 48, 255))
            C([(cx-30, ey), (cx+30, ey)], 9, (40, 40, 48, 255))
        a = np.asarray(im.resize((R, R), Image.LANCZOS)).astype('f4'); a[..., :3] *= a[..., 3:]/255; return a.astype('u1')
    return (expr, talk, blink, opt), make

def uncanny_face(mood, talk):
    def make(R):
        K = 2; im = Image.new('RGBA', (R*K, R*K), (0, 0, 0, 0)); d = ImageDraw.Draw(im); q = R*K/512
        E = lambda x, y, a, b, f: d.ellipse([(x-a)*q, (y-b)*q, (x+a)*q, (y+b)*q], fill=f)
        for s in (-1, 1):
            x = 256+s*74; E(x, 236, 46, 40, (120, 60, 45, 255)); E(x, 238, 42, 35, (250, 248, 244, 255)); E(x+4, 240, 25, 26, (62, 118, 190, 255)); E(x+4, 240, 17, 18, (110, 175, 230, 255)); E(x+4, 240, 11, 12, (8, 8, 12, 255)); E(x-4, 230, 6, 6, (255, 255, 255, 255))
            if mood == 'dark': E(x, 238, 42, 35, (12, 8, 10, 255)); E(x+3, 240, 6, 6, (235, 235, 235, 255))
            _curve(d, [((x-s*40)*q, (184+(16 if mood == 'dark' else 0))*q), ((x)*q, 174*q), ((x+s*42)*q, 186*q)], 11*q, (110, 56, 30, 255))
        if mood == 'dark' and not talk: _curve(d, [(196*q, 372*q), (316*q, 372*q)], 8*q, (110, 45, 40, 255))
        else:
            h = 34+(44 if talk == 2 else 16 if talk else 0); P = [(256+128*(i/16-1), 338+26*(1-(i/16-1)**2)) for i in range(33)]; B = [(x, y+h*(1-((x-256)/132)**2)+4) for x, y in P][::-1]
            d.polygon([(x*q, y*q) for x, y in P+B], fill=(250, 244, 228, 255) if not talk else (90, 14, 20, 255));
            for i in range(-9, 10):
                x = 256+i*13; e = 1-((x-256)/132)**2; y0 = 338+26*e
                if talk: d.rounded_rectangle([(x-6)*q, y0*q, (x+6)*q, (y0+15)*q], 4*q, fill=(250, 244, 228, 255)); d.rounded_rectangle([(x-6)*q, (y0+h*e-11)*q, (x+6)*q, (y0+h*e+2)*q], 4*q, fill=(250, 244, 228, 255))
                elif i < 9: _curve(d, [((x+6)*q, y0*q), ((x+6)*q, (y0+h*e)*q)], 3*q, (120, 80, 60, 255))
            if not talk: _curve(d, [(x*q, (y+h*.5*(1-((x-256)/132)**2))*q) for x, y in P], 3*q, (120, 80, 60, 255))
            _curve(d, [(x*q, y*q) for x, y in P+B+P[:1]], 7*q, (170, 70, 60, 255))
        a = np.asarray(im.resize((R, R), Image.LANCZOS)).astype('f4'); a[..., :3] *= a[..., 3:]/255; return a.astype('u1')
    return ('uncanny', mood, talk), make

ease = lambda x: (lambda v: v*v*(3-2*v))(min(1, max(0, x)))
def back(x):
    x = min(1, max(0, x)); return 1+2.2*(x-1)**3+1.2*(x-1)**2

def pose(name, t, lt, k):
    """Limb angles. t = global seconds, lt = seconds since the shot began, k = personal phase."""
    e = back(lt/.28); s = sin(t*2.1+k); p = dict(la=[.04*s, .07], ra=[-.04*s, .07], ll=[0, 0], rl=[0, 0], lean=0, y=.02*s, head=[.02*sin(t*1.7+k), .05*sin(t*.9+k), .03*sin(t*1.3+k)], turn=0, tilt=0)
    b = sin(t*9+k)
    def arms(a, r=.1, a2=None, r2=None): p['ra'] = [a*e, r*e]; p['la'] = [(a if a2 is None else a2)*e, (r if r2 is None else r2)*e]
    if name in ('walk', 'run', 'sneak'):
        f, a = dict(walk=(8.5, .62), run=(14, 1.05), sneak=(5, .4))[name]; w = sin(t*f+k); p.update(ll=[w*a, 0], rl=[-w*a, 0], la=[-w*a*.9, .08], ra=[w*a*.9, .08], y=.10*abs(cos(t*f+k)), lean=dict(walk=.04, run=.2, sneak=.25)[name]); p['head'][2] += .05*w
    elif name == 'wave': arms(-.1, .1); p['ra'] = [-.15, 2.55*e+.32*sin(t*11)]
    elif name == 'point': arms(-1.5, -.05, 0, .1); p['ra'][0] += .06*b
    elif name == 'pointup': arms(-2.8, .1, 0, .1)
    elif name == 'hold': arms(-1.25, -.18); p['ra'][0] += .04*s; p['la'][0] += .04*s
    elif name == 'carry': arms(-1.5, .02)
    elif name == 'reach': arms(-1.5-.1*b, .05, -1.4+.1*b, .05); p['lean'] = .14*e
    elif name == 'panic': arms(-2.5+.35*sin(t*19), .5, -2.5-.35*sin(t*19), .5); p['tilt'] = .05*sin(t*17)
    elif name == 'cheer': arms(-2.9, .3+.12*b); p['y'] = .28*abs(sin(t*7+k))
    elif name == 'hipsy': arms(.25, .5)
    elif name == 'shrug': arms(-.6, .75); p['head'][2] += .15*e
    elif name == 'think': arms(-2.1, -.35, -.7, -.3); p['head'][2] += .12
    elif name == 'cover': arms(-2.05, -.42)
    elif name == 'cross': arms(-1.15, -.55)
    elif name == 'hug': arms(-1.45, -.3); p['lean'] = .08
    elif name == 'talk': arms(-.75+.25*sin(t*6.5+k), .16, -.35+.22*sin(t*5.1+k), .14); p['head'][0] += .05*sin(t*8)
    elif name == 'laugh': arms(-.95+.1*sin(t*16), -.25); p['lean'] = -.08+.05*sin(t*16); p['y'] = .06*abs(sin(t*16)); p['head'][0] -= .22
    elif name == 'cower': arms(-2.2+.05*sin(t*30), -.3); p.update(ll=[-.5, 0], rl=[-.5, 0], y=-.28, lean=.25)
    elif name == 'shake': arms(-.2+.04*sin(t*33), .02); p['tilt'] = .02*sin(t*37); p['head'][1] += .05*sin(t*31)
    elif name in ('sit', 'sitwrite', 'sithold', 'sitwave', 'sitpoint', 'sitshake', 'sittalk', 'siteat'):
        p.update(ll=[-1.5, .02], rl=[-1.5, .02], y=0, sit=True); arms(-1.05, -.05)
        if name == 'sitwrite': p['ra'] = [-1.1+.05*sin(t*13), -.15+.06*sin(t*9)]
        if name == 'sithold': arms(-1.45, -.18)
        if name == 'sitwave': p['ra'] = [-.15, 2.5*e+.35*sin(t*10)]
        if name == 'sitpoint': p['ra'] = [-1.52, -.05]
        if name == 'sitshake': p['tilt'] = .025*sin(t*35); p['head'][1] += .06*sin(t*31)
        if name == 'sittalk': p['ra'] = [-1.2+.25*sin(t*6), .1]
        if name == 'siteat': p['ra'] = [-1.95+.35*sin(t*8), -.35]
    elif name == 'kneel': p.update(ll=[-1.5, 0], rl=[.1, 0], y=-1.0); arms(-.8, .05)
    elif name == 'pick': arms(-1.1, .05); p['lean'] = 1.05*e
    elif name == 'lie': p['flat'] = True; arms(0, .12)
    elif name == 'fall': arms(-2.7, .6); p['lean'] = -.5*e; p.update(ll=[-.5, .2], rl=[-.2, .2])
    elif name == 'jump': arms(-2.6, .35); p.update(y=1.5*sin(pi*min(1, lt/.55)), ll=[.4, 0], rl=[-.6, 0])
    elif name == 'climb': w = sin(t*7+k); arms(-2.6+.35*w, .05, -2.6-.35*w, .05); p.update(ll=[-.6+.4*w, 0], rl=[-.6-.4*w, 0])
    elif name == 'dance': w = sin(t*8+k); arms(-1.2-.9*w, .5, -1.2+.9*w, .5); p.update(tilt=.12*w, y=.18*abs(cos(t*8+k)), ll=[.3*w, .1], rl=[-.3*w, .1]); p['head'][2] -= .2*w
    elif name == 'nod': p['head'][0] += .17*sin(t*9)
    elif name == 'no': p['head'][1] += .4*sin(t*9)
    elif name == 'lookdown': p['head'][0] += .42*e
    elif name == 'lookup': p['head'][0] -= .42*e
    elif name == 'lookaround': p['head'][1] += .7*sin(t*2.6+k)
    elif name != 'idle': raise ValueError(f'unknown pose "{name}"')
    return p

def hair(b, H, st, col, k=0.):
    A = lambda *a, **o: b.add(H, *a, **o); L = lambda p, q, w, d=.34, c=col, tp=.1: b.lock(H, p, q, w, d, c, tp)
    if st in ('bald', 'none'): return
    cap = lambda h=.62, y=.5, g=1.46: A(0, y, -.09, g, h, g*.98, col, 'hair', 'cyl', r=.28, taper=.86, seed=k)
    if st == 'messy':
        cap(.66, .47); A(0, -.05, -.42, 1.36, .85, .62, col, 'hair', 'box', r=.2, seed=k)
        for x0, x1, y1, w in ((.10, -.60, .08, .74), (.30, -.22, .16, .74), (.42, .22, .24, .66), (.50, .64, .10, .44)): L((x0, .80, .34), (x1, y1, .72), w, .3, tp=.22)
        for i in range(9):
            a = i*2*pi/9+.3; L((.42*sin(a), .62, .42*cos(a)-.05), (.84*sin(a+.2), .50+.12*sin(i*2.3), .84*cos(a+.2)-.05), .66, .3, tp=.25)
        for i in range(7): a = pi*.38+i*pi*1.24/6; L((.66*sin(a), .3, .64*cos(a)-.05), (.80*sin(a+.1), -.42+.12*(i % 2), .78*cos(a+.1)-.05), .42, .22, tp=.15)
        L((.05, .72, 0), (.02, 1.14, .1), .5, .44); L((.34, .70, -.1), (.66, .92, .02), .5, .4)
    elif st in ('bob', 'long', 'bun', 'ponytail'):
        A(0, .58, .30, 1.30, .46, .84, col, 'hair', 'cyl', r=.2, seed=k)
        cap(.62, .47, 1.44); low = dict(bob=-.72, long=-1.75, bun=-.1, ponytail=-.1)[st]
        A(0, (low+.6)/2, -.42, 1.44, .6-low, .56, col, 'hair', 'box', r=.2, taper=1., seed=k)
        for s in (-1, 1):
            y = dict(bob=-.68, long=-1.35, bun=-.75, ponytail=-.5)[st]; w = .30 if st in ('bob', 'long') else .16
            A(s*.70, (y+.5)/2, .10 if st in ('bob', 'long') else .42, w, .5-y, .62 if st in ('bob', 'long') else .2, col, 'hair', 'box', r=.1, seed=k+s)
        for x0, x1, w in ((.12, -.56, .56), (.2, -.2, .5), (.14, .30, .5), (.22, .62, .46)): L((x0, .74, .36), (x1, .16, .73), w, .22, tp=.35)
        if st == 'bun':
            A(0, .98, -.12, .86, .66, .82, col, 'hair', 'cyl', r=.3, seed=k)
            for i in range(7): a = i*.9; A(.27*sin(a), 1.0+.13*cos(i*2.1), -.12+.27*cos(a), .5, .28, .42, col, 'hair', 'cyl', r=.13, rot=(.5*sin(i), a, .5), seed=k+i)
        if st == 'ponytail': A(0, .45, -.95, .5, 1.3, .45, col, 'hair', 'cyl', r=.2, taper=1.5, rot=(.35, 0, 0), seed=k)
    elif st == 'curly':
        r = np.random.default_rng(7); cap(.55, .45, 1.38)
        for i in range(44):
            a, h = r.uniform(0, 2*pi), r.uniform(0, 1); R = .74*math.sqrt(max(.05, 1-(h*.85)**2)); z = R*cos(a)-.06; y = .28+h*.62
            if z > .35 and y < .42: y += .25
            q = r.uniform(.34, .52); A(R*sin(a), y, z, q*1.1, q, q*1.1, col, 'hair', 'cyl', r=q*.46, seed=float(i))
    elif st == 'short':
        cap(.55, .5, 1.42); A(0, .15, -.45, 1.36, .7, .5, col, 'hair', 'box', r=.18, seed=k)
        for i in range(8): x = -.54+i*.155; L((x*.9, .74, .40), (x+.04*(-1)**i, .33+.05*(i % 2), .70), .26, .2, tp=.3)
    elif st == 'side':
        cap(.5, .52, 1.42); A(0, .12, -.45, 1.36, .75, .5, col, 'hair', 'box', r=.18, seed=k)
        for i in range(5): x = .56-i*.25; L((x+.12, .82, .42), (x-.30, .30+.05*(i % 2), .73), .44, .24, tp=.35)
    elif st == 'oldman':
        for s in (-1, 1): A(s*.64, .12, -.1, .24, .5, .8, col, 'hair', 'box', r=.11, seed=k); A(s*.27, .24, .62, .32, .11, .14, col, 'hair', 'box', r=.05, rot=(0, s*.4, s*-.12))
        A(0, .1, -.55, 1.15, .5, .28, col, 'hair', 'box', r=.12, seed=k)
    elif st == 'bowl':
        A(0, .66, -.05, 1.43, .72, 1.43, col, 'hair', 'cyl', r=.36, seed=k); A(0, .45, -.05, 1.43, .40, 1.43, col, 'hair', 'cyl', r=.02, seed=k); A(0, .2, -.42, 1.40, .8, .7, col, 'hair', r=.2, seed=k)
    else: raise ValueError(f'unknown hair "{st}"')

def hat(b, H, st, col):
    A = lambda *a, **o: b.add(H, *a, **o)
    if st == 'tophat': A(0, .62, -.05, 2.1, .14, 2.1, col, 'fabric', 'cyl', r=.06); A(0, 1.4, -.05, 1.5, 1.5, 1.5, col, 'fabric', 'cyl', r=.08, taper=1.06); A(0, .82, -.05, 1.56, .26, 1.56, 'b8892e', 'metal', 'cyl', r=.03)
    elif st == 'cap': A(0, .62, -.05, 1.52, .56, 1.52, col, 'fabric', 'cyl', r=.24); A(0, .42, .82, 1.2, .1, .8, col, 'fabric', 'cyl', r=.04, rot=(.12, 0, 0))
    elif st == 'police': A(0, .82, -.05, 1.75, .36, 1.7, col, 'fabric', 'cyl', r=.14, taper=1.1); A(0, .56, -.05, 1.48, .3, 1.48, '1a1d2b', 'plain', 'cyl', r=.05); A(0, .45, .76, 1.15, .08, .5, '101018', 'metal', 'cyl', r=.03, rot=(.25, 0, 0)); A(0, .84, .84, .28, .3, .08, 'e0b030', 'metal', 'cyl', rot=(1.5, 0, 0))
    elif st == 'chef': A(0, .7, -.05, 1.46, .42, 1.46, col, 'fabric', 'cyl', r=.06); [A(.38*sin(i*1.05), 1.15, -.05+.38*cos(i*1.05), .95, .75, .95, col, 'fabric', 'cyl', r=.34) for i in range(6)]
    elif st == 'crown': A(0, .74, -.05, 1.4, .3, 1.4, 'e6b32e', 'metal', 'cyl', r=.03); [b.lock(H, (.64*sin(i*.785), .84, -.05+.64*cos(i*.785)), (.7*sin(i*.785), 1.25, -.05+.7*cos(i*.785)), .34, .1, 'e6b32e', .05, 'metal') for i in range(8)]
    elif st == 'beanie': A(0, .6, -.05, 1.54, .75, 1.54, col, 'knit', 'cyl', r=.36); A(0, .32, -.05, 1.6, .28, 1.6, col, 'knit', 'cyl', r=.1); A(0, 1.06, -.05, .4, .4, .4, 'f2ead8', 'knit', 'cyl', r=.18)
    elif st == 'witch': A(0, .58, -.05, 2.4, .12, 2.4, col, 'fabric', 'cyl', r=.05); A(0, 1.5, -.05, 1.4, 1.9, 1.4, col, 'fabric', 'cyl', r=.05, taper=.08, rot=(-.12, 0, .1))
    elif st: raise ValueError(f'unknown hat "{st}"')

def actor(R, b, spec, pos, yaw, posename, expr, t, lt, talk=False, k=0., scale=1., held=None, tall=1., dark=False):
    """Adds one character. Returns world matrices of head and right hand for the camera and props."""
    P = pose(posename, t, lt, k); sit = P.get('sit'); S = np.diag([scale, scale*tall, scale, 1.])
    base = T(pos[0], pos[1]+(P['y']-(1.0 if sit else 0))*scale, pos[2], 0, yaw)@S
    if P.get('flat'): base = T(pos[0], pos[1]+.5*scale, pos[2], -pi/2, yaw)@T(0, -2.5*scale, 0)@S
    A = b.add; skin = spec['skin']; un = spec.get('kind') == 'uncanny'; mat, top = spec.get('top_mat', 'knit'), spec['top']; ac = float(spec.get('stripe', 0)); pmat, pants = spec.get('pants_mat', 'fabric'), spec['pants']; tw = .62 if un else 1.
    hip = base@T(0, 2., 0, P['lean'], 0, P['tilt'])
    for s, n in ((-1, 'll'), (1, 'rl')):
        a = P[n]; g = base@T(s*.5*tw, 2., 0, a[0], 0, s*a[1])
        if un:
            A(g, 0, -.45, 0, .62, .95, .62, pants, pmat, r=.12); A(g, 0, -1.25, 0, .24, 1.0, .24, skin, 'skin', 'cyl', r=.1); A(g, 0, -1.85, .12, .5, .3, .85, 'b3262a', 'fabric', r=.12); A(g, 0, -1.62, 0, .32, .3, .32, 'f2f2ee', 'knit', 'cyl', r=.05)
        else:
            A(g, 0, -.86, 0, .98, 1.72, .98, pants, pmat, r=.07, layer=ac, seed=k+s); A(g, 0, -1.83, .03, 1.0, .26, 1.05, spec.get('shoes', '2b2220'), 'plain', r=.06); A(g, 0, -1.955, .03, 1.03, .09, 1.09, 'e9e4d8', 'plain', r=.03)
    if spec.get('skirt'): A(hip, 0, -.45, 0, 2.15, 1.1, 1.25, spec['skirt'], 'fabric', r=.08, taper=.86, seed=k)
    A(hip, 0, 1., 0, 2.0*tw, 2.0, 1.*(.75 if un else 1), top, mat, r=.09, layer=ac, seed=k)
    if spec.get('collar'): A(hip, 0, 1.98, 0, .98*(.8 if un else 1), .2, .98*(.72 if un else 1), spec['collar'], 'knit', 'cyl', r=.08)
    if spec.get('buttons'): [A(hip, 0, .5+.42*i, .51, .13, .13, .06, spec['buttons'], 'metal', r=.03) for i in range(4)]
    if spec.get('tie'): b.lock(hip, (0, 1.9, .52), (0, .75, .55), .3, .06, spec['tie'], 1.2, 'fabric'); A(hip, 0, 1.86, .53, .26, .2, .12, spec['tie'], 'fabric', r=.04)
    if spec.get('vest'): [A(hip, s*.7, 1., .0, .66, 2.03, 1.06, spec['vest'], 'fabric', r=.07, seed=k+s) for s in (-1, 1)]
    if spec.get('apron'): A(hip, 0, .7, .5, 1.5, 1.7, .08, spec['apron'], 'fabric', r=.03)
    if spec.get('scarf'): A(hip, 0, 2.02, .02, 1.5, .42, 1.36, spec['scarf'], 'stripes', 'cyl', r=.18, layer=1.); A(hip, .42, 1.45, .56, .42, 1.1, .14, spec['scarf'], 'stripes', r=.06, layer=1.)
    if spec.get('pack'): A(hip, 0, 1.05, -.75, 1.4, 1.6, .55, spec['pack'], 'fabric', r=.18); A(hip, 0, .8, -1.06, 1., .7, .14, spec['pack'], 'fabric', r=.06)
    hands = {}
    for s, n in ((-1, 'la'), (1, 'ra')):
        a = P[n]; g = hip@T(s*(.86 if un else 1.5), 1.82 if un else 1.9, 0, a[0], 0, s*a[1])
        if un:
            A(g, 0, -.2, 0, .44, .62, .44, top, mat, r=.12, layer=ac); A(g, 0, -.75, 0, .2, .75, .2, skin, 'skin', 'cyl', r=.08); A(g, 0, -1.12, 0, .25, .25, .25, skin, 'skin', 'cyl', r=.12); A(g, 0, -1.5, 0, .18, .7, .18, skin, 'skin', 'cyl', r=.08); A(g, 0, -1.95, 0, .32, .34, .16, skin, 'skin', r=.08)
            for f in range(4): A(g, -.12+f*.08, -2.22, 0, .07, .34, .08, skin, 'skin', 'locyl', r=.03)
            A(g, s*-.2, -2.0, .03, .07, .28, .08, skin, 'skin', 'locyl', r=.03, rot=(0, 0, s*.6))
        else:
            A(g, 0, -.62, 0, .96, 1.44, .96, spec.get('sleeve', top), mat, r=.08, layer=ac, seed=k+s*2); A(g, 0, -1.6, 0, .92, .56, .92, skin, 'skin', r=.09)
        hands[n] = g@T(0, -1.9 if not un else -2.1, 0)
    hd = P['head']; nk = spec.get('neck', 0.); talkbob = .05*sin(t*13) if talk else 0
    if un and nk: A(hip, 0, 2+nk/2, 0, .3, nk+.4, .3, skin, 'skin', 'cyl', r=.05); [A(hip, 0, 2.05+i*.22, 0, .36, .1, .36, skin, 'skin', 'locyl', r=.05) for i in range(int(nk/.22))]
    H = hip@T(0, 2.62+nk, 0, hd[0]+talkbob, hd[1], hd[2])
    ts = 0
    if talk: v = sin(t*21+k)+.6*sin(t*33.7); ts = 2 if v > .45 else 1 if v > -.6 else 0
    blink = (t+k*1.7) % 3.3 < .11
    if un:
        H = H@np.diag([1.28, 1.34, 1.28, 1.]); A(H, 0, .08, 0, 1.3, 1.5, 1.3, skin, 'face', 'cyl', r=.5, layer=R.face(*uncanny_face('dark' if expr in ('angry', 'evil', 'dark', 'neutral') else 'smile', ts))); A(H, 0, -.04, .66, .15, .22, .16, skin, 'skin', 'cyl', r=.07)
        for s in (-1, 1): A(H, s*.66, .02, 0, .14, .36, .26, skin, 'skin', r=.06)
        A(hip, 0, 2.1, 0, .3, .5, .3, skin, 'skin', 'cyl', r=.05)
    else: A(H, 0, 0, 0, 1.26, 1.24, 1.26, skin, 'face', 'cyl', r=.2, layer=R.face(*draw_face(expr, ts, blink and not talk, spec.get('face', ''))), seed=k)
    if spec.get('nose'): A(H, 0, -.08, .66, .22, .26, .24, skin, 'skin', 'cyl', r=.1)
    if spec.get('hat') not in ('beanie', 'cap', 'police', 'chef') or spec.get('hair_style') in ('bob', 'long', 'ponytail'): hair(b, H, spec.get('hair_style', 'messy'), spec.get('hair', '3a2418'), k)
    elif spec.get('hair_style') not in ('bald', 'none', None): A(H, 0, .12, -.3, 1.4, .5, .95, spec['hair'], 'hair', r=.2)
    if spec.get('hat'): hat(b, H, spec['hat'], spec.get('hat_color', '20242e'))
    if spec.get('scarfmask'): A(H, 0, -.36, 0, 1.42, .56, 1.42, spec['scarfmask'], 'stripes', 'cyl', r=.2, layer=2.)
    return H, hands, hip

def load_cast(extra=None):
    c = json.loads((SKILL/'presets/cast.json').read_text()); c.update(extra or {}); return c
