"""Render Havis social post images from a JSON spec.

Usage: python3 tools/render.py spec.json
Writes posts/<date>-<slug>-square.jpg (1080x1080, Instagram) and
posts/<date>-<slug>-landscape.jpg (1200x627, LinkedIn) and
posts/<date>-<slug>-story.jpg (1080x1920, Instagram story), and prints their paths.
The story keeps text clear of Instagram's top bar and reply box.

Spec fields:
  date      "2026-11-30"
  slug      "seven-languages"   (lower case, letters, digits, hyphens)
  kicker    short label above the headline
  headline  main line; wrap the highlighted words in *asterisks*
  body      one supporting sentence
  chips     up to 8 short tags
  bubbles   optional list of [side, text] chat bubbles, side "in" or "out"
  chat      optional, replaces bubbles with a realistic WhatsApp phone screen:
            {"name": "Fibre Support", "sub": "Nexus assistant · online",
             "messages": [{"side": "in"|"out", "text": "...", "time": "07:42",
                           "card": {"title": "...", "lines": ["..."], "button": "..."}}]}
            (card and button optional; at most 4 messages)
  story_skip optional int: drop this many leading chat messages in the story only
            (the story phone is shorter, so long chats get cut at the top)
  cta       optional footer: {"label": "Sign up:", "link": "havisnexus.havis.co.za/form/nexus-recruit-signup", "email": ""}
            (email "" hides it; default is the Nexus sign-up link and sales@havis.co.za)
  shortlist optional, instead of chat: a phone showing a Nexus Recruit shortlist email:
            {"from": "Acme Talent via Nexus Recruit", "subject": "...", "note": "30 CVs read · 4 shown",
             "rows": [{"name": "...", "score": 91, "fit": "Within range", "why": "...", "check": "..."}]}
"""
import html, json, re, subprocess, sys, tempfile
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
LOGO = ROOT / 'brand' / 'havis-logo.png'
FONTS = Path('/usr/share/fonts/opentype/inter')
NAVY, DEEP, BRIGHT, TINT, INK = '#073340', '#0A78A3', '#19AAD7', '#EAF6FB', '#1B2A33'
SIGNUP = 'havisnexus.havis.co.za/form/havis-signup'


def esc_head(s):
    s = html.escape(s)
    return re.sub(r'\*(.+?)\*', rf'<span style="color:{DEEP}">\1</span>', s)


def phone(chat, u):
    """WhatsApp-style phone screen; u = pixel unit (font base)."""
    msgs = []
    for m in chat.get('messages', [])[:4]:
        side = 'out' if m.get('side') == 'out' else 'in'
        card = ''
        if m.get('card'):
            c = m['card']
            rows = ''.join(f'<div class="cl">{html.escape(x)}</div>' for x in c.get('lines', []))
            btn = f'<div class="cb">{html.escape(c["button"])}</div>' if c.get('button') else ''
            card = f'<div class="card"><div class="ct">{html.escape(c.get("title", ""))}</div>{rows}{btn}</div>'
        tick = '<span class="tk">✓✓</span>' if side == 'in' else ''
        msgs.append(f'<div class="m {side}">{card}<div class="mt">{html.escape(m["text"])}</div>'
                    f'<div class="tm">{html.escape(m.get("time", ""))}{tick}</div></div>')
    name = html.escape(chat.get('name', 'Your business'))
    ini = ''.join(w[0] for w in chat.get('name', 'YB').split()[:2]).upper()
    sub = html.escape(chat.get('sub', 'Nexus assistant · online'))
    return f'''<div class="ph" style="--u:{u}px"><div class="scr">
<div class="bar"><span>9:41</span><span class="nt"></span><span>5G ▮▮▮</span></div>
<div class="hd"><span class="bk">‹</span><span class="av">{ini}</span><div><div class="nm">{name} <span class="vf">✔</span></div><div class="sb">{sub}</div></div></div>
<div class="body"><div class="day">Today</div>{''.join(msgs)}</div>
<div class="inp"><span>Message</span><span class="mic">●</span></div></div></div>'''


