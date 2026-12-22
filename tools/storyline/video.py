"""Animated storyline sample: illustrated characters acting out today's Nexus story."""
import asyncio, math, subprocess, shutil, sys
from pathlib import Path
from playwright.async_api import async_playwright
from make import CSS, phone, LOGO, NAVY, BLUE, CYAN, TINT, LERATO, SIPHO, HEADSET, MSG1, MSG2, MSG3, MSG4

OUT = Path(__file__).parent
FPS = 30
DUR = 19.5


def ease(x):
    x = max(0.0, min(1.0, x)); return 1 - (1 - x) ** 3


def blink(t, times):
    for b in times:
        if 0 <= t - b < 0.16:
            return 0.12
    return 1.0


def face(skin, shade, hair, hair_style, shirt, shirt2, *, worry=0.0, mouth=0.4, eye=1.0, look=(0, 0),
         tilt=0.0, bob=0.0, extra_front='', extra_head=''):
    lx, ly = look
    puff = hair_style == 'puff'
    hair_full = {
        'puff': f'<ellipse cx="200" cy="108" rx="92" ry="74" fill="{hair}"/><circle cx="128" cy="140" r="34" fill="{hair}"/>'
                f'<circle cx="272" cy="140" r="34" fill="{hair}"/><circle cx="150" cy="80" r="38" fill="{hair}"/>'
                f'<circle cx="250" cy="80" r="38" fill="{hair}"/><circle cx="200" cy="66" r="40" fill="{hair}"/>',
        'short': f'<path d="M136 160 C130 92 170 72 202 72 C240 72 272 92 266 160 C258 128 240 112 202 112 C166 112 146 128 136 160Z" fill="{hair}"/>',
    }[hair_style]
    back = hair_full if puff else ''
    front = (f'<path d="M138 150 C138 96 170 84 200 84 C232 84 262 96 262 150 C250 120 226 110 200 112 C174 110 150 120 138 150Z" fill="{hair}"/>'
             if puff else hair_full)
    w, r = max(worry, 0), 8 * max(0, -worry)  # worried tilt / delighted raise
    ry = 8 * eye
    if mouth > 1.0:
        m = f'<path d="M178 206 Q200 {206 + 26 * (mouth - 0.4)} 222 206 Z" fill="#5a1f19"/><path d="M182 207 L218 207 L214 213 L186 213Z" fill="#fff"/>'
    else:
        m = f'<path d="M182 210 q18 {16 * mouth} 36 0" stroke="#7a3328" stroke-width="5" fill="none" stroke-linecap="round"/>'
    head = f'''<g transform="translate(0 {bob}) rotate({tilt} 200 230)">
  <ellipse cx="138" cy="178" rx="13" ry="18" fill="{shade}"/><ellipse cx="262" cy="178" rx="13" ry="18" fill="{shade}"/>
  {back}
  <ellipse cx="200" cy="168" rx="64" ry="78" fill="{skin}"/>
  {front}
  <path d="M168 {150 + 4 * w - r} L192 {150 - 7 * w - r}" stroke="#2a1a12" stroke-width="5.5" stroke-linecap="round"/>
  <path d="M208 {150 - 7 * w - r} L232 {150 + 4 * w - r}" stroke="#2a1a12" stroke-width="5.5" stroke-linecap="round"/>
  <ellipse cx="180" cy="170" rx="9" ry="{max(ry, 1.2) + 1.5}" fill="#fff"/><ellipse cx="220" cy="170" rx="9" ry="{max(ry, 1.2) + 1.5}" fill="#fff"/>
  <ellipse cx="{180 + lx}" cy="{170 + ly}" rx="6" ry="{max(ry * .85, 1)}" fill="#1d1410"/>
  <ellipse cx="{220 + lx}" cy="{170 + ly}" rx="6" ry="{max(ry * .85, 1)}" fill="#1d1410"/>
  <path d="M200 176 q-8 20 2 24" stroke="{shade}" stroke-width="5" fill="none" stroke-linecap="round"/>
  {m}
  <ellipse cx="160" cy="200" rx="12" ry="7" fill="#e07a6a" opacity="{.25 + .2 * max(0, mouth - .6)}"/>
  <ellipse cx="240" cy="200" rx="12" ry="7" fill="#e07a6a" opacity="{.25 + .2 * max(0, mouth - .6)}"/>
  {extra_head}</g>'''
    return f'''<path d="M60 420 C60 318 128 284 200 284 C272 284 340 318 340 420Z" fill="{shirt}"/>
  <path d="M160 288 L200 330 L240 288 C228 284 172 284 160 288Z" fill="{shirt2}"/>
  <rect x="176" y="222" width="48" height="74" rx="20" fill="{shade}"/>{head}{extra_front}'''


