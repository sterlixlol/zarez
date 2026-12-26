from math import cos, sin, pi, sqrt

UPM = 1000
METRICS = dict(ascender=952, descender=-278, xheight=501, capheight=702)
MASTERS = (400, 600, 800)
SIZES = (14, 22, 40)


def reading(s):
    return max(0, min(1, (40-s)/26))**2.65


class P:
    def __init__(self, x, y):
        self.ops = [('M', x, y)]
        self.hole = False

    def l(self, x, y):
        self.ops.append(('L', x, y))
        return self

    def q(self, a, b, x, y):
        self.ops.append(('Q', a, b, x, y))
        return self

    def c(self, a, b, d, e, x, y):
        self.ops.append(('C', a, b, d, e, x, y))
        return self

    def __add__(self, other):
        p = P(0, 0)
        p.ops = self.ops + [('L', *other.ops[0][1:])] + other.ops[1:]
        return p

    def __neg__(self):
        p = tr(self)
        p.hole = not self.hole
        return p

    def svg(self):
        def num(v):
            return str(round(v, 2))
        return ('-' if self.hole else '') + ''.join(
            op + ' '.join(map(num, vs)) for op, *vs in self.ops) + 'Z'


def flat(*pp):
    for p in pp:
        if isinstance(p, P):
            yield p
        else:
            yield from flat(*p)


def tr(p, dx=0, dy=0, sx=1, sy=1, xy=0, yx=0):
    q = P(0, 0)
    q.ops = []
    q.hole = p.hole
    for op, *vs in p.ops:
        out = []
        for x, y in zip(vs[::2], vs[1::2]):
            out.extend((dx + sx*x + xy*y, dy + sy*y + yx*x))
        q.ops.append((op, *out))
    return q


def transform(pp, *args, **kw):
    return [tr(p, *args, **kw) for p in flat(pp)]


def poly(*pts):
    p = P(*pts[0])
    for pt in pts[1:]:
        p.l(*pt)
    return p


def box(l, b, r, h):
    return poly((l, b), (l, h), (r, h), (r, b))


def oval(l, b, r, h, stress=.06):
    m, y = (l+r)/2, (b+h)/2
    a, d = m-stress*(r-l)/2, m+stress*(r-l)/2
    u, v = y+.024*(h-b), y-.024*(h-b)
    rx, ry = (r-l)*.5, (h-b)*.5
    return (P(a, h)
            .c(a-.553*rx, h, l, u+.545*ry, l, u)
            .c(l, u-.573*ry, d-.553*rx, b, d, b)
            .c(d+.563*rx, b, r, v-.548*ry, r, v)
            .c(r, v+.574*ry, a+.556*rx, h, a, h))


def dot(x, y, r, ratio=.94):
    return oval(x-r, y-r*ratio, x+r, y+r*ratio, .085)


