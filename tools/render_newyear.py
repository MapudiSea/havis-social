"""Render a dramatic Havis New Year greeting: fireworks over a night city skyline.

Usage: python3 tools/render_newyear.py spec.json
Spec: {"date","slug","kicker","title","year","message","sign","seed"}
Writes posts/<date>-<slug>-square.jpg (1080x1080), -landscape.jpg (1200x627), -story.jpg (1080x1920).
Fireworks are drawn on a canvas with additive blending (glow, drooping trails, sparkle tips, smoke haze),
seeded so the same spec always gives the same picture.
"""
import base64, html, json, sys
from pathlib import Path
from playwright.sync_api import sync_playwright
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
LOGO_B64 = base64.b64encode((ROOT / 'brand' / 'havis-logo.png').read_bytes()).decode()
F = '/usr/share/fonts/opentype/inter'
LORA = '/usr/share/fonts/truetype/google-fonts'

# bursts per format: (x 0-1, y 0-1, radius in u, hue palette name)
BURSTS = {
    'square': [(0.16, 0.16, 190, 'gold'), (0.84, 0.14, 200, 'cyan'), (0.50, 0.07, 120, 'white'),
               (0.93, 0.50, 120, 'rose'), (0.07, 0.52, 115, 'cyan'), (0.33, 0.04, 80, 'rose'), (0.68, 0.05, 85, 'gold')],
    'story': [(0.20, 0.11, 220, 'gold'), (0.80, 0.09, 230, 'cyan'), (0.50, 0.05, 130, 'white'),
              (0.90, 0.26, 140, 'rose'), (0.10, 0.27, 135, 'cyan'), (0.86, 0.73, 110, 'gold'), (0.14, 0.75, 100, 'white')],
    'landscape': [(0.11, 0.28, 200, 'gold'), (0.89, 0.24, 210, 'cyan'), (0.25, 0.08, 100, 'white'),
                  (0.75, 0.07, 110, 'rose'), (0.04, 0.72, 110, 'cyan'), (0.96, 0.70, 110, 'gold')],
}


