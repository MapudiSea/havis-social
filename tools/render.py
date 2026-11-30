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


def page(spec, w, h, square, story=False):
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
