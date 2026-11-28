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
  close     optional closing line for the end card (default "Your business, answering on WhatsApp 24/7.")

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
        d.text((self.W / 2, y + (1 - q1) * 30), 'Nexus', font=f1, fill=mix(NAVY, bg, q1), anchor='ma')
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
            d.text((self.W / 2, by + 58), SIGNUP, font=F('Inter-Bold', 40), fill=mix(WHITE, NAVY, q3), anchor='mm')
            d.text((self.W / 2, by + 120), 'sales@havis.co.za', font=F('Inter-SemiBold', 36), fill=mix(BRIGHT, NAVY, q3), anchor='mm')
        return im

    def frame(self, scene, t):
        return getattr(self, scene)(t)

    def render(self, out):
        tmp = out.with_name(out.stem + '.tmp.mp4')
        ff = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24',
                               '-s', f'{self.W}x{self.H}', '-r', str(FPS), '-i', '-',
                               '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '20', '-pix_fmt', 'yuv420p',
                               '-movflags', '+faststart', str(tmp)], stdin=subprocess.PIPE)
        for scene, dur in SCENES:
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
        shots = [(sq, s, d - 0.05) for s, d in SCENES] + [(vt, s, d - 0.05) for s, d in SCENES]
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
