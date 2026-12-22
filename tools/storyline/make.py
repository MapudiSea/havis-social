"""Storyline samples: illustrated people + WhatsApp chat, Havis brand."""
import base64, asyncio
from pathlib import Path
from playwright.async_api import async_playwright

OUT = Path(__file__).parent
LOGO = base64.b64encode(Path('/home/claude/havis-social/brand/havis-logo.png').read_bytes()).decode()
NAVY, BLUE, CYAN, TINT, INK = '#073340', '#0A78A3', '#19AAD7', '#EAF6FB', '#1B2A33'


def person(skin, shade, hair, hair_style, shirt, shirt2, extra=''):
    """Head-and-shoulders figure in a 400x420 box."""
    h = {
        'puff': f'<ellipse cx="200" cy="108" rx="92" ry="74" fill="{hair}"/>'
                f'<circle cx="128" cy="140" r="34" fill="{hair}"/><circle cx="272" cy="140" r="34" fill="{hair}"/>'
                f'<circle cx="150" cy="80" r="38" fill="{hair}"/><circle cx="250" cy="80" r="38" fill="{hair}"/>'
                f'<circle cx="200" cy="66" r="40" fill="{hair}"/>',
        'short': f'<path d="M136 160 C130 92 170 72 202 72 C240 72 272 92 266 160 C258 128 240 112 202 112 C166 112 146 128 136 160Z" fill="{hair}"/>',
        'bun': f'<circle cx="200" cy="52" r="34" fill="{hair}"/>'
               f'<path d="M134 168 C126 96 166 78 200 78 C236 78 276 96 268 168 C262 120 236 104 200 104 C166 104 142 120 134 168Z" fill="{hair}"/>',
    }[hair_style]
    back, front = (h, f'<path d="M138 150 C138 96 170 84 200 84 C232 84 262 96 262 150 C250 120 226 110 200 112 C174 110 150 120 138 150Z" fill="{hair}"/>') if hair_style == 'puff' else ('', h)
    beard = ''
    return f'''
  <path d="M60 420 C60 318 128 284 200 284 C272 284 340 318 340 420Z" fill="{shirt}"/>
  <path d="M160 288 L200 330 L240 288 C228 284 172 284 160 288Z" fill="{shirt2}"/>
  <rect x="176" y="222" width="48" height="74" rx="20" fill="{shade}"/>
  <ellipse cx="138" cy="178" rx="13" ry="18" fill="{shade}"/>
  <ellipse cx="262" cy="178" rx="13" ry="18" fill="{shade}"/>
  {back}
  <ellipse cx="200" cy="168" rx="64" ry="78" fill="{skin}"/>
  {front}
  <path d="M168 150 q12 -8 24 0" stroke="#2a1a12" stroke-width="5" fill="none" stroke-linecap="round"/>
  <path d="M208 150 q12 -8 24 0" stroke="#2a1a12" stroke-width="5" fill="none" stroke-linecap="round"/>
  <ellipse cx="180" cy="170" rx="6.5" ry="8" fill="#1d1410"/>
  <ellipse cx="220" cy="170" rx="6.5" ry="8" fill="#1d1410"/>
  <circle cx="182" cy="167" r="2" fill="#fff"/><circle cx="222" cy="167" r="2" fill="#fff"/>
  <path d="M200 176 q-8 20 2 24" stroke="{shade}" stroke-width="5" fill="none" stroke-linecap="round"/>
  <path d="M182 212 q18 14 36 0" stroke="#7a3328" stroke-width="5" fill="none" stroke-linecap="round"/>
  <ellipse cx="160" cy="200" rx="12" ry="7" fill="#e07a6a" opacity=".25"/>
  <ellipse cx="240" cy="200" rx="12" ry="7" fill="#e07a6a" opacity=".25"/>
  {beard}{extra}'''


LERATO = dict(skin='#8d5a3b', shade='#7a4a2f', hair='#1b120e', hair_style='puff', shirt='#d9894a', shirt2='#c47538')
SIPHO = dict(skin='#5e3a26', shade='#4f2f1e', hair='#120c09', hair_style='short', shirt='#ffffff', shirt2='#dfe9ee')

