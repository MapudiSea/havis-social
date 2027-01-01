"""Render realistic 3D Havis posts: a real-looking phone on a desk or counter (Blender/Cycles),
with the WhatsApp chat composited onto its screen and the Havis headline, logo, chips and footer
laid over the photo in the Havis colours.

Needs Blender's Python module once per fresh machine:  pip install bpy --break-system-packages
(about a minute). Everything else (Playwright, Pillow, numpy, ffmpeg) is already installed.

Usage:
  python3 tools/render_3d.py spec.json              -> static post: square, landscape and story JPGs (about 6 min)
  python3 tools/render_3d.py spec.json --check      -> quick low-quality preview of the same three images,
                                                       written to /tmp/<slug>-check-*.jpg (about 1 min)
  python3 tools/render_3d.py spec.json --video      -> realistic video (about 19 s): square + vertical MP4 and a cover
  python3 tools/render_3d.py spec.json --video --check -> contact sheet of key video frames, /tmp/<slug>-check.jpg

Writes posts/<date>-<slug>-square.jpg (Instagram post), -landscape.jpg (LinkedIn), -story.jpg (Instagram story),
or with --video posts/<date>-<slug>-square.mp4 (LinkedIn), -vertical.mp4 (Instagram reel AND story) and -cover.jpg.
Prints the paths.

Spec fields (static): same as tools/render.py with a `chat` (or a Nexus Recruit `shortlist` and `cta`), plus `scene`:
  date, slug, kicker, headline (*highlight*), body (one sentence), chips (4),
  chat {"name", "sub", "messages": [{"side": "in"|"out", "text", "time", "card": {...}}]}  (3-4 messages)
  scene   "desk_day" (office desk, laptop, mug, notebook) | "desk_night" (after hours, warm lamp)
          | "counter" (shop counter, parcel, card machine, plant) | "reception" (stone counter, plant, mug)
          | "warehouse" (concrete, parcels, card machine)
  story_skip  optional: drop this many leading messages in the story image only
Extra fields for --video (slug should end in "-3d"):
  hook  {"kicker": "23:48 · After hours", "title": "Lerato wants to join *tonight.*"}  (title about 6 words)
  end   {"kicker": "Nexus for gyms and fitness clubs", "headline": "New members message at midnight. *Nexus answers.*"}
  The chat plays on the phone: customer messages appear, Nexus replies after a typing indicator.
See specs/2027-01-01-gym-247-3d.json for an example.
"""
import html, json, math, os, re, subprocess, sys, tempfile
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'tools'))
from render import phone, phone_mail, PHONE_CSS, esc_head, foot, NAVY, DEEP, BRIGHT, TINT, INK, FONTS, LOGO, SIGNUP  # noqa: E402

SCENE = ROOT / 'tools' / 'scene3d' / 'scene.py'
TEX_W, TEX_H, TEX_U = 760, 1646, 36        # phone screen texture (aspect of the 3D screen)
FPS = 30


# ---------- helpers ----------
def fonts_css():
    return f'''@font-face {{ font-family: Inter; font-weight: 500; src: url('file://{FONTS}/Inter-Medium.otf'); }}
@font-face {{ font-family: Inter; font-weight: 600; src: url('file://{FONTS}/Inter-SemiBold.otf'); }}
@font-face {{ font-family: Inter; font-weight: 700; src: url('file://{FONTS}/Inter-Bold.otf'); }}
@font-face {{ font-family: Display; font-weight: 700; src: url('file://{FONTS}/InterDisplay-Bold.otf'); }}'''


def head_light(s):
    s = html.escape(s)
    return re.sub(r'\*(.+?)\*', rf'<span style="color:{BRIGHT}">\1</span>', s)


