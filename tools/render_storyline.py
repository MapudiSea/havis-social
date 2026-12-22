"""Render a storyline video (about 19 s, silent): drawn characters act out a short Nexus story.

Usage:
  python3 tools/render_storyline.py spec.json          -> renders both videos
  python3 tools/render_storyline.py spec.json --check  -> writes /tmp/<slug>-check.jpg, a contact sheet
                                                         (each scene near its end, vertical row then square row)

Writes posts/<date>-<slug>-square.mp4 (1080x1080, LinkedIn), posts/<date>-<slug>-vertical.mp4
(1080x1920, Instagram reel AND story) and posts/<date>-<slug>-cover.jpg, and prints their paths.
See specs/2026-12-22-storyline-billing.json for a full example.

Spec fields:
  date, slug
  business    fictional business shown in the chat header, e.g. "Marula Connect Accounts"
  characters  {"lerato": {"skin": "brown", "hair": "#1b120e", "hair_style": "puff", "shirt": "#d9894a", "headset": false}}
              skin: "deep" | "brown" | "medium" | "light" (or {"skin": hex, "shade": hex})
              hair_style: "puff" | "short" | "bun" | "long"     shirt: any hex colour
  scenes      4-6 scenes, total about 19 s:
    {"type": "person", "character": "lerato", "setting": "home_night" | "office_day" | "shop_day",
     "mood": "worried" | "happy" | "calm", "phone": true, "kicker": "21:14 · After hours",
     "title": "Lerato needs *one answer.*", "say": "\\"Did my December payment go through?\\"", "duration": 4.6}
       office_day shows a monitor whose rows tick to done; set "headset": true on the character for support staff.
    {"type": "chat", "kicker": "...", "title": "...", "duration": 5.6,
     "messages": [{"side": "in"|"out", "text": "...", "time": "21:14",
                   "card": {"title": "...", "lines": ["..."], "button": "..."}}]}   (3-4 messages; Nexus replies
                   get typing dots first; the newest 3 stay on screen)
    {"type": "end", "kicker": "Nexus for telcos, ISPs and enterprise teams",
     "headline": "Answers straight from *your own systems.*", "duration": 2.9}
  Title and headline: wrap the highlighted words in *asterisks*. Keep titles to about 7 words.
"""
import asyncio, html, json, math, re, shutil, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'tools' / 'storyline'))
from make import CSS, LOGO, NAVY, BLUE, CYAN, TINT, HEADSET  # noqa: E402
from video import face, ease, blink, bubble, EXTRA  # noqa: E402
from playwright.async_api import async_playwright  # noqa: E402

FPS = 30
SKINS = {'deep': ('#5e3a26', '#4f2f1e'), 'brown': ('#8d5a3b', '#7a4a2f'),
         'medium': ('#b07a52', '#9a6743'), 'light': ('#e0b48f', '#c99a75')}


def darker(hexc, f=0.86):
    h = hexc.lstrip('#')
    return '#' + ''.join(f'{int(int(h[i:i + 2], 16) * f):02x}' for i in (0, 2, 4))


def char_kw(c):
    s = c.get('skin', 'brown')
    skin, shade = SKINS[s] if s in SKINS else (s, c.get('shade', darker(s)))
    style = c.get('hair_style', 'short')
    return dict(skin=skin, shade=shade, hair=c.get('hair', '#1b120e'), hair_style=style if style in ('puff', 'short') else 'short',
                shirt=c.get('shirt', '#0A78A3'), shirt2=darker(c.get('shirt', '#0A78A3'))), style


def hair_extra(style, hair):
    if style == 'bun':
        return f'<circle cx="200" cy="66" r="32" fill="{hair}"/>', ''
    if style == 'long':
        return '', f'<path d="M136 150 C130 230 128 300 150 330 L250 330 C272 300 270 230 264 150Z" fill="{hair}"/>'
    return '', ''