PHONE_HAND = '''
  <path d="M300 420 C300 380 290 350 262 330 L250 318" stroke="{skin}" stroke-width="46" fill="none" stroke-linecap="round"/>
  <g transform="rotate(-12 262 290)"><rect x="226" y="226" width="76" height="132" rx="14" fill="#0b1418"/>
  <rect x="232" y="234" width="64" height="116" rx="9" fill="{glow}"/></g>
  <ellipse cx="262" cy="318" rx="30" ry="24" fill="{skin}"/>'''

HEADSET = '''
  <path d="M132 160 C132 70 268 70 268 160" stroke="#16323c" stroke-width="12" fill="none"/>
  <rect x="120" y="150" width="26" height="46" rx="10" fill="#16323c"/>
  <rect x="254" y="150" width="26" height="46" rx="10" fill="#16323c"/>
  <path d="M134 194 C140 230 160 232 182 226" stroke="#16323c" stroke-width="6" fill="none" stroke-linecap="round"/>
  <circle cx="184" cy="225" r="7" fill="#16323c"/>'''


def night_scene(vb="0 0 1000 560"):
    p = person(**LERATO, extra=PHONE_HAND.format(skin=LERATO['skin'], glow='#bfeaf7'))
    return f'''<svg viewBox="{vb}" xmlns="http://www.w3.org/2000/svg">
  <defs><radialGradient id="lamp" cx="0.2" cy="0.3" r="0.6"><stop offset="0" stop-color="#f6c66b" stop-opacity=".45"/><stop offset="1" stop-color="#f6c66b" stop-opacity="0"/></radialGradient>
  <radialGradient id="pg" cx="0.5" cy="0.5" r="0.5"><stop offset="0" stop-color="#bfeaf7" stop-opacity=".5"/><stop offset="1" stop-color="#bfeaf7" stop-opacity="0"/></radialGradient></defs>
  <rect width="1000" height="560" fill="#0b3d4c"/>
  <rect x="640" y="40" width="300" height="260" rx="10" fill="#06222b" stroke="#2c6475" stroke-width="10"/>
  <line x1="790" y1="40" x2="790" y2="300" stroke="#2c6475" stroke-width="8"/>
  <circle cx="870" cy="110" r="34" fill="#f3efd8"/><circle cx="884" cy="100" r="30" fill="#06222b"/>
  <circle cx="700" cy="90" r="3" fill="#fff"/><circle cx="740" cy="160" r="2.5" fill="#fff"/><circle cx="840" cy="210" r="2.5" fill="#fff"/><circle cx="900" cy="250" r="2" fill="#fff"/>
  <rect width="1000" height="560" fill="url(#lamp)"/>
  <rect x="110" y="120" width="12" height="300" fill="#2c6475"/><path d="M60 120 L172 120 L150 50 L82 50Z" fill="#f6c66b"/>
  <rect x="200" y="330" width="640" height="200" rx="40" fill="{BLUE}"/>
  <rect x="180" y="300" width="80" height="240" rx="36" fill="#0d6a90"/><rect x="780" y="300" width="80" height="240" rx="36" fill="#0d6a90"/>
  <rect x="0" y="520" width="1000" height="40" fill="#062c37"/>
  <ellipse cx="560" cy="300" rx="160" ry="160" fill="url(#pg)"/>
  <g transform="translate(330 120) scale(1)">{p}</g>
</svg>'''


def office_scene(vb="0 0 1000 560"):
    p = person(**SIPHO, extra=HEADSET)
    rows = ''.join(f'<rect x="676" y="{120+i*44}" width="200" height="30" rx="6" fill="{c}"/>'
                   f'<circle cx="696" cy="{135+i*44}" r="8" fill="{d}"/>'
                   for i, (c, d) in enumerate([('#eaf6fb', '#2bb673'), ('#eaf6fb', '#2bb673'), ('#eaf6fb', '#2bb673'), ('#fff4dc', '#f0a830')]))
    return f'''<svg viewBox="{vb}" xmlns="http://www.w3.org/2000/svg">
  <rect width="1000" height="560" fill="#dff1f8"/>
  <rect x="60" y="40" width="260" height="220" rx="10" fill="#bfe6f4" stroke="#fff" stroke-width="10"/>
  <circle cx="250" cy="100" r="34" fill="#ffd36b"/>
  <path d="M60 220 Q130 170 200 210 T320 200 L320 260 L60 260Z" fill="#9fd3e6"/>
  <rect x="640" y="70" width="270" height="230" rx="16" fill="{NAVY}"/>
  <rect x="656" y="86" width="238" height="198" rx="8" fill="#fff"/>
  <rect x="676" y="98" width="120" height="12" rx="6" fill="{BLUE}"/>
  {rows}
  <rect x="760" y="300" width="30" height="50" fill="{NAVY}"/><rect x="720" y="345" width="110" height="14" rx="7" fill="{NAVY}"/>
  <rect x="0" y="380" width="1000" height="180" fill="#b97a4a"/><rect x="0" y="380" width="1000" height="18" fill="#cf9161"/>
  <rect x="160" y="320" width="56" height="64" rx="10" fill="#fff"/><path d="M216 336 q24 0 24 18 q0 18 -24 18" stroke="#fff" stroke-width="9" fill="none"/>
  <path d="M176 300 q8 -14 0 -26 M196 300 q8 -14 0 -26" stroke="#9ab" stroke-width="5" fill="none" stroke-linecap="round"/>
  <g transform="translate(320 80) scale(0.98)">{p}</g>
  <rect x="300" y="400" width="420" height="22" rx="8" fill="#0b1418"/><rect x="380" y="380" width="260" height="24" rx="6" fill="#26363d"/>
</svg>'''