class Shooter:
    """One headless Chromium for all HTML screenshots."""
    def __enter__(self):
        from playwright.sync_api import sync_playwright
        self.pw = sync_playwright().start()
        self.br = self.pw.chromium.launch(args=['--allow-file-access-from-files'])
        return self

    def shot(self, doc, w, h, out, transparent=False):
        pg = self.br.new_page(viewport={'width': w, 'height': h})
        with tempfile.NamedTemporaryFile('w', suffix='.html', delete=False, encoding='utf-8') as f:
            f.write(doc); src = f.name
        pg.goto('file://' + src); pg.wait_for_timeout(120)
        pg.screenshot(path=str(out), omit_background=transparent)
        pg.close(); os.unlink(src)
        return out

    def __exit__(self, *a):
        self.br.close(); self.pw.stop()


def white_logo(td):
    """Havis logo for dark backgrounds: navy parts turned white, cyan swoosh kept."""
    out = Path(td) / 'logo-white.png'
    im = Image.open(LOGO).convert('RGBA')
    a = np.asarray(im).astype(np.float32)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    cyan = (b > 150) & (b - r > 60)
    a[..., :3][~cyan] = 255
    Image.fromarray(a.astype(np.uint8)).save(out)
    return out


# ---------- phone screen textures ----------
def screen_html(chat, messages, typing=False, clock=None):
    c = dict(chat, messages=messages)
    if typing:
        c['sub'] = 'typing…'
    inner = phone(c, TEX_U)
    if typing:
        dots = ('<div class="m out typ"><span></span><span></span><span></span></div>')
        inner = inner.replace('</div>\n<div class="inp">', dots + '</div>\n<div class="inp">', 1)
    if clock:
        inner = inner.replace('<span>9:41</span>', f'<span>{html.escape(clock)}</span>', 1)
    return wrap_screen(inner)


def mail_html(shortlist):
    return wrap_screen(phone_mail(shortlist, TEX_U * 0.95))


def wrap_screen(inner):
    return f'''<!doctype html><html><head><meta charset="utf-8"><style>{fonts_css()}
* {{ box-sizing: border-box; margin: 0; }}
html, body {{ width: {TEX_W}px; height: {TEX_H}px; overflow: hidden; background: #efe7de; }}
{PHONE_CSS.format(NAVY=NAVY, BRIGHT=BRIGHT, TINT=TINT, DEEP=DEEP)}
.ph {{ width: {TEX_W}px; height: {TEX_H}px; padding: 0; border-radius: 0; box-shadow: none; }}
.scr {{ border-radius: 0; }}
.bar {{ padding-top: calc(var(--u)*1.0); }}
.typ {{ display: flex; gap: calc(var(--u)*0.3); padding: calc(var(--u)*0.75) calc(var(--u)*0.9); }}
.typ span {{ width: calc(var(--u)*0.45); height: calc(var(--u)*0.45); border-radius: 50%; background: #8696a0; }}
.typ span:nth-child(2) {{ opacity: .7 }} .typ span:nth-child(3) {{ opacity: .45 }}
</style></head><body>{inner}</body></html>'''


# ---------- 3D render ----------
def render_scene(preset, w, h, framing, samples, td, tag, seed=3, extra=None):
    out, meta = Path(td) / f'{tag}.png', Path(td) / f'{tag}.json'
    job = dict(preset=preset, width=w, height=h, samples=samples, framing=framing, out=str(out), meta=str(meta), seed=seed)
    job.update(extra or {})
    jf = Path(td) / f'{tag}-job.json'; jf.write_text(json.dumps(job))
    r = subprocess.run([sys.executable, '-W', 'ignore', str(SCENE), str(jf)], capture_output=True, text=True)
    if r.returncode != 0 or not out.exists():
        sys.exit('Blender render failed:\n' + r.stdout[-2000:] + r.stderr[-2000:] +
                 '\n(Is bpy installed? pip install bpy --break-system-packages)')
    return Image.open(out).convert('RGB'), json.loads(meta.read_text())


def persp_coeffs(dst, src):
    """Coefficients for PIL PERSPECTIVE: maps output (dst) points to input (src) points."""
    A, B = [], []
    for (x, y), (u, v) in zip(dst, src):
        A.append([x, y, 1, 0, 0, 0, -u * x, -u * y]); B.append(u)
        A.append([0, 0, 0, x, y, 1, -v * x, -v * y]); B.append(v)
    return np.linalg.solve(np.array(A, float), np.array(B, float)).tolist()


