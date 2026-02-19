# -*- coding: utf-8 -*-
"""
 ╔══════════════════════════════════════════════════════════════════╗
 ║   HAND PAINTER  ·  ULTIMATE EDITION                            ║
 ║   MediaPipe + OpenCV  ·  Dark Neon  ·  Pro Gestures           ║
 ╠══════════════════════════════════════════════════════════════════╣
 ║  GESTES :                                                       ║
 ║    Index seul            → Dessiner                            ║
 ║    Index + Majeur (V)    → Pause / lever le stylo              ║
 ║    3 doigts (I+M+A)      → Gomme (curseur circulaire)          ║
 ║    Main ouverte (≥4)     → Changer couleur (1 fois/0.8s)      ║
 ║    Pouce seul            → Changer taille (1 fois/0.6s)       ║
 ║    Poing tenu 1.5s       → Effacer tout (barre de prog.)      ║
 ║                                                                 ║
 ║  CLAVIER :                                                      ║
 ║    ESPACE  → Guide       E → Gomme ON/OFF                     ║
 ║    Z       → Annuler     C → Effacer                          ║
 ║    S       → Sauvegarder Q → Quitter                          ║
 ╚══════════════════════════════════════════════════════════════════╝
"""
import sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

import cv2
import mediapipe as mp
import numpy as np
import math, time

mp_hands = mp.solutions.hands

# ══════════════════════════════════════════════════════════════════
#  DESIGN SYSTEM
# ══════════════════════════════════════════════════════════════════
PANEL_W  = 232
ERASER_W = 52        # demi-diamètre gomme

# Couleurs BGR
C = {
    'bg':      (13,  13,  18 ),
    'panel':   (20,  20,  30 ),
    'card':    (34,  34,  50 ),
    'card2':   (46,  46,  68 ),
    'sep':     (48,  48,  70 ),
    'accent':  (185, 105, 255),   # violet néon
    'accent2': (0,   218, 255),   # cyan
    'green':   (60,  230, 110),
    'orange':  (40,  165, 255),
    'red':     (65,  65,  245),
    'white':   (238, 238, 246),
    'grey':    (98,  98,  120),
    'grey2':   (50,  50,  70 ),
}

PALETTE = [
    ("Blanc",   (245, 245, 245)),
    ("Rouge",   (55,  55,  255)),
    ("Rose",    (185, 100, 255)),
    ("Orange",  (35,  160, 255)),
    ("Jaune",   (30,  232, 255)),
    ("Vert",    (50,  225, 90 )),
    ("Cyan",    (230, 212, 28 )),
    ("Bleu",    (255, 128, 28 )),
    ("Violet",  (218, 55,  178)),
]

BRUSH_SIZES = [2, 4, 7, 11, 18, 28, 42]


# ══════════════════════════════════════════════════════════════════
#  MATH / DRAW PRIMITIVES
# ══════════════════════════════════════════════════════════════════
def lerp(a, b, t):
    if isinstance(a, (tuple, list)):
        return tuple(int(a[i]*(1-t) + b[i]*t) for i in range(len(a)))
    return a + (b - a) * t

def clamp(v, lo, hi): return max(lo, min(hi, v))

def blend(img, ov, a):
    if a >= 1.0: img[:] = ov; return
    if a <= 0.0: return
    cv2.addWeighted(ov, a, img, 1-a, 0, img)