def phone(msgs, u=1.0, title='Marula Connect Accounts'):
    parts = []
    for m in msgs:
        side, text, time = m['side'], m['text'], m['time']
        card = ''
        if m.get('card'):
            c = m['card']
            card = (f'<div class="card"><b>{c["title"]}</b>' + ''.join(f'<div>{l}</div>' for l in c['lines'])
                    + (f'<div class="btn">{c["button"]}</div>' if c.get('button') else '') + '</div>')
        tick = ' <span class="tk">✓✓</span>' if side == 'in' else ''
        parts.append(f'<div class="msg {side}">{card}<div>{text}</div><div class="tm">{time}{tick}</div></div>')
    return f'''<div class="ph" style="--u:{u}"><div class="scr">
  <div class="bar"><span class="bk">‹</span><span class="av">MC</span><div><div class="nm">{title}</div><div class="sb">Nexus assistant · online</div></div></div>
  <div class="body">{''.join(parts)}</div>
  <div class="inp">Message</div></div></div>'''


CSS = f'''
* {{ box-sizing: border-box; margin: 0; }}
body {{ font-family: Inter, sans-serif; }}
.s {{ width: 1080px; height: 1080px; position: relative; overflow: hidden; display: flex; flex-direction: column; }}
.navy {{ background: {NAVY}; color: #fff; }} .tint {{ background: {TINT}; color: {NAVY}; }} .blue {{ background: {BLUE}; color: #fff; }} .white {{ background: #fff; color: {NAVY}; }}
.top {{ padding: 72px 80px 0; }}
.k {{ font-size: 24px; font-weight: 700; letter-spacing: .14em; text-transform: uppercase; color: {CYAN}; }}
.tint .k, .white .k {{ color: {BLUE}; }}
h1 {{ font-size: 68px; line-height: 1.06; font-weight: 800; letter-spacing: -.02em; margin-top: 22px; }}
h1 em {{ font-style: normal; color: {CYAN}; }} .tint h1 em, .white h1 em {{ color: {BLUE}; }}
p.sub {{ font-size: 32px; line-height: 1.35; margin-top: 22px; opacity: .9; max-width: 900px; }}
.art {{ flex: 1; display: flex; align-items: flex-end; justify-content: center; }}
.art svg {{ width: 100%; display: block; }}
.foot {{ position: absolute; left: 80px; right: 80px; bottom: 44px; display: flex; justify-content: space-between; align-items: center; font-size: 22px; font-weight: 600; }}
.dots span {{ display: inline-block; width: 14px; height: 14px; border-radius: 50%; background: currentColor; opacity: .3; margin-right: 10px; }}
.dots span.on {{ opacity: 1; }}
.clock {{ position: absolute; right: 80px; top: 64px; font-size: 40px; font-weight: 800; background: rgba(255,255,255,.12); padding: 10px 22px; border-radius: 16px; }}
.tint .clock, .white .clock {{ background: #fff; color: {NAVY}; box-shadow: 0 6px 20px rgba(7,51,64,.12); }}
.ph {{ width: calc(560px*var(--u)); background: #0b1418; border-radius: calc(56px*var(--u)); padding: calc(12px*var(--u)); box-shadow: 0 30px 70px rgba(7,51,64,.35); }}
.scr {{ background: #efe7de; border-radius: calc(46px*var(--u)); overflow: hidden; display: flex; flex-direction: column; height: calc(600px*var(--u)); }}
.bar {{ background: {NAVY}; color: #fff; display: flex; gap: calc(14px*var(--u)); align-items: center; padding: calc(30px*var(--u)) calc(24px*var(--u)) calc(18px*var(--u)); }}
.bk {{ font-size: calc(40px*var(--u)); color: {CYAN}; line-height: 1; }}
.av {{ width: calc(52px*var(--u)); height: calc(52px*var(--u)); border-radius: 50%; background: {CYAN}; color: {NAVY}; display: grid; place-items: center; font-weight: 800; font-size: calc(20px*var(--u)); }}
.nm {{ font-weight: 700; font-size: calc(23px*var(--u)); }} .sb {{ font-size: calc(17px*var(--u)); color: #b9e6f5; }}
.body {{ flex: 1; display: flex; flex-direction: column; justify-content: flex-end; gap: calc(12px*var(--u)); padding: calc(18px*var(--u)); color: {INK}; }}
.msg {{ max-width: 82%; padding: calc(12px*var(--u)) calc(16px*var(--u)) calc(8px*var(--u)); border-radius: calc(18px*var(--u)); font-size: calc(23px*var(--u)); line-height: 1.32; background: #fff; box-shadow: 0 1px 1px rgba(0,0,0,.08); }}
.msg.in {{ align-self: flex-end; background: #d9fdd3; }} .msg.out {{ align-self: flex-start; }}
.tm {{ font-size: calc(15px*var(--u)); color: #7b8a90; text-align: right; margin-top: calc(4px*var(--u)); }} .tk {{ color: #34b7f1; }}
.card {{ background: {TINT}; border-left: calc(6px*var(--u)) solid {BLUE}; border-radius: calc(10px*var(--u)); padding: calc(10px*var(--u)) calc(14px*var(--u)); margin-bottom: calc(10px*var(--u)); font-size: calc(20px*var(--u)); color: {NAVY}; }}
.btn {{ margin-top: calc(10px*var(--u)); background: {BLUE}; color: #fff; text-align: center; border-radius: calc(8px*var(--u)); padding: calc(8px*var(--u)); font-weight: 700; }}
.inp {{ margin: 0 calc(16px*var(--u)) calc(18px*var(--u)); background: #fff; border-radius: calc(30px*var(--u)); padding: calc(14px*var(--u)) calc(22px*var(--u)); color: #9aa; font-size: calc(19px*var(--u)); }}
.logo {{ height: 150px; }}
.cta {{ background: {NAVY}; color: #fff; border-radius: 22px; padding: 26px 34px; font-size: 30px; font-weight: 700; display: inline-block; }}
.cta small {{ display: block; font-size: 24px; color: {CYAN}; font-weight: 600; margin-top: 6px; }}
'''