class ScreenWarp:
    """Warps a screen texture onto the phone in a base render and blends it with the glass reflections."""
    def __init__(self, base, meta, ss=2):
        self.base = np.asarray(base).astype(np.float32) / 255
        self.W, self.H = base.size
        self.ss = ss
        dst = [(x * ss, y * ss) for x, y in meta['screen']]
        src = [(0, 0), (TEX_W, 0), (TEX_W, TEX_H), (0, TEX_H)]
        self.coef = persp_coeffs(dst, src)
        r = meta['radius'] / ((meta['screen'][1][0] - meta['screen'][0][0]) ** 2 +
                              (meta['screen'][1][1] - meta['screen'][0][1]) ** 2) ** 0.5 * TEX_W
        m = Image.new('L', (TEX_W, TEX_H), 0)
        ImageDraw.Draw(m).rounded_rectangle([0, 0, TEX_W - 1, TEX_H - 1], radius=int(r * 1.1), fill=255)
        self.mask = np.asarray(self._warp(m, 'L')).astype(np.float32)[..., None] / 255
        # a soft sheen across the glass, like a real screen under room light
        yy, xx = np.mgrid[0:self.H, 0:self.W]
        self.sheen = (np.clip(1 - np.abs((xx * 0.55 + yy) / (self.W + self.H) * 2.2 - 0.9) * 3, 0, 1) * 0.05)[..., None]

    def _warp(self, im, mode):
        big = im.transform((self.W * self.ss, self.H * self.ss), Image.PERSPECTIVE, self.coef, Image.BICUBIC)
        return big.resize((self.W, self.H), Image.LANCZOS)

    def composite(self, tex, brightness=0.97):
        t = np.asarray(self._warp(tex.convert('RGB'), 'RGB')).astype(np.float32) / 255 * brightness
        refl = np.clip(self.base * 0.55, 0, 1)
        scr = 1 - (1 - t) * (1 - refl)          # screen blend: reflections over the chat
        scr = np.clip(scr + self.sheen, 0, 1)
        out = self.base * (1 - self.mask) + scr * self.mask
        return Image.fromarray((np.clip(out, 0, 1) * 255 + 0.5).astype(np.uint8))


