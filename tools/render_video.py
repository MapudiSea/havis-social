"""Render a short Havis video post (about 15 s, silent) from a JSON spec.

Usage:
  python3 tools/render_video.py spec.json          -> renders both videos
  python3 tools/render_video.py spec.json --check  -> writes a contact sheet of key frames only

Writes posts/<date>-<slug>-square.mp4 (1080x1080, LinkedIn) and
posts/<date>-<slug>-vertical.mp4 (1080x1920, Instagram reel), plus
posts/<date>-<slug>-cover.jpg (a still of the opening scene), and prints their paths.
With --check it writes /tmp/<slug>-check.jpg instead.

Spec fields:
  date      "2026-12-01"
  slug      "late-night"          (lower case, letters, digits, hyphens)
  hook      opening line, <= 8 words          e.g. "Your customers message at 11pm."
  headline  answer line, <= 8 words; wrap the highlighted words in *asterisks*
  bubbles   2-3 chat bubbles: [["in", "customer text"], ["out", "Nexus reply"]]  (English)
  points    2-4 short benefit lines, <= 5 words each
  cta       optional {"link": "...", "email": ""} for the end card (email "" hides it)
  end_title optional big word on the end card (default "Nexus")
  close     optional closing line for the end card (default "Your business, answering on WhatsApp 24/7.")
  chat      optional, replaces bubbles with a realistic WhatsApp phone screen (typing dots, times, ticks):
            {"name": "Fibre Support", "sub": "Nexus assistant · online",
             "messages": [{"side": "in"|"out", "text": "...", "time": "07:42",
                           "card": {"title": "...", "lines": ["..."], "button": "..."}}]}
            (up to 5 messages; the chat scene lengthens to fit)

Scenes: hook (navy) -> chat (white) -> points (blue) -> end card with logo and sign-up link.
"""
import json, os, re, subprocess, sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
LOGO = ROOT / 'brand' / 'havis-logo.png'
FD = '/usr/share/fonts/opentype/inter/'
FPS = 30
NAVY, DEEP, BRIGHT = (7, 51, 64), (10, 120, 163), (25, 170, 215)
WHITE, TINT, INK = (255, 255, 255), (234, 246, 251), (27, 42, 51)
SIGNUP = 'havisnexus.havis.co.za/form/havis-signup'
SCENES = [('hook', 3.6), ('chat', 4.8), ('points', 4.2), ('end', 3.6)]
_fonts = {}


def F(name, size):
    key = (name, size)
    if key not in _fonts:
        _fonts[key] = ImageFont.truetype(FD + name + '.otf', size)
    return _fonts[key]


def ease(x):
    x = max(0.0, min(1.0, x))
    return 1 - (1 - x) ** 3


def prog(t, start, dur=0.45):
    return ease((t - start) / dur)


def mix(a, b, p):
    return tuple(int(b[i] + (a[i] - b[i]) * p) for i in range(3))


def tokens(text):
    out = []
    for i, part in enumerate(re.split(r'\*(.+?)\*', text)):
        for w in part.split():
            out.append((w, i % 2 == 1))
    return out


def wrap_tokens(d, toks, font, maxw):
    lines, cur = [], []
    for w, hi in toks:
        trial = ' '.join(x for x, _ in cur + [(w, hi)])
        if cur and d.textlength(trial, font=font) > maxw:
            lines.append(cur)
            cur = [(w, hi)]
        else:
            cur.append((w, hi))
    if cur:
        lines.append(cur)
    return lines


def wrap(d, text, font, maxw):
    return [' '.join(w for w, _ in ln) for ln in wrap_tokens(d, [(w, False) for w in text.split()], font, maxw)]