def phone_mail(sl, u):
    """Phone screen showing a Nexus Recruit shortlist email."""
    fitcls = {'within': 'fw', 'above': 'fa', 'below': 'fb'}
    rows = []
    for i, r in enumerate(sl.get('rows', [])[:4], 1):
        fc = fitcls.get(r.get('fit', '').split()[0].lower(), 'fw')
        chk = f'<div class="ck">Check: {html.escape(r["check"])}</div>' if r.get('check') else ''
        rows.append(f'''<div class="sr"><div class="sc">{int(r["score"])}<span>/100</span></div><div class="sd">
<div class="sn">{i}. {html.escape(r["name"])} <span class="fit {fc}">{html.escape(r.get("fit", ""))}</span></div>
<div class="sw">{html.escape(r.get("why", ""))}</div>{chk}</div></div>''')
    frm = html.escape(sl.get('from', 'Your company via Nexus Recruit'))
    ini = ''.join(w[0] for w in sl.get('from', 'NR').split()[:2]).upper()
    return f'''<div class="ph" style="--u:{u}px"><div class="scr ml">
<div class="bar"><span>9:41</span><span class="nt"></span><span>5G ▮▮▮</span></div>
<div class="hd"><span class="bk">‹</span><div><div class="nm">Inbox</div><div class="sb">1 new shortlist</div></div></div>
<div class="mh"><span class="av">{ini}</span><div><div class="mf">{frm}</div><div class="ms">{html.escape(sl.get("subject", ""))}</div></div></div>
<div class="mnote">{html.escape(sl.get("note", ""))}</div>
<div class="body mb">{''.join(rows)}</div>
<div class="inp"><span>Draft outreach ready</span><span class="mic">›</span></div></div></div>'''