def lerato_scene(t, happy, vb='0 0 1000 560'):
    if happy:
        k = ease(t / 0.5)
        mouth, worry, look, tilt = 0.4 + 0.9 * k, -0.8 * k, (2, -2), 4 * math.sin(t * 5) * (1 - min(t / 2.5, 1))
        bob = -10 * abs(math.sin(t * 6)) * max(0, 1 - t / 1.6)
        eye = blink(t, [1.6])
        glow = '#d9fdd3'
    else:
        mouth, worry = 0.35 - 0.6 * ease((t - 0.6) / 0.8), 0.9 * ease((t - 0.6) / 0.8)
        look = (4, 5)
        tilt, bob = -3 + 2 * math.sin(t * 1.4), 1.5 * math.sin(t * 2)
        eye = blink(t, [1.3, 3.4])
        glow = '#bfeaf7'
    hand_y = 318 + (-6 * math.sin(t * 2.2) if not happy else -14 * ease(t / 0.5))
    hand = f'''<path d="M300 420 C300 380 290 {hand_y + 32} 262 {hand_y + 12} L250 {hand_y}" stroke="{LERATO['skin']}" stroke-width="46" fill="none" stroke-linecap="round"/>
  <g transform="translate(0 {hand_y - 318}) rotate(-12 262 290)"><rect x="226" y="226" width="76" height="132" rx="14" fill="#0b1418"/>
  <rect x="232" y="234" width="64" height="116" rx="9" fill="{glow}"/></g>
  <ellipse cx="262" cy="{hand_y}" rx="30" ry="24" fill="{LERATO['skin']}"/>'''
    p = face(**LERATO, worry=worry, mouth=mouth, eye=eye, look=look, tilt=tilt, bob=bob, extra_front=hand)
    pulse = .35 + .15 * math.sin(t * 4)
    return f'''<svg viewBox="{vb}" xmlns="http://www.w3.org/2000/svg">
  <defs><radialGradient id="lamp" cx="0.2" cy="0.3" r="0.6"><stop offset="0" stop-color="#f6c66b" stop-opacity=".45"/><stop offset="1" stop-color="#f6c66b" stop-opacity="0"/></radialGradient>
  <radialGradient id="pg" cx="0.5" cy="0.5" r="0.5"><stop offset="0" stop-color="{glow}" stop-opacity="{pulse}"/><stop offset="1" stop-color="{glow}" stop-opacity="0"/></radialGradient></defs>
  <rect width="1000" height="560" fill="#0b3d4c"/>
  <rect x="640" y="40" width="300" height="260" rx="10" fill="#06222b" stroke="#2c6475" stroke-width="10"/>
  <line x1="790" y1="40" x2="790" y2="300" stroke="#2c6475" stroke-width="8"/>
  <circle cx="870" cy="110" r="34" fill="#f3efd8"/><circle cx="884" cy="100" r="30" fill="#06222b"/>
  {''.join(f'<circle cx="{x}" cy="{y}" r="{r}" fill="#fff" opacity="{.5 + .5 * math.sin(t * 3 + x)}"/>' for x, y, r in [(700, 90, 3), (740, 160, 2.5), (840, 210, 2.5), (900, 250, 2)])}
  <rect width="1000" height="560" fill="url(#lamp)"/>
  <rect x="110" y="120" width="12" height="300" fill="#2c6475"/><path d="M60 120 L172 120 L150 50 L82 50Z" fill="#f6c66b"/>
  <rect x="200" y="330" width="640" height="200" rx="40" fill="{BLUE}"/>
  <rect x="180" y="300" width="80" height="240" rx="36" fill="#0d6a90"/><rect x="780" y="300" width="80" height="240" rx="36" fill="#0d6a90"/>
  <rect x="0" y="520" width="1000" height="40" fill="#062c37"/>
  <ellipse cx="590" cy="{hand_y + 120}" rx="170" ry="170" fill="url(#pg)"/>
  <g transform="translate(330 120)">{p}</g>
</svg>'''