MSG1 = {'side': 'in', 'text': 'Hi. Is my December payment in?', 'time': '21:14'}
MSG2 = {'side': 'out', 'text': 'Hi Lerato. I checked our billing system. Your December payment is in.', 'time': '21:14',
        'card': {'title': 'Account MC-77214', 'lines': ['Invoice INV-30418: paid'], 'button': 'View itemised invoice'}}
MSG3 = {'side': 'in', 'text': 'Dankie! Send the receipt please.', 'time': '21:15'}
MSG4 = {'side': 'out', 'text': 'Done. Receipt RC-30871 is in this chat.', 'time': '21:15'}


def foot(i, n=5, light=False):
    dots = ''.join(f'<span class="{"on" if k == i else ""}"></span>' for k in range(n))
    return f'<div class="foot"><div class="dots">{dots}</div><div>Nexus by Havis</div></div>'


SLIDES = [
    ('navy', f'''<div class="clock">21:14</div><div class="top"><div class="k">A Nexus story</div>
      <h1>Lerato has one question <em>after hours.</em></h1>
      <p class="sub">"Did my December payment go through?" The call centre closed hours ago.</p></div>
      <div class="art">{night_scene()}</div>{foot(0)}'''),
    ('tint', f'''<div class="clock">21:14</div><div class="top"><div class="k">So she asks on WhatsApp</div>
      <h1>Nexus checks <em>her own account.</em></h1></div>
      <div class="art" style="align-items:center;padding-bottom:70px">{phone([MSG1, MSG2], u=1.0)}</div>{foot(1)}'''),
    ('white', f'''<div class="clock">21:15</div><div class="top"><div class="k">Linked to the billing system</div>
      <h1>Answer, invoice and receipt. <em>One minute.</em></h1></div>
      <div class="art" style="align-items:center;padding-bottom:70px">{phone([MSG2, MSG3, MSG4], u=1.0)}</div>{foot(2)}'''),
    ('tint', f'''<div class="clock">08:00</div><div class="top"><div class="k">Next morning</div>
      <h1>Sipho's team starts on <em>what needs a person.</em></h1>
      <p class="sub">No callback list of payment questions. Nexus answered them from the account.</p></div>
      <div class="art">{office_scene()}</div>{foot(3)}'''),
    ('white', f'''<div class="top" style="padding-top:120px"><img class="logo" src="data:image/png;base64,{LOGO}">
      <div class="k" style="margin-top:56px">Nexus for telcos, ISPs and enterprise teams</div>
      <h1>Answers straight from <em>your own systems.</em></h1>
      <p class="sub">Nexus links to your billing, CRM or network systems and answers customers on your WhatsApp number, 24/7.</p>
      <div style="margin-top:44px"><div class="cta">Try it: WhatsApp 066 032 8929<small>havisnexus.havis.co.za/form/havis-signup</small></div></div></div>{foot(4)}'''),
]