PHONE_CSS = '''
.ph {{ background: #0b1418; border-radius: calc(var(--u)*3.2); padding: calc(var(--u)*0.55); box-shadow: 0 calc(var(--u)*1.6) calc(var(--u)*4) rgba(7,51,64,.35); display: flex; }}
.scr {{ flex: 1; background: #efe7de; border-radius: calc(var(--u)*2.7); overflow: hidden; display: flex; flex-direction: column; font-family: Inter, sans-serif; }}
.bar {{ display: flex; justify-content: space-between; align-items: center; padding: calc(var(--u)*0.7) calc(var(--u)*1.5) calc(var(--u)*0.3); font-size: calc(var(--u)*0.8); font-weight: 700; color: #fff; background: {NAVY}; }}
.nt {{ width: calc(var(--u)*5); height: calc(var(--u)*1.2); background: #0b1418; border-radius: 99px; }}
.hd {{ display: flex; align-items: center; gap: calc(var(--u)*0.7); background: {NAVY}; color: #fff; padding: calc(var(--u)*0.5) calc(var(--u)*1) calc(var(--u)*0.8); }}
.bk {{ font-size: calc(var(--u)*1.8); line-height: 1; color: {BRIGHT}; }}
.av {{ width: calc(var(--u)*2.4); height: calc(var(--u)*2.4); border-radius: 50%; background: {BRIGHT}; color: {NAVY}; display: grid; place-items: center; font-weight: 700; font-size: calc(var(--u)*0.95); flex: none; }}
.nm {{ font-weight: 700; font-size: calc(var(--u)*1.05); }}
.vf {{ color: {BRIGHT}; font-size: calc(var(--u)*0.8); }}
.sb {{ font-size: calc(var(--u)*0.78); color: #b9e6f5; margin-top: 2px; }}
.body {{ flex: 1; padding: calc(var(--u)*0.9); display: flex; flex-direction: column; justify-content: flex-end; gap: calc(var(--u)*0.6); overflow: hidden; background-image: radial-gradient(rgba(7,51,64,.06) 1px, transparent 1px); background-size: calc(var(--u)*1.2) calc(var(--u)*1.2); }}
.day {{ align-self: center; background: #fff; color: #5b6b73; font-size: calc(var(--u)*0.72); font-weight: 600; padding: calc(var(--u)*0.25) calc(var(--u)*0.8); border-radius: 8px; }}
.m {{ white-space: pre-line; max-width: 84%; padding: calc(var(--u)*0.55) calc(var(--u)*0.8) calc(var(--u)*0.4); border-radius: calc(var(--u)*0.8); font-size: calc(var(--u)*0.98); line-height: 1.32; color: #111b21; box-shadow: 0 1px 1px rgba(0,0,0,.08); }}
.m.out {{ align-self: flex-start; background: #fff; border-top-left-radius: 3px; }}
.m.in {{ align-self: flex-end; background: #d9fdd3; border-top-right-radius: 3px; }}
.tm {{ text-align: right; font-size: calc(var(--u)*0.66); color: #667781; margin-top: 3px; }}
.tk {{ color: #53bdeb; margin-left: 4px; letter-spacing: -2px; }}
.card {{ background: {TINT}; border-left: calc(var(--u)*0.25) solid {DEEP}; border-radius: calc(var(--u)*0.5); padding: calc(var(--u)*0.5) calc(var(--u)*0.7); margin-bottom: calc(var(--u)*0.45); }}
.ct {{ font-weight: 700; color: {NAVY}; font-size: calc(var(--u)*0.95); }}
.cl {{ font-size: calc(var(--u)*0.82); color: #3b4a52; margin-top: 2px; }}
.cb {{ margin-top: calc(var(--u)*0.5); text-align: center; background: {DEEP}; color: #fff; font-weight: 700; border-radius: calc(var(--u)*0.5); padding: calc(var(--u)*0.4); font-size: calc(var(--u)*0.88); }}
.inp {{ display: flex; justify-content: space-between; align-items: center; margin: calc(var(--u)*0.6); background: #fff; border-radius: 99px; padding: calc(var(--u)*0.55) calc(var(--u)*1); color: #8696a0; font-size: calc(var(--u)*0.9); }}
.mic {{ color: {DEEP}; }}
.scr.ml {{ background: #fff; }}
.mh {{ display: flex; gap: calc(var(--u)*0.7); align-items: center; padding: calc(var(--u)*0.8) calc(var(--u)*1); border-bottom: 1px solid #e3e8eb; }}
.mh .av {{ background: {DEEP}; color: #fff; }}
.mf {{ font-weight: 700; font-size: calc(var(--u)*0.9); color: {NAVY}; }}
.ms {{ font-size: calc(var(--u)*0.85); color: #3b4a52; margin-top: 2px; }}
.mnote {{ font-size: calc(var(--u)*0.72); color: #667781; padding: calc(var(--u)*0.5) calc(var(--u)*1) 0; font-weight: 600; letter-spacing: .5px; text-transform: uppercase; }}
.body.mb {{ background: #fff; background-image: none; justify-content: flex-start; }}
.sr {{ display: flex; gap: calc(var(--u)*0.7); border: 1px solid #e3e8eb; border-radius: calc(var(--u)*0.7); padding: calc(var(--u)*0.6); }}
.sc {{ flex: none; width: calc(var(--u)*3); height: calc(var(--u)*3); border-radius: 50%; background: {TINT}; border: calc(var(--u)*0.18) solid {DEEP}; color: {NAVY}; font-weight: 700; font-size: calc(var(--u)*1.05); display: flex; flex-direction: column; align-items: center; justify-content: center; line-height: 1; }}
.sc span {{ font-size: calc(var(--u)*0.5); color: #667781; font-weight: 600; }}
.sd {{ min-width: 0; }}
.sn {{ font-weight: 700; font-size: calc(var(--u)*0.92); color: #111b21; }}
.fit {{ font-size: calc(var(--u)*0.62); font-weight: 700; padding: 2px calc(var(--u)*0.4); border-radius: 99px; margin-left: 4px; white-space: nowrap; }}
.fw {{ background: #dff5e3; color: #1e7a3a; }} .fa {{ background: #fdecd6; color: #a35a00; }} .fb {{ background: {TINT}; color: {DEEP}; }}
.sw {{ font-size: calc(var(--u)*0.78); color: #3b4a52; margin-top: 3px; line-height: 1.3; }}
.ck {{ font-size: calc(var(--u)*0.72); color: {DEEP}; margin-top: 3px; font-weight: 600; }}
'''