def character(c, t, mood, has_phone, glow):
    kw, style = char_kw(c)
    if mood == 'worried':
        k = ease((t - 0.6) / 0.8)
        expr = dict(worry=0.9 * k, mouth=0.35 - 0.6 * k, tilt=-3 + 2 * math.sin(t * 1.4), bob=1.5 * math.sin(t * 2))
        eye = blink(t, [1.3, 3.4])
    elif mood == 'happy':
        k = ease(t / 0.5)
        expr = dict(worry=-0.8 * k, mouth=0.4 + 0.9 * k, tilt=4 * math.sin(t * 5) * (1 - min(t / 2.5, 1)),
                    bob=-10 * abs(math.sin(t * 6)) * max(0, 1 - t / 1.6))
        eye = blink(t, [1.6])
    else:  # calm: settles into a smile and nods
        expr = dict(worry=-0.4 * ease((t - 1.0) / .6), mouth=0.4 + 0.7 * ease((t - 1.0) / 0.6), tilt=2 * math.sin(t * 1.5),
                    bob=6 * max(0, math.sin((t - 1.6) * 7)) if 1.6 < t < 2.5 else 0)
        eye = blink(t, [0.9, 2.9])
    look = (4, 5) if has_phone and mood != 'happy' else ((2, -2) if mood == 'happy' else (5 - 8 * ease((t - 1.2) / .5), 0))
    top, back = hair_extra(style, kw['hair'])
    front = ''
    if has_phone:
        hy = 318 + (-14 * ease(t / 0.5) if mood == 'happy' else -6 * math.sin(t * 2.2))
        front = f'''<path d="M300 420 C300 380 290 {hy + 32} 262 {hy + 12} L250 {hy}" stroke="{kw['skin']}" stroke-width="46" fill="none" stroke-linecap="round"/>
  <g transform="translate(0 {hy - 318}) rotate(-12 262 290)"><rect x="226" y="226" width="76" height="132" rx="14" fill="#0b1418"/>
  <rect x="232" y="234" width="64" height="116" rx="9" fill="{glow}"/></g>
  <ellipse cx="262" cy="{hy}" rx="30" ry="24" fill="{kw['skin']}"/>'''
    body = face(**kw, **expr, eye=eye, look=look, extra_front=front, extra_head=top + (HEADSET if c.get('headset') else ''))
    return back + body