def page(spec, w, h, kind):
    u = min(w, h) / 1080
    if kind == 'landscape':
        u = h / 760
    bursts = json.dumps([[x * w, y * h, r * u, p] for x, y, r, p in BURSTS[kind]])
    cfg = {'square': dict(title=118, year=230, msg=29, msgw=780, top='50%', sky=0.86),
           'story': dict(title=112, year=260, msg=32, msgw=860, top='50%', sky=0.80),
           'landscape': dict(title=92, year=150, msg=23, msgw=640, top='47%', sky=0.88)}[kind]
    title = html.escape(spec['title'])
    year = html.escape(str(spec['year']))
    return f'''<!DOCTYPE html><html><head><style>
@font-face {{ font-family: Inter; font-weight: 300; src: url('file://{F}/Inter-Light.otf'); }}
@font-face {{ font-family: Inter; font-weight: 600; src: url('file://{F}/Inter-SemiBold.otf'); }}
@font-face {{ font-family: Inter; font-weight: 800; src: url('file://{F}/Inter-ExtraBold.otf'); }}
@font-face {{ font-family: Lora; font-style: italic; src: url('file://{LORA}/Lora-Italic-Variable.ttf'); }}
* {{ margin:0; padding:0; box-sizing:border-box; }}
body {{ width:{w}px; height:{h}px; overflow:hidden; background:#020d12; color:#fff; font-family:Inter; position:relative; }}
canvas {{ position:absolute; inset:0; }}
.veil {{ position:absolute; inset:0; background: radial-gradient(ellipse 52% 30% at 50% {cfg['top']}, rgba(2,13,18,.82), rgba(2,13,18,.45) 60%, rgba(2,13,18,0) 100%); }}
.wrap {{ position:absolute; left:0; right:0; top:{cfg['top']}; transform:translateY(-50%); display:flex; flex-direction:column; align-items:center; text-align:center; }}
.logo {{ position:absolute; left:50%; transform:translateX(-50%); bottom:{(250 if kind=='story' else 34)*u}px; width:{(96 if kind!='landscape' else 70)*u}px; filter: brightness(0) invert(1); opacity:.95; }}
.kick {{ font-weight:600; letter-spacing:.34em; font-size:{19*u}px; color:#f3d48a; text-transform:uppercase; margin-bottom:{6*u}px; }}
h1 {{ font-family:Lora; font-style:italic; font-size:{cfg['title']*u}px; line-height:1.05; text-shadow:0 0 {30*u}px rgba(255,220,150,.35); }}
.year {{ font-weight:800; font-size:{cfg['year']*u}px; line-height:.95; letter-spacing:.02em; margin-top:{4*u}px;
  background: linear-gradient(180deg, #fff6d8 0%, #f6d27a 38%, #d49a3a 70%, #8a5a1c 100%); -webkit-background-clip:text; color:transparent;
  filter: drop-shadow(0 0 {22*u}px rgba(246,190,90,.55)) drop-shadow(0 {6*u}px {10*u}px rgba(0,0,0,.6)); }}
p {{ font-weight:300; font-size:{cfg['msg']*u}px; line-height:1.5; max-width:{cfg['msgw']*u}px; color:#e6f2f6; margin-top:{22*u}px; text-shadow:0 {2*u}px {8*u}px rgba(0,0,0,.8); }}
.sign {{ margin-top:{24*u}px; font-weight:600; letter-spacing:.2em; text-transform:uppercase; font-size:{17*u}px; color:#9fd3e6; }}
</style></head><body>
<canvas id="c" width="{w}" height="{h}"></canvas>
<div class="veil"></div>
<img class="logo" src="data:image/png;base64,{LOGO_B64}">
<div class="wrap">
  <div class="kick">{html.escape(spec['kicker'])}</div>
  <h1>{title}</h1>
  <div class="year">{year}</div>
  <p>{html.escape(spec['message'])}</p>
  <div class="sign">{html.escape(spec['sign'])}</div>
</div>
<script>
const W={w}, H={h}, U={u}, SKY={cfg['sky']};
let s={int(spec.get('seed', 2027))};
const R=()=>((s=(s*16807)%2147483647)-1)/2147483646;
let c=document.getElementById('c').getContext('2d');
const PAL={{gold:[[255,214,120],[255,170,60],[255,240,200]], cyan:[[120,225,255],[25,170,215],[220,250,255]],
  white:[[255,255,255],[255,236,200],[200,235,255]], rose:[[255,140,170],[255,90,120],[255,220,230]]}};
const rgba=(a,o)=>`rgba(${{a[0]}},${{a[1]}},${{a[2]}},${{o}})`;
// sky
let g=c.createLinearGradient(0,0,0,H);
g.addColorStop(0,'#01070b'); g.addColorStop(.55,'#04202b'); g.addColorStop(SKY,'#0b3a4a'); g.addColorStop(1,'#03141b');
c.fillStyle=g; c.fillRect(0,0,W,H);
for(let i=0;i<260;i++){{c.fillStyle=`rgba(220,240,255,${{R()*.5}})`; c.beginPath(); c.arc(R()*W,R()*H*SKY,R()*1.4*U+.3,0,7); c.fill();}}
const B={bursts};
c.globalCompositeOperation='lighter';
// colored glow lighting the sky behind each burst
for(const [x,y,r,p] of B){{const col=PAL[p][1]; let rg=c.createRadialGradient(x,y,0,x,y,r*2.2);
  rg.addColorStop(0,rgba(col,.22)); rg.addColorStop(.4,rgba(col,.07)); rg.addColorStop(1,rgba(col,0)); c.fillStyle=rg; c.fillRect(0,0,W,H);}}
// rising rocket trails
for(let i=0;i<5;i++){{const x=W*(R()<.5?.04+R()*.22:.74+R()*.22), y0=H*SKY, y1=y0-H*(.04+R()*.06); let lg=c.createLinearGradient(x,y0,x,y1);
  lg.addColorStop(0,'rgba(255,200,120,0)'); lg.addColorStop(1,'rgba(255,220,160,.7)'); c.strokeStyle=lg; c.lineWidth=2*U;
  c.beginPath(); c.moveTo(x,y0); c.quadraticCurveTo(x+(R()-.5)*30*U,(y0+y1)/2,x+(R()-.5)*20*U,y1); c.stroke();
  c.fillStyle='rgba(255,240,210,.9)'; c.beginPath(); c.arc(x,y1,2.4*U,0,7); c.fill();}}
// bursts
function burst(x,y,r,p){{const pal=PAL[p]; const n=Math.round(60+r/U*.25);
  // smoke
  for(let k=0;k<6;k++){{const sx=x+(R()-.5)*r, sy=y+(R()-.2)*r*.8, sr=r*(.4+R()*.5); let sg=c.createRadialGradient(sx,sy,0,sx,sy,sr);
    sg.addColorStop(0,'rgba(140,170,185,.05)'); sg.addColorStop(1,'rgba(140,170,185,0)'); c.fillStyle=sg; c.fillRect(sx-sr,sy-sr,sr*2,sr*2);}}
  for(let i=0;i<n;i++){{const a=i/n*Math.PI*2+R()*.08, len=r*(.72+R()*.32), col=pal[Math.floor(R()*3)];
    const pts=[]; const steps=26; for(let t=0;t<=steps;t++){{const f=t/steps, d=len*(1-Math.pow(1-f,1.8));
      pts.push([x+Math.cos(a)*d, y+Math.sin(a)*d + f*f*len*.38]);}}
    for(let t=1;t<pts.length;t++){{const f=t/steps, o=Math.sin(f*Math.PI*.95)*.7;
      c.strokeStyle=rgba(col,o*(f<.35?Math.pow(f/.35,2):1)); c.lineWidth=(2.6-1.6*f)*U;
      c.beginPath(); c.moveTo(pts[t-1][0],pts[t-1][1]); c.lineTo(pts[t][0],pts[t][1]); c.stroke();}}
    // sparkle tip + glitter falling below it
    const [tx,ty]=pts[pts.length-1]; c.fillStyle=rgba(pal[2],.95); c.beginPath(); c.arc(tx,ty,(1.6+R()*1.6)*U,0,7); c.fill();
    for(let k=0;k<3;k++){{c.fillStyle=rgba(col,.35+R()*.4); c.beginPath(); c.arc(tx+(R()-.5)*8*U,ty+R()*26*U,R()*1.3*U+.4,0,7); c.fill();}}
  }}
  let cg=c.createRadialGradient(x,y,0,x,y,r*.22); cg.addColorStop(0,'rgba(255,250,235,.45)'); cg.addColorStop(.3,rgba(pal[0],.15)); cg.addColorStop(1,rgba(pal[0],0));
  c.fillStyle=cg; c.beginPath(); c.arc(x,y,r*.28,0,7); c.fill();
}}
const main=c; const off=document.createElement('canvas'); off.width=W; off.height=H;
c=off.getContext('2d'); c.globalCompositeOperation='lighter';
for(const b of B) burst(...b);
c=main; c.globalCompositeOperation='lighter';
c.globalAlpha=.7; c.filter=`blur(${{18*U}}px)`; c.drawImage(off,0,0); c.globalAlpha=1; c.filter=`blur(${{5*U}}px)`; c.drawImage(off,0,0);
c.filter='none'; c.drawImage(off,0,0);
c.globalCompositeOperation='source-over';
// city skyline silhouette with lit windows
const base=H*SKY; let x=0;
c.fillStyle='rgba(30,70,85,.35)'; let x2=0; while(x2<W){{const bw=(30+R()*60)*U, bh=(20+R()*70)*U; c.fillRect(x2,base-bh,bw,bh+2); x2+=bw+R()*6*U;}}
while(x<W){{const bw=(36+R()*70)*U, bh=(40+Math.pow(R(),2)*(kindTall())*U);
  c.fillStyle='#02090c'; c.fillRect(x,base-bh,bw,bh+1);
  if(R()<.25){{c.fillRect(x+bw*.45,base-bh-22*U,2*U,22*U);}}
  for(let wy=base-bh+8*U; wy<base-6*U; wy+=11*U) for(let wx=x+5*U; wx<x+bw-7*U; wx+=10*U)
    if(R()<.22){{c.fillStyle=`rgba(255,${{200+Math.floor(R()*40)}},140,${{.35+R()*.5}})`; c.fillRect(wx,wy,4*U,5*U);}}
  x+=bw+R()*4*U;}}
function kindTall(){{return {170 if kind != 'landscape' else 120};}}
// ground / water reflection of the glow
let wg=c.createLinearGradient(0,base,0,H); wg.addColorStop(0,'#03151c'); wg.addColorStop(1,'#010608'); c.fillStyle=wg; c.fillRect(0,base,W,H-base);
c.globalCompositeOperation='lighter';
for(const [bx,by,r,p] of B){{ if(by>SKY*H*.7) continue; const col=PAL[p][1]; for(let k=0;k<14;k++){{
  c.fillStyle=rgba(col,.10*R()); c.fillRect(bx-r*.4+R()*r*.8, base+R()*(H-base), (10+R()*60)*U, 1.5*U);}}}}
c.globalCompositeOperation='source-over';
// vignette
let vg=c.createRadialGradient(W/2,H/2,Math.min(W,H)*.35,W/2,H/2,Math.max(W,H)*.75);
vg.addColorStop(0,'rgba(0,0,0,0)'); vg.addColorStop(1,'rgba(0,0,0,.55)'); c.fillStyle=vg; c.fillRect(0,0,W,H);
</script></body></html>'''


def main():
    spec = json.load(open(sys.argv[1]))
    sizes = {'square': (1080, 1080), 'landscape': (1200, 627), 'story': (1080, 1920)}
    with sync_playwright() as p:
        b = p.chromium.launch()
        for kind, (w, h) in sizes.items():
            pg = b.new_page(viewport={'width': w, 'height': h})
            pg.set_content(page(spec, w, h, kind)); pg.wait_for_timeout(600)
            out = ROOT / 'posts' / f"{spec['date']}-{spec['slug']}-{kind}.jpg"
            tmp = out.with_suffix('.png'); pg.screenshot(path=str(tmp))
            Image.open(tmp).convert('RGB').save(out, quality=93); tmp.unlink()
            print(out.relative_to(ROOT))
        b.close()


if __name__ == '__main__':
    main()