def sipho_scene(t, vb='0 0 1000 560'):
    k = ease(t / 0.8)
    tilt = 2 * math.sin(t * 1.5)
    nod = 6 * max(0, math.sin((t - 1.6) * 7)) if 1.6 < t < 2.5 else 0
    mouth = 0.4 + 0.7 * ease((t - 1.0) / 0.6)
    p = face(**SIPHO, worry=-0.4 * ease((t - 1.0) / .6), mouth=mouth, eye=blink(t, [0.9, 2.9]),
             look=(5 - 8 * ease((t - 1.2) / .5), 0), tilt=tilt, bob=nod, extra_head=HEADSET)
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
  <circle cx="250" cy="{110 - 10 * k}" r="34" fill="#ffd36b"/>
  <path d="M60 220 Q130 170 200 210 T320 200 L320 260 L60 260Z" fill="#9fd3e6"/>
  <rect x="640" y="70" width="270" height="230" rx="16" fill="{NAVY}"/>
  <rect x="656" y="86" width="238" height="198" rx="8" fill="#fff"/>
  <rect x="676" y="98" width="120" height="12" rx="6" fill="{BLUE}"/>
  {rows}
  <rect x="760" y="300" width="30" height="50" fill="{NAVY}"/><rect x="720" y="345" width="110" height="14" rx="7" fill="{NAVY}"/>
  <rect x="0" y="380" width="1000" height="180" fill="#b97a4a"/><rect x="0" y="380" width="1000" height="18" fill="#cf9161"/>
  <rect x="160" y="320" width="56" height="64" rx="10" fill="#fff"/><path d="M216 336 q24 0 24 18 q0 18 -24 18" stroke="#fff" stroke-width="9" fill="none"/>
  {steam}
  <g transform="translate(320 80) scale(0.98)">{p}</g>
  <rect x="300" y="400" width="420" height="22" rx="8" fill="#0b1418"/><rect x="380" y="380" width="260" height="24" rx="6" fill="#26363d"/>