def setting_svg(setting, inner, t, vb, glow):
    stars = ''.join(f'<circle cx="{x}" cy="{y}" r="{r}" fill="#fff" opacity="{.5 + .5 * math.sin(t * 3 + x)}"/>'
                    for x, y, r in [(700, 90, 3), (740, 160, 2.5), (840, 210, 2.5), (900, 250, 2)])
    if setting == 'home_night':
        pulse = .35 + .15 * math.sin(t * 4)
        return f'''<svg viewBox="{vb}" xmlns="http://www.w3.org/2000/svg">
  <defs><radialGradient id="lamp" cx="0.2" cy="0.3" r="0.6"><stop offset="0" stop-color="#f6c66b" stop-opacity=".45"/><stop offset="1" stop-color="#f6c66b" stop-opacity="0"/></radialGradient>
  <radialGradient id="pg" cx="0.5" cy="0.5" r="0.5"><stop offset="0" stop-color="{glow}" stop-opacity="{pulse}"/><stop offset="1" stop-color="{glow}" stop-opacity="0"/></radialGradient></defs>
  <rect width="1000" height="560" fill="#0b3d4c"/>
  <rect x="640" y="40" width="300" height="260" rx="10" fill="#06222b" stroke="#2c6475" stroke-width="10"/>
  <line x1="790" y1="40" x2="790" y2="300" stroke="#2c6475" stroke-width="8"/>
  <circle cx="870" cy="110" r="34" fill="#f3efd8"/><circle cx="884" cy="100" r="30" fill="#06222b"/>{stars}
  <rect width="1000" height="560" fill="url(#lamp)"/>
  <rect x="110" y="120" width="12" height="300" fill="#2c6475"/><path d="M60 120 L172 120 L150 50 L82 50Z" fill="#f6c66b"/>
  <rect x="200" y="330" width="640" height="200" rx="40" fill="{BLUE}"/>
  <rect x="180" y="300" width="80" height="240" rx="36" fill="#0d6a90"/><rect x="780" y="300" width="80" height="240" rx="36" fill="#0d6a90"/>
  <rect x="0" y="520" width="1000" height="40" fill="#062c37"/>
  <ellipse cx="590" cy="440" rx="170" ry="170" fill="url(#pg)"/>
  <g transform="translate(330 120)">{inner}</g></svg>'''
    if setting == 'office_day':
        rows = ''
        for i in range(4):
            done = t > 0.5 + i * 0.45
            rows += (f'<rect x="676" y="{120 + i * 44}" width="200" height="30" rx="6" fill="{"#eaf6fb" if done else "#f2f4f5"}"/>'
                     f'<circle cx="696" cy="{135 + i * 44}" r="8" fill="{"#2bb673" if done else "#c8d0d3"}"/>'
                     + (f'<path d="M692 {135 + i * 44} l3 3 l6 -6" stroke="#fff" stroke-width="2.5" fill="none"/>' if done else ''))
        steam = ''.join(f'<path d="M{176 + j * 20} {300 - (t * 30 + j * 12) % 30} q8 -14 0 -26" stroke="#9ab" stroke-width="5" fill="none" stroke-linecap="round" opacity="{.8 - ((t * 30 + j * 12) % 30) / 40}"/>' for j in range(2))
        return f'''<svg viewBox="{vb}" xmlns="http://www.w3.org/2000/svg">
  <rect width="1000" height="560" fill="#dff1f8"/>
  <rect x="60" y="40" width="260" height="220" rx="10" fill="#bfe6f4" stroke="#fff" stroke-width="10"/>
  <circle cx="250" cy="{110 - 10 * ease(t / .8)}" r="34" fill="#ffd36b"/>
  <path d="M60 220 Q130 170 200 210 T320 200 L320 260 L60 260Z" fill="#9fd3e6"/>
  <rect x="640" y="70" width="270" height="230" rx="16" fill="{NAVY}"/><rect x="656" y="86" width="238" height="198" rx="8" fill="#fff"/>
  <rect x="676" y="98" width="120" height="12" rx="6" fill="{BLUE}"/>{rows}
  <rect x="760" y="300" width="30" height="50" fill="{NAVY}"/><rect x="720" y="345" width="110" height="14" rx="7" fill="{NAVY}"/>
  <rect x="0" y="380" width="1000" height="180" fill="#b97a4a"/><rect x="0" y="380" width="1000" height="18" fill="#cf9161"/>
  <rect x="160" y="320" width="56" height="64" rx="10" fill="#fff"/><path d="M216 336 q24 0 24 18 q0 18 -24 18" stroke="#fff" stroke-width="9" fill="none"/>{steam}
  <g transform="translate(320 80) scale(0.98)">{inner}</g>
  <rect x="300" y="400" width="420" height="22" rx="8" fill="#0b1418"/><rect x="380" y="380" width="260" height="24" rx="6" fill="#26363d"/></svg>'''
    # shop_day: shelves of stock behind a counter
    boxes = ''.join(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="4" fill="{c}"/>'
                    for x, y, w, h, c in [(60, 70, 70, 60, '#d9a066'), (140, 90, 60, 40, '#e8c39a'), (210, 60, 80, 70, '#c98b52'),
                                          (60, 170, 90, 60, '#e8c39a'), (160, 180, 60, 50, '#d9a066'), (230, 160, 60, 70, '#c98b52'),
                                          (700, 70, 80, 60, '#c98b52'), (790, 90, 60, 40, '#d9a066'), (860, 60, 80, 70, '#e8c39a'),
                                          (700, 170, 60, 60, '#d9a066'), (770, 180, 80, 50, '#e8c39a'), (860, 160, 70, 70, '#c98b52')])
    return f'''<svg viewBox="{vb}" xmlns="http://www.w3.org/2000/svg">
  <rect width="1000" height="560" fill="#eaf6fb"/>
  <rect x="40" y="130" width="280" height="12" fill="#8a5a33"/><rect x="40" y="230" width="280" height="12" fill="#8a5a33"/>
  <rect x="680" y="130" width="280" height="12" fill="#8a5a33"/><rect x="680" y="230" width="280" height="12" fill="#8a5a33"/>{boxes}
  <g transform="translate(330 70)">{inner}</g>
  <rect x="0" y="400" width="1000" height="160" fill="{NAVY}"/><rect x="0" y="400" width="1000" height="16" fill="{BLUE}"/>
  <rect x="740" y="360" width="120" height="44" rx="8" fill="#26363d"/><rect x="752" y="370" width="96" height="22" rx="4" fill="#8fd3ea"/></svg>'''