# ---------- static layouts ----------
def layout_html(spec, bg, logo, w, h, mode):
    chips = ''.join(f'<span class="chip">{html.escape(c)}</span>' for c in spec.get('chips', [])[:6])
    body = f'<p class="body">{html.escape(spec["body"])}</p>' if spec.get('body') else ''
    if mode == 'story':
        h1, bs, lg, kk, cs = 84, 30, 104, 22, 24
        scrim = (f'linear-gradient(180deg, rgba(7,51,64,.96) 0%, rgba(7,51,64,.90) 22%, rgba(7,51,64,.5) 28%, '
                 f'rgba(7,51,64,0) 31%, rgba(7,51,64,0) 70%, rgba(7,51,64,.9) 76%)')
        main = f'''<div class="top"><img src="file://{logo}"><span class="kick">{html.escape(spec["kicker"])}</span></div>
<h1>{head_light(spec["headline"])}</h1>'''
        mpad = '170px 72px 34px'
    else:
        sq = mode == 'square'
        h1, bs, lg, kk, cs = (66, 25, 104, 18, 19) if sq else (44, 17, 64, 13, 13)
        scrim = ('linear-gradient(90deg, rgba(7,51,64,.97) 0%, rgba(7,51,64,.93) 34%, rgba(7,51,64,.55) 47%, '
                 'rgba(7,51,64,0) 58%)' if sq else
                 'linear-gradient(90deg, rgba(7,51,64,.97) 0%, rgba(7,51,64,.93) 46%, rgba(7,51,64,.5) 58%, rgba(7,51,64,0) 66%)')
        colw = '46%' if sq else '56%'
        main = f'''<div class="col" style="width:{colw}"><div class="top"><img src="file://{logo}">
<span class="kick">{html.escape(spec["kicker"])}</span></div><div>{"<h1>" + head_light(spec["headline"]) + "</h1>"}{body}</div>
<div class="chips">{chips}</div></div>'''
        mpad = '46px 56px 40px' if sq else '30px 44px 24px'
    story = mode == 'story'
    return f'''<!doctype html><html><head><meta charset="utf-8"><style>{fonts_css()}
* {{ box-sizing: border-box; margin: 0; }}
html, body {{ width: {w}px; height: {h}px; overflow: hidden; }}
.wrap {{ width: {w}px; height: {h}px; display: flex; flex-direction: column; font-family: Inter, sans-serif; color: #fff;
  background: {scrim}, url('file://{bg}') center/cover; }}
.main {{ flex: 1; min-height: 0; padding: {mpad}; display: flex; flex-direction: column; }}
.col {{ height: 100%; display: flex; flex-direction: column; justify-content: space-between; gap: 18px; }}
.sp {{ flex: 1; }}
.top {{ display: flex; gap: 18px; {'justify-content: space-between; align-items: center;' if story else 'flex-direction: column; align-items: flex-start;'} }}
.top img {{ height: {lg}px; }}
.kick {{ font-size: {kk}px; font-weight: 700; letter-spacing: 2px; text-transform: uppercase; color: {BRIGHT}; }}
h1 {{ font-family: Display, Inter, sans-serif; font-size: {h1}px; line-height: 1.04; letter-spacing: -1px; margin-top: {24 if story else 0}px;
  text-shadow: 0 2px 18px rgba(0,0,0,.25); }}
.body {{ font-size: {bs}px; line-height: 1.38; color: #d3ecf6; font-weight: 500; margin-top: {bs * 0.7}px; }}
.chips {{ display: flex; flex-wrap: wrap; gap: 10px; {'justify-content: center;' if story else ''} }}
.chip {{ border: 2px solid {BRIGHT}; border-radius: 999px; padding: {cs * 0.4}px {cs * 0.85}px; font-size: {cs}px; font-weight: 600;
  background: rgba(7,51,64,.78); color: #fff; }}
.foot {{ flex: none; background: {NAVY}; color: #fff; padding: {'26px 72px 230px' if story else ('24px 56px' if mode == 'square' else '14px 44px')};
  display: flex; {'flex-direction: column; gap: 10px;' if story else 'justify-content: space-between; align-items: center; gap: 20px;'} }}
.foot .u {{ font-weight: 700; font-size: {30 if story else (24 if mode == 'square' else 17)}px; white-space: nowrap; }}
.foot .u span {{ color: {BRIGHT}; }}
.foot .e {{ font-weight: 600; font-size: {28 if story else (22 if mode == 'square' else 16)}px; white-space: nowrap; }}
.chipbar {{ flex: none; background: {NAVY}; padding: 30px 72px 4px; }}
.chipbar .chips {{ justify-content: flex-start; }}
</style></head><body><div class="wrap"><div class="main">{main}</div>{f'<div class="chipbar"><div class="chips">{chips}</div></div>' if story else ''}{foot(spec)}</div></body></html>'''


FOOT_H = {'square': 80, 'landscape': 52, 'story': 0}   # photo area excludes the footer bar (story: footer overlaps)