</svg>'''


TYPING = {'side': 'out', 'text': '<span class="ty"><i></i><i></i><i></i></span>', 'time': ''}


def chat_msgs(t):
    seq = [(0.4, MSG1), (1.0, 'typing'), (1.9, MSG2), (3.3, MSG3), (3.8, 'typing'), (4.5, MSG4)]
    shown = []
    for at, m in seq:
        if t >= at:
            if m == 'typing':
                shown.append(TYPING)
            else:
                if shown and shown[-1] is TYPING:
                    shown.pop()
                shown.append(m)
    return shown[-3:]


def bubble(text, t, side='left'):
    s = ease(t / 0.35)
    return f'<div class="say {side}" style="transform:scale({0.6 + 0.4 * s});opacity:{s}">{text}</div>'


EXTRA = f'''
.v {{ position: relative; overflow: hidden; display: flex; flex-direction: column; font-family: Inter; }}
.cap {{ padding: 0 80px; }}
.cap .k {{ font-size: 26px; }}
.cap h1 {{ font-size: 72px; }}
.scene {{ position: relative; }}
.scene svg {{ width: 100%; display: block; }}
.say {{ position: absolute; background: #fff; color: {NAVY}; font-weight: 700; font-size: 38px; padding: 20px 28px; border-radius: 28px; box-shadow: 0 10px 30px rgba(0,0,0,.25); max-width: 560px; transform-origin: bottom left; line-height: 1.25; }}
.say.left {{ left: 70px; top: 30px; }}
.say.right {{ right: 60px; top: 24px; transform-origin: bottom right; }}
.ty i {{ display: inline-block; width: 12px; height: 12px; border-radius: 50%; background: #9aa; margin-right: 6px; }}
.fade {{ position: absolute; inset: 0; background: {NAVY}; pointer-events: none; }}
'''

SCENES = [('night', 0, 4.6), ('chat', 4.6, 10.2), ('happy', 10.2, 13.0), ('office', 13.0, 16.6), ('end', 16.6, DUR)]


def frame(t, W, H):
    vert = H > W
    for name, a, b in SCENES:
        if a <= t < b or (name == 'end' and t >= a):
            lt = t - a; break
    ti = ease(lt / 0.5)
    slide = f'style="transform:translateY({(1 - ti) * 30}px);opacity:{ti}"'
    gap = 300 if vert else 60
    LVB = '200 0 660 560' if vert else '0 0 1000 560'
    SVB = '140 0 680 560' if vert else '0 0 1000 560'
    if name == 'night':
        body = f'''<div class="cap" {slide} ><div class="k">21:14 · After hours</div><h1>Lerato needs <em>one answer.</em></h1></div>
        <div class="scene" style="margin-top:{gap}px">{lerato_scene(lt, False, LVB)}{bubble('"Did my December payment go through?"', lt - 1.0) if lt > 1.0 else ''}</div>'''
        bg = 'navy'
    elif name == 'chat':
        u = 1.62 if vert else 0.92
        body = f'''<div class="cap" {slide}><div class="k">21:14 · She asks on WhatsApp</div><h1>Nexus checks <em>her own account.</em></h1></div>
        <div style="flex:1;display:flex;align-items:center;justify-content:center;padding-bottom:{90 if vert else 40}px">{phone(chat_msgs(lt), u=u)}</div>'''
        bg = 'tint'
    elif name == 'happy':
        body = f'''<div class="cap" {slide}><div class="k">21:15 · Paid, with a receipt</div><h1>Answered from <em>the billing system.</em></h1></div>
        <div class="scene" style="margin-top:{gap}px">{lerato_scene(lt, True, LVB)}{bubble('Dankie! 🙌', lt - 0.4) if lt > 0.4 else ''}</div>'''
        bg = 'navy'
    elif name == 'office':
        body = f'''<div class="cap" {slide}><div class="k">08:00 · Next morning</div><h1>Sipho's team starts on <em>what needs a person.</em></h1></div>
        <div class="scene" style="margin-top:{gap - 40}px">{sipho_scene(lt, SVB)}{bubble('"No payment callbacks today. Faults first."', lt - 1.8, 'right') if lt > 1.8 else ''}</div>'''
        bg = 'tint'
    else:
        body = f'''<div class="cap" style="padding-top:{260 if vert else 70}px;text-align:center"><img src="data:image/png;base64,{LOGO}" style="height:{220 if vert else 150}px;opacity:{ti}">
        <div {slide}><div class="k" style="margin-top:40px">Nexus for telcos, ISPs and enterprise teams</div>
        <h1 style="font-size:{76 if vert else 64}px">Answers straight from <em>your own systems.</em></h1>
        <div style="margin-top:44px"><div class="cta">Try it: WhatsApp 066 032 8929<small>havisnexus.havis.co.za/form/havis-signup</small></div></div></div></div>'''
        bg = 'white'
    fade = max(0.0, 1 - lt / 0.25) if name != 'night' else max(0.0, 1 - lt / 0.4)
    top = 150 if vert else 70
    return f'''<style>{CSS}{EXTRA}</style><div class="v s {bg}" style="width:{W}px;height:{H}px;padding-top:{top}px">{body}
      <div class="foot"><div></div><div>Nexus by Havis</div></div><div class="fade" style="opacity:{fade}"></div></div>'''


async def render(W, H, name, check=False):
    d = OUT / f'frames-{name}'
    shutil.rmtree(d, ignore_errors=True); d.mkdir()
    async with async_playwright() as p:
        b = await p.chromium.launch()
        pg = await b.new_page(viewport={'width': W, 'height': H})
        times = [2.2, 4.5, 7.4, 10.2, 11.8, 14.0, 16.4, 18.5] if check else [i / FPS for i in range(int(DUR * FPS))]
        for i, t in enumerate(times):
            await pg.set_content(frame(t, W, H))
            await pg.screenshot(path=str(d / f'{i:04d}.png'))
        await b.close()
    if check:
        return d
    out = OUT / f'storyline-video-{name}.mp4'
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-framerate', str(FPS), '-i', str(d / '%04d.png'),
                    '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '20', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', str(out)], check=True)
    shutil.rmtree(d)
    print(out)


if __name__ == '__main__':
    check = '--check' in sys.argv
    async def main():
        await asyncio.gather(render(1080, 1920, 'vertical', check), render(1080, 1080, 'square', check))
    asyncio.run(main())