def phone(msgs, u, title):
    ini = ''.join(w[0] for w in title.split()[:2]).upper()
    parts = []
    for m in msgs:
        if m == 'typing':
            parts.append('<div class="msg out"><span class="ty"><i></i><i></i><i></i></span></div>'); continue
        card = ''
        if m.get('card'):
            c = m['card']
            card = (f'<div class="card"><b>{html.escape(c["title"])}</b>' + ''.join(f'<div>{html.escape(l)}</div>' for l in c.get('lines', []))
                    + (f'<div class="btn">{html.escape(c["button"])}</div>' if c.get('button') else '') + '</div>')
        tick = ' <span class="tk">✓✓</span>' if m['side'] == 'in' else ''
        parts.append(f'<div class="msg {m["side"]}">{card}<div>{html.escape(m["text"])}</div><div class="tm">{m.get("time", "")}{tick}</div></div>')
    return f'''<div class="ph" style="--u:{u}"><div class="scr">
  <div class="bar"><span class="bk">‹</span><span class="av">{ini}</span><div><div class="nm">{html.escape(title)}</div><div class="sb">Nexus assistant · online</div></div></div>
  <div class="body">{''.join(parts)}</div><div class="inp">Message</div></div></div>'''


def chat_at(messages, t, dur):
    seq, at = [], 0.4
    step = max(0.9, (dur - 1.2) / max(1, len(messages)))
    for m in messages:
        if m['side'] == 'out':
            seq.append((at, 'typing')); at += 0.6
        seq.append((at, m)); at += step - (0.6 if m['side'] == 'out' else 0)
    shown = []
    for a, m in seq:
        if t >= a:
            if m != 'typing' and shown and shown[-1] == 'typing':
                shown.pop()
            shown.append(m)
    return shown[-3:]


def rich(text):
    return re.sub(r'\*(.+?)\*', r'<em>\1</em>', html.escape(text))