def static(spec, check):
    preset = spec.get('scene', 'desk_day')
    base_name = f"{spec['date']}-{spec['slug']}"
    outdir = Path('/tmp') if check else ROOT / 'posts'
    k = 0.5 if check else 1.0
    samples = 12 if check else 56
    outs = []
    with tempfile.TemporaryDirectory() as td, Shooter() as sh:
        logo = white_logo(td)
        for mode, (w, h), framing in (('square', (1080, 1080), 'right'), ('landscape', (1200, 627), 'right'),
                                      ('story', (1080, 1920), 'bottom')):
            ph_h = h - FOOT_H[mode]
            img, meta = render_scene(preset, int(w * k), int(ph_h * k), framing, samples, td, mode, seed=spec.get('seed', 3),
                                     extra={'phone_rot': -5} if mode == 'story' else None)
            if check:
                img = img.resize((w, ph_h), Image.LANCZOS)
                meta['screen'] = [[x / k, y / k] for x, y in meta['screen']]; meta['radius'] /= k
            if spec.get('shortlist'):
                doc = mail_html(spec['shortlist'])
            else:
                msgs = spec['chat']['messages']
                if mode == 'story' and spec.get('story_skip'):
                    msgs = msgs[int(spec['story_skip']):]
                doc = screen_html(spec['chat'], msgs, clock=msgs[-1].get('time') if msgs else None)
            tex = sh.shot(doc, TEX_W, TEX_H, Path(td) / f'tex-{mode}.png')
            comp = ScreenWarp(img, meta).composite(Image.open(tex))
            bgp = Path(td) / f'bg-{mode}.png'
            canvas = Image.new('RGB', (w, h), NAVY); canvas.paste(comp, (0, 0)); canvas.save(bgp)
            png = sh.shot(layout_html(spec, bgp, logo, w, h, mode), w, h, Path(td) / f'final-{mode}.png')
            suffix = f'-check-{mode}.jpg' if check else f'-{mode}.jpg'
            out = outdir / (spec['slug'] + suffix if check else base_name + suffix)
            Image.open(png).convert('RGB').save(out, 'JPEG', quality=92)
            outs.append(out)
    for o in outs:
        print(o.relative_to(ROOT) if not check else o)


# ---------- video ----------
def overlay_html(w, h, inner, css=''):
    return f'''<!doctype html><html><head><meta charset="utf-8"><style>{fonts_css()}
* {{ box-sizing: border-box; margin: 0; }}
html, body {{ width: {w}px; height: {h}px; overflow: hidden; background: transparent; font-family: Inter, sans-serif; color: #fff; }}
.kick {{ font-weight: 700; letter-spacing: 2px; text-transform: uppercase; color: {BRIGHT}; }}
h1 {{ font-family: Display, Inter, sans-serif; line-height: 1.05; letter-spacing: -1px; }}
{css}</style></head><body>{inner}</body></html>'''


def hook_layer(spec, w, h, vert):
    hk = spec['hook']
    fs, ks, pad = (74, 24, 72) if vert else (58, 20, 56)
    top = 190 if vert else 60
    css = f'''.sc {{ position: absolute; left: 0; right: 0; top: 0; height: {int(h * (0.42 if vert else 0.46))}px;
  background: linear-gradient(180deg, rgba(7,51,64,.92) 0%, rgba(7,51,64,.7) 55%, rgba(7,51,64,0) 100%); }}
.t {{ position: absolute; left: {pad}px; right: {pad}px; top: {top}px; }}
.kick {{ font-size: {ks}px; }} h1 {{ font-size: {fs}px; margin-top: 14px; text-shadow: 0 2px 18px rgba(0,0,0,.3); }}'''
    return overlay_html(w, h, f'<div class="sc"></div><div class="t"><div class="kick">{html.escape(hk["kicker"])}</div>'
                              f'<h1>{head_light(hk["title"])}</h1></div>', css)


def tag_layer(spec, w, h, logo, vert):
    """Small Havis tag that stays on during the chat."""
    lg, ks, pad = (74, 20, 60) if vert else (58, 16, 44)
    top = 180 if vert else 36
    css = f'''.g {{ position: absolute; left: {pad}px; top: {top}px; display: flex; align-items: center; gap: 16px;
  background: rgba(7,51,64,.82); border-radius: 999px; padding: 10px 26px 10px 14px; }}
.g img {{ height: {lg}px; }} .kick {{ font-size: {ks}px; }}'''
    return overlay_html(w, h, f'<div class="g"><img src="file://{logo}"><span class="kick">{html.escape(spec["hook"]["kicker"])}</span></div>', css)