class Video:
    def __init__(self, spec, W, H):
        self.s, self.W, self.H = spec, W, H
        self.m = 90                       # side margin
        self.k = 1.0 if H <= W else 1.12  # type scale for the tall format
        lg = Image.open(LOGO).convert('RGBA')
        self.logo = lg.resize((int(W * 0.36), int(W * 0.36 * lg.height / lg.width)), Image.LANCZOS)
        self.small_logo = lg.resize((150, int(150 * lg.height / lg.width)), Image.LANCZOS)

    def fs(self, n):
        return int(n * self.k)

    def text_block(self, d, lines, font, x, y, color, bg, p, rise=40, gap=1.12, highlight=None):
        if p <= 0:
            return y + len(lines) * font.size * gap
        dy = (1 - p) * rise
        for ln in lines:
            if isinstance(ln, list):
                cx = x
                for w, hi in ln:
                    col = highlight if (hi and highlight) else color
                    d.text((cx, y + dy), w, font=font, fill=mix(col, bg, p))
                    cx += d.textlength(w + ' ', font=font)
            else:
                d.text((x, y + dy), ln, font=font, fill=mix(color, bg, p))
            y += font.size * gap
        return y

    def label(self, d, color, bg):
        d.text((self.m, 70), 'NEXUS BY HAVIS', font=F('Inter-Bold', 28), fill=mix(color, bg, 1))

    def hook(self, t):
        bg = NAVY
        im = Image.new('RGB', (self.W, self.H), bg)
        d = ImageDraw.Draw(im)
        self.label(d, BRIGHT, bg)
        mw = self.W - 2 * self.m
        f1, f2 = F('InterDisplay-Bold', self.fs(92)), F('InterDisplay-Bold', self.fs(104))
        l1 = wrap(d, self.s['hook'], f1, mw)
        l2 = wrap_tokens(d, tokens(self.s['headline']), f2, mw)
        total = len(l1) * f1.size * 1.12 + 60 + len(l2) * f2.size * 1.12
        y = (self.H - total) / 2
        y = self.text_block(d, l1, f1, self.m, y, WHITE, bg, prog(t, 0.2)) + 60
        self.text_block(d, l2, f2, self.m, y, WHITE, bg, prog(t, 1.4), highlight=BRIGHT)
        return im

    def bubble(self, d, side, text, y, p, bg):
        f = F('Inter-Medium', self.fs(44))
        lines = wrap(d, text, f, self.W * 0.62)
        bw = max(d.textlength(l, font=f) for l in lines) + 72
        bh = len(lines) * f.size * 1.25 + 50
        x0 = self.m if side == 'in' else self.W - self.m - bw
        fill, col = (TINT, NAVY) if side == 'in' else (NAVY, WHITE)
        if p > 0:
            dy = (1 - p) * 30
            d.rounded_rectangle((x0, y + dy, x0 + bw, y + bh + dy), 40, fill=mix(fill, bg, p))
            ty = y + 25 + dy
            for l in lines:
                d.text((x0 + 36, ty), l, font=f, fill=mix(col, bg, p))
                ty += f.size * 1.25
        return y + bh + 26

    def chat(self, t):
        bg = WHITE
        im = Image.new('RGB', (self.W, self.H), bg)
        d = ImageDraw.Draw(im)
        self.label(d, DEEP, bg)
        bubbles = self.s.get('bubbles', [])[:3]
        f = F('Inter-Medium', self.fs(44))
        heights = [len(wrap(d, b[1], f, self.W * 0.62)) * f.size * 1.25 + 76 for b in bubbles]
        y = (self.H - sum(heights)) / 2
        for i, (side, text) in enumerate(bubbles):
            y = self.bubble(d, side, text, y, prog(t, 0.3 + i * 1.1, 0.4), bg)
        return im

    def points(self, t):
        bg = DEEP
        im = Image.new('RGB', (self.W, self.H), bg)
        d = ImageDraw.Draw(im)
        self.label(d, WHITE, bg)
        pts = self.s.get('points', [])[:4]
        f = F('InterDisplay-Bold', self.fs(78))
        mw = self.W - 2 * self.m - 60
        blocks = [wrap(d, p, f, mw) for p in pts]
        total = sum(len(b) * f.size * 1.12 for b in blocks) + 50 * (len(blocks) - 1)
        y = (self.H - total) / 2
        for i, lines in enumerate(blocks):
            p = prog(t, 0.2 + i * 0.8)
            if p > 0:
                dy = (1 - p) * 40
                d.rounded_rectangle((self.m, y + 14 + dy, self.m + 18, y + f.size * 1.0 + dy), 5, fill=mix(BRIGHT, bg, p))
            y = self.text_block(d, lines, f, self.m + 50, y, WHITE, bg, p) + 50
        return im

    def end(self, t):
        bg = WHITE
        im = Image.new('RGB', (self.W, self.H), bg).convert('RGBA')
        p = prog(t, 0.1, 0.6)
        lg = self.logo.copy()
        lg.putalpha(lg.getchannel('A').point(lambda v: int(v * p)))
        top = int(self.H * (0.14 if self.H > self.W else 0.09))
        im.alpha_composite(lg, ((self.W - lg.width) // 2, int(top + (1 - p) * 30)))
        im = im.convert('RGB')
        d = ImageDraw.Draw(im)
        y = top + lg.height + int(self.H * 0.05)
        q1 = prog(t, 0.7)
        f1 = F('InterDisplay-Bold', self.fs(110))
        d.text((self.W / 2, y + (1 - q1) * 30), self.s.get('end_title', 'Nexus'), font=f1, fill=mix(NAVY, bg, q1), anchor='ma')
        y += f1.size * 1.25
        q2 = prog(t, 1.0)
        f2 = F('Inter-Medium', self.fs(40))
        for l in wrap(d, self.s.get('close') or 'Your business, answering on WhatsApp 24/7.', f2, self.W - 2 * self.m):
            d.text((self.W / 2, y + (1 - q2) * 30), l, font=f2, fill=mix(INK, bg, q2), anchor='ma')
            y += f2.size * 1.3
        q3 = prog(t, 1.5)
        if q3 > 0:
            by = y + 60 + (1 - q3) * 30
            d.rounded_rectangle((self.m, by, self.W - self.m, by + 170), 28, fill=mix(NAVY, bg, q3))
            c = self.s.get('cta') or {}
            link, email = c.get('link', SIGNUP), c.get('email', 'sales@havis.co.za')
            fl = F('Inter-Bold', 40)
            while d.textlength(link, font=fl) > self.W - 2 * self.m - 40 and fl.size > 24:
                fl = F('Inter-Bold', fl.size - 2)
            d.text((self.W / 2, by + (58 if email else 85)), link, font=fl, fill=mix(WHITE, NAVY, q3), anchor='mm')
            if email:
                d.text((self.W / 2, by + 120), email, font=F('Inter-SemiBold', 36), fill=mix(BRIGHT, NAVY, q3), anchor='mm')
        return im

    def scenes(self):
        sc = list(SCENES)
        if self.s.get('chat'):
            n = len(self.s['chat'].get('messages', [])[:5])
            sc[1] = ('chat', round(0.6 + 1.5 * n + 1.0, 2))
        elif self.s.get('shortlist'):
            sc[1] = ('chat', 6.6)
        return sc

    def msg_layout(self, d, m, inner):
        f = F('Inter-Medium', self.fs(self.cf))
        maxw = inner * 0.78
        lines = [l for part in m['text'].split('\n') for l in wrap(d, part, f, maxw - 2 * self.pad)]
        w = max(d.textlength(l, font=f) for l in lines) + 2 * self.pad
        h = len(lines) * f.size * 1.3 + self.pad * 0.8 + self.fs(self.cf * 0.7) + 8
        card = m.get('card')
        ch = 0
        if card:
            ft, fl = F('Inter-Bold', self.fs(self.cf * 0.95)), F('Inter-Medium', self.fs(self.cf * 0.8))
            ch = ft.size * 1.4 + len(card.get('lines', [])) * fl.size * 1.35 + self.pad * 0.8
            if card.get('button'):
                ch += self.fs(self.cf * 2.0)
            w = max(w, maxw)
            h += ch + self.pad * 0.4
        return lines, w, h, ch

    def draw_msg(self, d, m, x0, y, w, h, ch, lines, p, bg):
        out = m.get('side') == 'out'
        fill = (255, 255, 255) if out else (217, 253, 211)
        r = self.fs(22)
        d.rounded_rectangle((x0, y, x0 + w, y + h), r, fill=mix(fill, bg, p))
        f = F('Inter-Medium', self.fs(self.cf))
        ty = y + self.pad * 0.55
        card = m.get('card')
        if card:
            cx0, cx1 = x0 + self.pad * 0.5, x0 + w - self.pad * 0.5
            d.rounded_rectangle((cx0, ty, cx1, ty + ch), self.fs(14), fill=mix(TINT, bg, p))
            d.rectangle((cx0, ty, cx0 + 7, ty + ch), fill=mix(DEEP, bg, p))
            ft, fl = F('Inter-Bold', self.fs(self.cf * 0.95)), F('Inter-Medium', self.fs(self.cf * 0.8))
            cy = ty + self.pad * 0.4
            d.text((cx0 + 26, cy), card.get('title', ''), font=ft, fill=mix(NAVY, bg, p))
            cy += ft.size * 1.4
            for ln in card.get('lines', []):
                d.text((cx0 + 26, cy), ln, font=fl, fill=mix((59, 74, 82), bg, p))
                cy += fl.size * 1.35
            if card.get('button'):
                bh = self.fs(self.cf * 1.6)
                d.rounded_rectangle((cx0 + 26, cy + 6, cx1 - 20, cy + 6 + bh), self.fs(12), fill=mix(DEEP, bg, p))
                d.text(((cx0 + cx1) / 2, cy + 6 + bh / 2), card['button'], font=F('Inter-Bold', self.fs(self.cf * 0.85)),
                       fill=mix(WHITE, DEEP, p), anchor='mm')
            ty += ch + self.pad * 0.4
        for l in lines:
            d.text((x0 + self.pad, ty), l, font=f, fill=mix((17, 27, 33), bg, p))
            ty += f.size * 1.3
        ft = F('Inter-Medium', self.fs(self.cf * 0.62))
        tm = m.get('time', '') + ('' if out else '  ✓✓')
        d.text((x0 + w - self.pad * 0.6, y + h - self.pad * 0.35), tm, font=ft,
               fill=mix((102, 119, 129) if out else (83, 189, 235), bg, p), anchor='rd')

    def phone_chat(self, t):
        bg = TINT
        im = Image.new('RGB', (self.W, self.H), bg)
        d = ImageDraw.Draw(im)
        tall = self.H > self.W
        pw = int(self.W * (0.78 if tall else 0.62))
        ph = int(self.H * (0.80 if tall else 0.90))
        px, py = (self.W - pw) // 2, int(self.H * (0.12 if tall else 0.05))
        self.cf, self.pad = (34 if tall else 27), self.fs(30 if tall else 23)
        if tall:
            ft = F('InterDisplay-Bold', self.fs(60))
            d.text((self.W / 2, py * 0.55), self.s.get('chat_title', 'Live on WhatsApp'), font=ft, fill=NAVY, anchor='mm')
        bez = int(pw * 0.03)
        d.rounded_rectangle((px, py, px + pw, py + ph), int(pw * 0.12), fill=(11, 20, 24))
        sx0, sy0, sx1, sy1 = px + bez, py + bez, px + pw - bez, py + ph - bez
        d.rounded_rectangle((sx0, sy0, sx1, sy1), int(pw * 0.10), fill=(239, 231, 222))
        hh = int((sy1 - sy0) * (0.12 if tall else 0.15))
        d.rounded_rectangle((sx0, sy0, sx1, sy0 + hh + 40), int(pw * 0.10), fill=NAVY)
        d.rectangle((sx0, sy0 + hh, sx1, sy0 + hh + 40), fill=(239, 231, 222))
        d.rounded_rectangle(((sx0 + sx1) / 2 - pw * 0.12, sy0 + 14, (sx0 + sx1) / 2 + pw * 0.12, sy0 + 14 + pw * 0.05), 99, fill=(11, 20, 24))
        chat = self.s['chat']
        ar = int(hh * 0.27)
        ax, ay = sx0 + int(pw * 0.11), sy0 + int(hh * 0.66)
        d.ellipse((ax - ar, ay - ar, ax + ar, ay + ar), fill=BRIGHT)
        ini = ''.join(w[0] for w in chat.get('name', 'YB').split()[:2]).upper()
        d.text((ax, ay), ini, font=F('Inter-Bold', int(ar * 0.8)), fill=NAVY, anchor='mm')
        d.text((ax + ar + 22, ay - 6), chat.get('name', 'Your business'), font=F('Inter-Bold', self.fs(self.cf * 1.0)), fill=WHITE, anchor='ls')
        d.text((ax + ar + 22, ay + 8), chat.get('sub', 'Nexus assistant · online'), font=F('Inter-Medium', self.fs(self.cf * 0.7)), fill=(185, 230, 245), anchor='lt')
        # input bar
        ib = self.fs(self.cf * 2.0)
        d.rounded_rectangle((sx0 + 20, sy1 - ib - 24, sx1 - 20, sy1 - 24), 99, fill=WHITE)
        d.text((sx0 + 50, sy1 - 24 - ib / 2), 'Message', font=F('Inter-Medium', self.fs(self.cf * 0.85)), fill=(134, 150, 160), anchor='lm')
        # messages, bottom aligned
        inner = sx1 - sx0 - 40
        msgs = chat.get('messages', [])[:5]
        top, bottom = sy0 + hh + 50, sy1 - ib - 50
        starts = []
        tt = 0.6
        for m in msgs:
            typing = m.get('side') == 'out'
            starts.append((tt, typing))
            tt += 1.5
        shown, typing_now = [], False
        for m, (st, typ) in zip(msgs, starts):
            if typ and st <= t < st + 0.7:
                typing_now = True
                break
            appear = st + (0.7 if typ else 0)
            if t >= appear:
                shown.append((m, prog(t, appear, 0.3)))
        layouts = [(m, p) + self.msg_layout(d, m, inner) for m, p in shown]
        layer = im.copy()
        d = ImageDraw.Draw(layer)
        y = bottom
        if typing_now:
            th = self.fs(self.cf * 2.0)
            y -= th
            d.rounded_rectangle((sx0 + 20, y, sx0 + 20 + self.fs(self.cf * 3.4), y + th), self.fs(22), fill=WHITE)
            for i in range(3):
                ph_ = (t * 4 + i * 0.6) % 2
                rr = self.fs(self.cf * 0.18)
                cx = sx0 + 20 + self.fs(self.cf * (0.95 + i * 0.75))
                cy = y + th / 2 - (6 if ph_ < 1 else 0)
                d.ellipse((cx - rr, cy - rr, cx + rr, cy + rr), fill=(134, 150, 160))
            y -= 18
        for m, p, lines, w, h, ch in reversed(layouts):
            y -= h
            if y + h < top:
                break
            dy = (1 - p) * 30
            x0 = sx0 + 20 if m.get('side') == 'out' else sx1 - 20 - w
            self.draw_msg(d, m, x0, y + dy, w, h, ch, lines, p, (239, 231, 222))
            y -= 18
        box = (sx0, sy0 + hh + 20, sx1, bottom + 10)
        im.paste(layer.crop(box), box[:2])
        return im

    def shortlist_scene(self, t):
        bg = TINT
        im = Image.new('RGB', (self.W, self.H), bg)
        d = ImageDraw.Draw(im)
        tall = self.H > self.W
        pw = int(self.W * (0.80 if tall else 0.64))
        ph = int(self.H * (0.80 if tall else 0.90))
        px, py = (self.W - pw) // 2, int(self.H * (0.12 if tall else 0.05))
        u = 36 if tall else 27
        if tall:
            d.text((self.W / 2, py * 0.55), self.s.get('chat_title', 'Your shortlist'), font=F('InterDisplay-Bold', self.fs(60)), fill=NAVY, anchor='mm')
        bez = int(pw * 0.03)
        d.rounded_rectangle((px, py, px + pw, py + ph), int(pw * 0.12), fill=(11, 20, 24))
        sx0, sy0, sx1, sy1 = px + bez, py + bez, px + pw - bez, py + ph - bez
        d.rounded_rectangle((sx0, sy0, sx1, sy1), int(pw * 0.10), fill=WHITE)
        hh = int((sy1 - sy0) * (0.10 if tall else 0.12))
        d.rounded_rectangle((sx0, sy0, sx1, sy0 + hh + 40), int(pw * 0.10), fill=NAVY)
        d.rectangle((sx0, sy0 + hh, sx1, sy0 + hh + 40), fill=WHITE)
        d.rounded_rectangle(((sx0 + sx1) / 2 - pw * 0.12, sy0 + 14, (sx0 + sx1) / 2 + pw * 0.12, sy0 + 14 + pw * 0.05), 99, fill=(11, 20, 24))
        d.text((sx0 + 40, sy0 + hh * 0.62), 'Inbox', font=F('Inter-Bold', int(u * 1.1)), fill=WHITE, anchor='lm')
        sl = self.s['shortlist']
        y = sy0 + hh + 50
        p0 = prog(t, 0.2)
        ar = int(u * 1.3)
        d.ellipse((sx0 + 30, y, sx0 + 30 + 2 * ar, y + 2 * ar), fill=mix(DEEP, WHITE, p0))
        ini = ''.join(w[0] for w in sl.get('from', 'NR').split()[:2]).upper()
        d.text((sx0 + 30 + ar, y + ar), ini, font=F('Inter-Bold', int(u * 0.9)), fill=mix(WHITE, DEEP, p0), anchor='mm')
        tx = sx0 + 30 + 2 * ar + 20
        d.text((tx, y + 4), sl.get('from', ''), font=F('Inter-Bold', int(u * 0.85)), fill=mix(NAVY, WHITE, p0))
        for i, ln in enumerate(wrap(d, sl.get('subject', ''), F('Inter-Medium', int(u * 0.8)), sx1 - tx - 30)[:2]):
            d.text((tx, y + u * 1.2 + i * u), ln, font=F('Inter-Medium', int(u * 0.8)), fill=mix(INK, WHITE, p0))
        y += 2 * ar + 30
        d.text((sx0 + 30, y), sl.get('note', '').upper(), font=F('Inter-Bold', int(u * 0.62)), fill=mix((102, 119, 129), WHITE, p0))
        y += u + 10
        fits = {'within': ((223, 245, 227), (30, 122, 58)), 'above': ((253, 236, 214), (163, 90, 0)), 'below': (TINT, DEEP)}
        for i, r in enumerate(sl.get('rows', [])[:4]):
            st = 0.9 + i * 0.9
            p = prog(t, st, 0.35)
            fw = F('Inter-Medium', int(u * 0.72))
            why = wrap(d, r.get('why', ''), fw, sx1 - sx0 - 60 - 3.4 * u)[:2]
            chh = u * 0.9 if r.get('check') else 0
            h = u * 1.4 + len(why) * u * 0.95 + chh + 24
            if y + h > sy1 - 120:
                break
            if p > 0:
                dy = (1 - p) * 30
                x0, x1 = sx0 + 24, sx1 - 24
                d.rounded_rectangle((x0, y + dy, x1, y + h + dy), 18, outline=mix((227, 232, 235), WHITE, p), width=2, fill=WHITE)
                cr = int(u * 1.3)
                cx, cy = x0 + 14 + cr, y + dy + 14 + cr
                d.ellipse((cx - cr, cy - cr, cx + cr, cy + cr), fill=mix(TINT, WHITE, p), outline=mix(DEEP, WHITE, p), width=max(3, int(u * 0.16)))
                sc = int(r['score'] * min(1, max(0, (t - st) / 0.8)))
                d.text((cx, cy - 4), str(sc), font=F('Inter-Bold', int(u * 0.95)), fill=mix(NAVY, WHITE, p), anchor='mm')
                d.text((cx, cy + u * 0.55), '/100', font=F('Inter-SemiBold', int(u * 0.45)), fill=mix((102, 119, 129), WHITE, p), anchor='mm')
                tx = x0 + 28 + 2 * cr
                name = f"{i + 1}. {r['name']}"
                fn = F('Inter-Bold', int(u * 0.85))
                d.text((tx, y + dy + 14), name, font=fn, fill=mix((17, 27, 33), WHITE, p))
                fit = r.get('fit', '')
                if fit:
                    fbg, fco = fits.get(fit.split()[0].lower(), fits['within'])
                    ff = F('Inter-Bold', int(u * 0.58))
                    fx = tx + d.textlength(name, font=fn) + 12
                    fwid = d.textlength(fit, font=ff) + 22
                    d.rounded_rectangle((fx, y + dy + 16, fx + fwid, y + dy + 16 + u * 0.85), 99, fill=mix(fbg, WHITE, p))
                    d.text((fx + 11, y + dy + 16 + u * 0.42), fit, font=ff, fill=mix(fco, WHITE, p), anchor='lm')
                ty = y + dy + 14 + u * 1.2
                for ln in why:
                    d.text((tx, ty), ln, font=fw, fill=mix((59, 74, 82), WHITE, p))
                    ty += u * 0.95
                if r.get('check'):
                    d.text((tx, ty), 'Check: ' + r['check'], font=F('Inter-SemiBold', int(u * 0.68)), fill=mix(DEEP, WHITE, p))
            y += h + 14
        ib = int(u * 2.0)
        pb = prog(t, 0.9 + 4 * 0.9)
        d.rounded_rectangle((sx0 + 20, sy1 - ib - 24, sx1 - 20, sy1 - 24), 99, fill=mix(DEEP, WHITE, pb) if pb > 0 else (245, 247, 248))
        d.text(((sx0 + sx1) / 2, sy1 - 24 - ib / 2), 'Draft outreach ready  ›', font=F('Inter-Bold', int(u * 0.85)), fill=mix(WHITE, DEEP, pb) if pb > 0 else (134, 150, 160), anchor='mm')
        return im

    def frame(self, scene, t):
        if scene == 'chat' and self.s.get('shortlist'):
            return self.shortlist_scene(t)
        if scene == 'chat' and self.s.get('chat'):
            return self.phone_chat(t)
        return getattr(self, scene)(t)

    def render(self, out):
        tmp = out.with_name(out.stem + '.tmp.mp4')
        ff = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24',
                               '-s', f'{self.W}x{self.H}', '-r', str(FPS), '-i', '-',
                               '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '20', '-pix_fmt', 'yuv420p',
                               '-movflags', '+faststart', str(tmp)], stdin=subprocess.PIPE)
        for scene, dur in self.scenes():
            for k in range(int(round(dur * FPS))):
                ff.stdin.write(self.frame(scene, k / FPS).tobytes())
        ff.stdin.close()
        assert ff.wait() == 0, 'ffmpeg failed'
        os.replace(tmp, out)