def frame(spec, t, W, H):
    vert = H > W
    a = 0
    for sc in spec['scenes']:
        if t < a + sc['duration'] or sc is spec['scenes'][-1]:
            break
        a += sc['duration']
    lt = t - a
    ti = ease(lt / 0.5)
    slide = f'style="transform:translateY({(1 - ti) * 30}px);opacity:{ti}"'
    cap = f'<div class="cap" {slide}><div class="k">{html.escape(sc.get("kicker", ""))}</div><h1>{rich(sc.get("title", ""))}</h1></div>'
    kind = sc['type']
    if kind == 'person':
        c = spec['characters'][sc['character']]
        setting = sc.get('setting', 'home_night')
        glow = '#d9fdd3' if sc.get('mood') == 'happy' else '#bfeaf7'
        inner = character(c, lt, sc.get('mood', 'calm'), sc.get('phone', False), glow)
        vb = ('200 0 660 560' if setting == 'home_night' else '160 0 680 560') if vert else '0 0 1000 560'
        say = sc.get('say', '')
        side = 'right' if setting == 'office_day' else 'left'
        body = f'''{cap}<div class="scene" style="margin-top:{300 if vert else 60}px">{setting_svg(setting, inner, lt, vb, glow)}
          {bubble(html.escape(say), lt - 1.0, side) if say and lt > 1.0 else ''}</div>'''
        bg = 'navy' if setting == 'home_night' else 'tint'
    elif kind == 'chat':
        u = 1.62 if vert else 0.92
        body = f'''{cap}<div style="flex:1;display:flex;align-items:center;justify-content:center;padding-bottom:{90 if vert else 40}px">
          {phone(chat_at(sc['messages'], lt, sc['duration']), u, spec['business'])}</div>'''
        bg = 'tint'
    else:
        body = f'''<div class="cap" style="padding-top:{260 if vert else 70}px;text-align:center"><img src="data:image/png;base64,{LOGO}" style="height:{220 if vert else 150}px;opacity:{ti}">
        <div {slide}><div class="k" style="margin-top:40px">{html.escape(sc.get("kicker", "Nexus by Havis"))}</div>
        <h1 style="font-size:{76 if vert else 64}px">{rich(sc.get("headline", ""))}</h1>
        <div style="margin-top:44px"><div class="cta">Try it: WhatsApp 066 032 8929<small>havisnexus.havis.co.za/form/havis-signup</small></div></div></div></div>'''
        bg = 'white'
    fade = max(0.0, 1 - lt / (0.4 if a == 0 else 0.25))
    return f'''<style>{CSS}{EXTRA}</style><div class="v s {bg}" style="width:{W}px;height:{H}px;padding-top:{150 if vert else 70}px">{body}
      <div class="foot"><div></div><div>Nexus by Havis</div></div><div class="fade" style="opacity:{fade}"></div></div>'''


async def render(spec, W, H, name, check, tmp):
    d = tmp / name
    shutil.rmtree(d, ignore_errors=True); d.mkdir(parents=True)
    total = sum(s['duration'] for s in spec['scenes'])
    if check:
        times, a = [], 0
        for s in spec['scenes']:
            times.append(a + s['duration'] - 0.15); a += s['duration']
    else:
        times = [i / FPS for i in range(int(total * FPS))]
    async with async_playwright() as p:
        b = await p.chromium.launch()
        pg = await b.new_page(viewport={'width': W, 'height': H})
        for i, t in enumerate(times):
            await pg.set_content(frame(spec, t, W, H))
            await pg.screenshot(path=str(d / f'{i:04d}.png'))
        await b.close()
    return d


def main():
    spec = json.loads(Path(sys.argv[1]).read_text())
    check = '--check' in sys.argv
    tmp = Path('/tmp') / f'storyline-{spec["slug"]}'

    async def both():
        return await asyncio.gather(render(spec, 1080, 1920, 'vertical', check, tmp), render(spec, 1080, 1080, 'square', check, tmp))
    dv, ds = asyncio.run(both())
    if check:
        from PIL import Image
        v, s = sorted(dv.glob('*.png')), sorted(ds.glob('*.png'))
        sheet = Image.new('RGB', (len(v) * 300, 534 + 300), 'gray')
        for i, f in enumerate(v):
            sheet.paste(Image.open(f).convert('RGB').resize((300, 534)), (i * 300, 0))
        for i, f in enumerate(s):
            sheet.paste(Image.open(f).convert('RGB').resize((300, 300)), (i * 300, 534))
        out = Path('/tmp') / f'{spec["slug"]}-check.jpg'
        sheet.save(out); print(out); return
    base = ROOT / 'posts' / f'{spec["date"]}-{spec["slug"]}'
    for d, name in ((ds, 'square'), (dv, 'vertical')):
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-framerate', str(FPS), '-i', str(d / '%04d.png'), '-c:v', 'libx264',
                        '-preset', 'veryfast', '-crf', '20', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', f'{base}-{name}.mp4'], check=True)
        print(f'{base}-{name}.mp4')
    from PIL import Image
    Image.open(sorted(dv.glob('*.png'))[int(2.5 * FPS)]).convert('RGB').save(f'{base}-cover.jpg', quality=90)
    print(f'{base}-cover.jpg')
    shutil.rmtree(tmp, ignore_errors=True)


if __name__ == '__main__':
    main()