def glyphs(w, s=14):
    progress = (w-400)/400
    ink = progress*(.80+.20*progress)
    book = (1-progress)**1.7
    near = reading(s)
    air = .036*book+near*(.044-.006*progress)
    shoulder_room = 18*book+(22-3*progress)*near
    def u(a, b):
        return a+(b-a)*ink
    def width(a, b, ends=0):
        extra = (1-.5*ends)*a*air+ends*shoulder_room
        return round(a+(b-a)*progress*(.83+.17*progress)+extra)

    X, C, A, D = 520, 702, 732, -217
    V, H, O = u(81, 162), u(64, 110)+2*near, u(86, 167)
    B, J = V+6, H+4
    S = u(36, 61)+17*book+(19-8*progress)*near
    F = u(44, 77)+4*book+11*near
    L = u(68, 88)+shoulder_room
    thin = u(69, 116)
    os = u(11, 13)
    G = {}

    def visit(a, fn):
        if not a:
            return a
        if isinstance(a[0], str):
            return a[:1]+visit(a[1:], fn)
        if isinstance(a[0], (tuple, list)):
            return type(a)(visit(p, fn) for p in a)
        return type(a)(v for x,y in zip(a[::2], a[1::2]) for v in fn(x,y))

    def points(p):
        pts = []
        visit(p.ops, lambda x,y: pts.append((x,y)) or ())
        return pts

    def reshape(p, fn):
        q = tr(p)
        q.ops = visit(p.ops, fn)
        return q

    def join_bar(paths, edge, top):
        rim = [x for p in paths for x,y in points(p) if abs(y-edge) < 13]
        if not rim:
            return paths
        left, right = min(rim), max(rim)
        level = edge-1 if top else edge+1

        def seat(x,y):
            if abs(y-edge) >= 13:
                return x,y
            a = max(0, min(1, (min(x-left, right-x)-10)/(32+.24*S)))
            return x, y+(level-y)*a*a*(3-2*a)

        return [reshape(p,seat) for p in paths]

    def roman_diagonals(ch, paths):
        h, v = (X,V) if ch == 'м' else (C,B)
        sides = {-1: [], 1: []}
        for i,p in enumerate(paths):
            pts = points(p)
            for a,b in zip(pts, pts[1:]+pts[:1]):
                x,y = a
                dx,dy = b[0]-x,b[1]-y
                if abs(dy) < .24*h or not min(y,b[1]) <= h/2 < max(y,b[1]):
                    continue
                slope = dx/dy
                if .19 < abs(slope) < 1.35:
                    sides[1 if slope > 0 else -1].append(
                        (x+(h/2-y)*slope, i, a, b, slope))

        # Measure across the stroke, not across a horizontal slice.
        shifts = [[] for p in paths]
        for direction, pair in sides.items():
            if len(pair) != 2:
                continue
            left,right = sorted(pair, key=lambda a:a[0])
            slope = (left[4]+right[4])/2
            target = (thin+3 if direction > 0 else v)*sqrt(1+slope*slope)
            excess = max(0, right[0]-left[0]-target)
            amount = min(18, excess/2)*(1-2*progress)*(1-.1*near)
            for (_,i,a,b,k), dx in ((left,amount),(right,-amount)):
                for x,y in (a,b):
                    if .1*h < y < .9*h:
                        shifts[i].append((x,y,0,max(-34,min(34,-dx/k))))
                    else:
                        shifts[i].append((x,y,dx,0))

        def trim(p, anchors):
            if not anchors:
                return p
            def move(x,y):
                ax = ay = weight = 0
                for a,b,dx,dy in anchors:
                    d = (x-a)**2+(y-b)**2
                    t = max(0,min(1,(4900-d)/4116))
                    t = t*t*(3-2*t)
                    ax += t*dx
                    ay += t*dy
                    weight += t
                return x+ax/max(1,weight), y+ay/max(1,weight)
            return reshape(p,move)
        return [trim(p,q) for p,q in zip(paths,shifts)]

    def pare_arms(ch, advance, paths):
        h, v = (C, B) if ch.isupper() else (X, V)
        twin = ch in 'Жж'
        spine = advance/2 if twin else L+v/2
        reach = advance-spine
        amount = (1-2*progress)*(1-.12*near)

        def cut(x, y):
            d = x-spine
            if d < 0 and not twin:
                return x
            r, t = abs(d)/reach, y/h
            gate = min(1, 7*(r-.24), 8*(.94-r), 6*t, 7*(1-t))
            if gate <= 0:
                return x
            ridge = reach*(.405+.62*abs(t-.515))
            shift = max(-22, min(22, (ridge-abs(d))*(.302-.082*t)))
            return x+shift*gate*amount*(1 if d > 0 else -1)

        return [reshape(p,lambda x,y:(cut(x,y),y)) for p in paths]

    def accent(kind, advance, upper):
        b,t = (764,889) if upper else (591,738)
        m = (b+t)/2
        z = u(43,61)
        half = min(147, advance/2-23)
        if kind == 'bare':
            return []
        if kind in ('acute','grave','double'):
            p = P(-76,b+13).q(-81,b+17,-74,b+25)
            p.l(2-12*ink,t-7).q(9-12*ink,t+2,21-12*ink,t)
            p.l(83,t-11).q(98,t-15,88,t-26)
            p.l(-12+9*ink,b+4).q(-18+9*ink,b-2,-27+9*ink,b+1)
            if kind == 'double':
                return [tr(p,-77,0,.72),tr(p,69,0,.72)]
            return [tr(p,0,0,-1 if kind == 'grave' else 1)]
        if kind == 'dia':
            r = min(z,advance*.15)
            d = min(u(87,104),advance/2-r-20)
            return [dot(-d,m,r),dot(d,m,r)]
        if kind == 'dot':
            return [dot(0,m,u(49,66))]
        if kind == 'circ':
            a = half
            q = min(a*.48,z+14)
            return [poly((-a,b+18),(-q*.57,t),(q*.57,t),(a,b+18),
                         (a-q,b),(0,t-z-14),(q-a,b))]
        if kind == 'macron':
            return [P(-half,m-z*.54).l(-half+5,m+z*.52)
                    .q(0,m+z*.42,half,m+z*.57)
                    .l(half-5,m-z*.51).q(0,m-z*.42,-half,m-z*.54)]
        if kind == 'tilde':
            d = (t-b)/2
            p = P(-157,m-20).c(-142,m+34,-111,t,-74,t)
            p.c(-19,t,20,b+z,70,b+z).q(102,b+z,116,m+33)
            p.l(157,m+19).c(142,m-34,111,b,74,b)
            p.c(19,b,-20,t-z,-70,t-z).q(-102,t-z,-116,m-33)
            return [p]
        if kind == 'breve':
            p = P(-147,t-10).q(-136,b,0,b).q(134,b,147,t-10)
            p.l(147-z,t).q(81,b+z,0,b+z).q(-82,b+z,z-147,t)
            return [p]
        if kind == 'ring':
            a = u(79,87)
            r = a-u(38,50)
            return [oval(-a,m-a+5,a,m+a+5),-oval(-r,m-r+5,r,m+r+5)]
        if kind == 'cedilla':
            p = P(-23,18).l(-48,-70).q(-52,-83,-38,-81)
            p.c(1,-76,30,-87,30,-110).c(30,-141,-16,-155,-69,-139)
            p.l(-79,-176).q(-46,-193,-1,-193)
            p.c(60,-193,95,-157,95,-113)
            p.c(95,-72,67,-49,11,-44).l(35,18)
            return [p]
        if kind == 'comma':
            r = u(44,58)
            p = P(3,-44).c(r*.7,-44,r+4,-63,r+4,-95)
            p.c(r+4,-145,22,-190,-29,-212)
            p.q(-39,-216,-43,-206).l(-53,-184)
            p.q(-55,-177,-45,-172).q(-15,-154,-6,-133)
            p.c(-r*.72,-130,-r,-113,-r,-88)
            p.c(-r,-64,-r*.65,-44,3,-44)
            return [p]
        raise ValueError(kind)

    def relatives(ch, advance, paths):
        a = round(advance)
        if ch in ('!','?'):
            G['¡' if ch == '!' else '¿'] = a,[tr(p,a,X-10,-1,-1) for p in paths]
        if ch == '-':
            G['‐'] = G['‑'] = a,paths
        if ch == '’':
            G['ʼ'] = a,paths
        if ch not in _ACCENTS:
            return
        body = paths
        if ch == 'i':
            body = [p for p in paths if min(y for x,y in points(p)) < X]
        center = a*(.477 if ch == 'a' else .535 if ch in 'CГг' else .5)
        for variant,kind in _ACCENTS[ch]:
            marks = accent(kind,a,ch.isupper())
            G[variant] = a,body+[tr(p,center) for p in marks]

    for space,size in (('\u2002',500),('\u2003',1000),('\u2009',165),('\u202f',165)):
        G[space] = size,[]

    def put(chars, advance, *pp):
        paths = list(flat(*pp))
        if chars:
            ch = chars[0]
            if ch in 'ДЛПЉдлпљ':
                paths = join_bar(paths,C if ch.isupper() else X,True)
            elif ch in 'ЦЏШцџш':
                paths = join_bar(paths,0,False)
            elif progress < .5 and ch in 'KКЖkкж':
                paths = pare_arms(ch,advance,paths)
            elif progress < .5 and ch in 'MМмN№':
                paths = roman_diagonals(ch,paths)
            for letter in chars:
                relatives(letter,advance,paths)
        for ch in chars:
            G[ch] = round(advance), paths
        return paths

    def use(ch, *args, **kw):
        return transform(G[ch][1], *args, **kw)

    def foot(x, y=0, v=V, kind='f', s=S):
        f = F
        if kind == 'n':
            return P(x, y).l(x+v, y)
        if kind == 'r':
            p = foot(0, 0, v, 'l', s)
            return rev(tr(p, x+v, y, -1))
        if kind == 'k':
            return (P(x, y+1.50*f)
                    .c(x, y+.35*f, x+.16*v, y-.10*f, x+.61*v, y-.10*f)
                    .c(x+.97*v, y-.10*f, x+v+1.14*s, y+.15*f, x+v+1.14*s, y+.73*f)
                    .q(x+v+1.13*s, y+1.03*f, x+v+.94*s, y+1.05*f)
                    .c(x+v+.35*s, y+.94*f, x+v, y+1.20*f, x+v, y+1.88*f))
        p = (P(x, y+1.72*f)
             .c(x, y+(1.02+.04*near)*f, x-(.97+.14*near)*s, y+(1.01-.05*near)*f, x-1.01*s, y+.55*f)
             .c(x-1.07*s, y+(.17-.08*near)*f, x-(.73+.09*near)*s, y-.075*f, x-.26*s, y-.075*f))
        if kind == 'l':
            return p.q(x+.24*v, y-.01*f, x+v, y)
        return (p.c(x+.16*v, y-.075*f, x+.65*v, y+.124*f, x+v+.64*s, y+.004*f)
                .q(x+v+.78*s, y-.018*f, x+v+.88*s, y+.126*f)
                .c(x+v+1.35*s, y+(.79+.12*near)*f, x+v+(.58+.14*near)*s, y+.86*f, x+v+.25*s, y+1.20*f)
                .q(x+v, y+1.46*f, x+v, y+1.78*f))

    def rev(p):
        ops = p.ops
        q = P(*ops[-1][-2:])
        for i in range(len(ops)-1, 0, -1):
            op, *vs = ops[i]
            end = ops[i-1][-2:]
            if op == 'C':
                q.c(*vs[2:4], *vs[:2], *end)
            elif op == 'Q':
                q.q(*vs[:2], *end)
            else:
                q.l(*end)
        q.hole = p.hole
        return q

    def hat(x, h=X, v=V, kind='f', s=S):
        f = F
        if kind == 'n':
            return P(x+v, h).l(x, h)
        if kind == 'r':
            return rev(tr(hat(0, 0, v, 'l', s), x+v, h, -1))
        if kind == 'a':
            return (P(x+v, h-1.36*f)
                    .c(x+v, h+.13*f, x+.91*v, h+.22*f, x+.50*v, h+.18*f)
                    .c(x+.06*v, h+.14*f, x-.42*s, h-.15*f, x-.91*s, h-.10*f)
                    .q(x-1.16*s, h-.08*f, x-1.17*s, h-.32*f)
                    .c(x-1.24*s, h-1.01*f, x-.68*s, h-1.18*f, x, h-1.19*f))
        if kind == 'l':
            p = P(x+v, h).q(x+.23*v, h-.026*f, x-.60*s, h+.067*f)
        else:
            p = (P(x+v, h-1.57*f)
                 .c(x+v, h-.97*f, x+v+.91*s, h-.91*f, x+v+1.01*s, h-.47*f)
                 .c(x+v+1.13*s, h-.03*f, x+v+.57*s, h+.115*f, x+v+.16*s, h+.073*f)
                 .c(x+.72*v, h+.014*f, x+.17*v, h-.049*f, x-.60*s, h+.067*f))
        return (p.q(x-.88*s, h+.11*f, x-.95*s, h-.075*f)
                .c(x-1.27*s, h-.81*f, x-(.82+.12*near)*s, h-1.13*f, x, h-1.20*f))

    def stem(x, b=0, h=X, v=V, t='f', d='f', s=S):
        return foot(x, b, v, d, s) + hat(x, h, v, t, s)

    def beam(x, a, b, h, v, t='f', d='f', s=S):
        k = (a-x)/(h-b)
        return tr(stem(-v/2, b, h, v, t, d, s), x-k*b, 0, xy=k)

    def rib(l, b, r, t=H):
        return (P(l, b).q(.47*l+.53*r, b+.061*t, r, b)
                .l(r, b+t).q(.43*l+.57*r, b+.961*t, l, b+t))

    def slip(l, b, r, t=H, cut=10):
        return (P(l+cut, b+.04*t).q((l+r)/2, b+.11*t, r-cut, b)
                .q(r-.32*cut, b, r, b+.28*t)
                .l(r+cut*.27, b+.78*t).q(r+.5*cut, b+1.08*t, r-cut, b+1.04*t)
                .q((l+r)/2, b+.94*t, l+cut, b+t)
                .q(l, b+t, l, b+.76*t).l(l-.29*cut, b+.24*t)
                .q(l-.46*cut, b, l+cut, b+.04*t))

    def roof(l, r, h, t, depth, both=True):
        a = u(59, 105)+10*near
        z = u(14, 25)
        p = (P(l+z, h+5)
             .c(l+.27*(r-l), h-3, r-.29*(r-l), h-4, r-1.24*z, h+6)
             .q(r+5, h+8, r, h-1.26*z)
             .l(r-20, h-depth+z)
             .q(r-23, h-depth-7, r-1.37*z-22, h-depth)
             .l(r-a-12, h-depth+9)
             .l(r-a-6, h-t-13)
             .q(r-a-5, h-t, r-a-23, h-t)
             .q((l+r)/2, h-t+5, l+a+24, h-t-1))
        if not both:
            return p.l(l, h-t).l(l, h+3)
        return (p.q(l+a+8, h-t-1, l+a+5, h-t-20)
                .l(l+a-9, h-depth+10)
                .q(l+.36*a, h-depth-10, l+5, h-depth)
                .q(l-9, h-depth+3, l-7, h-depth+19)
                .l(l-1, h-z).q(l, h+4, l+z, h+5))

    def ring(l, b, r, h, v=O, t=H):
        return [oval(l, b, r, h, .039), -oval(l+v, b+t, r-v, h-t, u(.080, .126))]

    def sack(x, v, r, b, h, t=H, o=O):
        a = x+v
        m = a+.355*(r-a)
        y = (b+h)/2
        i = r-o-a
        top, low = h-t+3, b+t-3
        return (P(x+.55*v, b)
                .c(a, b, m-.09*(r-a), b-4, m, b-4)
                .c(m+.405*(r-a), b-4, r, b+.18*(h-b), r, y+2)
                .c(r, h-.17*(h-b), m+.39*(r-a), h+5, m-3, h+5)
                .q(a+.12*(r-a), h+5, x+.54*v, h)
                .l(x+.54*v, h-t)
                .q(a+.18*i, top, a+.35*i, top)
                .c(a+.763*i, top, r-o, y+.57*(top-y), r-o, y-3)
                .c(r-o, y-.64*(y-low), a+.795*i, low, a+.368*i, low)
                .q(a+.17*i, low, x+.55*v, b+t))

    def dbl(W, h, v, t):
        x, r = L, W-u(36, 31)
        a = x+v
        g = r-a
        m, y = a+.365*g, .522*h
        z = .435*t
        outer = (P(x+.43*v, 0)
                 .c(a+.07*g, -1, m-.17*g, -5, m, -5)
                 .c(m+.40*g, -5, r, .093*h, r, .274*h)
                 .c(r, .409*h, a+.847*g, y-.009*h, a+.635*g, y+.002*h)
                 .c(a+.816*g, y+.043*h, r-.072*g, .648*h, r-.072*g, .765*h)
                 .c(r-.072*g, .917*h, a+.714*g, h+5, a+.321*g, h+5)
                 .q(a+.126*g, h+5, x+.43*v, h))
        def counter(i, low, high, top):
            cy = (low+high)/2-2
            return (P(a, low+2).q(a+.18*i, low, a+.411*i, low)
                    .c(a+.82*i, low, a+i, cy-.58*(cy-low), a+i, cy)
                    .c(a+i, cy+.65*(high-cy), a+.769*i, high, a+.366*i, high)
                    .q(a+.17*i, high, a, high-(3 if top else 1)))
        low = counter(g-v-5, t*.94-3, y-z, False)
        upper = counter(.928*g-v-2, y+z, h-t*.94+3, True)
        return [stem(x, 0, h, v, 'l', 'l'), outer, -low, -upper]

    # Lowercase rounds
    W = width(550, 650)
    margin = u(38, 32)+7*near
    put('oо', W, ring(margin, -os, W-margin, X+os))

    W = width(519, 607)
    l, r = u(37, 31)+7*near, W-u(31, 27)-7*near
    m, g = W*.495, r-l
    y, t = u(224, 216), u(55, 76)
    a = l+O+1
    e = (P(a, y)
         .c(a+13, u(118, 144), m-.065*g, H-7, m+.073*g, H-7)
         .c(m+.216*g, H-7, r-.158*g, u(96, 127), r-.086*g, u(143, 164))
         .q(r-.065*g, u(157, 176), r-.032*g, u(151, 171))
         .q(r+1, u(149, 169), r-1, u(128, 148))
         .l(r-9, u(89, 98))
         .c(r-.116*g, 26, m+.178*g, -os, m+.037*g, -os)
         .c(l+.218*g, -os, l, 95, l, 254)
         .c(l, 415, l+.207*g, X+os, m-1, X+os)
         .c(r-.183*g, X+os, r, 428, r, 282)
         .q(r, 252, r-10, y+5)
         .q(m+.09*g, y+3, a, y))
    b, h = r-O+7, X+os-H+1
    mid = (a+b)/2-5
    eye = (P(a-2, y+t)
           .c(a, y+t+.592*(h-y-t), mid-.552*(mid-a), h, mid, h)
           .c(mid+.598*(b-mid), h, b-3, h-.407*(h-y-t), b, y+t+15)
           .q(m-.05*g, y+t+8, a-2, y+t))
    put('eе', W, e, -eye)

    W = width(495, 605)
    l, r = u(33, 30)+7*near, W-u(20, 18)-8*near
    x = r-u(58, 74)-V
    n, m = x+V, .481*W
    a = l+V+25+9*near
    y = u(306, 301)
    top, neck = X+os-H, u(351, 329)
    aa = (P(l+17, 397)
          .c(l+17, 482, m-.158*W, X+os, m+5, X+os)
          .c(m+.28*W, X+os, n, 451, n, u(343, 313))
          .l(n, u(128, 151))
          .c(n, u(78, 93), n+16, u(68, 83), r-8, u(83, 100))
          .q(r+4, u(87, 103), r+5, u(70, 84))
          .c(r+11, 21, r-u(32, 43), -os, n-u(14, 29), -os)
          .c(x+.36*V, -os, x+17, 15, x+2, u(60, 65))
          .c(x-43, 13, x-.191*W, -os, m-.136*W, -os)
          .c(l+.104*W, -os, l, 43, l, u(129, 140))
          .c(l, u(239, 249), m-.164*W, y-3, x, y)
          .l(x, neck)
          .c(x, neck+.69*(top-neck), x-.068*W, top, m-8, top)
          .q(a+31, top, a+8, top-14)
          .l(a-2, u(379, 361))
          .q(a-4, u(365, 348), a-19, u(362, 345))
          .c(l+54, u(345, 319), l+17, u(363, 340), l+17, 397))
    ay, b = y-u(55, 76), H-8
    g = x-l-O+2
    hole = (P(x, ay)
            .c(x-.625*g, ay, x-g, ay-.219*(ay-b), x-g, b+.448*(ay-b))
            .c(x-g, b+.174*(ay-b), x-.827*g, b, x-.588*g, b)
            .q(x-.277*g, b, x, u(121, 151)))
    put('aа', W, aa, -hole)

    def open_c(W, h, v, t, cap=False):
        l, r = u(38, 32)+7*near, W-u(28, 26)-7*near
        m, g = W*.522, r-l
        d = u(71, 118)+(5 if cap else 0)+8*near
        y = h*.639-9*near
        a, b, top = l+v, t-4, h+os-t
        return (P(r-d-9, y+12)
                .q(r-d+20, y-4, r-32, y+1)
                .q(r-17, y+1, r-15, y+19)
                .l(r+2, h-.101*h)
                .q(r+6, h-.066*h, r-14, h-.052*h)
                .c(m+.254*g, h-.005*h, m+.116*g, h+os, m-.017*g, h+os)
                .c(l+.21*g, h+os, l, .807*h, l, .484*h)
                .c(l, .191*h, l+.199*g, -os, m-.008*g, -os)
                .c(m+.203*g, -os, r-.077*g, .064*h, r+1, .178*h)
                .l(r+5, .244*h)
                .q(r+6, .274*h, r-13, .286*h)
                .q(r-28, .296*h, r-39, .281*h)
                .c(r-.176*g, .188*h, m+.168*g, b, m+.024*g, b)
                .c(m-.56*(m-a), b, a, .506*h-.59*(.506*h-b), a, .506*h)
                .c(a, .506*h+.576*(top-.506*h), m-.624*(m-a), top, m-.005*g, top)
                .q(m+.113*g, top, r-d+4, h-t-.032*h)
                .l(r-d-9, y+12))

    W = width(484, 563)
    put('cс', W, open_c(W, X, O, H))
    W = width(521, 620, 1)
    put('в', W, dbl(W, X, V, H))

    # The Serbian be has a bent neck, with the return entering the bowl off centre.
    W = width(546, 639)
    l, r = u(37, 32)+7*near, W-u(37, 31)-7*near
    m, g = W*.503, r-l
    be = (P(r-44, A+26)
          .c(r+4, A+3, r+7, A-H*.58, r-25, A-H*.96)
          .c(r-66, A-H*1.43, m+.035*g, A-H*1.02, m-.112*g, A-H*1.06)
          .c(m-.21*g, A-H*1.09, l+V*.91, A-H*1.29, l+V*.91, u(610, 562))
          .c(l+V*.91, u(571, 532), m-.058*g, 530, m+.121*g, 492)
          .c(r-.078*g, 441, r, 353, r, 240)
          .c(r, 88, m+.246*g, -os, m+5, -os)
          .c(l+.177*g, -os, l, 87, l, 239)
          .c(l, 360, l+.105*g, 444, l+.329*g, 483)
          .c(l+.134*g, 521, l+.047*g, 558, l+.047*g, 626)
          .c(l+.047*g, 704, m-.298*g, A+3, m-.085*g, A+3)
          .c(m+.093*g, A+3, r-90, A-3, r-44, A+26))
    put('б', W, be, -oval(l+O, H-os, r-O, 493-H+2, .112))

    def ze(W, h, v, t):
        l, r = u(31, 27)+6*near, W-u(35, 30)-6*near
        m, g = W*.481, r-l
        y = h*.52
        a = u(63, 107)
        b, d = t*.938-4, h-t*.938+3
        vl, vu = r-v, r-.043*g-v+3
        yl, yu = y-.446*t, y+.446*t
        kl, ku = (b+yl)/2, (d+yu)/2
        return (P(l+14, h-.086*h)
                .q(l+16, h-.047*h, l+37, h-.039*h)
                .c(l+.18*g, h+.002*h, m-.12*g, h+os, m+.009*g, h+os)
                .c(r-.22*g, h+os, r-.043*g, .911*h, r-.043*g, .76*h)
                .c(r-.043*g, .644*h, r-.15*g, .565*h, m+.16*g, y+.007*h)
                .c(r-.091*g, y-.012*h, r, .385*h, r, .267*h)
                .c(r, .091*h, m+.26*g, -os, m-.003*g, -os)
                .c(m-.18*g, -os, l+.085*g, .024*h, l+.008*g, .079*h)
                .q(l-5, .092*h, l, .132*h)
                .l(l+16, .24*h)
                .q(l+23, .307*h, l+a+10, .28*h)
                .l(l+a+3, b+.052*h)
                .q(m-.139*g, b, m-.006*g, b)
                .c(m+.6*(vl-m), b, vl, b+.397*(kl-b), vl, kl)
                .c(vl, kl+.69*(yl-kl), m+.52*(vl-m), yl, m-.046*g, yl)
                .l(m-.115*g, yl)
                .q(m-.231*g, yl, m-.216*g, y+.16*t)
                .l(m-.197*g, yu)
                .l(m-.063*g, yu)
                .c(m+.488*(vu-m), yu, vu, ku-.61*(ku-yu), vu, ku)
                .c(vu, ku+.633*(d-ku), m+.56*(vu-m), d, m-.015*g, d)
                .q(m-.136*g, d, l+a+15, d-.038*h)
                .l(l+a+7, .713*h)
                .q(l+a+2, .659*h, l+2, .702*h)
                .l(l+14, h-.086*h))

    W = width(466, 550)
    put('з', W, ze(W, X, O, H))

    # Straight-sided Cyrillic
    def pair(W, h, v, kind):
        x, z = L, W-L-v
        a, e = x+v, z
        if kind == 'n':
            return [stem(x, 0, h, v, 'l'), stem(z, 0, h, v, 'r'),
                    rib(x+.55*v, h-(H if h == X else J), z+.46*v, H if h == X else J)]
        if kind == 'h':
            return [stem(x, 0, h, v), stem(z, 0, h, v),
                    rib(x+.6*v, .505*h-.5*H, z+.4*v)]
        # The diagonal is measured normal to the stroke, independently of the span.
        d = u(76, 123)+(7 if h == C else 0)
        toe = u(15, 29)
        span = e-a-2*toe
        slope = (h*h-d*d)/(h*span+d*sqrt(h*h+span*span-d*d))
        k = h-slope*(e-a-toe)
        rise = u(30, 44)
        arc = (P(a-.35*v, 0).l(a+2, 0)
               .q(a+toe, 0, a+toe+rise/slope, rise)
               .l(e-25/slope, h-k-25).q(e, h-k, e, h-k+18)
               .l(e+.32*v, h).l(e-2, h)
               .q(e-toe, h, e-toe-rise/slope, h-rise)
               .l(a+25/slope, k+25).q(a, k, a, k-18))
        return [stem(x, 0, h, v, 'f', 'l'), stem(z, 0, h, v, 'r'), arc]

    for ch, lo, hi, kind in [('п', 573, 683, 'n'), ('н', 578, 692, 'h'), ('и', 586, 703, 'i')]:
        W = width(lo, hi, 2)
        put(ch, W, pair(W, X, V, kind))

    def em(W, h, v):
        m = W*.5
        v1, v2 = .80*v, .965*v
        drift = u(16, 23)
        a, z = L+drift+v1, W-L-drift-v2
        c = m+u(9, 19)
        b = u(29, 43)
        y = h*u(.265, .445)
        left = beam(L+v1/2, a-v1/2, 0, h, v1, 'l')
        right = beam(W-L-v2/2, z+v2/2, 0, h, v2, 'r')
        mid = (P(a-.56*v1, h)
               .l(a+u(13, 53), h)
               .q(a+u(32, 71), h, a+u(41, 82), h-25)
               .l(c-9, y+21).q(c-5, y+9, c-4, y-3)
               .q(c-1, y-12, c+3, y+2)
               .l(c+10, y+24).l(z-u(39, 56), h-25)
               .q(z-u(29, 46), h, z-u(10, 26), h)
               .l(z+.56*v2, h).l(z+.09*v2, h*u(.788, .69))
               .l(m+b+9, 27).q(m+b+1, 3, m+b-10, 2)
               .l(m-b+13, 0).q(m-b-7, 0, m-b-18, 27)
               .l(a-.10*v1, h*u(.786, .685)))
        return [left, mid, right]

    W = width(704, 836, 2)
    put('м', W, em(W, X, V))
    W = width(472, 597)
    put('т', W, roof(23+6*near, W-15-7*near, X, H, u(157, 213)+23*near),
        stem((W-V)/2, 0, X-H*.53, V, 'n'))
    W = width(413, 508, 1)
    put('г', W, stem(L, 0, X, V, 'l'),
        roof(L+.46*V, W-22-5*near, X, H, u(166, 223)+18*near, False))

    def fork(a, r, h, v):
        g, y = r-a, .487*h
        t = u(58, 91) + (6 if h == C else 0)
        d = u(.101, .158)
        return (P(a-.28*v, y+t*.5).l(a+.082*g, y+t*.5)
                .c(a+.19*g, y+t*.5, a+.223*g, y+t*.56, a+.289*g, y+.196*h)
                .l(a+(.552-d)*g, h-.97*F)
                .c(a+(.562-d)*g, h-.90*F, a+.287*g, h-.85*F, a+.286*g, h-.37*F)
                .q(a+.275*g, h+.079*F, a+.354*g, h+.064*F)
                .c(a+.492*g, h-.018*F, a+.63*g, h-.027*F, a+.781*g, h+.057*F)
                .q(a+.901*g, h+.114*F, a+.89*g, h-.369*F)
                .c(a+.884*g, h-.971*F, a+(.623+d)*g, h-.855*F, a+(.555+d)*g, h-1.32*F)
                .l(a+.542*g, y+.17*h)
                .c(a+.475*g, y+.069*h, a+.419*g, y+.045*h, a+.347*g, y+.045*h)
                .q(a+.314*g, y+.039*h, a+.349*g, y+.027*h)
                .c(a+.604*g, y+.012*h, a+.646*g, y-.081*h, a+.715*g, .306*h)
                .l(a+.792*g, .207*h)
                .q(a+.863*g, .116*h, r-9, .149*h)
                .q(r+3, .152*h, r+5, .13*h)
                .c(r+14, .034*h, r-.066*g, -os, a+.783*g, -os)
                .c(a+.623*g, -os, a+.537*g, .058*h, a+.457*g, .19*h)
                .l(a+.352*g, y-.161*h)
                .c(a+.299*g, y-.081*h, a+.251*g, y-t*.5, a+.104*g, y-t*.5)
                .l(a-.28*v, y-t*.5))

    def ka(W, h, v, asc=False):
        return [stem(L, 0, A if asc else h, v, 'a' if asc else 'f'),
                fork(L+v, W-u(18, 20), h, v)]

    W = width(540, 648, 1)
    put('к', W, ka(W, X, V))
    put('k', W, ka(W, X, V, True))

    def zhe(W, h, v):
        x = (W-v)/2
        arm = fork(x+v, W-17, h, v)
        return [stem(x, 0, h, v), arm, tr(arm, W, 0, -1)]

    W = width(816, 947)
    put('ж', W, zhe(W, X, V))

    def left_leg(x, h, v, short=False):
        a = thin+(5 if h == C else 0)
        top = hat(x, h, a, 'l')
        if short:
            return (top.c(x, .52*h, x-.032*h, .315*h, x-.19*h, .07*h)
                    .l(x+a-.162*h, .07*h)
                    .c(x+a-.024*h, .341*h, x+a, .584*h, x+a, h))
        return (top.c(x-1, .504*h, x-.048*h, .238*h, x-.155*h, .177*h)
                .q(x-.209*h, .148*h, 38, .189*h)
                .q(21, .201*h, 17, .166*h)
                .c(5, .056*h, 38, -os, u(89, 114), -os)
                .c(x+.066*h, -os, x+a-.006*h, .36*h, x+a, h))

    def ell(W, h, v, compound=False):
        x, z = u(173, 210)+(29 if h == C else 0), W-L-v
        t = H if h == X else J
        return [left_leg(x, h, v), rib(x+.34*thin, h-t, z+.56*v, t),
                stem(z, 0, h, v, 'r', 'l' if compound else 'f')]

    W = width(565, 671, 1)
    put('л', W, ell(W, X, V))

    def platform(l, r, t, left=True):
        a, depth = u(73, 123), u(138, 154)
        z = u(19, 28)
        p = (P(l+z, t)
             .q((l+r)*.5, t-3, r-z, t)
             .q(r+5, t, r+1, t-1.33*z)
             .l(r-20, -depth+z)
             .q(r-23, -depth-10, r-1.37*z-20, -depth)
             .l(r-a-7, -depth+8)
             .l(r-a+2, 0))
        if not left:
            return p.q((l+r)/2, 5, l, 0).l(l, t)
        return (p.q((l+r)/2, 6, l+a+6, 0)
                .l(l+a-8, -depth+z)
                .q(l+a-11, -depth-17, l+2, -depth+6)
                .l(l-1, t-z).q(l, t, l+z, t))

    def de(W, h, v):
        x = u(177, 219)+(34 if h == C else 0)
        z = W-v-u(107, 124)
        t = H if h == X else J
        return [left_leg(x, h, v, True), rib(x+.4*thin, h-t, z+.48*v, t),
                stem(z, t*.5, h, v, 'r', 'n'), platform(17, W-14, t)]

    W = width(594, 712)
    put('д', W, de(W, X, V))

    def sh(W, h, v, n, tail=''):
        t = H if h == X else J
        z = W-L-v-(u(29, 37) if tail == 'r' else 0)
        pp = [stem(L, 0, h, v, 'f', 'l')]
        if n == 3:
            pp.append(stem((L+z)/2, t*.45, h, v, 'f', 'n'))
        pp.append(stem(z, 0, h, v, 'f', 'n' if tail == 'r' else 'r'))
        if tail == 'r':
            pp.append(platform(L+.49*v, W-13, t, False))
        else:
            pp.append(rib(L+.45*v, 0, z+.53*v, t))
        if tail == 'm':
            a = u(72, 123)
            x = W/2
            pp.append(P(x-a/2, t*.55).l(x+a/2, t*.55)
                      .l(x+a/2-4, -95).q(x+a/2-4, -147, x+4, -148)
                      .q(x-a/2-20, -151, x-a/2-16, -103)
                      .q(x-a/2, -66, x-a/2, t*.55))
        return pp

    for ch, lo, hi, n, tail in [('ц', 592, 708, 2, 'r'), ('џ', 577, 689, 2, 'm'),
                                  ('ш', 804, 982, 3, '')]:
        W = width(lo, hi, 2)
        put(ch, W, sh(W, X, V, n, tail))

    def che(W, h, v):
        x, z = L, W-L-v
        a = z-x-v
        y = .292*h
        t = H+(5 if h == C else 0)
        p = (hat(x, h, v)
             .l(x, .632*h)
             .c(x, .406*h, x+.38*a, y-6, x+v+.237*a, y-6)
             .q(z-.253*a, y-6, z+.12*v, y+.125*h)
             .l(z+.13*v, y+t+.168*h)
             .q(z-.244*a, y+t+.012*h, x+v+.36*a, y+t+.012*h)
             .c(x+v+.067*a, y+t+.012*h, x+v, y+t+.09*h, x+v, .645*h))
        return [p, stem(z, 0, h, v)]

    W = width(550, 657, 2)
    put('ч', W, che(W, X, V))

    # Open joins on bowls and shoulders
    def belly(a, r, h=X, v=O, t=H):
        g = r-a
        m = a+.475*g
        i = r-v-a
        return (P(a-5, h-.155*h)
                .c(a+.112*g, h-.036*h, a+.299*g, h+os, m, h+os)
                .c(r-.195*g, h+os, r, .807*h, r, .513*h)
                .c(r, .206*h, r-.215*g, -os, m-.014*g, -os)
                .q(a+.205*g, -os, a-5, .091*h)
                .l(a-5, .091*h+t+.022*h)
                .q(a+.225*i, t-5, a+.478*i, t-5)
                .c(a+.806*i, t-5, r-v, .287*h, r-v, .486*h)
                .c(r-v, .717*h, a+.75*i, h-t+3, a+.43*i, h-t+3)
                .q(a+.187*i, h-t+3, a-5, h-.155*h-t-.035*h))

    W = width(566, 668, 1)
    bowl = belly(L+V, W-margin)
    put('pр', W, stem(L, D, X, V, 'a'), bowl)
    put('b', W, stem(L, 0, A, V, 'a', 'l'), bowl)
    z = W-L-V
    turned = tr(bowl, W, X, -1, -1)
    put('d', W, stem(z, 0, A, V, 'a', 'k'), turned)
    put('q', W, stem(z, D, X, V, 'r'), turned)

    W = width(729, 844)
    x = (W-V)/2
    side = belly(x+V, W-u(35, 29), X, O-4, H-4)
    put('ф', W, stem(x, D, A, V, 'a'), side, tr(side, W, X, -1, -1))

    def shoulder(a, z, h, v=V):
        g, y = z-a, h*u(.588, .492)
        top = h-H+2
        arc = (P(a-6, h-.199*h)
               .c(a+.233*g, h-.064*h, a+.5*g, h+os, a+.75*g+.171*v, h+os)
               .c(z+.637*v, h+os, z+v, h-.153*h, z+v, y)
               .l(z, y)
               .c(z, y+.702*(top-y), a+.866*g, top, a+.58*g, top)
               .q(a+.291*g, top, a-6, h-.199*h-H-.039*h))
        return arc, y

    def hook(x, y, b, v, span):
        r = x+v
        return (P(x, y).l(x, b+u(155, 194))
                .c(x, b+H*1.20, x-.26*span, b+H*.76, x-.591*span, b+H*.76)
                .q(x-.817*span, b+H*.76, x-.92*span, b+H*1.08)
                .q(x-.979*span, b+H*1.18, x-span, b+H*.98)
                .c(x-1.15*span, b+H*.27, x-.616*span, b-6, x-.168*span, b-6)
                .c(x+.676*v, b-6, r, b+71, r, b+u(165, 206))
                .l(r, y))

    def arches(W, asc, count=1, cross=False, desc=False):
        top = A if asc else X
        h = u(437, 423) if cross else X
        z = W-L-V
        pp = [stem(L, 0, top, V, 'a')]
        for i in range(count):
            a = L+V+i*(z-L)/count
            b = L+(i+1)*(z-L)/count
            arc, y = shoulder(a, b, h)
            pp.append(arc)
            if desc:
                pp.append(hook(b, y+2, D+4, V, u(133, 160)))
            else:
                pp.append(stem(b, 0, y+2, V, 'n'))
        if cross:
            a, r = L-S-21, L+V+u(144, 165)
            b, t = u(501, 490), u(62, 96)
            pp.append(P(a+9, b+t+4).q(a+22, b+t-1, L, b+t)
                      .l(r, b+t).q(r+1, b-1, r-.57*t, b-2)
                      .l(L-.064*V, b).q(a-21, b, a+9, b+t+4))
        return pp

    W = width(561, 661, 2)
    put('n', W, arches(W, False))
    put('h', W, arches(W, True))
    put('ћ', W, arches(W, True, cross=True))
    put('ђ', W, arches(W, True, cross=True, desc=True))
    W = width(828, 982, 2)
    put('m', W, arches(W, False, 2))
    W = width(561, 661, 2)
    z = W-L-V
    arc, y = shoulder(L+V, z, X)
    put('u', W, tr(arc, W, X, -1, -1), stem(L, X-y-2, X, V, 'f', 'n'),
        stem(z, 0, X, V, 'f', 'k'))

    W = width(248, 344, 2)
    x = (W-V)/2
    put('l', W, stem(x, 0, A, V, 'a'))
    put('i', W, stem(x, 0, X, V, 'a'), dot(x+V*.49, 677, u(55, 85)))
    W = width(255, 350, 2)
    x = W-L-V
    put('jј', W, stem(x, 186, X, V, 'a', 'n'), hook(x, 189, D+4, V, u(141, 164)),
        dot(x+V*.48, 677, u(55, 85)))

    def soft_sign(W, h, v, mode):
        r = W-u(33, 29)
        t = H if h == X else J
        if mode == 'l':
            base = width(550, 671, 1) if h == X else width(684, 788, 1)
            pp = ell(base, h, v, True)
        else:
            base = width(556, 690, 2) if h == X else width(681, 779, 2)
            z = base-L-v
            pp = [stem(L, 0, h, v), stem(z, 0, h, v, 'f', 'l'),
                  rib(L+v*.54, h*.5-t*.49, z+.5*v, t)]
        z = base-L-v
        pp.append(sack(z, v, r, 0, u(.588, .625)*h, t*.91, v+5))
        return pp

    for ch, mode, lo, hi in [('љ', 'l', 841, 994), ('њ', 'n', 848, 999)]:
        W = width(lo, hi)
        put(ch, W, soft_sign(W, X, V, mode))

    def ex(W, h, v):
        p = .82*S
        a = u(91, 134)+(13 if h == C else 0)+.84*shoulder_room
        return [beam(a, W-a, 0, h, thin+3, s=p),
                beam(W-a, a, 0, h, v+5, s=p)]

    W = width(510, 619, 2)
    put('xх', W, ex(W, X, V))

    def vee(l, r, h, v, d, mid=None, first='f', last='f', s=S):
        m = (l+r)*.5+(.053*(r-l) if mid is None else mid)
        b = .39*v+.055*d
        kl = (m-b-l+v*.5)/h
        kr = (r+d*.5-m-b)/h
        p = tr(hat(-v/2, 0, v, first, s), l, h, xy=-kl)
        q = tr(hat(-d/2, 0, d, last, s), r, h, xy=kr)
        y = (v+d-2*b)/(kl+kr)
        a = m-b+v-kl*y
        p.l(m-b-5, 23).q(m-b+2, -2, m-b+20, -3)
        p.q(m+.14*b, -7, m+b-9, 5).l(m+b+5, 25)
        p = p + q
        return p.l(a+4, y+12).q(a, y-3, a-4, y+12)

    tuck = ink**2*(7+8*near)
    W = width(515, 608, 2)
    a = L+V/2-6-tuck
    put('v', W, vee(a, W-L-thin/2+4+tuck, X, V, thin, s=S-tuck))
    def double_v(W, h, v):
        relief = tuck if h == X else 0
        a = L+v/2-8-relief
        m = W/2
        return [vee(a, m, h, v*.94, thin, 9, 'f', 'n', .88*S-relief),
                vee(m, W-L-thin/2+6+relief, h, v*.94, thin, 7, 'n', 'f', .88*S-relief),
                stem(m-v*.46, h-F*1.85, h, v*.92, 'f', 'n', .84*S-.48*relief)]
    W = width(750, 896, 2)
    put('w', W, double_v(W, X, V))

    def why(W, h, v, cap=False):
        y, b = (145, -12) if cap else (0, D-7)
        relief = 0 if cap else tuck
        l = L+v*.5-4-relief
        r = W-L-thin*.5+6+relief
        m = W*.497
        d = thin+(4 if cap else 0)
        k = (m-.40*v-l+v/2)/(h-y)
        j = (r+.5*d-m-.57*d)/(h-y)
        p = tr(hat(-v/2, 0, v, s=S-relief), l, h, xy=-k)
        q = tr(hat(-d/2, 0, d, s=S-relief), r, h, xy=j)
        p.l(m-.415*v, y+15)
        p.c(m-.656*v, b+H*1.16, .309*W, b+H*.797, .243*W, b+H*.797)
        p.q(.168*W, b+H*.797, .132*W, b+H*1.20)
        p.q(.112*W, b+H*1.37, .088*W, b+H*1.14)
        p.c(.025*W, b+H*.42, .098*W, b, .226*W, b)
        p.c(.378*W, b, m+.57*d-j*(y-b)*.63, y-(y-b)*.63, m+.57*d, y)
        p = p + q
        ny = (v*.60+d*.43)/(k+j)
        nx = m+.60*v-k*ny
        return p.l(nx+5, y+ny+13).q(nx, y+ny-6, nx-5, y+ny+13)

    W = width(525, 622, 2)
    put('yу', W, why(W, X, V))

    # Latin text forms
    W = width(399, 493, 1)
    a = L+V
    r = W-u(24, 23)
    put('r', W, stem(L, 0, X, V, 'a'),
        P(a-6, 365).c(a+48, 470, a+u(90, 70), X+os, r-u(63, 73), X+os)
        .q(r+7, X+os, r+3, u(449, 425))
        .l(r-10, u(379, 338)).q(r-13, u(356, 314), r-u(75, 127), u(371, 325))
        .l(r-u(79, 133), u(439, 403))
        .q(a+u(76, 54), u(445, 403), a-7, u(274, 237)))

    W = width(371, 461)
    x = u(91, 115)
    r = W-17
    put('t', W,
        P(x, X+u(111, 115)).q(x+V*.63, X+u(155, 153), x+V, X+u(142, 142))
        .l(x+V, u(150, 177)).c(x+V, H+9, r-92, H-1, r-34, H+28)
        .q(r-11, H+41, r-4, H+16)
        .c(r+11, 17, r-70, -os, x+V*.88, -os)
        .c(x+V*.25, -os, x, 44, x, u(135, 158)),
        slip(21, X-H+2, r-1, H, 17))
    W = width(368, 461)
    x = u(90, 114)
    r = W+27
    put('f', W, stem(x, 0, 551, V, 'n'),
        P(x, 511).l(x, 568)
        .c(x, 679, x+67, A+15, r-u(92, 119), A+15)
        .c(r-17, A+15, r+22, 694, r-3, 616)
        .q(r-8, 595, r-u(79, 126), 603)
        .l(r-u(87, 132), u(666, 643))
        .c(x+V+10, A-H+9, x+V, 628, x+V, 568).l(x+V, 511),
        slip(23, X-H+3, W-7, H, 16))

    def ess(W, h, v, t):
        l, r = u(32, 28)+6*near, W-u(32, 28)-6*near
        m, g = W*.497, r-l
        a = u(60, 98)+(5 if h == C else 0)+5*near
        z, k = h*.509, .465*v
        b, d = .943*t-5, h-.943*t+5
        low, high = .51*b+.49*(z-k), .51*d+.49*(z+k)
        x, e = l+v+3, r-v+3
        return (P(r-a-3, .688*h)
                .q(r-a+9, .661*h, r-22, .677*h)
                .q(r-12, .68*h, r-11, .706*h)
                .l(r+1, .902*h)
                .q(r+4, .935*h, r-17, .953*h)
                .c(m+.245*g, .994*h, m+.124*g, h+os, m-.01*g, h+os)
                .c(l+.224*g, h+os, l+8, .91*h, l+8, .724*h)
                .c(l+8, .568*h, l+.17*g, z+.028*h, m-.012*g, z-k)
                .c(m-.012*g+.282*(m-.012*g-l-.17*g), z-k-.282*(k+.028*h),
                   e, low+.484*(z-k-low), e, low)
                .c(e, low-.621*(low-b), m+.544*(e-m), b, m-.019*g, b)
                .q(m-.155*g, b, l+a+2, b+.051*h)
                .l(l+a+8, .294*h)
                .q(l+a+8, .326*h, l+30, .32*h)
                .q(l+13, .318*h, l+11, .286*h)
                .l(l-1, .109*h)
                .q(l-5, .075*h, l+20, .057*h)
                .c(l+.161*g, .018*h, m-.147*g, -os, m+.002*g, -os)
                .c(r-.209*g, -os, r, .097*h, r, .285*h)
                .c(r, .451*h, r-.147*g, z+.006*h, m+.031*g, z+k)
                .c(m+.031*g-.295*(r-.147*g-m-.031*g), z+k+.295*(k-.006*h),
                   x, high-.487*(high-z-k), x, high)
                .c(x, high+.648*(d-high), m-.553*(m-x), d, m+.013*g, d)
                .q(m+.148*g, d, r-a+4, d-.047*h)
                .l(r-a-3, .688*h))

    W = width(452, 524)
    put('sѕ', W, ess(W, X, V, H))

    def zed(W, h, v, t):
        l, r = u(31, 26), W-u(31, 26)
        a, d = u(56, 95), u(155, 205)
        return (P(l+12, h+4)
                .q(W*.51, h-4, r-19, h+4)
                .q(r+6, h+5, r, h-.47*t)
                .l(r-8, h-.83*t)
                .l(l+v+16, t-2)
                .q(W*.58, t+4, r-a-18, t)
                .l(r-a+1, d-8)
                .q(r-a+6, d+11, r+7, d-6)
                .l(r-8, 13).q(r-10, -9, r-39, -5)
                .q(W*.5, 4, l+9, -2)
                .q(l-8, -2, l-4, .36*t)
                .l(l+4, .88*t).l(r-v-10, h-t)
                .q(W*.47, h-t+3, l+a+15, h-t-1)
                .l(l+a-1, h-d+5)
                .q(l+a-6, h-d-17, l-9, h-d)
                .l(l-1, h-16).q(l+1, h+4, l+12, h+4))

    W = width(466, 543)
    put('z', W, zed(W, X, V, H))

    W = width(532, 625)
    l, r = u(44, 36), W-u(73, 74)
    m = (l+r)/2
    gtop = ring(l, 174, r, X+os, O-6, H*.88)
    ear = (P(r-.48*V, 438)
           .c(r-4, 515, W-49, 553, W-22, 543)
           .q(W+14, 531, W-7, 478)
           .l(W-17, 451).q(r+25, 473, r-.26*V, 410))
    g = r-l
    band = u(88, 109)
    bottom = (P(l+.244*g, 217)
              .c(l+.089*g, 185, l+5, 153, l+5, 108)
              .q(l+5, 62, l+.149*g, 35)
              .c(l+.025*g, 14, l-21, -23, l-21, -81)
              .c(l-21, -172, m-.27*W, D-14, m+6, D-14)
              .c(m+.294*W, D-14, W-28, -162, W-28, -51)
              .c(W-28, 52, W-.205*W, band-4, l+.447*g, band)
              .c(l+.293*g, band+2, l+.211*g, band+9, l+.211*g, 137)
              .q(l+.211*g, 164, l+.389*g, 191))
    a, z = l+V-12, W-V-13
    low, high = D-14+.80*H, u(21, -10)
    inside = (P(a, -83)
              .c(a, -38, a+.123*(z-a), high, a+.294*(z-a), high)
              .c(a+.832*(z-a), high-8, z, high-12, z, -76)
              .c(z, -122, m+.168*W, low, m+3, low)
              .c(m-.14*W, low, a, low+.32*(-83-low), a, -83))
    put('g', W, gtop, ear, bottom, -inside)

    # Capitals
    W = width(738, 818)
    put('OО', W, ring(u(43, 35), -os, W-u(43, 35), C+os, B+9, J))
    tail = (P(W*.365, 54)
            .c(W*.479, 33, W*.63, -69, W*.793, -69)
            .q(W*.898, -69, W*.943, -38)
            .q(W*.965, -36, W*.966, -66)
            .c(W*.969, -119, W*.916, -160, W*.83, -160)
            .c(W*.681, -160, W*.533, -36, W*.389, -22)
            .q(W*.331, -16, W*.275, -24)
            .q(W*.252, -24, W*.26, -2)
            .q(W*.287, 44, W*.365, 54))
    put('Q', W, use('O'), tail)
    W = width(665, 742)
    put('CС', W, open_c(W, C, B+8, J, True))
    W = width(633, 730, 1)
    put('BВ', W, dbl(W, C, B, J))
    W = width(714, 817)
    put('D', W, stem(L, 0, C, B, 'l', 'l'),
        sack(L, B, W-u(40, 34), 0, C, J, B+9))
    W = width(613, 707)
    a = L+B
    put('PР', W, stem(L, 0, C, B, 'l'),
        sack(L, B, W-u(35, 30), 254, C, J, B+9))
    W = width(685, 780)
    r = W-15
    put('R', W, stem(L, 0, C, B, 'l'),
        sack(L, B, W-u(93, 104), 265, C, J, B+8),
        P(a+u(62, 36), 302)
        .c(W*.612, 309, W*.68, 275, W*.758, 193)
        .l(W*.849, 102).q(W*.913, 48, r-9, 87)
        .q(r+5, 94, r+8, 74)
        .c(r+14, 15, r-28, -os, W*.861, -os)
        .c(W*.71, -os, W*.689, 45, W*.593, 165)
        .c(W*.532, 245, W*.479, 274, a+u(62, 36), 264))

    for ch, lo, hi, kind in [('П', 711, 806, 'n'), ('HН', 718, 814, 'h'),
                             ('И', 738, 838, 'i')]:
        W = width(lo, hi, 2)
        put(ch, W, pair(W, C, B, kind))
    W = width(835, 967, 2)
    put('MМ', W, em(W, C, B))
    W = width(722, 810, 2)
    v = thin+6
    x, z = L, W-L-v
    put('N', W, stem(x, 0, C, v, 'l'), stem(z, 0, C, v, 'f', 'r'),
        P(x+.45*v, C).l(x+v+u(17, 37), C)
        .q(x+v+u(34, 52), C, x+v+u(53, 69), C-27)
        .l(z+8, u(144, 209)).l(z+.55*v, 0)
        .l(z-u(13, 40), 0).q(z-u(32, 53), 0, z-u(53, 74), 31)
        .l(x+v-9, C-u(144, 201)))

    W = width(682, 775, 2)
    a, z = L+thin/2-5, W-L-B/2+1
    m = W*.492
    k = (m-.55*B-a+thin*.5)/C
    j = (z+B/2-m-.56*B)/C
    left = tr(foot(-thin/2, 0, thin), a, 0, xy=k)
    right = tr(foot(-B/2, 0, B), z, 0, xy=-j)
    y = C-u(132, 186)
    capA = (left.l(m-6, y-15).q(m-1, y+8, m+5, y-15) + right)
    capA.l(m+.59*B, C-19)
    capA.q(m+.49*B, C+17, m+.17*B, C+12)
    capA.l(m-.59*B, C+1)
    capA.q(m-.85*B, C-4, m-.74*B, C-30)
    capA.l(m-.56*B, C-55)
    put('AА', W, capA, rib(a+.113*W, u(188, 173), z-.115*W, J))

    W = width(676, 772, 2)
    put('V', W, vee(L+B/2-4, W-L-thin/2+5, C, B+5, thin+4))
    W = width(952, 1091, 2)
    put('W', W, double_v(W, C, B))
    W = width(664, 768, 2)
    put('XХ', W, ex(W, C, B))
    W = width(663, 756, 2)
    x = (W-B)/2
    y = u(243, 224)
    l, r = L+B/2-6, W-L-thin/2+5
    p = tr(hat(-B/2, 0, B), l, C, xy=-(x-l+B/2)/(C-y))
    q = tr(hat(-thin/2, 0, thin), r, C, xy=(r+thin/2-x-B)/(C-y))
    put('Y', W, stem(x, 0, y+27, B, 'n'),
        (p.l(x, y).l(x+B, y)+q).l(W*.5+6, y+u(127, 173))
        .q(W*.5, y+u(113, 157), W*.5-7, y+u(129, 173)))
    W = width(665, 759, 2)
    put('У', W, why(W, C, B, True))

    W = width(718, 819, 2)
    l, r = L, W-L
    d = thin+9
    p = (hat(l, C, B).l(l, 268)
         .c(l, 81, W*.247, -os, W*.502, -os)
         .c(W*.754, -os, r, 82, r, 274))
    p = p + hat(r-d, C, d)
    p.l(r-d, 282).c(r-d, 135, W*.686, J-3, W*.515, J-3)
    p.c(W*.35, J-3, l+B, 144, l+B, 291)
    put('U', W, p)
    W = width(302, 397, 2)
    put('I', W, stem((W-B)/2, 0, C, B, s=S*1.18))
    W = width(422, 526)
    x = W-L-B
    put('JЈ', W, stem(x, 290, C, B, 'f', 'n', S*1.19),
        hook(x, 293, -9, B, u(189, 217)))
    W = width(635, 738, 1)
    put('KК', W, ka(W, C, B))
    W = width(945, 1081)
    put('Ж', W, zhe(W, C, B))
    W = width(564, 652)
    put('З', W, ze(W, C, B+8, J))
    W = width(591, 677)
    put('SЅ', W, ess(W, C, B, J))
    W = width(609, 697)
    put('Z', W, zed(W, C, B+8, J))
    W = width(631, 725)
    put('TТ', W, roof(24, W-17, C, J, u(194, 236)),
        stem((W-B)/2, 0, C-J*.47, B, 'n', s=S*1.27))

    def endbar(l, r, b, t, depth):
        a = u(56, 104)
        return (P(l, b).q(.5*(l+r), b+5, r-33, b-5)
                .q(r-9, b-10, r-7, b+15)
                .l(r+8, b+depth-9)
                .q(r+10, b+depth+15, r-a+7, b+depth+5)
                .l(r-a-13, b+t+16).q(r-a-15, b+t, r-a-32, b+t)
                .q((l+r)/2, b+t+4, l, b+t))

    def middle(l, r, y, t):
        return (P(l, y-.5*t).l(r-.69*t, y-.5*t)
                .l(r-.74*t, y-1.24*t)
                .q(r+.06*t, y-1.51*t, r+.08*t, y-.98*t)
                .l(r+.18*t, y+1.22*t)
                .q(r+.19*t, y+1.48*t, r-.57*t, y+1.36*t)
                .l(r-.67*t, y+.5*t).l(l, y+.5*t))

    for ch, lo, hi in [('EЕ', 593, 681), ('F', 557, 646), ('Г', 535, 626)]:
        W = width(lo, hi)
        pp = [stem(L, 0, C, B, 'l', 'l' if ch == 'EЕ' else 'f'),
              roof(L+.42*B, W-32, C, J, u(176, 221), False)]
        if ch != 'Г':
            pp.append(middle(L+.54*B, W-u(116, 131), 359 if ch == 'EЕ' else 332, J*.89))
        if ch == 'EЕ':
            pp.append(endbar(L+.49*B, W-34, 0, J, u(165, 210)))
        put(ch, W, pp)
    W = width(555, 655)
    put('L', W, stem(L, 0, C, B, 'f', 'l'),
        endbar(L+.46*B, W-31, 0, J, u(183, 224)))
    W = width(619, 717)
    put('Б', W, stem(L, 0, C, B, 'l', 'l'),
        roof(L+.52*B, W-58, C, J, u(171, 217), False),
        sack(L, B, W-u(36, 31), 0, 414, J, B+7))

    W = width(713, 795)
    l, r = u(43, 35), W-u(53, 45)
    a = r-B
    m = W*.53
    put('G', W,
        P(r-89, 482)
        .q(r-58, 467, r-16, 481).l(r+1, 639)
        .q(r+4, 658, r-22, 668)
        .c(m+.131*W, 707, m+.066*W, C+os, m-.007*W, C+os)
        .c(l+.196*W, C+os, l, 572, l, 341)
        .c(l, 130, l+.189*W, -os, m-.011*W, -os)
        .q(m+.167*W, -os, r, 64)
        .l(r, 272).l(a, 272).l(a, J+24)
        .q(m+.088*W, J-5, m, J-5)
        .c(l+B+.109*W, J-5, l+B+8, 202, l+B+8, 353)
        .c(l+B+8, 543, m-.136*W, C-J+7, m+.013*W, C-J+7)
        .q(m+.117*W, C-J+7, r-u(72, 121), C-J-24)
        .l(r-u(87, 137), 482),
        slip(r-B-u(96, 89), 274-J*.52, r+34, J, 16),
        box(a, 180, r, 280))

    W = width(678, 779)
    put('Л', W, ell(W, C, B))
    W = width(719, 828)
    put('Д', W, de(W, C, B))
    W = width(685, 781, 2)
    put('Ч', W, che(W, C, B))
    for ch, lo, hi, n, tail in [('Ц', 749, 852, 2, 'r'), ('Џ', 716, 818, 2, 'm'),
                                  ('Ш', 971, 1147, 3, '')]:
        W = width(lo, hi, 2)
        put(ch, W, sh(W, C, B, n, tail))
    for ch, mode, lo, hi in [('Љ', 'l', 990, 1153), ('Њ', 'n', 1002, 1166)]:
        W = width(lo, hi)
        put(ch, W, soft_sign(W, C, B, mode))

    W = width(835, 951)
    m = W/2
    put('Ф', W, stem(m-B/2, 0, C, B, s=S*1.17),
        ring(31, u(99, 96), W-31, C-u(99, 96), B+5, J-4))
    W = width(795, 905)
    x, z = .368*W-B/2, W-L-B
    arc, y = shoulder(x+B, z, 421, B)
    shared = [roof(22, .765*W, C, J, u(185, 221)),
              stem(x, 0, C-.5*J, B, 'n'), arc]
    put('Ћ', W, shared, stem(z, 0, y+2, B, 'n'))
    put('Ђ', W, shared, hook(z, y+2, -188, B, u(184, 211)))

    # Figures
    W = width(604, 677)
    put('0', W, ring(u(44, 35)+7*near, -os, W-u(44, 35)-7*near, C+os, B+9, J+2))
    W = width(397, 493)
    x = .536*W-B/2
    p = foot(x, 0, B, 'f', S*1.77)
    p.l(x+B, C-32).q(x+B, C+17, x+.632*B, C+10)
    p.c(x+.182*B, C+2, x-.23*B, C-51, 48, C-62)
    p.q(22, C-66, 28, C-91).l(35, C-u(134, 164))
    p.q(38, C-u(148, 179), 55, C-u(144, 175))
    p.q(x-.31*B, C-u(132, 165), x, C-u(108, 141))
    put('1', W, p)
    W = width(559, 636)
    l, r, m = u(36, 33), W-39, .495*W
    v, a = B+8, u(62, 107)
    top, z = C-J+4, r-v-6
    p = (P(l+8, 487).l(l+20, 620)
         .q(l+22, 649, l+43, 662)
         .c(m-.189*W, 697, m-.091*W, C+os, m+.009*W, C+os)
         .c(r-.156*W, C+os, r-6, 624, r-6, 506)
         .c(r-6, 358, r-.154*W, 285, m-.031*W, 180)
         .q(m-.155*W, 106, l+u(124, 167), J+4)
         .q(l+u(111, 153), J-6, l+u(127, 172), J-3)
         .q(m, J+10, r-a-23, J)
         .l(r-a+1, u(196, 225))
         .q(r-a+7, u(220, 250), r+5, u(204, 236))
         .l(r-9, 20).q(r-12, -12, r-49, -6)
         .c(m+.139*W, 6, m-.075*W, 1, l+35, -2)
         .q(l-8, -4, l-7, 27)
         .q(l-7, J*.844, l+17, J*.844+18)
         .c(m-.112*W, 239, z, 344, z, 492)
         .c(z, 492+.672*(top-492), m+.59*(z-m), top, m-.016*W, top)
         .q(m-.136*W, top, l+a+26, top-29)
         .l(l+a+12, 493).q(l+a+7, 467, l+8, 487))
    put('2', W, p)
    W = width(556, 633)
    l, r, m = u(35, 31), W-u(36, 32), .471*W
    a = u(60, 101)
    z, b, t = r-B-5, J-5, 426-.828*J
    y = (b+t)/2-4
    put('3', W,
        P(l+30, C+6).q(m, C-6, r-51, C+5)
        .q(r-4, C+8, r-12, C-29)
        .l(r-23, C-J*.818).l(m+u(8, 29), 426)
        .c(r-.11*W, 434, r+2, 342, r+2, 224)
        .c(r+2, 82, m+.24*W, -os, m-.016*W, -os)
        .c(m-.19*W, -os, l+24, 33, l-3, 117)
        .q(l-18, 158, l+16, 172)
        .l(l+u(46, 72), 185)
        .c(l+u(82, 115), 109, m-.119*W, b, m-.006*W, b)
        .c(m+.596*(z-m), b, z, y-.601*(y-b), z, y)
        .c(z, y+.695*(t-y), m+.394*(z-m), t+4, m-.097*W, t)
        .q(m-.174*W, t-1, m-.16*W, t+37)
        .l(m-.149*W, 409).l(r-u(124, 182), C-J)
        .q(m, C-J+3, l+a+32, C-J-2)
        .l(l+a+11, 516)
        .q(l+a+6, 491, l+2, 510).l(l+14, C-13)
        .q(l+16, C+7, l+30, C+6))
    W = width(596, 681)
    x, r, l = W-u(212, 273), W-23, 23
    y = u(164, 151)
    t = J
    top = x+u(7, 13)
    four = (P(l-2, y+18).l(l+5, y+t-3)
            .l(top-u(27, 40), C-26)
            .q(top-u(4, 14), C+1, top+15, C+1)
            .l(x+B+u(11, 14), C+7)
            .q(x+B+u(42, 46), C+6, x+B+u(24, 32), C-27)
            .q(x+B, C-52, x+B, C-88)
            .l(x+B, y+t)
            .l(r-15, y+t+3).q(r+8, y+t+5, r+5, y+t-17)
            .l(r-5, y+7).q(r-8, y-6, r-24, y-4)
            .q(W*.553, y+3, l+23, y-1).q(l-5, y, l-2, y+18))
    aperture = (P(x, y+t).l(x, C-u(100, 148))
                .q(x-2, C-u(98, 147), x-10, C-u(110, 159))
                .l(l+u(89, 125), y+t+12)
                .q(l+u(79, 114), y+t, l+u(93, 127), y+t))
    put('4', W, four, -aperture, stem(x, 0, y+12, B, 'n'))
    W = width(561, 641)
    l, r, m = 39, W-u(36, 32), W*.481
    z, b, t = r-B-6, J-6, 457-J
    y = (b+t)/2+1
    put('5', W,
        P(l+55, C+4).q(m, C-7, r-23, C+6)
        .q(r+5, C+7, r+1, C-17)
        .l(r-11, C-J+21).q(r-15, C-J-7, r-42, C-J-5)
        .q(m, C-J+3, l+u(119, 163), C-J+1)
        .l(l+u(101, 142), 417)
        .q(m-.076*W, 457, m+.035*W, 457)
        .c(r-.147*W, 457, r, 366, r, 233)
        .c(r, 86, m+.234*W, -os, m-.011*W, -os)
        .c(m-.204*W, -os, l+20, 38, l-5, 120)
        .q(l-17, 163, l+17, 177)
        .l(l+u(46, 76), 187)
        .c(l+u(88, 114), 106, m-.11*W, b, m, b)
        .c(m+.601*(z-m), b, z, y-.577*(y-b), z, y)
        .c(z, y+.639*(t-y), m+.542*(z-m), t, m-.005*W, t)
        .q(m-.131*W, t, l+u(79, 108), t-55)
        .l(l+24, t-37).q(l+9, t-34, l+12, t-12)
        .l(l+38, C-16).q(l+40, C+5, l+55, C+4))
    W = width(587, 671)
    l, r = u(40, 34), W-u(35, 32)
    m, a = W*.512, B+5
    six = (P(r-31, 626)
           .q(r-17, 655, r-50, 672)
           .q(m+.166*W, C+os, m+.049*W, C+os)
           .c(l+.184*W, C+os, l, 545, l, 306)
           .c(l, 96, l+.159*W, -os, m, -os)
           .c(r-.159*W, -os, r, 86, r, 225)
           .c(r, 358, r-.144*W, 453, m+.036*W, 453)
           .q(m-.097*W, 453, l+a-2, 373)
           .c(l+a+6, 524, m-.075*W, C-J+3, m+.066*W, C-J+3)
           .q(m+.172*W, C-J+3, r-u(77, 87), C-J-30)
           .q(r-u(58, 69), C-J-44, r-u(52, 60), C-J-24))
    x, z = l+a, r-a
    b, t = J-7, 453-J*.94+1
    c1, c2 = x+.476*(z-x), x+.549*(z-x)
    small = (P(x, u(288, 276))
             .q(x+.167*(z-x), t, c1, t)
             .c(c1+.58*(z-c1), t, z, 221+.574*(t-221), z, 221)
             .c(z, 221-.596*(221-b), c2+.563*(z-c2), b, c2, b)
             .c(c2-.654*(c2-x), b, x, b+.41*(276-b), x, u(288, 276)))
    put('6', W, six, -small)
    put('9', W, use('6', W, C, -1, -1))
    W = width(542, 620)
    l, r = 27, W-27
    a = u(63, 109)
    put('7', W,
        P(l+23, C+6)
        .c(W*.33, C-3, W*.629, C-6, r-28, C+6)
        .q(r+14, C+10, r+5, C-23)
        .l(r-5, C-.85*J)
        .c(W*.71, 453, W*.57, 254, W*.544, 17)
        .q(W*.541, -7, W*.49, -5)
        .l(W*.544-B+8, 1)
        .q(W*.544-B-16, 2, W*.544-B-10, 35)
        .c(W*.544-B+13, 251, W*.59, 452, r-u(97, 149), C-J)
        .q(W*.48, C-J+5, l+a+23, C-J-3)
        .l(l+a+5, u(492, 464))
        .q(l+a, u(462, 436), l-8, u(481, 453))
        .l(l+4, C-15).q(l+6, C+8, l+23, C+6))
    W = width(581, 663)
    l, r, m = u(36, 31), W-u(36, 31), W*.5
    a = B+5
    eight = (P(m, C+os)
             .c(r-.188*W, C+os, r-23, 645, r-23, 534)
             .c(r-23, 455, r-.136*W, 398, m+.148*W, 364)
             .c(r-.111*W, 319, r, 268, r, 184)
             .c(r, 56, m+.207*W, -os, m, -os)
             .c(l+.183*W, -os, l, 52, l, 175)
             .c(l, 265, l+.097*W, 318, m-.155*W, 356)
             .c(l+.128*W, 406, l+23, 451, l+23, 534)
             .c(l+23, 642, m-.196*W, C+os, m, C+os))
    x, z = l+a+9, r-a-9
    t, b = C-J*.939+6, J*.939-6
    y, q = u(397, 422), u(318, 293)
    eyetop = (P(m+.051*W, y)
              .c(m+.141*W, y+39, z, 471, z, 526)
              .c(z, 526+.593*(t-526), m+.521*(z-m), t, m-.012*W, t)
              .c(m-.607*(m-x), t, x, 537+.544*(t-537), x, 537)
              .c(x, 474, m-.088*W, y+46, m+.051*W, y))
    x, z = l+a-3, r-a+3
    eyelow = (P(m-.047*W, q)
              .c(m-.148*W, q-37, x, 236, x, 184)
              .c(x, 184-.598*(184-b), m-.518*(m-x), b, m+.011*W, b)
              .c(m+.619*(z-m), b, z, 175-.543*(175-b), z, 175)
              .c(z, 237, m+.094*W, q-48, m-.047*W, q))
    put('8', W, eight, -eyetop, -eyelow)
    tab = width(612, 688)
    for c in '0123456789':
        G[c+'.tnum'] = tab, use(c, (tab-G[c][0])/2)

    # Marks above and across the alphabet
    def caron(m, b):
        d = u(136, 157)
        return (P(m-d, b+122).q(m-d-5, b+144, m-d+18, b+144)
                .l(m-u(94, 104), b+144).l(m+2, b+u(67, 86))
                .l(m+u(93, 98), b+144).l(m+d-16, b+144)
                .q(m+d+13, b+144, m+d-2, b+120)
                .l(m+u(27, 43), b+5).q(m, b-7, m-u(29, 44), b+6))

    def acute(m, b):
        return (P(m-u(51, 60), b+9)
                .l(m+u(21, 20), b+143)
                .q(m+u(29, 30), b+162, m+u(54, 59), b+151)
                .l(m+u(115, 143), b+128)
                .q(m+u(132, 154), b+115, m+u(111, 139), b+98)
                .l(m+u(13, 26), b+2).q(m-4, b-6, m-u(51, 60), b+9))

    for accented, base in zip('čćžšČĆŽŠ', 'cczsCCZS'):
        W = G[base][0]
        b = 591 if base.islower() else 763
        mark = acute if accented in 'ćĆ' else caron
        put(accented, W, use(base), mark(.508*W, b))
    W = G['d'][0]
    put('đ', W, use('d'), slip(W-L-V-119, u(550, 535), W-11, u(55, 88), 15))
    W = G['D'][0]
    put('Đ', W, use('D'), slip(10, 347-.5*H, L+B+u(118, 138), H*.88, 14))

    # Punctuation
    put(' \u00a0', width(244, 269))
    R = u(56, 81)
    W = width(241, 285)
    m = W/2
    put('.', W, dot(m, R*.77, R))
    put('·', W, dot(m, 267, R*.90))
    put(':', W, dot(m, R*.77, R), dot(m, X-R, R))
    def comma(x, y, k=1):
        a = R*k
        return (P(x-.68*a, y-2.35*a)
                .q(x-.99*a, y-2.24*a, x-.92*a, y-2.07*a)
                .q(x-.39*a, y-.96*a, x-.36*a, y-.61*a)
                .c(x-1.27*a, y-.31*a, x-1.06*a, y+1.01*a, x+.03*a, y+1.01*a)
                .c(x+.71*a, y+1.01*a, x+1.10*a, y+.59*a, x+.92*a, y-.13*a)
                .q(x+.61*a, y-1.29*a, x-.34*a, y-2.26*a)
                .q(x-.51*a, y-2.44*a, x-.68*a, y-2.35*a))
    put(',', W, comma(m, R*.7, 1.052))
    put(';', W, comma(m, R*.7, 1.052), dot(m, X-R, R))
    put('…', W*2.68, [dot(m+i*W*.84, R*.77, R) for i in range(3)])
    qwidth = width(192, 235)
    for ch, n, orient in [('‚', 1, 0), ('„', 2, 0), ('’', 1, 1), ('”', 2, 1),
                          ('‘', 1, 2), ('“', 2, 2)]:
        a = qwidth*.819
        parts = []
        for i in range(n):
            x = qwidth*.5+i*a
            if orient == 0:
                parts.append(comma(x, R*.72, .91))
            elif orient == 1:
                parts.append(comma(x, C-R*.73, .91))
            else:
                parts.append(tr(comma(0, 0, .91), x, C-2.04*R, -1, -1))
        put(ch, qwidth+(n-1)*a, parts)
    for ch, n in [("'", 1), ('"', 2)]:
        pp = []
        for i in range(n):
            a = qwidth*.5+i*qwidth*.82
            pp.append(P(a-.48*R, 499).l(a-.95*R, 678)
                      .q(a-1.01*R, 717, a+.17*R, 716)
                      .q(a+1.16*R, 716, a+.91*R, 665)
                      .l(a+.39*R, 500).q(a+.33*R, 481, a-.48*R, 499))
        put(ch, qwidth*(1+(n-1)*.82), pp)

    W = width(292, 350)
    m = W/2
    put('!', W, dot(m-2, R*.81, R*1.04),
        P(m-.62*R, u(206, 224))
        .l(m-1.16*R, 657)
        .q(m-1.24*R, 705, m-.77*R, 710)
        .q(m+.24*R, 726, m+.88*R, 705)
        .q(m+1.27*R, 697, m+1.16*R, 644)
        .l(m+.43*R, u(207, 224)).q(m+.31*R, u(180, 204), m-.62*R, u(206, 224)))
    W = width(461, 543)
    m, r = W*.48, W-36
    z, t = r-B+4, C-J+6
    put('?', W, dot(m, R*.81, R*1.04),
        P(42, 497).l(53, 631)
        .q(55, 660, 87, 677)
        .q(W*.331, C+os, m+.022*W, C+os)
        .c(r-.158*W, C+os, r, 642, r, 536)
        .c(r, 451, r-.072*W, 414, m+.165*W, 352)
        .c(m+.076*W, 301, m+.47*R, 274, m+.53*R, u(209, 228))
        .q(m+.49*R, u(184, 203), m-.74*R, u(205, 223))
        .c(m-.88*R, 294, m-.54*R, 346, m+.046*W, 410)
        .c(m+.116*W, 455, z, 483, z, 527)
        .c(z, 527+.617*(t-527), m+.626*(z-m), t, m-.003*W, t)
        .q(m-.111*W, t, 54+u(69, 111), t-34)
        .l(47+u(62, 106), 500).q(101, 473, 42, 497))

    W = width(487, 570)
    a = W*.375
    d = u(68, 104)
    p = (P(a+24, 456).q(a+43, 476, a+67, 453)
         .l(a+84, 435).l(78+d, 264)
         .l(a+75, 90).q(a+80, 68, a+45, 55)
         .l(a+24, 54).l(31, 237).q(15, 266, 37, 282))
    put('«', W, p, tr(p, W*.403))
    put('»', W, use('«', W, 0, -1))
    Rb = u(60, 89)
    W = width(328, 399)
    p = (P(W-49, 781).q(W-21, 798, W-9, 770)
         .l(W-5, 752)
         .c(W-126, 620, 52+Rb, 470, 52+Rb, 282)
         .c(52+Rb, 94, W-123, -81, W-8, -193)
         .q(W+7, -217, W-32, -231)
         .c(92, -121, 44, 96, 44, 273)
         .c(44, 474, 118, 669, W-49, 781))
    put('(', W, p)
    put(')', W, tr(p, W, 0, -1))
    W = width(323, 392)
    a, b = 65, Rb
    p = poly((a, -206), (a, 763), (W-25, 763), (W-29, 763-b),
             (a+b, 763-b), (a+b, -206+b), (W-24, -206+b), (W-28, -206))
    put('[', W, p)
    put(']', W, tr(p, W, 0, -1))
    W = width(360, 432)
    m, r = W*.397, W-24
    p = (P(r, 763)
         .c(m+23, 775, m, 734, m, 625)
         .l(m, 407).q(m, 308, 36, 308)
         .l(31, 249).q(m, 247, m, 149)
         .l(m, -70).c(m, -178, m+37, -211, r, -206)
         .l(r+4, -206+Rb)
         .q(m+Rb, -206+Rb, m+Rb, -51)
         .l(m+Rb, 158).q(m+Rb, 256, 113, 280)
         .q(m+Rb, 298, m+Rb, 398).l(m+Rb, 613)
         .q(m+Rb, 763-Rb, r+4, 763-Rb))
    put('{', W, p)
    put('}', W, tr(p, W, 0, -1))

    W = width(391, 448)
    d = u(65, 93)
    slash = poly((24, -163), (W-31-d, 781), (W-26, 771), (30+d, -176))
    put('/', W, slash)
    put('\\', W, tr(slash, W, 0, -1))
    put('|', width(252, 292), box((width(252, 292)-d)/2, -181, (width(252, 292)+d)/2, 772))
    put('_', 522, box(5, -148, 517, -148+Rb))
    for ch, size, y in [('-', 339, 263), ('–', 555, 268), ('—', 910, 268)]:
        put(ch, size, slip(35, y-.47*Rb, size-35, Rb*1.04, 11))
    put('•', 431, dot(215, 271, u(100, 128), .98))
    put('`', 338, tr(acute(169, 562), 338, 0, -1))
    put('^', 556, poly((45, 342), (238, 712), (310, 712), (512, 342),
                       (512-Rb, 342), (275, 600), (45+Rb, 342)))

    # Mathematical setting
    M = 596
    d = u(63, 88)
    c = 279
    def dash(y):
        return slip(59, y-d/2, M-59, d, 8)
    def plus(y):
        return [dash(y), box((M-d)/2, y-232, (M+d)/2, y+232)]
    put('+', M, plus(c))
    put('−', M, dash(c))
    put('±', M, plus(c+87), dash(49))
    put('=', M, dash(c+85), dash(c-85))
    put('≡', M, dash(c+151), dash(c), dash(c-151))
    put('∓', M, plus(c-82), dash(516))
    put('⋅', M, dot(M/2, c, R*.89))
    put('⊥', M, dash(58), box((M-d)/2, 52, (M+d)/2, 517))
    put('∥', M, [box(x-d/2, -78, x+d/2, 675) for x in (M*.338, M*.662)])
    put('∠', 672, poly((44, 23), (44, 23+d), (500, 576), (500+d*.71, 576-d*.71),
                       (44+d*1.378, 23+d), (630, 23+d), (630, 23)))
    put('∆△', 727, poly((26, 0), (336, C+3), (387, C+3), (701, 0)),
        -poly((26+1.57*d, d), (361, C-1.991*d), (701-1.58*d, d)))
    put('√', 681, P(28, 296).l(161, 344).q(177, 350, 186, 333)
        .l(300, 89).l(543, 770).q(548, 786, 572, 785)
        .l(678, 785).l(672, 785-d).l(594, 785-d)
        .l(334, -13).q(329, -30, 311, -30)
        .l(269, -30).l(121, 263).l(42, 240))
    W = width(798, 859)
    m, y = W/2, 279
    l, r = 34, W-34
    b, h = y-176, y+176
    x = .268*W
    left = (P(m, y+.62*d)
            .c(x+81, h-17, x+62, h, x, h)
            .c(l+69, h, l, y+107, l, y)
            .c(l, y-104, l+69, b, x, b)
            .c(x+65, b, x+98, b+27, m, y-.62*d))
    gap = (P(m-.66*d, y)
           .c(x+63, y+66, x+39, h-d, x, h-d)
           .c(x-65, h-d, l+d, y+61, l+d, y)
           .c(l+d, y-63, x-62, b+d, x, b+d)
           .c(x+41, b+d, x+63, y-66, m-.66*d, y))
    put('∞', W, left+tr(left, W, 2*y, -1, -1), -gap, -tr(gap, W, 0, -1))
    W = width(608, 699)
    l, r = u(141, 156), W-u(183, 240)
    v = V*.895
    put('π', W, slip(34, X-H, W-24, H, 17),
        P(l, X-H*.53).c(l-1, 260, l-35, 99, 46, 49)
        .q(33, 37, 45, 18).q(93, -44, 141, 18)
        .c(l+v-2, 115, l+v-1, 291, l+v, X-H*.53),
        stem(r, 0, X-H*.55, v, 'n', 'k'))
    put('≠', M, use('='), poly((145, 10), (M-203, 557), (M-135, 551), (209, 7)))
    put('÷', M, dash(c), dot(M/2, c+162, R*.85), dot(M/2, c-162, R*.85))
    d1 = d*.71
    cross = poly((90, c-171), (90+d1, c-171-d1), (507, c+171), (507-d1, c+171+d1))
    put('×', M, cross, tr(cross, M, 0, -1))
    wave = (P(55, c-26).c(111, c+84, 189, c+98, 294, c+35)
            .c(390, c-22, 445, c-21, 505, c+64)
            .l(548, c+27)
            .c(485, c-86, 395, c-89, 290, c-29)
            .c(193, c+28, 145, c+17, 97, c-64))
    put('~', M, wave)
    put('≈', M, tr(wave, 0, 93), tr(wave, 0, -93))
    less = poly((63, c+34), (M-68, c+242), (M-68, c+242-d),
                (150, c), (M-68, c-242+d), (M-68, c-242), (63, c-34))
    put('<', M, less)
    put('>', M, tr(less, M, 0, -1))
    put('≤', M, tr(less, 0, 116, 1, .85), dash(19))
    put('≥', M, use('≤', M, 0, -1))

    W = 762
    p = (P(53, c+d/2).l(565, c+d/2)
         .q(495, c+104, 439, c+197)
         .l(488, c+233)
         .q(607, c+83, 712, c+33)
         .l(712, c-33)
         .q(596, c-94, 488, c-233)
         .l(439, c-197).q(499, c-100, 565, c-d/2).l(53, c-d/2))
    put('→', W, p)
    put('←', W, tr(p, W, 0, -1))
    put('↑', W, tr(p, W/2+c, -93, 0, 0, -1, 1))
    put('↓', W, tr(p, W/2-c, 678, 0, 0, 1, -1))
    put('✓', 718, P(43, 291).q(36, 308, 54, 324).l(101, 360)
        .q(114, 370, 131, 350).l(267, 182)
        .q(435, 456, 624, 675).q(648, 708, 671, 684)
        .l(691, 663).q(704, 650, 690, 632)
        .q(498, 382, 320, 42).q(298, 4, 255, 43))

    W = width(421, 466)
    put('°', W, ring(48, 389, W-48, C+os, u(58, 81), u(55, 72)))
    W = width(827, 897)
    a = u(58, 84)
    pct = ring(34, 359, u(347, 381), C+os, a, a*.88)
    put('%', W, pct, transform(pct, W, C, -1, -1),
        poly((145, -12), (W-215, C+12), (W-148, C+12), (211, -12)))
    for ch, sub, base in zip('⁰¹²³⁴⁵⁶⁷⁸⁹', '₀₁₂₃₄₅₆₇₈₉', '0123456789'):
        adv = G[base][0]*.65+13
        put(ch, adv, use(base, 6, 353, .65, .604))
        put(sub, adv, use(base, 6, -137, .65, .604))
    prime = (P(43, 440).l(98, 687).q(103, 716, 123, 714)
             .l(123+Rb, 707).l(43+Rb*.78, 439).q(51, 431, 43, 440))
    put('′', 173+Rb, prime)
    put('″', 305+2*Rb, prime, tr(prime, 132+Rb))
    W = width(846, 941)
    put('½', W, use('1', 0, 328, .606, .551),
        use('2', W-G['2'][0]*.594, 0, .594, .551),
        poly((156, -18), (W-221, C+18), (W-155, C+18), (222, -18)))

    # Commercial and editorial signs
    W = width(660, 726)
    h = u(57, 77)
    slant = .164
    put('#', W, [tr(box(x, -9, x+h, C+9), -C*.5*slant, 0, xy=slant)
                 for x in (W*.325-h/2, W*.675-h/2)],
        slip(53, 213-h/2, W-78, h), slip(78, 489-h/2, W-53, h))
    W = G['S'][0]
    put('$', W, use('S'), box(W*.5-Rb*.38, -88, W*.5+Rb*.38, C+91))
    W = width(630, 708)
    pp = open_c(W, C, B+8, J, True)
    put('€', W, tr(pp, 35, 0, .949, 1),
        slip(17, 394, W*.676, Rb*.81), slip(8, 254, W*.638, Rb*.81))
    W = width(441, 503)
    m = W/2
    star = []
    for i in range(5):
        a = i*2*pi/5
        k = u(34, 49)
        arm = (P(-k*.53, -9).l(-k, 145).q(-k-4, 174, 1, 174)
               .q(k+4, 174, k, 143).l(k*.53, -9))
        star.append(tr(arm, m, 545, cos(a), cos(a), -sin(a), sin(a)))
    put('*', W, star, dot(m, 545, u(39, 54), 1))

    W = width(721, 809)
    l, r = 37, W-20
    v = B+3
    amp = (P(W*.285, 385)
           .c(W*.173, 471, W*.122, 519, W*.122, 564)
           .c(W*.122, 655, W*.241, C+os, W*.383, C+os)
           .c(W*.537, C+os, W*.663, 660, W*.663, 556)
           .c(W*.663, 482, W*.572, 428, W*.461, 378)
           .l(W*.696, 177)
           .q(W*.759, 242, W*.743, 306)
           .l(W*.674, 315).q(W*.654, 318, W*.663, 366)
           .q(W*.799, 359, W*.923, 367)
           .q(W*.94, 317, W*.89, 310)
           .l(W*.85, 303).q(W*.849, 211, W*.766, 130)
           .q(W*.841, 60, r-9, 88)
           .q(r+5, 94, r+5, 70)
           .c(r+5, 10, r-38, -os, W*.868, -os)
           .q(W*.772, -os, W*.686, 63)
           .q(W*.557, -os, W*.384, -os)
           .c(l+.124*W, -os, l, 69, l, 181)
           .c(l, 272, W*.119, 327, W*.285, 385))
    x, z = W*.122+v*.865, W*.663-v*.835
    y = C-J*.91+4
    amp_top = (P(W*.375, 436)
               .q(z, 497, z, 554)
               .c(z, 554+.64*(y-554), z-.22*(z-x), y, W*.392, y)
               .c(x+.197*(z-x), y, x, 564+.571*(y-564), x, 564)
               .q(x, 513, W*.375, 436))
    amp_bottom = (P(W*.329, 319)
                  .q(l+v, 256, l+v, 187)
                  .c(l+v, 187-.633*(194-J), W*.311, J-7, W*.409, J-7)
                  .q(W*.516, J-7, W*.588, 126))
    put('&', W, amp, -amp_top, -amp_bottom)

    W = width(908, 986)
    m, y = W*.49, 299
    t = u(56, 76)
    l, r = 35, W-35
    at = (P(W*.715, -49)
          .q(W*.598, -108, m, -108)
          .c(W*.224, -108, l, 50, l, 285)
          .c(l, 544, W*.247, 724, W*.525, 724)
          .c(W*.776, 724, r, 576, r, 350)
          .c(r, 190, W*.874, 79, W*.732, 79)
          .q(W*.633, 79, W*.6, 148)
          .l(W*.668, 193)
          .q(W*.697, 123, W*.754, 141)
          .c(W*.858, 162, r-t, 260, r-t, 352)
          .c(r-t, 550, W*.742, 724-t, W*.526, 724-t)
          .c(W*.286, 724-t, l+t, 506, l+t, 287)
          .c(l+t, 84, W*.276, -108+t, m, -108+t)
          .q(W*.601, -108+t, W*.689, 11))
    ao = (P(W*.623, 495)
          .q(W*.541, 536, W*.46, 536)
          .c(W*.324, 536, W*.224, 435, W*.224, 278)
          .c(W*.224, 154, W*.29, 85, W*.395, 85)
          .q(W*.519, 85, W*.607, 193)
          .l(W*.635, 90).l(W*.7, 129)
          .l(W*.724, 510).l(W*.64, 518))
    ai = (P(W*.608, 430)
          .q(W*.55, 472, W*.475, 472)
          .c(W*.376, 472, W*.224+t+19, 387, W*.224+t+19, 280)
          .c(W*.224+t+19, 199, W*.363, 154, W*.431, 154)
          .q(W*.527, 154, W*.598, 256))
    put('@', W, at, ao, -ai)

    W = width(837, 884)
    pp = ring(32, -50, W-32, 751, u(54, 72), u(55, 72))
    cw = G['C'][0]
    put('©', W, pp, use('C', W*.5-cw*.297, 142, .594, .594))
    W = width(1061, 1167)
    n = G['N'][0]
    l = n*.925+25
    put('№', W, use('N', 0, 0, .925, 1),
        ring(l, 321, W-35, C+5, u(60, 89), u(51, 73)),
        slip(l-9, 204, W-28, Rb))

    W = width(519, 596)
    l, r, m = 41, W-41, W*.5
    v, t = u(76, 115), u(60, 87)
    p = (P(r-16, 606)
         .q(r-9, 657, r-40, 682)
         .q(m+.102*W, 730, m-.007*W, 730)
         .c(l+72, 730, l+12, 672, l+12, 590)
         .q(l+12, 517, l+83, 464)
         .q(l, 415, l, 332)
         .c(l, 242, m-.174*W, 200, m, 147)
         .c(m+.139*W, 106, r-v, 78, r-v, 33)
         .c(r-v, -11, m+.10*W, -42, m-.005*W, -42)
         .q(l+89, -42, l+53, 31)
         .q(l+43, 51, l+13, 32)
         .q(l-11, -26, l+35, -66)
         .q(l+86, -112, m-.009*W, -112)
         .c(r-60, -112, r-12, -50, r-12, 37)
         .q(r-12, 110, r-83, 161)
         .q(r, 208, r, 301)
         .c(r, 389, m+.155*W, 431, m, 479)
         .c(m-.133*W, 519, l+v, 548, l+v, 589)
         .c(l+v, 635, m-.104*W, 730-t, m, 730-t)
         .q(r-96, 730-t, r-57, 590)
         .q(r-38, 570, r-16, 606))
    inside = (P(l+v, 345).q(l+v, 399, l+126, 426)
              .c(m+.164*W, 344, r-v, 327, r-v, 279)
              .q(r-v, 229, r-126, 199)
              .c(m-.181*W, 280, l+v, 297, l+v, 345))
    put('§', W, p, -inside)

    def finish(p, lower):
        if not lower:
            return p.svg()
        q = tr(p)
        def adjust(y):
            if y <= X:
                return y-19*near*max(0, y)/X
            return y-19*near*max(0, A-y)/(A-X)
        q.ops = [(op, *(adjust(n) if i%2 else n for i, n in enumerate(vs)))
                 for op, *vs in q.ops]
        return q.svg()

    return {name: (adv, [finish(p, name[0].islower()) for p in paths])
            for name, (adv, paths) in G.items()}


