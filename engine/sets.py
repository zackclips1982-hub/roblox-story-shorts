"""Environments, props, light presets, printed signs. Units: a character is 5.2 tall. +z is toward the usual camera, floor at y=0."""
import math, os
from math import sin, cos, pi
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from gfx import T
I = T()

LIGHTS = {  # key direction/colour, ambient from above/below, sky
 'day':    dict(dir=(-.45, .8, .5), key=(2.7, 2.35, 1.85), sky=(.40, .50, .66), gnd=(.30, .25, .21), top=(.05, .27, .72), hor=(.42, .70, .95), cloud=.9, fog=(.42, .64, .86), fogd=.0032, sat=1.25, expo=.76, bloom=.35),
 'sunset': dict(dir=(-.8, .38, .35), key=(3.0, 1.45, .62), sky=(.45, .36, .50), gnd=(.30, .20, .17), top=(.10, .11, .36), hor=(1.0, .42, .15), cloud=.7, fog=(.8, .4, .22), fogd=.008, sat=1.25, expo=.85, bloom=.5),
 'night':  dict(dir=(.45, .8, .45), key=(.42, .60, 1.15), sky=(.12, .17, .36), gnd=(.07, .08, .14), top=(.003, .009, .045), hor=(.02, .05, .17), stars=1., fog=(.015, .03, .09), fogd=.005, sat=1.18, expo=1.15, bloom=.9, vig=.5),
 'snow':   dict(dir=(-.3, .8, .5), key=(1.2, 1.3, 1.5), sky=(.55, .62, .78), gnd=(.4, .42, .48), top=(.35, .45, .6), hor=(.7, .78, .88), cloud=.4, fog=(.68, .75, .85), fogd=.022, sat=1.1, expo=.85, bloom=.4),
 'room':   dict(dir=(-.35, .85, .55), key=(1.75, 1.52, 1.22), sky=(.50, .47, .44), gnd=(.35, .28, .23), top=(.08, .32, .75), hor=(.5, .75, .95), cloud=.8, sat=1.10, expo=.84, bloom=.35, vig=.32),
 'cozy':   dict(dir=(-.5, .7, .55), key=(1.8, 1.36, .92), sky=(.40, .34, .30), gnd=(.30, .21, .15), top=(.01, .02, .07), hor=(.03, .06, .18), stars=1., sat=1.08, expo=.92, bloom=.5, vig=.5),
 'dim':    dict(dir=(-.6, .6, .5), key=(.75, .72, .72), sky=(.20, .20, .24), gnd=(.12, .10, .10), top=(.03, .05, .12), hor=(.08, .12, .22), sat=1.0, expo=1.0, bloom=.6, vig=.65),
 'horror': dict(dir=(.2, -.35, .9), key=(1.0, .62, .40), sky=(.08, .09, .14), gnd=(.16, .10, .07), top=(.002, .004, .014), hor=(.01, .015, .04), stars=.5, sat=1.05, expo=1.1, bloom=.9, vig=.8),
 'bedtime':dict(dir=(.6, .65, .45), key=(.55, .72, 1.25), sky=(.15, .19, .36), gnd=(.10, .09, .14), top=(.003, .01, .05), hor=(.03, .06, .19), stars=1., sat=1.15, expo=1.15, bloom=.8, vig=.55),
 'memory': dict(dir=(-.5, .7, .5), key=(1.5, 1.35, 1.1), sky=(.36, .34, .32), gnd=(.24, .21, .18), top=(.3, .35, .4), hor=(.6, .62, .6), sat=.45, expo=.80, bloom=.6, vig=.75, tint=(1.06, 1., .88)),
}
for v in LIGHTS.values():
    for k, d in dict(top=(0, 0, 0), hor=(0, 0, 0), cloud=0., stars=0.).items(): v.setdefault(k, d)

def font(size, bold=True):
    return ImageFont.truetype(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'assets', 'DejaVuSans-Bold.ttf'), size)

def sign_image(text, bg='1f3f3c', fg='f4ecd6', style='sign', aspect=1.):
    """Text printed on a board. aspect = board width / height, so letters are not stretched."""
    def make(R):
        W, H = (2000, max(120, int(2000/aspect))) if aspect >= 1 else (max(120, int(2000*aspect)), 2000)
        im = Image.new('RGBA', (W, H), '#'+bg); d = ImageDraw.Draw(im); m = min(W, H)
        if style == 'sign': d.rectangle([m*.05]*2+[W-m*.05, H-m*.05], outline='#'+fg, width=max(3, int(m*.022)))
        if style == 'paper':
            r = np.random.default_rng(5); y = H*.70
            while y < H*.95: d.line([(W*.09, y), (W*r.uniform(.6, .91), y)], fill='#8a8175', width=max(3, int(m*.010))); y += H*.045
        lines = text.split('/'); box = (W*.86, H*(.56 if style == 'paper' else .78)); s = 10
        if style == 'chalk': d.rectangle([m*.04]*2+[W-m*.04, H-m*.04], outline='#9a6236', width=int(m*.05)); box = (W*.62, H*.42)
        while s < 900:
            f = font(s+8); w = max(f.getlength(l) for l in lines)
            if w > box[0] or (s+8)*1.18*len(lines) > box[1]: break
            s += 8
        f = font(s); y = (H*.38 if style == 'paper' else H*.5)-s*1.18*(len(lines)-1)/2
        for l in lines: d.text((W/2, y), l, font=f, fill='#'+fg, anchor='mm'); y += s*1.18
        return np.asarray(im.resize((R, R), Image.LANCZOS))
    return ('sign', text, bg, fg, style, round(aspect, 2)), make