def main():
    spec = json.loads(Path(sys.argv[1]).read_text(encoding='utf-8'))
    assert re.fullmatch(r'[a-z0-9-]+', spec['slug']), 'slug: lower case, digits, hyphens only'
    base = f"{spec['date']}-{spec['slug']}"
    sq, vt = Video(spec, 1080, 1080), Video(spec, 1080, 1920)
    if '--check' in sys.argv:
        shots = [(sq, s, d - 0.05) for s, d in sq.scenes()] + [(vt, s, d - 0.05) for s, d in vt.scenes()]
        tiles = [v.frame(s, t).resize((v.W // 3, v.H // 3)) for v, s, t in shots]
        sheet = Image.new('RGB', (4 * 360 + 30, 360 + 640 + 10), (128, 128, 128))
        for i, im in enumerate(tiles):
            sheet.paste(im, ((i % 4) * 370, 0 if i < 4 else 370))
        path = Path(f'/tmp/{spec["slug"]}-check.jpg')
        sheet.save(path, quality=88)
        print(path)
        return
    out = ROOT / 'posts'
    out.mkdir(exist_ok=True)
    sq.render(out / f'{base}-square.mp4')
    vt.render(out / f'{base}-vertical.mp4')
    sq.frame('hook', SCENES[0][1] - 0.05).save(out / f'{base}-cover.jpg', quality=90)
    for name in ('square.mp4', 'vertical.mp4', 'cover.jpg'):
        print(f'posts/{base}-{name}')


if __name__ == '__main__':
    main()