_ACCENTS = {'I':[('İ','dot')], 'i':[('ı','bare')]}
for _kind,_plain,_marked in (
    ('acute',  'AEINORSUWYZГК', 'ÁÉÍŃÓŔŚÚẂÝŹЃЌ'),
    ('grave',  'AEIOUWYЕИ',     'ÀÈÌÒÙẀỲЀЍ'),
    ('circ',   'AEIOUWY',       'ÂÊÎÔÛŴŶ'),
    ('dia',    'AEIOUWY',       'ÄËÏÖÜẄŸ'),
    ('tilde',  'ANO',           'ÃÑÕ'),
    ('macron', 'AEIOU',         'ĀĒĪŌŪ'),
    ('breve',  'AG',            'ĂĞ'),
    ('ring',   'AU',            'ÅŮ'),
    ('double', 'OU',            'ŐŰ'),
    ('cedilla','CS',            'ÇŞ'),
    ('comma',  'ST',            'ȘȚ'),
    ('dot',    'Z',             'Ż'),
):
    for _a,_b in zip(_plain+_plain.lower(),_marked+_marked.lower(),strict=True):
        _ACCENTS.setdefault(_a,[]).append((_b,_kind))


def kern(w, s=14):
    t = (w-400)/400
    out = {}
    def k(ls, rs, a, b=None):
        val = a if b is None else a+(b-a)*t
        val = round(val*(1-.17*reading(s))) if val < 0 else round(val)
        for l in ls:
            for r in rs:
                out[l, r] = val

    roundlow = 'аоесбзaceosčćš'
    bowl = 'оесaceočć'
    upright = 'вгжикмнптчшћцџђјрnhmipruj'
    dots = '.,…‚„'
    high = '“”‘’"'
    capitals = 'OQCGОСФČĆ'
    for left, amount in [('TТ', -65), ('Г', -72)]:
        k(left, roundlow, amount, amount+9)
        k(left, 'длљ', -64, -59)
        k(left, upright+'уф', -27, -21)
        k(left, 'xvywхуз', -38, -29)
        k(left, 'ААA', -69, -62)
        k(left, dots, -80, -74)
        k(left, capitals, -20, -16)
        k(left, 'ДЛЉ', -40, -37)
    k('ГTТ', 'б', -20, -10)
    k('УY', roundlow, -64, -57)
    k('УY', upright+'уxvwy', -35, -31)
    k('УY', 'длљ', -72, -64)
    k('УY', 'AАДЛЉ', -68, -65)
    k('УY', dots, -82, -76)
    k('УY', capitals, -32, -28)
    k('VW', roundlow+'длљ', -44, -39)
    k('VW', upright, -18, -15)
    k('VW', 'AАДЛЉ', -55, -47)
    k('VW', dots, -75, -65)
    k('VW', capitals, -24, -19)
    k('РP', 'aаоеосеoec', -20, -16)
    k('РP', 'длљДЛЉ', -50, -42)
    k('РP', 'AА', -61, -53)
    k('РP', dots, -87, -73)
    k('F', roundlow, -32, -25)
    k('F', dots+'AА', -67, -60)
    k('F', 'лд', -42)
    k('АA', 'TТУYVW', -60, -53)
    k('АA', capitals, -23, -20)
    k('АA', high, -69, -61)
    k('АA', 'туvwy', -28, -25)
    k('ДЛЉ', 'ТTГ', -22, -18)
    k('L', 'TТYVW', -69, -62)
    k('L', high, -68, -59)
    k('L', capitals, -25)
    k('КKЖXХ', capitals, -26, -21)
    k('КKЖXХ', bowl, -23, -19)
    k('КKЖXХ', 'туvwy', -24, -19)
    k(capitals+'D', 'TТVWYУ', -24, -21)
    k(capitals+'D', 'AАXХДЛЉ', -22, -18)
    k(capitals+'D', dots, -24, -20)
    k('г', bowl+'а', -18, -15)
    k('г', 'длљ', -31, -24)
    k('г', dots, -44, -37)
    k('т', bowl, -13, -10)
    k('т', 'адлљ', -18, -15)
    k('т', dots, -32, -27)
    k('кжхkx', bowl, -17, -14)
    k('кжхkx', 'а', -8)
    k('увyvw', bowl+'а', -14, -12)
    k('уyvw', 'длљ', -23, -20)
    k('уyvw', dots, -46, -40)
    k('r', 'acdegoq', -16, -12)
    k('r', dots, -38, -32)
    k('f', 'aceo', -14, -10)
    k('f', high+')]', 25, 34)
    k('f', 'bhkl', 22, 43)
    k('f', 'f', 14, 28)
    k('r', 'tyv', 13, 17)
    k('оерсobep', 'кжхтyvwx', -12, -10)
    k('оерсobep', 'длљ', -12, -10)
    k('оерсobep', dots, -13)
    k('адлљ', 'тг', -10)
    k('дцџ', 'дцџ', 11, 15)
    k('б', 'лд', -12)
    k('„‚', 'ААЛДAJ', 14, 18)
    k('„‚', 'TТГYУVW', -64, -58)
    k('„‚', capitals, -26, -22)
    k('„‚', 'туvyw', -34, -29)
    k('“‘', 'AАДЛЉ', -52, -47)
    k('“‘', roundlow, -27, -23)
    k('.“', '”’', -21)
    k('сcčć', 'т', 19, 23)
    k('ое', 'т', 1, 3)
    k('т', 'ипн', 5, 9)
    k('к', 'а', 4, 8)
    k('2', '35', 12, 19)
    k('2', '02689', 6, 10)
    k('5', '2', 6, 9)
    k('7', '40', -23, -20)
    k('7', 'АA', -44)
    k('7', dots, -63, -53)
    k('1', '0', -9)
    k('4', '7', -13)
    k('0', dots, -18)
    k('f', '17BDEFHIKLNPRTUZĐŽБВГЕИКНЊПРТЋЂЦЧШЏ', 52, 58)
    k('f', 'MVWXYМУХЖ', 34, 49)
    k('f', '}³', 52, 59)
    k('f', '¹²', 24, 32)
    k('Qqg', 'jј', 18, 76)
    k('[]', 'jј', 28, 72)
    k('Ђђ', 'аоес', -21, -18)
    k('(', ')', 34, 39)
    k('(', 'јj', 46, 76)
    k('дДцЦ', 'јj', 23, 72)
    k('ТTГ', 'hђћ', -4, 7)
    k('ТTГ', 'хx', -15, 0)
    k('УY', 'ђћh', -12, -5)
    def family(ch):
        return [ch]+[v for v,_ in _ACCENTS.get(ch,())]
    for (l,r),amount in list(out.items()):
        for a in family(l):
            for b in family(r):
                out.setdefault((a,b),amount)
    k('f','ìíîïī',46,57)
    k('TТГVWУY','ìíîïī',7,17)
    return out