def pro_page(spec, w, h, mode):
    """Layout with a realistic phone screen. mode: square | landscape | story."""
    chips = ''.join(f'<span class="chip">{html.escape(c)}</span>' for c in spec.get('chips', [])[:6])
    body = f'<p class="body">{html.escape(spec["body"])}</p>' if spec.get('body') else ''
    mk = (lambda u: phone(spec['chat'], u)) if spec.get('chat') else (lambda u: phone_mail(spec['shortlist'], u))
    top = f'<div class="top"><img src="file://{LOGO}"><span class="kick">{html.escape(spec["kicker"])}</span></div>'
    head = f'<h1>{esc_head(spec["headline"])}</h1>'
    if mode == 'story' and spec.get('chat') and spec.get('story_skip'):
        chat = dict(spec['chat'], messages=spec['chat']['messages'][int(spec['story_skip']):])
        mk = lambda u: phone(chat, u)
    if mode == 'story':
        u, h1, bs, lg, kk, cs = 24, 82, 30, 110, 22, 23
        main = f'''{top}{head}{body if len(spec.get("body", "")) < 110 else ""}<div class="pw" style="height:800px;width:560px;align-self:center">{mk(u)}</div><div class="chips">{chips}</div>'''
        mpad = '170px 72px 40px'
    elif mode == 'square':
        u, h1, bs, lg, kk, cs = 19.5, 64, 26, 110, 18, 19
        main = f'''<div class="row"><div class="col">{top}<div>{head}{body}</div><div class="chips">{chips}</div></div>
<div class="pw" style="width:430px">{mk(u)}</div></div>'''
        mpad = '48px 56px 40px'
    else:
        u, h1, bs, lg, kk, cs = 12, 44, 18, 66, 13, 13
        main = f'''<div class="row"><div class="col">{top}<div>{head}{body}</div><div class="chips">{chips}</div></div>
<div class="pw" style="width:290px">{mk(u)}</div></div>'''
        mpad = '30px 44px 24px'
    story = mode == 'story'
    return f'''<!doctype html><html><head><meta charset="utf-8"><style>
@font-face {{ font-family: Inter; font-weight: 500; src: url('file://{FONTS}/Inter-Medium.otf'); }}
@font-face {{ font-family: Inter; font-weight: 600; src: url('file://{FONTS}/Inter-SemiBold.otf'); }}
@font-face {{ font-family: Inter; font-weight: 700; src: url('file://{FONTS}/Inter-Bold.otf'); }}
@font-face {{ font-family: Display; font-weight: 700; src: url('file://{FONTS}/InterDisplay-Bold.otf'); }}
* {{ box-sizing: border-box; margin: 0; }}
html, body {{ width: {w}px; height: {h}px; overflow: hidden; }}
.wrap {{ width: {w}px; height: {h}px; display: flex; flex-direction: column; font-family: Inter, sans-serif; color: {NAVY};
  background: radial-gradient(circle at 85% 20%, {TINT} 0, #fff 55%); }}
.main {{ flex: 1; min-height: 0; overflow: hidden; padding: {mpad}; display: flex; flex-direction: column; justify-content: space-between; gap: {20 if mode == 'story' else 28}px; }}
.row {{ display: flex; gap: {48 if mode == 'square' else 36}px; height: 100%; align-items: stretch; }}
.col {{ flex: 1; display: flex; flex-direction: column; justify-content: space-between; gap: 18px; min-width: 0; }}
.pw {{ display: flex; flex: none; }}
.pw .ph {{ flex: 1; }}
.top {{ display: flex; align-items: center; gap: 18px; {'justify-content: space-between;' if story else 'flex-direction: column; align-items: flex-start;'} }}
.top img {{ height: {lg}px; }}
.kick {{ font-size: {kk}px; font-weight: 700; letter-spacing: 2px; text-transform: uppercase; color: {DEEP}; }}
h1 {{ font-family: Display, Inter, sans-serif; font-size: {h1}px; line-height: 1.04; letter-spacing: -1px; }}
.body {{ font-size: {bs}px; line-height: 1.38; color: {INK}; font-weight: 500; margin-top: {bs * 0.7}px; }}
.chips {{ display: flex; flex-wrap: wrap; gap: 10px; {'justify-content: center;' if story else ''} }}
.chip {{ border: 2px solid {BRIGHT}; border-radius: 999px; padding: {cs * 0.4}px {cs * 0.85}px; font-size: {cs}px; font-weight: 600; background: #fff; }}
.foot {{ flex: none; background: {NAVY}; color: #fff; padding: {'26px 72px 230px' if story else ('24px 56px' if mode == 'square' else '14px 44px')}; display: flex; {'flex-direction: column; gap: 10px;' if story else 'justify-content: space-between; align-items: center; gap: 20px;'} }}
.foot .u {{ font-weight: 700; font-size: {30 if story else (24 if mode == 'square' else 17)}px; white-space: nowrap; }}
.foot .u span {{ color: {BRIGHT}; }}
.foot .e {{ font-weight: 600; font-size: {28 if story else (22 if mode == 'square' else 16)}px; white-space: nowrap; }}
{PHONE_CSS.format(NAVY=NAVY, BRIGHT=BRIGHT, TINT=TINT, DEEP=DEEP)}
</style></head><body><div class="wrap"><div class="main">{main}</div>
{foot(spec)}</div></body></html>'''