def end_layer(spec, w, h, logo, vert):
    e = spec['end']
    fs, ks, lg = (82, 24, 150) if vert else (64, 20, 120)
    css = f'''.e {{ position: absolute; inset: 0; display: flex; flex-direction: column; align-items: center; justify-content: center;
  text-align: center; padding: 0 {80 if vert else 90}px {260 if vert else 40}px; gap: 26px; }}
.e img {{ height: {lg}px; }} .kick {{ font-size: {ks}px; }} h1 {{ font-size: {fs}px; }}
.cta {{ margin-top: 10px; font-weight: 700; font-size: {30 if vert else 26}px; }} .cta span {{ color: {BRIGHT}; }}
.wa {{ font-weight: 600; font-size: {27 if vert else 23}px; color: #d3ecf6; }}'''
    return overlay_html(w, h, f'''<div class="e"><img src="file://{logo}"><div class="kick">{html.escape(e["kicker"])}</div>
<h1>{head_light(e["headline"])}</h1><div class="cta"><span>Get started:</span> {SIGNUP}</div>
<div class="wa">Try it on WhatsApp: 066 032 8929</div></div>''', css)


def timeline(msgs):
    """Screen states with start times. Nexus replies get 1 s of typing first."""
    states, t = [], 0.8
    states.append((0.0, [], False))
    for i, m in enumerate(msgs):
        if m.get('side') == 'out':
            states.append((t, msgs[:i], True)); t += 1.0
        states.append((t, msgs[:i + 1], False))
        t += 3.0 if m.get('card') else 2.5
    return states, t + 0.6


def ease(x):
    x = min(max(x, 0.0), 1.0)
    return x * x * (3 - 2 * x)