def strip():
    small = phone([MSG1, MSG2], u=0.58)
    return f'''<div style="width:1200px;height:627px;background:{NAVY};color:#fff;font-family:Inter;position:relative;overflow:hidden">
  <div style="padding:34px 44px 0;display:flex;justify-content:space-between;align-items:flex-end">
    <div><div class="k" style="font-size:16px">A Nexus story</div>
    <div style="font-size:40px;font-weight:800;letter-spacing:-.02em;margin-top:8px">One question. Answered from <span style="color:{CYAN}">your own systems.</span></div></div></div>
  <div style="display:flex;gap:20px;padding:24px 44px 0">
    {''.join(f'<div style="flex:1;background:{bg};border-radius:22px;overflow:hidden;height:420px;position:relative;display:flex;flex-direction:column">'
             f'<div style="padding:16px 20px 0;color:{fg};font-size:17px;font-weight:700"><span style="background:{CYAN};color:{NAVY};border-radius:8px;padding:3px 10px;margin-right:8px">{t}</span>{cap}</div>'
             f'<div style="flex:1;display:flex;align-items:{al};justify-content:center;overflow:hidden">{art}</div></div>'
             for bg, fg, t, cap, art, al in [
                 ('#0b3d4c', '#fff', '21:14', 'Lerato asks if her payment is in', f'<div style="width:100%">{night_scene("260 60 600 500")}</div>', 'flex-end'),
                 (TINT, NAVY, '21:14', 'Nexus checks the billing system', f'<div style="transform:translateY(12px)">{small}</div>', 'center'),
                 ('#dff1f8', NAVY, '08:00', "Sipho's team skips the callbacks", f'<div style="width:100%">{office_scene("160 40 760 520")}</div>', 'flex-end')])}
  </div>
  <div style="position:absolute;left:44px;right:44px;bottom:22px;display:flex;justify-content:space-between;font-size:17px;font-weight:600;color:#b9e6f5">
    <span>For telcos, ISPs and enterprise teams</span><span>havisnexus.havis.co.za/form/havis-signup</span></div>
</div>'''


async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        pg = await b.new_page(viewport={'width': 1080, 'height': 1080})
        for i, (cls, inner) in enumerate(SLIDES, 1):
            await pg.set_content(f'<style>{CSS}</style><div class="s {cls}">{inner}</div>')
            await pg.wait_for_timeout(150)
            await pg.screenshot(path=str(OUT / f'storyline-carousel-{i}.jpg'), type='jpeg', quality=90)
        await pg.set_viewport_size({'width': 1200, 'height': 627})
        await pg.set_content(f'<style>{CSS}</style>{strip()}')
        await pg.wait_for_timeout(150)
        await pg.screenshot(path=str(OUT / 'storyline-linkedin-strip.jpg'), type='jpeg', quality=90)
        await b.close()

if __name__ == "__main__":
    asyncio.run(main())