def foot(spec):
    c = spec.get('cta') or {}
    label, link = html.escape(c.get('label', 'Get started:')), html.escape(c.get('link', SIGNUP))
    email = c.get('email', 'sales@havis.co.za')
    e = f'<span class="e">{html.escape(email)}</span>' if email else ''
    return f'<div class="foot"><span class="u"><span>{label}</span> {link}</span>{e}</div>'


def page(spec, w, h, square, story=False):
    if spec.get('chat') or spec.get('shortlist'):
        return pro_page(spec, w, h, 'story' if story else ('square' if square else 'landscape'))
    k = 1.0 if square else 0.62
    chips = ''.join(f'<span class="chip">{html.escape(c)}</span>' for c in spec.get('chips', [])[:8])
    bubbles = ''.join(
        f'<div class="b {"out" if side == "out" else "in"}">{html.escape(t)}</div>'
        for side, t in spec.get('bubbles', [])[:3])
    body = f'<p class="body">{html.escape(spec["body"])}</p>' if spec.get('body') else ''
    if square:
        main = f'''<div class="top"><img src="file://{LOGO}"><span class="kick">{html.escape(spec["kicker"])}</span></div>
<h1>{esc_head(spec["headline"])}</h1>{body}
{f'<div class="chat">{bubbles}</div>' if bubbles else ''}
<div class="chips">{chips}</div>'''
    else:
        side = f'<div class="panel">{bubbles}</div>' if bubbles else ''
        main = f'''<div class="row"><div class="col">
<div class="top"><img src="file://{LOGO}"><span class="kick">{html.escape(spec["kicker"])}</span></div>
<h1>{esc_head(spec["headline"])}</h1>{body}<div class="chips">{chips}</div></div>{side}</div>'''
    return f'''<!doctype html><html><head><meta charset="utf-8"><style>
@font-face {{ font-family: Inter; font-weight: 500; src: url('file://{FONTS}/Inter-Medium.otf'); }}
@font-face {{ font-family: Inter; font-weight: 600; src: url('file://{FONTS}/Inter-SemiBold.otf'); }}
@font-face {{ font-family: Inter; font-weight: 700; src: url('file://{FONTS}/Inter-Bold.otf'); }}
@font-face {{ font-family: Display; font-weight: 700; src: url('file://{FONTS}/InterDisplay-Bold.otf'); }}
* {{ box-sizing: border-box; margin: 0; }}
html, body {{ width: {w}px; height: {h}px; overflow: hidden; background: #fff; }}
.wrap {{ width: {w}px; height: {h}px; display: flex; flex-direction: column; font-family: Inter, sans-serif; color: {NAVY}; }}
.main {{ flex: 1; min-height: 0; overflow: hidden; padding: {(230 if story else 60*k)}px {72*k}px {(80 if story else 36*k)}px; display: flex; flex-direction: column; justify-content: {'space-evenly' if story else 'space-between'}; gap: {22*k}px; }}
.row {{ display: flex; gap: 40px; height: 100%; }}
.col {{ flex: 1.3; display: flex; flex-direction: column; justify-content: space-between; gap: 14px; }}
.panel {{ flex: 1; background: {TINT}; border-radius: 24px; padding: 28px; display: flex; flex-direction: column; justify-content: center; gap: 14px; }}
.top {{ display: flex; align-items: center; justify-content: space-between; gap: 20px; }}
.top img {{ height: {140 if square else 72}px; }}
.kick {{ font-size: {22*k + (4 if not square else 0)}px; font-weight: 700; letter-spacing: 2px; text-transform: uppercase; color: {DEEP}; text-align: right; }}
h1 {{ font-family: Display, Inter, sans-serif; font-size: {(96 if story else 84) if square else 46}px; line-height: 1.05; letter-spacing: -1px; }}
.body {{ font-size: {32 if square else 20}px; line-height: 1.35; color: {INK}; font-weight: 500; }}
.chat {{ display: flex; flex-direction: column; gap: 14px; }}
.b {{ font-size: {32*k if square else 22}px; font-weight: 500; padding: {18*k if square else 14}px {28*k if square else 20}px; border-radius: 26px; max-width: 82%; }}
.b.in {{ align-self: flex-start; background: {TINT if square else '#fff'}; border-bottom-left-radius: 6px; }}
.b.out {{ align-self: flex-end; background: {NAVY}; color: #fff; border-bottom-right-radius: 6px; }}
.chips {{ display: flex; flex-wrap: wrap; gap: {12*k}px; }}
.chip {{ border: 2px solid {BRIGHT}; border-radius: 999px; padding: {10 if square else 6}px {20 if square else 13}px; font-size: {24 if square else 15}px; font-weight: 600; }}
.foot {{ flex: none; background: {NAVY}; color: #fff; padding: {28 if square else 16}px {72 if square else 48}px {(260 if story else (28 if square else 16))}px; display: flex; {'flex-direction: column; align-items: flex-start; gap: 12px;' if story else 'justify-content: space-between; align-items: center; gap: 20px;'} }}
.foot .u {{ font-weight: 700; font-size: {(30 if story else 25) if square else 18}px; white-space: nowrap; }}
.foot .u span {{ color: {BRIGHT}; }}
.foot .e {{ font-weight: 600; font-size: {(28 if story else 23) if square else 17}px; white-space: nowrap; }}
</style></head><body><div class="wrap"><div class="main">{main}</div>
<div class="foot"><span class="u"><span>Get started:</span> {SIGNUP}</span><span class="e">sales@havis.co.za</span></div></div></body></html>'''