def video(spec, check):
    preset = spec.get('scene', 'desk_day')
    msgs = spec['chat']['messages'][:4]
    states, chat_end = timeline(msgs)
    end_dur = 5.2
    total = chat_end + end_dur
    base_name = f"{spec['date']}-{spec['slug']}"
    zoom = 1.14
    k = 0.5 if check else 1.0
    with tempfile.TemporaryDirectory() as td, Shooter() as sh:
        logo = white_logo(td)
        # screen textures per state
        texs = []
        for i, (t0, ms, typing) in enumerate(states):
            clock = ms[-1]['time'] if ms else msgs[0].get('time')
            texs.append(Image.open(sh.shot(screen_html(spec['chat'], ms, typing, clock), TEX_W, TEX_H, Path(td) / f'st{i}.png')))
        sheet = []
        for fmt, (W, H), framing in (('vertical', (1080, 1920), 'bottom'), ('square', (1080, 1080), 'center')):
            vert = fmt == 'vertical'
            bw, bh = int(W * zoom * k), int(H * zoom * k)
            img, meta = render_scene(preset, bw, bh, framing, 10 if check else 48, td, fmt, seed=spec.get('seed', 3),
                                     extra={'box': (0.5, 0.58 if vert else 0.5, 0.60 if vert else 0.80), 'phone_rot': -6})
            warp = ScreenWarp(img, meta)
            comps = [warp.composite(t) for t in texs]
            xs = [p[0] for p in meta['screen']]; ys = [p[1] for p in meta['screen']]
            pcx, pcy = (min(xs) + max(xs)) / 2 / bw, (min(ys) + max(ys)) / 2 / bh
            hook = Image.open(sh.shot(hook_layer(spec, W, H, vert), W, H, Path(td) / f'hook-{fmt}.png', True)).convert('RGBA')
            tag = Image.open(sh.shot(tag_layer(spec, W, H, logo, vert), W, H, Path(td) / f'tag-{fmt}.png', True)).convert('RGBA')
            endl = Image.open(sh.shot(end_layer(spec, W, H, logo, vert), W, H, Path(td) / f'end-{fmt}.png', True)).convert('RGBA')
            navy = Image.new('RGB', (W, H), NAVY)

            def frame(t):
                # which screen state, with a short crossfade
                idx = max(i for i, s in enumerate(states) if s[0] <= t)
                f = ease((t - states[idx][0]) / 0.28)
                im = comps[idx] if idx == 0 or f >= 1 else Image.blend(comps[idx - 1], comps[idx], f)
                # slow push-in towards the phone
                z = 1 + (zoom - 1) * ease(t / chat_end)
                cw, ch_ = bw / z, bh / z
                cx = bw / 2 + (pcx * bw - bw / 2) * (z - 1) / (zoom - 1 + 1e-9) * 0.6
                cy = bh / 2 + (pcy * bh - bh / 2) * (z - 1) / (zoom - 1 + 1e-9) * 0.6
                x0 = min(max(cx - cw / 2, 0), bw - cw); y0 = min(max(cy - ch_ / 2, 0), bh - ch_)
                im = im.resize((W, H), Image.BICUBIC, box=(x0, y0, x0 + cw, y0 + ch_))
                if t >= chat_end - 0.2:
                    e = ease((t - chat_end + 0.2) / 0.9)
                    im = Image.blend(im, im.filter(ImageFilter.GaussianBlur(14)), e)
                    im = Image.blend(im, navy, 0.86 * e)
                im = im.convert('RGBA')
                ha = 1 - ease((t - 2.6) / 0.5) if t < 3.1 else 0
                ha *= ease(t / 0.5)
                if ha > 0:
                    lay = hook.copy(); lay.putalpha(lay.getchannel('A').point(lambda v: int(v * ha))); im.alpha_composite(lay)
                ta = ease((t - 2.9) / 0.5) * (1 - ease((t - chat_end + 0.2) / 0.5))
                if ta > 0:
                    lay = tag.copy(); lay.putalpha(lay.getchannel('A').point(lambda v: int(v * ta))); im.alpha_composite(lay)
                ea = ease((t - chat_end - 0.3) / 0.6)
                if ea > 0:
                    lay = endl.copy(); lay.putalpha(lay.getchannel('A').point(lambda v: int(v * ea))); im.alpha_composite(lay)
                return im.convert('RGB')

            if check:
                keys = [1.5] + [s[0] + 0.9 for s in states[1:]] + [total - 0.5]
                sheet.append([frame(min(t, total - 0.05)) for t in keys])
                continue
            out = ROOT / 'posts' / f'{base_name}-{fmt}.mp4'
            n = int(round(total * FPS))
            pr = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}',
                                   '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '20',
                                   '-pix_fmt', 'yuv420p', '-movflags', '+faststart', str(out)], stdin=subprocess.PIPE)
            for i in range(n):
                fr_ = frame(i / FPS)
                pr.stdin.write(fr_.tobytes())
                if vert and abs(i / FPS - (states[-1][0] + 1.0)) < 0.5 / FPS:
                    fr_.save(ROOT / 'posts' / f'{base_name}-cover.jpg', 'JPEG', quality=90)
            pr.stdin.close(); pr.wait()
            print(out.relative_to(ROOT))
        if check:
            th = 480
            rows = [[im.resize((int(im.width * th / im.height), th)) for im in row] for row in sheet]
            sw = max(sum(i.width for i in r) for r in rows)
            cs = Image.new('RGB', (sw, th * len(rows)), 'white')
            for ri, r in enumerate(rows):
                x = 0
                for im in r: cs.paste(im, (x, ri * th)); x += im.width
            p = Path('/tmp') / f"{spec['slug']}-check.jpg"; cs.save(p, quality=88); print(p)
        else:
            print((ROOT / 'posts' / f'{base_name}-cover.jpg').relative_to(ROOT))


def main():
    spec = json.loads(Path(sys.argv[1]).read_text(encoding='utf-8'))
    assert re.fullmatch(r'[a-z0-9-]+', spec['slug']), 'slug: lower case, digits, hyphens only'
    check = '--check' in sys.argv
    if '--video' in sys.argv:
        video(spec, check)
    else:
        static(spec, check)


if __name__ == '__main__':
    main()