class Kit:
    """Builders shared by sets and props."""
    def __init__(self, R, b): self.R, self.b, self.A = R, b, b.add
    def sign(self, M, x, y, z, w, h, text, bg='1f3f3c', fg='f4ecd6', style='sign', d=.12, rot=(0, 0, 0), glow=0.):
        self.A(M, x, y, z, w, h, d, bg, 'image', 'lo', r=.02, layer=self.R.image(*sign_image(text, bg, fg, style, w/h)), rot=rot, glow=glow)
    def window(self, M, x, y, z, w, h, frame='e9e2d0', glass='9fd4ee', glow=.55, bars=1, curtain=None):
        A = self.A; A(M, x, y, z, w, h, .1, glass, 'glow', 'lo', glow=glow, cast=False)
        for s in (-1, 1): A(M, x+s*w/2, y, z+.08, .2, h+.2, .24, frame, 'wood', 'lo'); A(M, x, y+s*h/2, z+.08, w+.3, .2, .28, frame, 'wood', 'lo')
        for i in range(bars): A(M, x+(i+1)*w/(bars+1)-w/2, y, z+.06, .1, h, .14, frame, 'plain', 'lo')
        A(M, x, y, z+.06, w, .1, .14, frame, 'plain', 'lo')
        if curtain:
            for s in (-1, 1):
                for i in range(4): A(M, x+s*(w/2+.35-i*.26), y-.1, z+.3+.05*(i % 2), .3, h+.9, .22, curtain, 'fabric', 'locyl', r=.1, seed=i)
            A(M, x, y+h/2+.45, z+.32, w+1.6, .14, .14, '6b4226', 'wood', 'locyl', rot=(0, 0, 0))
    def door(self, M, x, y0, z, w=2.6, h=6.2, col='7c3b22', frame='5a2c1a', open=0.):
        A = self.A
        for s in (-1, 1): A(M, x+s*(w/2+.15), y0+h/2, z, .34, h+.2, .5, frame, 'wood', 'lo')
        A(M, x, y0+h+.12, z, w+.9, .4, .55, frame, 'wood', 'lo')
        if open: A(M, x, y0+h/2, z-.12, w, h, .05, '0a0a10', 'plain', 'lo')
        D = M@T(x-w/2, y0, z+.1, 0, -open); A(D, w/2, h/2, 0, w, h, .22, col, 'wood', 'lo')
        for i in (0, 1): A(D, w/2, h*(.27+.45*i), .12, w*.66, h*.32, .08, col, 'wood', 'lo')
        A(D, w*.86, h*.48, .24, .26, .26, .26, 'd9a93a', 'metal', 'locyl', r=.12)
    def desk(self, M, x, z, top='a8784c', chair='c98f22', tw=2.5, paper=True, seat=True):
        A = self.A; A(M, x, 2.32, z, tw, .2, 1.7, top, 'wood', r=.04, seed=x)
        for i in (-1, 1):
            for j in (-1, 1): A(M, x+i*(tw/2-.15), 1.12, z+j*.7, .12, 2.24, .12, '262d3a', 'metal', 'lo')
        A(M, x, 1.95, z, tw-.4, .5, 1.4, '2c3444', 'plain', 'lo')
        if paper: A(M, x+.2, 2.435, z+.1, .72, .02, .95, 'f3efe4', 'plain', 'lo', rot=(0, .15, 0)); A(M, x-.75, 2.5, z, .6, .16, .8, ('2f8f8c', 'a8352c', '4d7a3a', '35507e')[int(abs(x*3+z)) % 4], 'fabric', 'lo', rot=(0, -.1, 0))
        if seat: self.chair(M, x, z-1.75, chair)
    def chair(self, M, x, z, col='e0a321', yaw=0.):
        C = M@T(x, 0, z, 0, yaw); A = self.A; A(C, 0, 1.02, 0, 1.5, .16, 1.4, col, 'plain', r=.06); A(C, 0, 2.35, -.68, 1.5, 1.0, .14, col, 'plain', r=.06)
        for i in (-1, 1):
            for j in (-1, 1): A(C, i*.62, .5, j*.56, .1, 1.0, .1, '262d3a', 'metal', 'lo')
            A(C, i*.6, 1.5, -.68, .1, 1.2, .1, '262d3a', 'metal', 'lo')
    def shelf(self, M, x, z, w=4., h=5., rows=3, seed=0, yaw=0.):
        C = M@T(x, 0, z, 0, yaw); A = self.A; r = np.random.default_rng(seed); A(C, 0, h/2, -.4, w, h, .15, '6e3f22', 'wood', 'lo')
        for s in (-1, 1): A(C, s*w/2, h/2, 0, .18, h, .95, '8a5230', 'wood', 'lo')
        for j in range(rows+1):
            y = .12+j*(h-.2)/rows; A(C, 0, y, 0, w, .16, .95, '8a5230', 'wood', 'lo'); q = -w/2+.25
            while j < rows and q < w/2-.3:
                bw = r.uniform(.16, .32); bh = r.uniform(.62, .92)*(h/rows-.35); A(C, q+bw/2, y+.08+bh/2, .05, bw, bh, .62, r.choice(['c0392b', 'e0a030', '2e7d78', '34508a', '6c8f3c', 'd8cbb0', '7b3f78']), 'fabric', 'lo', r=.02); q += bw+.025+(r.random() < .1)*.5
    def tree(self, M, x, z, s=1., col='2f6b2a', seed=0):
        r = np.random.default_rng(seed); A = self.A; A(M, x, 2.2*s, z, .75*s, 4.6*s, .75*s, '5d3a22', 'wood', 'locyl', taper=.7)
        for i in range(11): a = i*2.4; R = 1.6*s*r.uniform(.4, 1); q = s*r.uniform(1.9, 2.9); A(M, x+R*sin(a), (4.7+r.uniform(0, 2.4))*s, z+R*cos(a), q, q*.85, q, col, 'leaves', 'locyl', r=q*.36, seed=i, rot=(r.uniform(-.4, .4), a, r.uniform(-.4, .4)))
    def pine(self, M, x, z, s=1., snow=False):
        self.A(M, x, .8*s, z, .5*s, 1.8*s, .5*s, '4c301e', 'wood', 'locyl')
        for i in range(4): self.A(M, x, (2.+i*1.35)*s, z, (3.4-i*.72)*s, 2.1*s, (3.4-i*.72)*s, 'dfe8ee' if snow and i > 1 else '1f4f33', 'leaves', 'locyl', r=.05, taper=.12, seed=i)
    def bush(self, M, x, z, s=1., col='3b7a2f'):
        for i in range(5): a = i*1.26; self.A(M, x+.55*s*sin(a), .5*s, z+.4*s*cos(a), 1.1*s, 1.*s, 1.1*s, col, 'leaves', 'locyl', r=.42*s, seed=i)
    def lamp(self, M, x, z, on=True):
        A = self.A; A(M, x, 3.4, z, .22, 6.8, .22, '1d2226', 'metal', 'locyl'); A(M, x, .3, z, .6, .6, .6, '1d2226', 'metal', 'locyl', taper=.6); A(M, x, 7.2, z, .62, .95, .62, 'ffd98a', 'glow', 'lo', taper=1.25, glow=2.6 if on else .6, cast=False); A(M, x, 7.85, z, 1., .35, 1., '1d2226', 'metal', 'lo', taper=.2)
    def fence(self, M, x0, x1, z, col='f1ece0'):
        n = int((x1-x0)/.62)
        for i in range(n+1): self.A(M, x0+i*.62, .85, z, .38, 1.7, .12, col, 'wood', 'lo', seed=i); self.A(M, x0+i*.62, 1.78, z, .38, .3, .12, col, 'wood', 'lo', taper=.1, seed=i)
        for y in (.55, 1.3): self.A(M, (x0+x1)/2, y, z-.1, x1-x0+.4, .2, .1, col, 'wood', 'lo')
    def house(self, M, x, z, w=9., h=8., col='5f9a97', mat='siding', roof='6d2f28', door='c8962a', yaw=0., lit=False, porch=False):
        C = M@T(x, 0, z, 0, yaw); A = self.A; g = dict(glass='ffd277', glow=1.7) if lit else dict(glass='54809a', glow=.32)
        A(C, 0, h/2, 0, w, h, 7, col, mat, 'lo', r=.03, seed=x); A(C, 0, h+1.6, 0, w+1.2, 3.4, 8.4, roof, 'shingle', 'lo', r=.03, taper=.35); A(C, 0, h+.05, 0, w+1.3, .3, 8.5, 'ede5d2', 'wood', 'lo'); A(C, 0, .35, 0, w+.3, .7, 7.3, '8b857b', 'brick', 'lo')
        for s in (-1, 1): A(C, s*(w/2), h/2, 3.5, .4, h, .4, 'ede5d2', 'wood', 'lo'); self.window(C, s*w*.3, h*.74, 3.55, w*.2, h*.24, **g); self.window(C, s*w*.33, h*.33, 3.55, w*.2, h*.28, **g)
        self.door(C, 0, .3, 3.6, 2.5, min(5.9, h*.7), door, 'ede5d2')
        A(C, w*.28, h+2.5, -1, 1.2, 3.4, 1.2, '8c4634', 'brick', 'lo')
        if porch:
            A(C, 0, .35, 5.6, w, .7, 4.2, '94603a', 'planks', 'lo'); A(C, 0, 6.9, 5.6, w+.5, .4, 4.6, roof, 'shingle', 'lo')
            for i in range(3): A(C, 0, .12+.2*i, 8.5-.42*i, 3.4, .24, .6, 'a56c42', 'wood', 'lo')
            for i in (-1, -.36, .36, 1): A(C, i*(w/2-.3), 3.8, 7.5, .36, 6., .36, 'f1ece0', 'wood', 'lo')
            for s in (-1, 1):
                A(C, s*w*.34, 2.4, 7.5, w*.3, .18, .2, 'f1ece0', 'wood', 'lo')
                for i in range(6): A(C, s*(w*.22+i*w*.05), 1.55, 7.5, .13, 1.7, .13, 'f1ece0', 'wood', 'lo')
    def shop(self, M, x, z, text, col='c2443c', trim='f3ead4', w=8., yaw=0., lit=False):
        C = M@T(x, 0, z, 0, yaw); A = self.A; A(C, 0, 4.4, 0, w, 8.8, 6, col, 'brick', 'lo', seed=x); A(C, 0, 8.95, 0, w+.6, .5, 6.6, trim, 'wood', 'lo'); self.sign(C, 0, 7.1, 3.12, w*.86, 1.5, text, col, trim)
        for i in range(8): A(C, -w/2+w*(i+.5)/8, 5.55, 3.75, w/8, .12, 1.7, trim if i % 2 else col, 'fabric', 'lo', rot=(.45, 0, 0))
        self.window(C, w*.2, 2.9, 3.1, w*.46, 3., trim, 'ffd98a' if lit else '7fb4c8', 1.4 if lit else .4, 2); self.door(C, -w*.28, 0, 3.1, 2., 4.9, '2d6a5f', trim); r = np.random.default_rng(int(abs(x))+1)
        for i in range(9): A(C, w*.2+(i % 5-2)*.62, 1.75+(i//5)*.9, 3.32, .44, .62, .3, r.choice(['e8a0b8', 'f2d04a', '6cc0b0', 'e0603a']), 'plain', 'locyl', r=.1)
    def clocktower(self, M, x, z, hour=9*pi/6):
        A = self.A; A(M, x, 9, z, 5, 18, 5, 'a08a68', 'brick', 'lo'); A(M, x, 18.4, z, 6, .8, 6, 'e4d6b4', 'wood', 'lo'); A(M, x, 20.6, z, 6.4, 4, 6.4, '3a4d5c', 'shingle', 'lo', taper=.05)
        A(M, x, 14.4, z+2.52, 4.2, .2, 4.2, '6d4422', 'wood', 'cyl', rot=(pi/2, 0, 0)); A(M, x, 14.4, z+2.6, 3.7, .2, 3.7, 'fff1c4', 'glow', 'cyl', rot=(pi/2, 0, 0), glow=1.1)
        for i in range(12): A(M, x+1.5*sin(i*pi/6), 14.4+1.5*cos(i*pi/6), z+2.75, .14, .34, .05, '20140e', 'plain', 'lo', rot=(0, 0, -i*pi/6))
        for a, l, w in ((hour, .85, .2), (0., 1.3, .13)): A(M, x+l/2*sin(a), 14.4+l/2*cos(a), z+2.8, w, l, .05, '20140e', 'plain', 'lo', rot=(0, 0, -a))
    def table(self, M, x, z, w=5., d=2.6, col='a8683a', h=2.4): self.A(M, x, h, z, w, .24, d, col, 'wood', r=.06); [self.A(M, x+i*(w/2-.3), h/2, z+j*(d/2-.3), .26, h, .26, col, 'wood', 'lo') for i in (-1, 1) for j in (-1, 1)]
    def room(self, wall, wmat, floor, fmat, w=20., dn=-9., df=13., h=9.5, trim='7a4526', ceil='ece4d2', wains=None, lights='panel'):
        A = self.A; c = (dn+df)/2; L = df-dn
        A(I, 0, -.15, c, w, .3, L, floor, fmat, 'lo'); A(I, 0, h+.15, c, w, .3, L, ceil, 'plaster', 'lo', cast=False)
        for x, z, a, b in ((0, dn-.15, w, .3), (0, df+.15, w, .3), (-w/2-.15, c, .3, L), (w/2+.15, c, .3, L)):
            A(I, x, h/2, z, a, h, b, wall, wmat, 'lo', cast=False); f = 1 if x > 0 or z > 0 else -1; ox, oz = (-f*.2 if a < 1 else 0), (-f*.2 if b < 1 else 0)
            A(I, x+ox, .3, z+oz, a, .6, b, trim, 'wood', 'lo', cast=False); A(I, x+ox, h-.2, z+oz, a, .4, b, trim, 'wood', 'lo', cast=False)
            if wains: A(I, x+ox*.5, 1.6, z+oz*.5, a, 3.2, b, wains, 'siding', 'lo', cast=False); A(I, x+ox, 3.25, z+oz, a, .2, b, trim, 'wood', 'lo', cast=False)
        if lights == 'panel':
            for i in (-1, 0, 1):
                for j in range(4): A(I, i*6, h-.05, dn+3+j*5.4, 2.6, .12, 1.3, 'fffaf0', 'glow', 'lo', glow=2.2, cast=False)
            for i in range(7): A(I, -9+i*3, h-.02, c, .07, .06, L, '9a948a', 'plain', 'lo', cast=False)
            for j in range(8): A(I, 0, h-.02, dn+j*3, w, .06, .07, '9a948a', 'plain', 'lo', cast=False)
        else: A(I, 0, h-.8, 0, .1, 1.6, .1, '2a2320', 'plain', 'lo', cast=False); A(I, 0, h-1.9, 0, 1.7, .8, 1.7, 'e9c06a', 'glow', 'locyl', taper=.45, glow=1.5, cast=False)

SEATS = [(x, z) for z in (-5.2, -1.2) for x in (-6.4, -3.2, 0, 3.2, 6.4)]
def s_class(k):
    A = k.A; k.room('d6c39a', 'plaster', '7f8676', 'tile', trim='5a3a26', wains=None); k.sign(I, 0, 5.6, -8.85, 8, 3.4, 'Monday/3 x 4 = 12     7 x 8 = 56/9 - 5 = 4     6 + 7 = 13', '1f4a42', '9db5a8', 'chalk'); A(I, 0, 3.75, -8.6, 8.4, .2, .4, '9a6236', 'wood', 'lo')
    k.shelf(I, -7.4, -8.2, 4, 5, 3, 1); k.shelf(I, 7.4, -8.2, 4, 5, 3, 2)
    for i in range(9): A(I, -9.8, 4.4+(i % 3)*1.1, -5+i//3*1.4, .06, .95, 1., ['d8a23a', '2f7f86', 'b0463a', '6c4f86', '5f8f45'][i*7 % 5], 'plain', 'lo')
    for z in (-5, 0, 5): k.window(I@T(9.85, 5.4, z, 0, -pi/2), 0, 0, 0, 3.8, 4., '3a3f4a', '8fc7ea', .8, 2)
    for x, z in SEATS: k.desk(I, x, z)
    k.table(I, 0, 9.5, 5.5, 2.4, '7a4526')
    A(I, 5.4, 7.6, -8.75, 1.5, .16, 1.5, '2a2320', 'plain', 'cyl', rot=(pi/2, 0, 0)); A(I, 5.4, 7.6, -8.65, 1.25, .16, 1.25, 'f6f0df', 'plain', 'cyl', rot=(pi/2, 0, 0)); A(I, 5.4, 7.8, -8.52, .08, .48, .04, '1a1614', 'plain', 'lo'); A(I, 5.56, 7.6, -8.52, .36, .08, .04, '1a1614', 'plain', 'lo')
def s_cafeteria(k):
    A = k.A; k.room('e0cfa8', 'plaster', '8a8c82', 'tile', trim='1d4a48'); A(I, 0, 1.6, -7.6, 17, 3.2, 1.8, '1f5a56', 'siding', 'lo'); A(I, 0, 3.25, -7.5, 17.4, .22, 2.2, 'c9ced0', 'metal', 'lo'); A(I, 0, 7.4, -7.6, 18, 1.7, 1.4, '16403f', 'plain', 'lo')
    for x, t in ((-6, 'HOT LUNCH'), (0, 'CAFETERIA'), (6, 'MILK & FRUIT')): k.sign(I, x, 7.4, -6.85, 4.6, 1., t, '16403f', 'f4ecd6', 'plain')
    for i in range(26): A(I, -8+i*.64, 3.62, -7.1+.4*(i % 2), .5, .5, .5, ['c8322a', '6fa52f', 'e8a02c'][i//3 % 3], 'plain', 'cyl', r=.23)
    for z in (-3.6, 1.6, 6.8):
        for x in (-5, 5):
            A(I, x, 2.4, z, 7.4, .22, 2.4, '7fcdb8', 'plain', r=.06); A(I, x, 1.2, z, .5, 2.4, 1.2, '3a3f4a', 'metal', 'lo'); z < 5 and [k.chair(I, x+i*2.3, z-1.9, 'c98f22') for i in (-1, 0, 1)]
            for i in (-1, 1): A(I, x+i*2.2, 2.56, z+.2, 1.5, .1, 1.1, 'b8bcc0', 'metal', r=.04); A(I, x+i*2.2+.3, 2.78, z+.2, .42, .4, .42, 'c8322a', 'plain', 'cyl', r=.18); A(I, x+i*2.2-.35, 2.74, z+.2, .6, .3, .6, 'd9a050', 'plain', r=.08)
def s_hall(k):
    A = k.A; k.room('d8cba8', 'plaster', 'a7a294', 'tile', w=11., dn=-24., trim='2f7f78', wains='3f9088')
    for s in (-1, 1):
        for i in range(14):
            C = I@T(s*5.3, 0, -22+i*1.7, 0, -s*pi/2); A(C, 0, 3.2, 0, 1.6, 6.2, .8, '3f8f86', 'plain', 'lo', r=.04); [A(C, 0, 5.1+j*.28, .42, .9, .08, .06, '1d4a48', 'plain', 'lo') for j in range(3)]; A(C, .5, 3.1, .45, .14, .4, .12, 'c9ced0', 'metal', 'lo')
    k.door(I, 0, 0, -23.8, 3.4, 6.6, '7c3b22'); k.sign(I, 0, 7.8, -23.7, 4, 1., 'EXIT', '9a2a22')
def s_bedroom(k):
    A = k.A; k.room('6fa7ae', 'paper', 'a5683a', 'planks', w=17., trim='7a4224', lights='lamp', wains='e6e0d0'); bx = -3.2
    A(I, bx, .9, -5.4, 4.6, 1., 6.6, '6d3a1f', 'wood', r=.08); A(I, bx, 1.6, -5.4, 4.3, .7, 6.4, 'f0ebdf', 'fabric', r=.2); A(I, bx, 1.75, -4.4, 4.55, .75, 4.5, 'a03030', 'quilt', r=.18); A(I, bx, 2.6, -8.6, 4.9, 3.6, .4, '6d3a1f', 'wood', r=.1); A(I, bx, 2.15, -7.6, 2.8, .7, 1.4, 'faf6ea', 'fabric', r=.3)
    k.window(I, 3.6, 5.3, -8.85, 3.6, 3.6, '8a5230', '8fc7ea', .7, 1, 'f3eee2'); A(I, .5, 1.1, -7.9, 1.6, 2.2, 1.5, '8a5230', 'wood', r=.05); A(I, .5, 2.5, -7.9, .5, .6, .5, '3f7f86', 'plain', 'locyl'); A(I, .5, 3.2, -7.9, 1.1, .8, 1.1, 'ffd890', 'glow', 'locyl', taper=.6, glow=1.4, cast=False)
    A(I, .6, .03, 1., 7, .06, 5, '35657a', 'paper', 'cyl', r=.02); k.shelf(I, 7.4, -4, 4, 5, 3, 4, -pi/2); k.door(I@T(-8.35, 0, 3, 0, pi/2), 0, 0, 0, 2.8, 6.4)
    k.sign(I, -3.2, 6.6, -8.8, 1.9, 1.5, 'DREAM/BIG', 'e8b84a', '7a2f1d'); A(I, 6.4, .7, -7.6, 1.8, 1.4, 1.5, 'c2443c', 'wood', r=.1); A(I, 5.2, .5, -5.8, 1., 1., 1., 'e8a02c', 'plain', 'cyl', r=.48)
def s_kitchen(k):
    A = k.A; k.room('e9ddb8', 'paper', 'b98a55', 'planks', w=18., trim='2f6f62', lights='lamp', wains='4f9a88'); A(I, 0, 1.7, -7.8, 15, 3.4, 2, '3a7d70', 'siding', 'lo'); A(I, 0, 3.5, -7.7, 15.2, .25, 2.3, 'c99a62', 'wood', 'lo'); k.window(I, 0, 6.2, -8.85, 4, 2.8, 'f1ece0', '8fc7ea', .75, 1, 'c8483c')
    for s in (-1, 1): A(I, s*5.4, 6.2, -8.4, 4, .18, 1.1, '8a5230', 'wood', 'lo'); [A(I, s*5.4-1.5+i*.6, 6.6, -8.3, .42, .6, .42, ['c8483c', 'e9d9a8', '3f7f86', 'e0a030'][i % 4], 'plain', 'locyl', r=.08) for i in range(6)]
    A(I, 6.6, 3.2, -7.7, 2.6, 6.4, 2.2, 'dfe3e0', 'metal', r=.15); A(I, -5., 3.9, -7.6, .9, .7, .9, '3a3f4a', 'metal', 'locyl'); k.table(I, 0, -.6, 6.4, 3.4, 'a87a4e'); [k.chair(I, x, -3.2, '8a4a26') for x in (-1.8, 1.8)]
    for x in (-1.8, 1.8): A(I, x, 2.58, -.4, 1.3, .08, 1.3, 'f6f3ea', 'plain', 'cyl', r=.03); A(I, x*1.55, 2.85, -1.3, .4, .7, .4, 'dbe9ee', 'plain', 'locyl')
def s_living(k):
    A = k.A; k.room('b98a5a', 'paper', '8a5230', 'planks', w=18., trim='5a2c1a', lights='lamp', wains='7a4526'); A(I, 0, .9, -6, 6.4, 1.2, 2.6, '3f6f5a', 'fabric', r=.25); A(I, 0, 2.2, -7.1, 6.4, 2.4, .9, '3f6f5a', 'fabric', r=.3); [A(I, s*3.1, 1.5, -6, .9, 1.8, 2.7, '3f6f5a', 'fabric', r=.28) for s in (-1, 1)]
    k.shelf(I, -7, -8.1, 3.6, 6.4, 4, 8); A(I, 6.6, 4.7, -8.2, 4, 9.4, 1.4, '9a4a38', 'brick', 'lo'); A(I, 6.6, 1.6, -7.4, 2.4, 2.8, .3, '0d0a0a', 'plain', 'lo'); [b for b in [A(I, 6.6+i*.45, 1., -7.2, .5, 1.1+.4*(i % 2), .3, 'ff8a2a', 'glow', 'locyl', taper=.1, glow=3., cast=False) for i in (-1, 0, 1)]]
    A(I, 6.6, 3.5, -7.2, 4.4, .3, 1.2, '5a2c1a', 'wood', 'lo'); k.window(I, 0, 6, -8.85, 3.6, 3.2, '5a2c1a', '35507e', .5, 1, '8c2f2a'); A(I, 0, .04, -1, 9, .07, 6, '8c2f2a', 'paper', 'lo'); A(I, 0, 1, -2.6, 3.4, .2, 1.8, '6d3a1f', 'wood', r=.05); [A(I, s*1.4, .5, -2.6, .2, 1, 1.4, '6d3a1f', 'wood', 'lo') for s in (-1, 1)]
def ground(k, col='5f8f3a'):
    k.A(I, 0, -.3, 0, 240, .5, 240, col, 'grass', 'lo'); r = np.random.default_rng(2)
    for i in range(11): a = -2.6+i*.52; k.A(I, 110*sin(a), 4, -110*cos(a)+15, 60, r.uniform(16, 34), 44, '4a7a58', 'grass', 'locyl', r=6, taper=.25)
def s_street(k, lit=False):
    A = k.A; ground(k); A(I, 0, -.04, 0, 13, .16, 150, '6d7078', 'asphalt', 'lo'); [A(I, 0, .05, -60+i*5, .3, .02, 2.4, 'e8dfc4', 'plain', 'lo') for i in range(26)]
    for s in (-1, 1): A(I, s*9.2, .06, 0, 5.4, .32, 150, 'bfb39c', 'paving', 'lo'); A(I, s*6.4, .08, 0, .4, .4, 150, 'd8d2c4', 'plain', 'lo')
    for i, (t, c) in enumerate((('CANDY', 'c2443c'), ('BAKERY', 'c98a3a'), ('TOYS', '3f6fa8'))): k.shop(I, -15.2, 4-i*10, t, c, yaw=pi/2, lit=lit)
    for i, (c, m, d) in enumerate((('5f9a97', 'siding', 'e0a321'), ('a4553f', 'brick', '2d6a5f'), ('d9c48a', 'siding', '8c2f2a'))): k.house(I, 16.4, 4-i*12, 9, 8, c, m, door=d, yaw=-pi/2, lit=lit)
    for z in (9, -6, -21): [k.lamp(I, s*7.2, z, lit) for s in (-1, 1)]
    for i in range(6): k.tree(I, (-1)**i*(11.3), 10-i*7.2, .85, seed=i)
    k.clocktower(I, 0, -44); [k.house(I, s*13, -44, 11, 9, 'a4553f' if s > 0 else 'd9c48a', 'brick' if s > 0 else 'siding', lit=lit) for s in (-1, 1)]
    for x, z in ((-15, 24), (15, 24)): k.house(I, x, z, 10, 8, '9a6a8a' if x < 0 else '6a8a5f', yaw=pi, lit=lit)
    k.house(I, 0, 40, 14, 10, 'b0644a', 'brick', yaw=pi, lit=lit); [k.pine(I, -30+i*5.2, -62, 1.7) for i in range(12)]
def s_porch(k, lit=False):
    A = k.A; ground(k); k.house(I, 0, -9.5, 13, 10, '3f7f7a', 'siding', door='1f5a48', lit=lit, porch=True); A(I, 0, -.02, 6, 3, .1, 13, 'b8ab94', 'paving', 'lo'); A(I, 0, -.03, 16, 120, .12, 8, '6d7078', 'asphalt', 'lo'); A(I, 0, .02, 10.6, 120, .2, 2.6, 'bfb39c', 'paving', 'lo')
    k.fence(I, -11, -2.2, 6.5); k.fence(I, 2.2, 11, 6.5); [k.bush(I, x, -.4, .9) for x in (-5.5, -4, 4, 5.5)]; k.tree(I, -10, -1, 1.2, seed=3); k.tree(I, 11, -4, 1.3, seed=4); k.lamp(I, 4.6, 9.8, lit)
    A(I, -2.9, 1.3, 8.2, .3, 2.6, .3, 'f1ece0', 'wood', 'lo'); A(I, -2.9, 2.9, 8.2, 1., .9, 1.5, '2d6a5f', 'metal', r=.25); [k.house(I, s*19, -10, 10, 8, 'd9c48a' if s < 0 else 'a4553f', lit=lit) for s in (-1, 1)]; [k.house(I, s*11, 27, 11, 9, 'a4553f' if s < 0 else '9a6a8a', yaw=pi, lit=lit) for s in (-1, 1)]
def s_square(k, lit=False):
    A = k.A; ground(k); A(I, 0, -.02, -4, 44, .14, 44, 'b8ab94', 'paving', 'lo'); k.clocktower(I, 0, -20); k.shop(I, -13, -17, 'BANK', '8d8a7c', lit=lit); k.shop(I, 13, -17, 'SCHOOL', 'a4553f', w=10., lit=lit); [k.house(I, s*22, 0, 9, 8, 'd9c48a' if s < 0 else '5f9a97', yaw=-s*pi/2, lit=lit) for s in (-1, 1)]
    A(I, 0, .45, -9, 6, .9, 6, 'a89e8c', 'brick', 'cyl'); A(I, 0, 1.2, -9, 1.6, 2.2, 1.6, 'a89e8c', 'brick', 'locyl'); A(I, 0, .86, -9, 5.2, .1, 5.2, '4fa3c0', 'metal', 'cyl'); [k.lamp(I, x, z, lit) for x in (-8, 8) for z in (-9, 4)]; [k.tree(I, x, z, 1., seed=int(x)+20) for x, z in ((-14, -6), (14, -6), (-15, 8), (15, 8))]; [k.house(I, x, 27, 10, 8, c, yaw=pi, lit=lit) for x, c in ((-12, 'a4553f'), (0, '5f9a97'), (12, 'd9c48a'))]
def s_field(k):
    ground(k, '67a03c'); r = np.random.default_rng(1); [k.b.lock(I, (x, 0, z), (x+.1, h, z+.05), .12, .05, '6fae3f', .1, 'plain') for x, z, h in zip(r.uniform(-14, 14, 260), r.uniform(-14, 6, 260), r.uniform(.3, .8, 260))]
    [k.pine(I, x, -30+3*sin(x), 1.6) for x in range(-40, 41, 6)]; k.tree(I, -9, -9, 1.5, seed=1); k.tree(I, 12, -14, 1.6, seed=2); k.fence(I, -20, 20, -18)
    for x, z in zip(r.uniform(-9, 9, 26), r.uniform(-9, 4, 26)): k.A(I, x, .55, z, .3, .14, .3, r.choice(['f4e04a', 'f7f3ea', 'e0607a']), 'plain', 'locyl')
def s_forest(k):
    ground(k, '3f5f2c'); r = np.random.default_rng(6); k.A(I, 0, -.02, 0, 4.4, .1, 80, '7a5a38', 'plaster', 'lo')
    for i in range(46):
        x, z = r.uniform(4, 26)*(-1)**i, r.uniform(-34, 13); (k.pine if i % 3 else k.tree)(I, x, z, r.uniform(1.1, 1.9))
    [k.bush(I, r.uniform(3.5, 12)*(-1)**i, r.uniform(-14, 6), 1.1, '2f5f2a') for i in range(14)]; [k.A(I, r.uniform(3, 9)*(-1)**i, .3, r.uniform(-12, 5), 1.4, .9, 1.1, '77756e', 'plaster', 'locyl', r=.4) for i in range(8)]
def s_void(k): k.A(I, 0, -.15, 0, 120, .3, 120, '3a3c48', 'plaster', 'lo')
SETS = dict(class_=s_class, cafeteria=s_cafeteria, hall=s_hall, bedroom=s_bedroom, kitchen=s_kitchen, living=s_living, street=s_street, porch=s_porch, square=s_square, field=s_field, forest=s_forest, void=s_void); SETS['class'] = SETS.pop('class_')
# camera stays inside: x half width, y max, z min, z max
BOUNDS = {'class': (9.4, 9, -8, 12.4), 'cafeteria': (9.4, 9, -6, 12.4), 'hall': (4.7, 9, -23, 12.4), 'bedroom': (7.9, 9, -8, 12.4), 'kitchen': (8.4, 9, -6, 12.4), 'living': (8.4, 9, -6, 12.4)}
DEFAULT_LIGHT = {'class': 'room', 'cafeteria': 'room', 'hall': 'room', 'bedroom': 'room', 'kitchen': 'room', 'living': 'cozy'}
LAMPS = {('living', '*'): [((6.6, 1.6, -5.8), 1.6, (1.9, .8, .25))], ('bedroom', 'bedtime'): [((.5, 3.4, -7.2), 1.2, (1.6, .95, .4))], ('street', 'night'): [((7.2, 6.6, -6), 2.2, (1.8, 1.2, .5)), ((-7.2, 6.6, -6), 2.2, (1.8, 1.2, .5)), ((7.2, 6.6, 9), 2.2, (1.8, 1.2, .5))],
         ('porch', 'night'): [((0, 6., -3.4), 2.4, (1.9, 1.2, .5)), ((4.6, 6.8, 9.8), 2., (1.8, 1.2, .5))], ('square', 'night'): [((8, 6.6, 4), 2.2, (1.8, 1.2, .5)), ((-8, 6.6, 4), 2.2, (1.8, 1.2, .5)), ((-8, 6.6, -9), 2., (1.8, 1.2, .5))]}

def prop(k, name, M, t, lt, o):
    """Moving or hand-held things. o: options from the shot."""
    A = lambda *a, **q: k.A(M, *a, **q); c = o.get('color'); L = lambda p, q, w, d, col, tp=.1, mat='plain': k.b.lock(M, p, q, w, d, col, tp, mat); wob = sin(t*9)*.05
    if name in ('note', 'poster', 'sign', 'book', 'newspaper'):
        w, h = o.get('size', dict(note=(1.5, 1.9), poster=(2.6, 3.4), sign=(4.6, 2.2), book=(1.7, 2.1), newspaper=(3.2, 2.3))[name]); k.sign(M, 0, 0, 0, w, h, o.get('text', ' '), c or dict(sign='e8b32a', book='7a2f2a').get(name, 'f3ecd9'), o.get('ink', '1b1718' if name != 'book' else 'f0d28a'), 'sign' if name in ('sign', 'book') else 'paper', d=.3 if name == 'book' else .07)
        if name == 'sign': [A(s*w*.36, -h/2-1.2, -.1, .22, 2.6, .22, '5a3a24', 'wood', 'lo') for s in (-1, 1)]
        if name == 'book': A(0, 0, -.04, w-.1, h-.1, .3, 'f3ecd9', 'plain', 'lo')
    elif name == 'box': A(0, .7, 0, 1.6, 1.4, 1.6, c or 'b98450', 'wood', r=.04); A(0, 1.46, -.8*min(1, lt*3)*o.get('open', 0), 1.7, .2, 1.7, c or 'a5713f', 'wood', rot=(-1.1*min(1, lt*3)*o.get('open', 0), 0, 0)); A(0, .7, .82, .4, .4, .08, 'e0b030', 'metal')
    elif name == 'gift': A(0, .7, 0, 1.6, 1.4, 1.6, c or 'c2342c', 'plain', r=.05); A(0, .7, 0, .3, 1.43, 1.64, 'f2cf4a', 'fabric'); A(0, .7, 0, 1.64, 1.43, .3, 'f2cf4a', 'fabric'); [A(s*.32, 1.6, 0, .6, .3, .3, 'f2cf4a', 'fabric', 'cyl', r=.14, rot=(0, 0, s*.5)) for s in (-1, 1)]
    elif name == 'phone': A(0, 0, 0, .8, 1.5, .12, '17181d', 'metal', r=.06); A(0, 0, .07, .68, 1.3, .02, c or '7fd0ff', 'glow', glow=1.8)
    elif name == 'flashlight': A(0, 0, .1, .4, .4, 1.3, '23262e', 'metal', r=.12); A(0, 0, .8, .56, .56, .3, 'fff3c0', 'glow', r=.12, glow=5.)
    elif name == 'candle': A(0, .4, 0, .3, .8, .3, 'f4ecd6', 'plain', 'cyl'); A(0, 1., 0, .2, .45+wob, .2, 'ffb03a', 'glow', 'cyl', taper=.05, glow=5.)
    elif name == 'key': A(0, .5, 0, .6, .16, .6, c or 'e0b030', 'metal', 'cyl', rot=(pi/2, 0, 0)); A(0, -.2, 0, .14, 1.1, .12, c or 'e0b030', 'metal'); [A(.18, -.45-i*.22, 0, .3, .1, .12, c or 'e0b030', 'metal') for i in (0, 1)]
    elif name == 'door': k.door(M, 0, 0, 0, col=c or '7c3b22', open=o.get('open', 0)*min(1, lt*2.4))
    elif name == 'bed': A(0, .9, 0, 4.6, 1., 6.6, '6d3a1f', 'wood', r=.08); A(0, 1.6, 0, 4.3, .7, 6.4, 'f0ebdf', 'fabric', r=.2)
    elif name == 'blanket': A(0, 0, 0, 4.7, .9, 4.6, c or 'a03030', o.get('mat', 'quilt'), r=.35)
    elif name == 'table': k.table(M, 0, 0, col=c or 'a8683a')
    elif name == 'desk': k.desk(M, 0, 0, seat=o.get('seat', True))
    elif name == 'chair': k.chair(M, 0, 0, c or 'e0a321')
    elif name == 'pancakes':
        n = o.get('n', 7); [A(.05*sin(i*2), .12+i*.2, .05*cos(i*3), 1.7, .2, 1.7, 'd9903f', 'plaster', 'cyl', r=.09) for i in range(n)]; A(.0, .1+n*.2, 0, 1.3, .1, 1.2, '7a3514', 'metal', 'cyl', r=.04); A(0, .28+n*.2, 0, .5, .28, .5, 'ffe27a', 'plain', r=.06)
    elif name == 'apple': A(0, 0, 0, .72, .7, .72, c or 'd2261f', 'metal', 'cyl', r=.32); A(0, .42, 0, .07, .3, .07, '4a2c18', 'plain', 'lo')
    elif name == 'cake': A(0, .5, 0, 2.2, 1., 2.2, c or 'f4c6d2', 'plain', 'cyl', r=.12); A(0, 1.05, 0, 2.3, .25, 2.3, 'fff6ea', 'plain', 'cyl', r=.12); [A(.7*sin(i*1.26), 1.45, .7*cos(i*1.26), .12, .6, .12, '6cc0e0', 'plain', 'locyl') for i in range(5)]; [A(.7*sin(i*1.26), 1.88, .7*cos(i*1.26), .14, .3, .14, 'ffb03a', 'glow', 'locyl', taper=.1, glow=4.) for i in range(5)]
    elif name == 'watch': A(0, 0, 0, 1., .2, 1., 'e0b030', 'metal', 'cyl', rot=(pi/2, 0, 0)); A(0, 0, .08, .8, .2, .8, 'fff8e4', 'plain', 'cyl', rot=(pi/2, 0, 0)); a = t*o.get('speed', .5); A(.14*sin(a), .14*cos(a), .22, .06, .34, .03, '1a1614', rot=(0, 0, -a))
    elif name == 'clock': a = o.get('hour', 0)*pi/6; A(0, 0, 0, 3, .3, 3, '6d3a1f', 'wood', 'cyl', rot=(pi/2, 0, 0)); A(0, 0, .1, 2.6, .3, 2.6, 'fff4d8', 'plain', 'cyl', rot=(pi/2, 0, 0)); [A(1.08*sin(i*pi/6), 1.08*cos(i*pi/6), .27, .08, .22, .03, '1a1614', rot=(0, 0, -i*pi/6)) for i in range(12)]; [A(l/2*sin(q), l/2*cos(q), .3, w, l, .04, '1a1614', rot=(0, 0, -q)) for q, l, w in ((a, .62, .14), (a*12+.0, .98, .09))]
    elif name == 'dog':
        f = c or 'c98a4a'; w = sin(t*11)*.4 if o.get('walk') else 0; A(0, 1., 0, .9, .8, 1.6, f, 'knit', r=.25); A(0, 1.65, .95, .95, .85, .85, f, 'knit', r=.25); A(0, 1.5, 1.45, .5, .4, .5, 'f4e6cc', 'plain', r=.15); A(0, 1.65, 1.72, .2, .16, .12, '17120f', 'metal', r=.06); [A(s*.24, 1.85, 1.38, .15, .2, .08, '17120f', 'metal', r=.04) for s in (-1, 1)]; [A(s*.5, 1.75, .9, .16, .7, .45, '7a4a26', 'knit', r=.08) for s in (-1, 1)]; [A(s*.3, .35, z, .26, .75, .28, f, 'knit', r=.08, rot=(w*s*(1 if z > 0 else -1), 0, 0)) for s in (-1, 1) for z in (-.55, .55)]; A(0, 1.5, -.95, .2, .8, .2, f, 'knit', r=.08, rot=(-.7, 0, .5*sin(t*14)))
    elif name == 'cat':
        f = c or '2a2730'; A(0, .8, 0, .7, .65, 1.4, f, 'knit', r=.25); A(0, 1.35, .75, .85, .75, .7, f, 'knit', r=.25); [L((s*.28, 1.62, .75), (s*.34, 2.05, .75), .3, .18, f, .1, 'knit') for s in (-1, 1)]; [A(s*.2, 1.4, 1.1, .2, .22, .06, 'e8d84a', 'glow', r=.08, glow=1.3) for s in (-1, 1)]; [A(s*.2, 1.4, 1.14, .06, .2, .04, '0a0a0c') for s in (-1, 1)]; [A(s*.22, .3, z, .2, .65, .2, f, 'knit', r=.07) for s in (-1, 1) for z in (-.5, .5)]; A(0, 1.3, -.85, .16, 1.1, .16, f, 'knit', r=.07, rot=(-.35, 0, .35*sin(t*3)))
    elif name == 'bird': f = c or '3f6fd0'; A(0, 0, 0, .7, .65, .9, f, 'knit', r=.3); A(0, .5, .35, .55, .5, .5, f, 'knit', r=.22); L((0, .5, .6), (0, .45, 1.), .2, .14, 'f0a02a'); [A(s*.18, .58, .56, .1, .13, .08, '101010', r=.04) for s in (-1, 1)]; [A(s*.6, .1, 0, .8, .1, .6, f, 'knit', r=.04, rot=(0, 0, s*.8*sin(t*18))) for s in (-1, 1)]
    elif name == 'crow_giant' or name == 'shadow':
        f = '08070c'; h = 9.; A(0, h*.42, 0, 2.6, h*.8, 1.5, f, 'plain', 'cyl', r=.6, taper=.7); A(0, h*.9, 0, 2., 2.1, 1.9, f, 'plain', 'cyl', r=.8); [A(s*.42, h*.93, .92, .42, .3, .1, c or 'fff2b0', 'glow', r=.12, glow=5.) for s in (-1, 1)]; [k.b.lock(M, (s*1.1, h*.72, 0), (s*(2.7+.2*sin(t*2)), h*.28, 1.3), .5, .5, f, .6, 'plain') for s in (-1, 1)]; [k.b.lock(M, (s*2.6, h*.3, 1.2), (s*(2.5+i*.25), h*.16, 1.7+.1*i), .16, .16, f, .1, 'plain') for s in (-1, 1) for i in range(4)]
    elif name == 'bubble': A(0, 0, 0, 1.6, 1.6, 1.6, c or 'ff8cc0', 'metal', 'cyl', r=.78)
    elif name == 'coin': A(0, 0, 0, .9, .14, .9, 'f0c040', 'metal', 'cyl', rot=(pi/2, t*4, 0))
    elif name == 'umbrella': A(0, 0, 0, .1, 3.4, .1, '3a2a20', 'wood', 'locyl'); A(0, 1.7, 0, 3.6, .9, 3.6, c or 'c2342c', 'fabric', 'cyl', taper=.08)
    elif name == 'bicycle':
        f = c or 'd22a24'
        for z in (-1.3, 1.3):
            for i in range(16): a = i*pi/8+t*o.get('spin', 6); A(0, .95+.85*sin(a), z+.85*cos(a), .13, .36, .13, '1d1d20', 'plain', 'lo', rot=(-a, 0, 0));
            for i in range(4): A(0, .95, z, .03, 1.65, .03, 'c9ced0', 'metal', 'lo', rot=(i*pi/4+t*o.get('spin', 6), 0, 0))
        L((0, .95, -1.3), (0, 2., -.6), .13, .13, f, 1., 'metal'); L((0, 2., -.6), (0, 2.1, .9), .13, .13, f, 1., 'metal'); L((0, .95, 1.3), (0, 2.7, .8), .13, .13, f, 1., 'metal'); L((0, .9, -.1), (0, 2.1, .9), .13, .13, f, 1., 'metal'); L((0, .9, -.1), (0, 2.3, -.65), .13, .13, f, 1., 'metal'); A(0, 2.35, -.65, .5, .16, .8, '3a2418'); A(0, 2.75, .8, 1.7, .12, .12, 'c9ced0', 'metal'); A(0, 2.2, 1.7, 1.4, .9, 1., 'c08a46', 'knit', r=.12)
    elif name == 'machine': A(0, 2., 0, 3., 4., 2., c or '5d7f8f', 'metal', r=.15); [A(-.8+i*.8, 3., 1.03, .5, .5, .1, ['e0402a', 'f0c040', '4fc070'][i], 'glow', 'lo', glow=.6+2.4*(int(t*5+i) % 3 == 0)) for i in range(3)]; A(0, 1.6, 1.03, 1.8, 1., .1, '14202a', 'glow', glow=.3); [A(s*.9, 4.6, 0, .3, 1.6, .3, '9aa4aa', 'metal', 'cyl') for s in (-1, 1)]
    elif name == 'gravestone': A(0, 1.2, 0, 1.9, 2.4, .5, '8a8c8f', 'plaster', r=.22); k.sign(M, 0, 1.4, .27, 1.5, 1.1, o.get('text', 'R.I.P.'), '8a8c8f', '2a2a2e', 'plain', d=.04)
    elif name == 'crack': [L((x, 0, z), (x+dx, .04, z+dz), .14, .05, '0b0a0c', .5) for x, z, dx, dz in ((0, 0, 1.3, .6), (0, 0, -1.2, .7), (0, 0, .3, -1.3), (1.2, .6, .7, -.5), (-1.1, .7, -.8, .3))]
    elif name == 'fire': [A(.45*sin(i*2.1), .6+.25*sin(t*13+i*2), .4*cos(i*2.1), .8, 1.4+.4*sin(t*11+i), .8, ['ff5a1a', 'ffa02a', 'ffd84a'][i % 3], 'glow', 'locyl', taper=.05, glow=3.2, cast=False) for i in range(7)]
    elif name == 'ball': A(0, 0, 0, 1., 1., 1., c or 'e0402a', 'plain', 'cyl', r=.48)
    elif name == 'crawler':
        n = o.get('n', 14); f = c or 'a8616a'
        for i in range(n): q = i*.42; x = .28*sin(q*1.4-t*3); y = .28+.05*sin(q*2-t*9); A(x, y, -q, .62-.25*i/n, .5-.2*i/n, .5, f, 'skin', 'cyl', r=.2); [k.b.lock(M, (x+s*.2, y, -q), (x+s*(.85+.1*sin(t*12+i)), .02, -q+.25*sin(t*12+i*1.7)), .13, .13, f, .4, 'skin') for s in (-1, 1)]
        A(.28*sin(-t*3), .36, .35, .75, .6, .75, f, 'skin', 'cyl', r=.26); [A(.28*sin(-t*3)+s*.18, .5, .66, .16, .16, .1, '0c0608', 'metal', r=.07) for s in (-1, 1)]
    elif name == 'broom': A(0, 0, 0, .16, 4.4, .16, c or 'a8703a', 'wood', 'locyl'); A(0, 2.5, 0, 1.2, .9, .5, 'e0b860', 'hair', taper=1.3)
    elif name == 'ruler':
        h = o.get('h', 20); A(0, h/2, 0, 1., h, .2, 'e0b24a', 'wood'); [A(-.28 if i % 2 else -.15, i*h/40, .12, .4 if i % 2 else .66, .07, .04, '20140e') for i in range(1, 40)]
    elif name == 'block': w, h, d = o.get('size', (1, 1, 1)); A(0, 0, 0, w, h, d, c or 'c9b48a', o.get('mat', 'plain'), r=o.get('r', .06), glow=o.get('glow', 0))
    elif name == 'cylinder': w, h, d = o.get('size', (1, 1, 1)); A(0, 0, 0, w, h, d, c or 'c9b48a', o.get('mat', 'plain'), 'cyl', r=o.get('r', .06), taper=o.get('taper', 1), glow=o.get('glow', 0))
    else: raise ValueError(f'unknown prop "{name}"')
PROPS = 'note poster sign book newspaper box gift phone flashlight candle key door bed blanket table desk chair pancakes apple cake watch clock dog cat bird shadow bubble coin umbrella bicycle machine gravestone crack fire ball block cylinder crawler broom ruler'.split()

def effect(k, name, t, lt, at):
    x0, y0, z0 = at; r = np.random.default_rng(11)
    if name in ('snow', 'rain', 'leaves', 'dust', 'embers'):
        n, sp, sz, col, mat, gl = dict(snow=(170, 1.6, .09, 'ffffff', 'glow', .9), rain=(190, 17, .03, 'a9c8e8', 'glow', .7), leaves=(34, 1.8, .22, 'd98a2a', 'leaves', 0), dust=(60, -.15, .035, 'ffe9b8', 'glow', 1.3), embers=(60, -2.2, .06, 'ff9a3a', 'glow', 4.))[name]
        for a, b, c, d in r.uniform(0, 1, (n, 4)): y = (b*11-t*sp*(.7+.6*d)) % 11; k.A(I, x0+a*22-11+.5*sin(t*1.3+d*9), y, z0+c*20-10, sz, sz if name != 'rain' else .8, sz, col, mat, 'lo', r=.02, glow=gl, cast=False, rot=(t*d*3, d*6, 0) if name == 'leaves' else (0, 0, 0))
    elif name in ('burst', 'confetti', 'smoke', 'sparkle'):
        for i, (a, b, c, d) in enumerate(r.uniform(-1, 1, (46, 4))):
            v = min(1, lt*2.2); f = max(0, 1-lt/1.3)
            if name == 'smoke': q = (.4+1.2*v)*(.5+abs(d)); f and k.A(I, x0+a*1.6*v, y0+abs(b)*2*v+lt*.5, z0+c*1.6*v, q*f, q*f, q*f, 'cfc8bc', 'plaster', 'locyl', r=q*f*.45, cast=False)
            elif f: q = (.22 if name != 'sparkle' else .1)*f; k.A(I, x0+a*4.5*v, y0+(b*3+2)*v-(4.5*lt*lt if name != 'sparkle' else 0), z0+c*4.5*v, q, q, q*(.3 if name == 'confetti' else 1), ['e0402a', 'f2cf4a', '4fa3e0', '5fc070'][i % 4] if name == 'confetti' else 'ffe9a0' if name == 'sparkle' else 'b9a184', 'glow' if name == 'sparkle' else 'plain', 'lo', r=.02, glow=5. if name == 'sparkle' else 0, rot=(lt*9*a, lt*7*b, 0), cast=False)
    elif name != 'none': raise ValueError(f'unknown effect "{name}"')
EFFECTS = 'snow rain leaves dust embers burst confetti smoke sparkle flicker shake flash'.split()