def _rrect_fill(img, x1, y1, x2, y2, r, color):
    r = max(0, min(r, (x2-x1)//2, (y2-y1)//2))
    cv2.rectangle(img, (x1+r, y1), (x2-r, y2), color, -1)
    cv2.rectangle(img, (x1, y1+r), (x2, y2-r), color, -1)
    for cx, cy in [(x1+r,y1+r),(x2-r,y1+r),(x1+r,y2-r),(x2-r,y2-r)]:
        cv2.circle(img, (cx, cy), r, color, -1)

def rrect(img, x1, y1, x2, y2, r, color, fa=1.0):
    if fa >= 1.0:
        _rrect_fill(img, x1, y1, x2, y2, r, color)
    else:
        ov = img.copy()
        _rrect_fill(ov, x1, y1, x2, y2, r, color)
        blend(img, ov, fa)

def rrect_stroke(img, x1, y1, x2, y2, r, color, thick=1):
    r = max(0, min(r, (x2-x1)//2, (y2-y1)//2))
    for sa, ea, cx, cy in [(180,270,x1+r,y1+r),(270,360,x2-r,y1+r),
                            (90,180,x1+r,y2-r),(0,90,x2-r,y2-r)]:
        cv2.ellipse(img,(cx,cy),(r,r),0,sa,ea,color,thick)
    cv2.line(img,(x1+r,y1),(x2-r,y1),color,thick)
    cv2.line(img,(x1+r,y2),(x2-r,y2),color,thick)
    cv2.line(img,(x1,y1+r),(x1,y2-r),color,thick)
    cv2.line(img,(x2,y1+r),(x2,y2-r),color,thick)

def text_c(img, txt, cx, cy, sc, color, thick=1):
    font = cv2.FONT_HERSHEY_SIMPLEX
    (tw, th), _ = cv2.getTextSize(txt, font, sc, thick)
    cv2.putText(img, txt, (cx-tw//2, cy+th//2), font, sc, color, thick, cv2.LINE_AA)

def text_l(img, txt, x, y, sc, color, thick=1):
    cv2.putText(img, txt, (x, y), cv2.FONT_HERSHEY_SIMPLEX, sc, color, thick, cv2.LINE_AA)

def glow_circle(img, cx, cy, r, color, alpha=0.9):
    """Cercle lumineux avec halos concentriques."""
    for extra, a in [(r+16, 0.04), (r+9, 0.09), (r+4, 0.18)]:
        ov = img.copy()
        cv2.circle(ov, (cx, cy), extra, color, -1)
        blend(img, ov, a * alpha)
    cv2.circle(img, (cx, cy), r, color, -1)
    hi = tuple(min(255, int(c*1.6)) for c in color)
    if r > 4: cv2.circle(img, (cx-r//3, cy-r//3), r//3, hi, -1)

def neon_stroke(canvas, p1, p2, color, thick):
    """Trait avec effet néon multi-pass."""
    for ex, a in [(thick+14, 0.04), (thick+8, 0.10), (thick+3, 0.20)]:
        ov = canvas.copy()
        cv2.line(ov, p1, p2, color, ex)
        blend(canvas, ov, a)
    cv2.line(canvas, p1, p2, color, thick)
    hi = tuple(min(255, int(c*1.55)) for c in color)
    cv2.line(canvas, p1, p2, hi, max(1, thick//3))

def make_vignette(h, w):
    vy, vx = np.mgrid[0:h, 0:w].astype(np.float32)
    v = 1.0 - 0.70 * ((vx/w - .5)**2 + (vy/h - .5)**2) * 4.8
    return np.clip(v, 0.0, 1.0)


# ══════════════════════════════════════════════════════════════════
#  SMOOTH TRACKER
# ══════════════════════════════════════════════════════════════════
class Smooth:
    def __init__(self, factor=0.25):
        self._v = None
        self._f = factor

    def update(self, val):
        if self._v is None: self._v = float(val)
        self._v += (val - self._v) * (1.0 - self._f)
        return self._v

    def reset(self): self._v = None
    def get(self): return self._v


# ══════════════════════════════════════════════════════════════════
#  APP STATE  — source unique de vérité
# ══════════════════════════════════════════════════════════════════
class AppState:
    def __init__(self):
        self.color_idx = 0
        self.size_idx  = 2
        self.eraser    = False      # ← toggle gomme (clavier E ou bouton)
        self.gesture   = 'NONE'
        self.clear_prog = 0.0
        self.fps       = 0

    @property
    def color(self):  return PALETTE[self.color_idx][1]
    @property
    def size(self):   return BRUSH_SIZES[self.size_idx]
    @property
    def color_name(self): return PALETTE[self.color_idx][0]

    def next_color(self):
        self.color_idx = (self.color_idx + 1) % len(PALETTE)

    def next_size(self):
        self.size_idx = (self.size_idx + 1) % len(BRUSH_SIZES)

    def toggle_eraser(self):
        self.eraser = not self.eraser

    # Le mode de dessin effectif tient compte du toggle E
    def draw_mode(self, gesture_is_erase=False):
        """Retourne 'erase' ou 'draw'."""
        if self.eraser or gesture_is_erase:
            return 'erase'
        return 'draw'


# ══════════════════════════════════════════════════════════════════
#  GESTURE DETECTOR
# ══════════════════════════════════════════════════════════════════
class GestureDetector:
    DRAW  = 'DRAW'
    PAUSE = 'PAUSE'
    ERASE = 'ERASE'    # 3 doigts
    COLOR = 'COLOR'
    SIZE  = 'SIZE'
    CLEAR = 'CLEAR'
    NONE  = 'NONE'

    CLEAR_HOLD = 1.5   # secondes pour effacer
    COLOR_CD   = 0.80  # cooldown couleur
    SIZE_CD    = 0.60  # cooldown taille

    def __init__(self):
        self._fist_t = None
        self._col_t  = 0.0
        self._siz_t  = 0.0

    def _fingers(self, lm, w, h):
        tips  = [4, 8, 12, 16, 20]
        bases = [3, 6, 10, 14, 18]
        up = []
        for i,(t,b) in enumerate(zip(tips, bases)):
            tx, ty = lm[t].x*w, lm[t].y*h
            bx, by = lm[b].x*w, lm[b].y*h
            if i == 0:
                # Pouce : distance vs poignet
                wx, wy = lm[0].x*w, lm[0].y*h
                up.append(math.hypot(tx-wx,ty-wy) > math.hypot(bx-wx,by-wy)*1.05)
            else:
                up.append(ty < by - 12)
        return up

    def detect(self, lm, w, h):
        """
        Returns (gesture_name, extra_value)
          CLEAR → extra = progress 0..1
          COLOR → extra = 1 si nouveau déclenchement, 0 si cooldown
          SIZE  → extra = 1 si nouveau déclenchement, 0 si cooldown
          others → extra = 0
        """
        f   = self._fingers(lm, w, h)
        n   = sum(f)
        now = time.time()

        # ── Poing (n==0) → CLEAR avec hold ──────────────────
        if n == 0:
            if self._fist_t is None: self._fist_t = now
            prog = clamp((now - self._fist_t) / self.CLEAR_HOLD, 0.0, 1.0)
            return self.CLEAR, prog
        self._fist_t = None

        # ── Index seul → DRAW ────────────────────────────────
        if f[1] and not f[2] and not f[3] and not f[4] and not f[0]:
            return self.DRAW, 0.0

        # ── V (index+majeur) → PAUSE ─────────────────────────
        if f[1] and f[2] and not f[3] and not f[4] and not f[0]:
            return self.PAUSE, 0.0

        # ── 3 doigts (index+majeur+annulaire) → ERASE ────────
        if f[1] and f[2] and f[3] and not f[4] and not f[0]:
            return self.ERASE, 0.0

        # ── Main ouverte (≥4 doigts) → COLOR ─────────────────
        if n >= 4:
            if now - self._col_t >= self.COLOR_CD:
                self._col_t = now
                return self.COLOR, 1.0   # trigger
            return self.COLOR, 0.0       # cooldown

        # ── Pouce seul → SIZE ─────────────────────────────────
        if f[0] and not any(f[1:]):
            if now - self._siz_t >= self.SIZE_CD:
                self._siz_t = now
                return self.SIZE, 1.0
            return self.SIZE, 0.0

        return self.NONE, 0.0


# ══════════════════════════════════════════════════════════════════
#  DRAWING CANVAS
# ══════════════════════════════════════════════════════════════════
class Canvas:
    def __init__(self, w, h):
        self.w, self.h = w, h
        self.buf  = np.zeros((h, w, 3), dtype=np.uint8)
        self._hist = []
        self._snap_t = 0.0

    def maybe_snapshot(self):
        if time.time() - self._snap_t > 1.2:
            self._hist.append(self.buf.copy())
            if len(self._hist) > 30: self._hist.pop(0)
            self._snap_t = time.time()

    def undo(self):
        if self._hist: self.buf = self._hist.pop()

    def clear(self):
        self._hist.append(self.buf.copy())
        self.buf[:] = 0

    def stroke(self, p1, p2, color, size, erase=False):
        if erase:
            cv2.line(self.buf, p1, p2, (0,0,0), ERASER_W * 2)
        else:
            neon_stroke(self.buf, p1, p2, color, size)

    def composite(self, bg):
        out = bg.copy()
        mask = self.buf.any(axis=2)
        out[mask] = self.buf[mask]
        return out


# ══════════════════════════════════════════════════════════════════
#  TOAST NOTIFICATION SYSTEM
# ══════════════════════════════════════════════════════════════════
class Toasts:
    def __init__(self): self._q = []

    def push(self, msg, dur=2.2, col=None):
        # dépile si doublon récent
        if self._q and self._q[-1]['m'] == msg: return
        self._q.append({'m': msg, 't': time.time(), 'd': dur,
                        'c': col or C['accent2']})

    def draw(self, img, ox):
        now = time.time()
        self._q = [x for x in self._q if now - x['t'] < x['d']]
        for i, x in enumerate(reversed(self._q)):
            age  = now - x['t']
            prog = age / x['d']
            alpha = max(0.0, 1.0 - prog**2.2)
            slide = int((1.0 - min(1.0, age * 10.0)) * 55)
            msg  = x['m']
            (tw,_), _ = cv2.getTextSize(msg, cv2.FONT_HERSHEY_SIMPLEX, 0.52, 1)
            px = ox + 20 + slide
            py = img.shape[0] - 68 - i * 50
            ov = img.copy()
            rrect(ov, px-14, py-28, px+tw+22, py+12, 11, C['card2'], 0.94)
            cv2.rectangle(ov, (px-14, py-28), (px-9, py+12), x['c'], -1)
            blend(img, ov, alpha)
            tc = tuple(int(c*alpha) for c in x['c'])
            text_l(img, msg, px, py, 0.52, tc)


# ══════════════════════════════════════════════════════════════════
#  ANIMATED PANEL
# ══════════════════════════════════════════════════════════════════
class Panel:
    # Positions Y fixes des sections (pour hit_test)
    Y_COLORS = 130
    Y_SIZES  = None   # calculé dynamiquement
    Y_TOOLS  = None

    def __init__(self, w, h):
        self.w, self.h = w, h
        self._av = {}
        # précalcul positions
        rows = math.ceil(len(PALETTE) / 3)
        self.Y_COLORS = 130
        self.Y_SIZES  = self.Y_COLORS + rows * 46 + 34
        self.Y_TOOLS  = self.Y_SIZES + 72

    def _a(self, k, target, spd=0.14):
        v = self._av.get(k, 0.0)
        v += (target - v) * spd
        self._av[k] = v
        return v

    # ── RENDER ──────────────────────────────────────────────────
    def render(self, img, st: AppState):
        img[:self.h, :self.w] = C['panel']
        # ligne brillante
        cv2.line(img, (self.w, 0), (self.w, self.h), C['sep'], 1)
        ov = img.copy()
        cv2.rectangle(ov, (0,0), (self.w, 2), (100,80,160), -1)
        blend(img, ov, 0.6)

        y = self._header(img, st, 8)
        y = self._gesture_indicator(img, st, y)
        y = self._section(img, y, "COULEUR  (main ouverte = suivante)")
        y = self._colors(img, y, st)
        y = self._section(img, y, "TAILLE  (pouce seul = suivante)")
        y = self._sizes(img, y, st)
        y = self._section(img, y, "OUTILS")
        self._tools(img, y, st)
        self._footer(img, st)

    def _header(self, img, st, y):
        rrect(img, 8, y, self.w-8, y+58, 9, C['card'], 0.94)
        cv2.rectangle(img, (8, y), (13, y+58), C['accent'], -1)
        text_l(img, "HAND",        22, y+26, 0.88, C['white'], 1)
        text_l(img, "PAINTER  ULTIMATE", 22, y+46, 0.33, C['accent2'])
        # mini puce couleur active
        col = PALETTE[st.color_idx][1]
        glow_circle(img, self.w-22, y+29, 11, col, 0.6)
        return y + 68

    def _gesture_indicator(self, img, st, y):
        g = st.gesture
        INFO = {
            'DRAW':  (C['green'],  'DRAW',  'Dessin actif'),
            'PAUSE': (C['grey'],   'PAUSE', 'Stylo leve'),
            'ERASE': (C['orange'], 'ERASE', 'Gomme [geste]'),
            'COLOR': (C['accent2'],'COLOR', 'Couleur chg'),
            'SIZE':  (C['accent2'],'SIZE',  'Taille chg'),
            'CLEAR': (C['red'],    'CLEAR', 'Poing - tenir'),
            'NONE':  (C['grey2'],  '---',   'En attente...'),
        }
        col, lbl, desc = INFO.get(g, INFO['NONE'])

        # fond animé
        a_draw = self._a('gi_draw', 1.0 if g=='DRAW' else 0.0)
        bg = lerp(C['card'], col, a_draw * 0.25)
        rrect(img, 8, y, self.w-8, y+48, 8, bg, 0.92)

        # dot pulsant
        pulse = 0.5 + 0.5*math.sin(time.time()*6) if g in ('DRAW','ERASE') else 0.35
        ov = img.copy()
        cv2.circle(ov, (24, y+24), 8, col, -1)
        blend(img, ov, pulse)
        cv2.circle(img, (24, y+24), 8, col, 1)

        text_l(img, lbl,  40, y+20, 0.52, col, 1)
        text_l(img, desc, 40, y+36, 0.30, C['grey'])

        # barre de progression clear
        cp = st.clear_prog
        if cp > 0:
            bw = self.w - 28
            rrect(img, 14, y+52, 14+bw, y+60, 4, C['grey2'], 0.7)
            rrect(img, 14, y+52, 14+int(bw*cp), y+60, 4, C['red'], 0.95)
            text_l(img, "Tenir pour effacer...", 14, y+76, 0.30, C['red'])
            return y + 82
        return y + 56

    def _section(self, img, y, label):
        text_l(img, label, 12, y+13, 0.27, C['grey'])
        cv2.line(img, (12, y+17), (self.w-12, y+17), C['sep'], 1)
        return y + 24

    def _colors(self, img, y, st):
        cols = 3
        sw   = (self.w - 20) // cols
        sh   = 46
        for i, (name, col) in enumerate(PALETTE):
            row = i // cols; c = i % cols
            x1 = 10 + c*sw; y1 = y + row*sh
            x2 = x1 + sw - 4; y2 = y1 + sh - 5
            is_sel = (st.color_idx == i)
            a = self._a(f'co{i}', 1.0 if is_sel else 0.0)

            # fond
            bg = lerp(C['card'], tuple(int(c2*0.38 + C['card'][k]*0.62)
                      for k,c2 in enumerate(col)), a * 0.75)
            rrect(img, x1, y1, x2, y2, 7, bg, 0.94)

            # bordure néon sélection
            if a > 0.04:
                ov = img.copy()
                rrect_stroke(ov, x1, y1, x2, y2, 7, C['accent'], 2)
                blend(img, ov, a * 0.88)

            # swatch
            cx2 = x1 + 14; cy2 = (y1+y2)//2
            cv2.circle(img, (cx2, cy2), 10, col, -1)
            hi = tuple(min(255, int(c2*1.45)) for c2 in col)
            cv2.circle(img, (cx2-3, cy2-3), 3, hi, -1)

            # label
            lc = C['white'] if is_sel else C['grey']
            text_l(img, name, cx2+16, cy2+5, 0.30, lc)

        rows = math.ceil(len(PALETTE)/cols)
        return y + rows*sh + 6

    def _sizes(self, img, y, st):
        n  = len(BRUSH_SIZES)
        sp = (self.w - 20) // n
        for i, sz in enumerate(BRUSH_SIZES):
            cx = 10 + i*sp + sp//2; cy = y + 28
            is_sel = (st.size_idx == i)
            a = self._a(f'sz{i}', 1.0 if is_sel else 0.0)
            r = min(sz//2 + 2, 20)

            if a > 0.04:
                ov = img.copy()
                cv2.circle(ov, (cx, cy), r+9, C['accent'], 2)
                blend(img, ov, a * 0.38)

            col = lerp(C['grey'], C['white'], a)
            cv2.circle(img, (cx, cy), r, col, -1 if is_sel else 1)
            text_l(img, str(sz), cx-8, cy+44, 0.27, C['grey'])
        return y + 64

    def _tools(self, img, y, st):
        """4 boutons : Gomme, Effacer, Annuler, Guide."""
        BTNS = [
            ("GOMME  [E]",    st.eraser, C['orange']),
            ("EFFACER [C]",   False,     C['red']   ),
            ("ANNULER [Z]",   False,     C['grey']  ),
            ("GUIDE [ESPACE]",False,     C['accent']),
        ]
        for i, (lbl, active, ac) in enumerate(BTNS):
            x1, y1 = 10, y + i*40
            x2, y2 = self.w-10, y1+32
            a = self._a(f'tb{i}', 1.0 if active else 0.0)

            bg = lerp(C['card'], tuple(int(ac[k]*0.38 + C['card'][k]*0.62)
                      for k in range(3)), a * 0.85)
            rrect(img, x1, y1, x2, y2, 7, bg, 0.94)

            if a > 0.04:
                ov = img.copy()
                rrect_stroke(ov, x1, y1, x2, y2, 7, ac, 2)
                blend(img, ov, a * 0.82)

            (tw,_),_ = cv2.getTextSize(lbl, cv2.FONT_HERSHEY_SIMPLEX, 0.38, 1)
            lc = C['white'] if active else C['grey']
            text_l(img, lbl, (x1+x2-tw)//2, (y1+y2)//2+6, 0.38, lc)

    def _footer(self, img, st):
        y0 = self.h - 30
        cv2.rectangle(img, (0, y0), (self.w, self.h), (11,11,16), -1)
        cv2.line(img, (0, y0), (self.w, y0), C['sep'], 1)
        text_l(img, f"FPS {st.fps}", 12, y0+19, 0.33, C['grey'])
        # mini pinceau preview
        col = st.color; sz = min(st.size//2+1, 13)
        cv2.circle(img, (self.w-20, y0+15), sz, col, -1)
        hi = tuple(min(255,int(c*1.5)) for c in col)
        cv2.circle(img, (self.w-22, y0+12), sz//3, hi, -1)

    # ── HIT TEST ────────────────────────────────────────────────
    def hit_test(self, mx, my):
        """Retourne une tuple action ou None."""
        # couleurs
        cols = 3; sw = (self.w-20)//cols; sh = 46
        y0 = self.Y_COLORS
        for i in range(len(PALETTE)):
            row=i//cols; col=i%cols
            x1=10+col*sw; y1=y0+row*sh
            if x1<=mx<=x1+sw-4 and y1<=my<=y1+sh-5:
                return ('color', i)

        # tailles
        y0 = self.Y_SIZES
        n=len(BRUSH_SIZES); sp=(self.w-20)//n
        for i in range(n):
            cx=10+i*sp+sp//2; cy=y0+28
            if math.hypot(mx-cx, my-cy) < 22:
                return ('size', i)

        # boutons outils
        y0 = self.Y_TOOLS
        ACTIONS = [('eraser',),('clear',),('undo',),('guide',)]
        for i, act in enumerate(ACTIONS):
            y1=y0+i*40; y2=y1+32
            if 10<=mx<=self.w-10 and y1<=my<=y2:
                return act
        return None


# ══════════════════════════════════════════════════════════════════
#  GUIDE OVERLAY  (tutoriel animé)
# ══════════════════════════════════════════════════════════════════
class Guide:
    DUR = 12.0

    GESTURES = [
        ("Index seul",            "Dessiner / Tracer"),
        ("Index + Majeur  (V)",   "Lever le stylo"),
        ("Index+Maj+Annulaire",   "Mode Gomme"),
        ("Main ouverte (≥4)",     "Changer la couleur"),
        ("Pouce seul",            "Changer la taille"),
        ("Poing tenu 1.5s",       "Effacer tout"),
    ]
    KEYS = [
        ("ESPACE", "Guide"),  ("E", "Gomme ON/OFF"),
        ("Z",      "Annuler"),("C", "Effacer"),
        ("S",      "Sauvegarder"),("Q","Quitter"),
    ]
    TIPS = [
        "Bon eclairage = meilleure detection MediaPipe",
        "Garde la main a 40-70 cm de la camera",
        "Mouvements lents = traits nets et precis",
        "Clique sur le panel gauche a la souris aussi",
    ]

    def __init__(self, w, h):
        self.W, self.H = w, h
        self._start = time.time()
        self._done  = False

    def active(self): return not self._done and time.time()-self._start < self.DUR
    def skip(self):   self._done = True
    def show(self):   self._start = time.time(); self._done = False

    def render(self, img):
        if not self.active(): return
        elapsed = time.time() - self._start
        prog    = elapsed / self.DUR
        fo      = max(0.0, 1.0 - max(0.0, (prog-0.88)/0.12))

        # fond sombre
        ov = img.copy(); ov[:] = C['bg']
        blend(img, ov, 0.93 * fo)

        W, H = self.W, self.H
        cX   = W // 2

        # ── Titre ──
        text_c(img, "GUIDE D'UTILISATION", cX, 65, 0.95, C['accent'], 2)
        text_c(img, "Hand Painter  -  ULTIMATE EDITION", cX, 100, 0.42, C['accent2'])
        cv2.line(img, (cX-300, 116), (cX+300, 116), C['sep'], 1)

        # ── Gestes (2 colonnes) ──
        gy   = 130
        gcW  = 340
        offX = cX - gcW - 10
        text_c(img, "GESTES DE LA MAIN", cX, gy+10, 0.36, C['grey'])
        gy += 26
        half = len(self.GESTURES)//2
        for col in range(2):
            gx = offX + col*(gcW+20)
            for j in range(half):
                idx = col*half + j
                if idx >= len(self.GESTURES): break
                gesture, desc = self.GESTURES[idx]
                ry = gy + j*58
                rrect(img, gx, ry, gx+gcW, ry+50, 9, C['card'], 0.90)
                cv2.rectangle(img, (gx, ry), (gx+4, ry+50), C['accent'], -1)
                # numéro badge
                cv2.circle(img, (gx+22, ry+25), 14, C['card2'], -1)
                rrect_stroke(img, gx+8, ry+11, gx+36, ry+39, 8, C['accent2'], 1)
                text_c(img, str(idx+1), gx+22, ry+25, 0.40, C['accent2'], 1)
                # textes
                text_l(img, gesture, gx+46, ry+22, 0.38, C['white'], 1)
                text_l(img, desc,    gx+46, ry+38, 0.31, C['grey'])

        # ── Raccourcis ──
        ky  = gy + half*58 + 14
        cv2.line(img, (cX-300, ky), (cX+300, ky), C['sep'], 1)
        ky += 14
        text_c(img, "RACCOURCIS CLAVIER", cX, ky+10, 0.36, C['grey'])
        ky += 26
        kw  = 132
        tot = len(self.KEYS) * kw
        kx0 = cX - tot//2
        for ki, (key, kdesc) in enumerate(self.KEYS):
            kx = kx0 + ki*kw
            rrect(img, kx, ky, kx+kw-8, ky+40, 8, C['card2'], 0.92)
            rrect_stroke(img, kx, ky, kx+kw-8, ky+40, 8, C['accent'], 1)
            text_c(img, f"[{key}]",  kx+(kw-8)//2, ky+17, 0.40, C['accent'], 1)
            text_c(img, kdesc,       kx+(kw-8)//2, ky+33, 0.28, C['grey'])

        # ── Astuces pro ──
        ty = H - 90
        cv2.line(img, (cX-300, ty), (cX+300, ty), C['sep'], 1)
        text_c(img, "ASTUCES PRO", cX, ty+16, 0.36, C['accent2'])
        ty += 28
        for i, tip in enumerate(self.TIPS):
            tx = cX - 310 + (i%2)*(cX)
            tty = ty + (i//2)*22
            text_l(img, "  * " + tip, tx, tty, 0.30, C['grey'])

        # ── Barre progression ──
        by = H - 22
        bw = W - 200; bx = 100
        rrect(img, bx, by-6, bx+bw, by+4, 4, C['grey2'], 0.65)
        rrect(img, bx, by-6, bx+int(bw*prog), by+4, 4, C['accent2'], 0.90)
        text_c(img, "ESPACE = commencer | barre se ferme dans " + str(int(self.DUR-elapsed)+1) + "s",
               cX, H-32, 0.33, C['grey'])

        # fade global
        if fo < 1.0:
            ov2 = np.zeros_like(img)
            blend(img, ov2, 1.0-fo)


# ══════════════════════════════════════════════════════════════════
#  CURSOR RENDERER
# ══════════════════════════════════════════════════════════════════
def draw_cursor(img, cx, cy, color, size, mode, eraser_global):
    """
    mode = 'draw' | 'erase_gesture' | 'pause' | 'idle'
    eraser_global = True si toggle [E] actif
    """
    # Gomme : soit geste 3-doigts, soit toggle E
    is_erase = (mode == 'erase_gesture') or eraser_global

    if is_erase:
        r = ERASER_W
        # anneau gomme
        ov = img.copy()
        cv2.circle(ov, (cx,cy), r+6, (180,180,210), 1)
        blend(img, ov, 0.4)
        cv2.circle(img, (cx,cy), r, (170,170,200), 1)
        # croisillon
        cv2.line(img, (cx-r,cy), (cx+r,cy), (130,130,160), 1)
        cv2.line(img, (cx,cy-r), (cx,cy+r), (130,130,160), 1)
        # label
        text_c(img, "GOMME", cx, cy+r+16, 0.32, (150,150,180))

    elif mode == 'draw':
        glow_circle(img, cx, cy, size//2, color, 0.95)

    else:  # pause / idle
        r = size//2 + 5
        ov = img.copy()
        cv2.circle(ov, (cx,cy), r+7, color, 1)
        blend(img, ov, 0.28)
        cv2.circle(img, (cx,cy), r, color, 1)
        for ang in [0, 90, 180, 270]:
            cos_a = math.cos(math.radians(ang))
            sin_a = math.sin(math.radians(ang))
            sx = cx + int((r+4)*cos_a);  sy = cy + int((r+4)*sin_a)
            ex = cx + int((r+13)*cos_a); ey = cy + int((r+13)*sin_a)
            cv2.line(img, (sx,sy), (ex,ey), color, 1)


# ══════════════════════════════════════════════════════════════════
#  HAND SKELETON (discret)
# ══════════════════════════════════════════════════════════════════
def draw_skeleton(view, lm, w, h):
    for conn in mp_hands.HAND_CONNECTIONS:
        x1=int(lm[conn[0]].x*w); y1=int(lm[conn[0]].y*h)
        x2=int(lm[conn[1]].x*w); y2=int(lm[conn[1]].y*h)
        cv2.line(view,(x1,y1),(x2,y2),(38,38,58),1)
    for i in range(21):
        cv2.circle(view,(int(lm[i].x*w),int(lm[i].y*h)),2,(58,58,82),-1)


# ══════════════════════════════════════════════════════════════════
#  ERASER INDICATOR  (pastille en haut de la caméra)
# ══════════════════════════════════════════════════════════════════
def draw_eraser_badge(img, ox, eraser_on):
    """Affiche un badge GOMME ON dans le coin caméra si actif."""
    if not eraser_on: return
    t = 0.5 + 0.5*math.sin(time.time()*4)
    col = lerp(C['orange'], C['white'], t*0.4)
    x, y = ox + 14, 14
    rrect(img, x, y, x+94, y+24, 6, C['card2'], 0.88)
    rrect_stroke(img, x, y, x+94, y+24, 6, C['orange'], 1)
    text_l(img, "GOMME  ON  [E]", x+8, y+17, 0.30, col)


# ══════════════════════════════════════════════════════════════════
#  MAIN
# ══════════════════════════════════════════════════════════════════
def main():
    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        print("[ERREUR] Camera introuvable!"); return

    cap.set(cv2.CAP_PROP_FRAME_WIDTH,  1280)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
    cap.set(cv2.CAP_PROP_FPS,          60)
    cap.set(cv2.CAP_PROP_BUFFERSIZE,   1)

    ret, frame = cap.read()
    frame = cv2.flip(frame, 1)
    cam_h, cam_w = frame.shape[:2]
    total_w = cam_w + PANEL_W

    vign   = make_vignette(cam_h, cam_w)
    st     = AppState()
    canvas = Canvas(cam_w, cam_h)
    panel  = Panel(PANEL_W, cam_h)
    toasts = Toasts()
    guide  = Guide(total_w, cam_h)
    gdet   = GestureDetector()
    sx_s   = Smooth(0.27)
    sy_s   = Smooth(0.27)

    prev_pt  = None
    fps_q    = []

    # ── Mouse callback ────────────────────────────────────────
    def on_mouse(event, mx, my, flags, _):
        if event != cv2.EVENT_LBUTTONDOWN: return
        if mx >= PANEL_W: return
        r = panel.hit_test(mx, my)
        if not r: return
        if   r[0] == 'color':   st.color_idx = r[1]; toasts.push(f"Couleur : {st.color_name}")
        elif r[0] == 'size':    st.size_idx  = r[1]; toasts.push(f"Taille : {st.size}px")
        elif r[0] == 'eraser':
            st.toggle_eraser()
            toasts.push("Gomme " + ("ON" if st.eraser else "OFF"),
                        col=C['orange'] if st.eraser else C['grey'])
        elif r[0] == 'clear':   canvas.clear(); toasts.push("Canvas efface!", col=C['red'])
        elif r[0] == 'undo':    canvas.undo();  toasts.push("Annulation!")
        elif r[0] == 'guide':
            if guide.active(): guide.skip()
            else:              guide.show()

    win = "Hand Painter  ULTIMATE"
    cv2.namedWindow(win, cv2.WINDOW_NORMAL)
    cv2.resizeWindow(win, total_w, cam_h)
    cv2.setMouseCallback(win, on_mouse)
    toasts.push("Bienvenue !  ESPACE = Guide", 3.5)
    print("[OK] Hand Painter ULTIMATE | ESPACE=Guide  E=Gomme  Z=Annuler  S=Save  Q=Quitter")

    with mp_hands.Hands(
        max_num_hands=1,
        min_detection_confidence=0.72,
        min_tracking_confidence=0.65,
        model_complexity=1,
    ) as hands:

        while True:
            ret, frame = cap.read()
            if not ret: break
            frame = cv2.flip(frame, 1)

            # filtre sombre + vignette
            fd = (frame.astype(np.float32) * 0.65)
            for ch in range(3): fd[:,:,ch] *= vign
            fd = np.clip(fd, 0, 255).astype(np.uint8)

            res  = hands.process(cv2.cvtColor(fd, cv2.COLOR_BGR2RGB))
            view = canvas.composite(fd)

            gesture    = GestureDetector.NONE
            clear_prog = 0.0
            cursor_mode = 'idle'

            if res.multi_hand_landmarks:
                lm   = res.multi_hand_landmarks[0].landmark
                gest, gval = gdet.detect(lm, cam_w, cam_h)
                gesture = gest

                ix = int(lm[8].x * cam_w)
                iy = int(lm[8].y * cam_h)
                sx = int(sx_s.update(ix))
                sy = int(sy_s.update(iy))

                # ── DRAW ────────────────────────────────────
                if gest == GestureDetector.DRAW:
                    # Le toggle E peut activer la gomme même en DRAW
                    if st.eraser:
                        cursor_mode = 'erase_gesture'
                        if prev_pt:
                            canvas.maybe_snapshot()
                            canvas.stroke(prev_pt, (sx,sy), None, 0, erase=True)
                    else:
                        cursor_mode = 'draw'
                        if prev_pt:
                            canvas.maybe_snapshot()
                            canvas.stroke(prev_pt, (sx,sy), st.color, st.size, erase=False)
                    prev_pt = (sx, sy)

                # ── ERASE (geste 3 doigts) ───────────────────
                elif gest == GestureDetector.ERASE:
                    cursor_mode = 'erase_gesture'
                    if prev_pt:
                        canvas.maybe_snapshot()
                        canvas.stroke(prev_pt, (sx,sy), None, 0, erase=True)
                    prev_pt = (sx, sy)

                # ── COLOR ────────────────────────────────────
                elif gest == GestureDetector.COLOR:
                    cursor_mode = 'idle'; prev_pt = None
                    if gval > 0:
                        st.next_color()
                        toasts.push(f"Couleur : {st.color_name}")

                # ── SIZE ─────────────────────────────────────
                elif gest == GestureDetector.SIZE:
                    cursor_mode = 'idle'; prev_pt = None
                    if gval > 0:
                        st.next_size()
                        toasts.push(f"Taille : {st.size}px")

                # ── CLEAR ────────────────────────────────────
                elif gest == GestureDetector.CLEAR:
                    cursor_mode = 'idle'; prev_pt = None
                    clear_prog = gval
                    if gval >= 1.0:
                        canvas.clear()
                        toasts.push("Canvas efface!", col=C['red'])
                        gdet._fist_t = None

                # ── PAUSE / NONE ─────────────────────────────
                else:
                    cursor_mode = 'idle'; prev_pt = None

                draw_skeleton(view, lm, cam_w, cam_h)
                draw_cursor(view, sx, sy, st.color, st.size,
                            cursor_mode, st.eraser)

            else:
                sx_s.reset(); sy_s.reset(); prev_pt = None

            # ── Mise à jour état ──────────────────────────
            st.gesture    = gesture
            st.clear_prog = clear_prog

            fps_q.append(time.time())
            fps_q[:] = [t for t in fps_q if time.time()-t < 1.0]
            st.fps = len(fps_q)

            # ── Assemblage UI final ───────────────────────
            ui = np.zeros((cam_h, total_w, 3), dtype=np.uint8)
            ui[:, PANEL_W:] = view
            panel.render(ui, st)
            draw_eraser_badge(ui, PANEL_W, st.eraser)
            toasts.draw(ui, PANEL_W)

            if guide.active():
                guide.render(ui)

            if not guide.active():
                text_l(ui, "ESPACE=Guide  E=Gomme  Z=Undo  S=Save  C=Clear  Q=Quit",
                       PANEL_W+10, cam_h-10, 0.30, (42,42,62))

            cv2.imshow(win, ui)
            key = cv2.waitKey(1) & 0xFF

            if key in (ord('q'), 27):
                break
            elif key == ord(' '):
                if guide.active(): guide.skip()
                else:              guide.show()
            elif key == ord('e'):
                st.toggle_eraser()
                toasts.push("Gomme " + ("ON" if st.eraser else "OFF"),
                            col=C['orange'] if st.eraser else C['grey'])
            elif key == ord('c'):
                canvas.clear(); toasts.push("Canvas efface!", col=C['red'])
            elif key == ord('z'):
                canvas.undo();  toasts.push("Annulation!")
            elif key == ord('s'):
                fname = f"dessin_{int(time.time())}.png"
                cv2.imwrite(fname, canvas.buf)
                toasts.push(f"Sauvegarde : {fname}")
                print(f"[SAVE] {fname}")

    cap.release()
    cv2.destroyAllWindows()
    print("[FIN] Hand Painter ULTIMATE - Au revoir!")


if __name__ == "__main__":
    main()