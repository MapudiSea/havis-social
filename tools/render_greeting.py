"""Render a classy Havis seasonal greeting card (no chat, no product pitch).

Usage: python3 tools/render_greeting.py spec.json
Spec: {"date","slug","kicker","title","message","sign","style"}
  style: "christmas" (default, hanging baubles) or "plain" (no ornaments: for public holidays such as
  Freedom Day, Youth Day, Women's Day, Heritage Day, Day of Reconciliation, Good Friday)
Writes posts/<date>-<slug>-square.jpg (1080x1080), -landscape.jpg (1200x627), -story.jpg (1080x1920).
"""
import html, json, sys
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
LOGO = ROOT / 'brand' / 'havis-logo.png'
F = '/usr/share/fonts/opentype/inter'
LORA = '/usr/share/fonts/truetype/google-fonts'
GOLD = '#D4B06A'
import base64
LOGO_B64 = base64.b64encode(LOGO.read_bytes()).decode()

def bauble(x, length, r, u, delay=0):
    # hanging ornament: thin string, cap, outlined ball with a fine highlight
    return f'''<div class="bb" style="left:{x}%;">
      <div class="str" style="height:{length*u}px"></div>
      <div class="cap" style="width:{r*0.5*u}px;height:{r*0.32*u}px"></div>
      <div class="ball" style="width:{r*u}px;height:{r*u}px"><div class="band"></div></div></div>'''

def page(spec, w, h, kind):
    u = min(w, h) / 1080
    if kind == 'landscape':
        u = h / 760
    title = html.escape(spec['title'])
    bbs = {
        'square': [(9, 150, 70), (19, 90, 46), (81, 110, 52), (91, 190, 74)],
        'story': [(12, 300, 80), (24, 200, 52), (76, 230, 58), (88, 340, 84)],
        'landscape': [(6, 170, 70), (15, 100, 48), (85, 120, 52), (94, 200, 74)],
    }[kind]
    baubles = ''.join(bauble(x, l, r, u) for x, l, r in bbs) if spec.get('style', 'christmas') == 'christmas' else ''
    # scattered snow / starlight dots (deterministic)
    import random
    rnd = random.Random(25)
    dots = ''.join(
        f'<i style="left:{rnd.random()*100:.1f}%;top:{rnd.random()*100:.1f}%;'
        f'width:{(1+rnd.random()*3)*u:.1f}px;height:{(1+rnd.random()*3)*u:.1f}px;opacity:{0.15+rnd.random()*0.45:.2f}"></i>'
        for _ in range(90))
    big = {'square': 150, 'story': 170, 'landscape': 132}[kind]
    if len(spec['title']) > 16:  # longer names like "Day of Reconciliation"
        big = int(big * 0.72)
    msgw = {'square': 760, 'story': 820, 'landscape': 900}[kind]
    gap = {'square': 1, 'story': 1.5, 'landscape': 0.8}[kind]
    return f'''<!DOCTYPE html><html><head><style>
@font-face {{ font-family: Inter; font-weight: 300; src: url('file://{F}/Inter-Light.otf'); }}
@font-face {{ font-family: Inter; font-weight: 500; src: url('file://{F}/Inter-Medium.otf'); }}
@font-face {{ font-family: Inter; font-weight: 600; src: url('file://{F}/Inter-SemiBold.otf'); }}
@font-face {{ font-family: Lora; font-style: italic; src: url('file://{LORA}/Lora-Italic-Variable.ttf'); }}
* {{ margin:0; padding:0; box-sizing:border-box; }}
body {{ width:{w}px; height:{h}px; overflow:hidden; font-family:Inter;
  background: radial-gradient(ellipse at 50% 38%, #0b4a5c 0%, #073340 45%, #03202a 100%); color:#fff; position:relative; }}
.dots i {{ position:absolute; border-radius:50%; background:#cfeefa; }}
.frame {{ position:absolute; inset:{28*u}px; border:{1.5*u}px solid {GOLD}; opacity:.75; }}
.frame2 {{ position:absolute; inset:{40*u}px; border:{0.8*u}px solid {GOLD}; opacity:.35; }}
.bb {{ position:absolute; top:{28*u}px; transform:translateX(-50%); display:flex; flex-direction:column; align-items:center; }}
.str {{ width:{1.2*u}px; background:{GOLD}; opacity:.8; }}
.cap {{ background:{GOLD}; border-radius:{3*u}px {3*u}px 0 0; }}
.ball {{ border-radius:50%; border:{2*u}px solid {GOLD}; position:relative; overflow:hidden;
  background: radial-gradient(circle at 32% 30%, rgba(25,170,215,.55), rgba(10,120,163,.25) 45%, rgba(7,51,64,.2) 75%); }}
.band {{ position:absolute; left:0; right:0; top:46%; height:{1.2*u}px; background:{GOLD}; opacity:.7; }}
.wrap {{ position:absolute; inset:0; display:flex; flex-direction:column; align-items:center; justify-content:center; text-align:center; }}
.logo {{ width:{120*u}px; filter: brightness(0) invert(1); margin-bottom:{38*u*gap}px; }}
.kick {{ font-weight:600; letter-spacing:.32em; font-size:{20*u}px; color:{GOLD}; text-transform:uppercase; margin-bottom:{14*u*gap}px; }}
h1 {{ font-family:Lora; font-style:italic; font-weight:500; font-size:{big*u}px; line-height:1.05; color:#fff; }}
.div {{ display:flex; align-items:center; gap:{16*u}px; margin:{34*u*gap}px 0 {30*u*gap}px; }}
.div span {{ width:{110*u}px; height:{1*u}px; background:{GOLD}; }}
.div svg {{ width:{26*u}px; height:{26*u}px; }}
p {{ font-weight:300; font-size:{30*u}px; line-height:1.5; max-width:{msgw*u}px; color:#e3f1f6; }}
.sign {{ margin-top:{36*u*gap}px; font-weight:500; letter-spacing:.18em; text-transform:uppercase; font-size:{18*u}px; color:#9fd3e6; }}
</style></head><body>
<div class="dots">{dots}</div><div class="frame"></div><div class="frame2"></div>{baubles}
<div class="wrap">
  <img class="logo" src="data:image/png;base64,{LOGO_B64}">
  <div class="kick">{html.escape(spec['kicker'])}</div>
  <h1>{title}</h1>
  <div class="div"><span></span><svg viewBox="0 0 24 24"><path d="M12 1 L14 10 L23 12 L14 14 L12 23 L10 14 L1 12 L10 10 Z" fill="{GOLD}"/></svg><span></span></div>
  <p>{html.escape(spec['message'])}</p>
  <div class="sign">{html.escape(spec['sign'])}</div>
</div></body></html>'''

def main():
    spec = json.load(open(sys.argv[1]))
    sizes = {'square': (1080, 1080), 'landscape': (1200, 627), 'story': (1080, 1920)}
    with sync_playwright() as p:
        b = p.chromium.launch()
        for kind, (w, h) in sizes.items():
            pg = b.new_page(viewport={'width': w, 'height': h})
            pg.set_content(page(spec, w, h, kind)); pg.wait_for_timeout(400)
            out = ROOT / 'posts' / f"{spec['date']}-{spec['slug']}-{kind}.jpg"
            tmp = out.with_suffix('.png'); pg.screenshot(path=str(tmp))
            from PIL import Image
            Image.open(tmp).convert('RGB').save(out, quality=92); tmp.unlink()
            print(out.relative_to(ROOT))
        b.close()

if __name__ == '__main__':
    main()