def shoot(doc, w, h, out):
    with tempfile.TemporaryDirectory() as td:
        src = Path(td) / 'p.html'; png = Path(td) / 'p.png'
        src.write_text(doc, encoding='utf-8')
        subprocess.run(['google-chrome', '--headless=new', '--no-sandbox', '--disable-gpu', '--hide-scrollbars',
                        '--allow-file-access-from-files', f'--window-size={w},{h}', f'--screenshot={png}', src.as_uri()],
                       check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        Image.open(png).convert('RGB').resize((w, h)).save(out, 'JPEG', quality=92)


def main():
    spec = json.loads(Path(sys.argv[1]).read_text(encoding='utf-8'))
    assert re.fullmatch(r'[a-z0-9-]+', spec['slug']), 'slug: lower case, digits, hyphens only'
    out = ROOT / 'posts'; out.mkdir(exist_ok=True)
    base = f"{spec['date']}-{spec['slug']}"
    sq, ls, st = out / f'{base}-square.jpg', out / f'{base}-landscape.jpg', out / f'{base}-story.jpg'
    shoot(page(spec, 1080, 1080, True), 1080, 1080, sq)
    shoot(page(spec, 1200, 627, False), 1200, 627, ls)
    shoot(page(spec, 1080, 1920, True, story=True), 1080, 1920, st)
    for f in (sq, ls, st): print(f.relative_to(ROOT))


if __name__ == '__main__':
    main()
