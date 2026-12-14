"""
skilltwin_ui.py - DNA-themed interface layer for SkillTwin AI.

Pure presentation. It takes plain Python values (names, percentages, lists) and
never touches the recommendation engine, datasets or PKL artifacts.

Typical use inside app.py:

    import skilltwin_ui as ui
    st.set_page_config(page_title="SkillTwin", page_icon="🧬", layout="wide")
    ui.inject_theme()
    page = ui.render_nav(["Overview", "Discover", "Insights", "Pathways", "About"])
"""

from __future__ import annotations

import html
import json
import math
from urllib.parse import quote

import plotly.graph_objects as go
import streamlit as st
import streamlit.components.v1 as components

SCORE_LABEL = "Skill Relevance Alignment"
SCORE_NOTE = (
    "Scores indicate alignment between the skills you provided and occupational "
    "relevance in the O*NET dataset. They are not AI confidence, employment "
    "probability, job-selection probability, or a guarantee of career suitability."
)

PALETTE = {
    "void": "#05030d",
    "midnight": "#0b0720",
    "violet": "#7c5cff",
    "indigo": "#6366f1",
    "blue": "#38bdf8",
    "cyan": "#22d3ee",
    "text": "#e6e8ff",
    "muted": "#8f94c4",
}


def _e(value) -> str:
    return html.escape(str(value), quote=True)


def _clamp(pct) -> float:
    try:
        return max(0.0, min(100.0, float(pct)))
    except (TypeError, ValueError):
        return 0.0


# --------------------------------------------------------------------------
# Theme
# --------------------------------------------------------------------------
def _helix_tile() -> str:
    """Seamless double-helix SVG tile used as a faint, scrolling page edge."""
    a, b, rungs = [], [], []
    for y in range(0, 201, 5):
        x = 40 - 30 * math.cos(2 * math.pi * y / 200)
        a.append(f"{x:.1f},{y}")
        b.append(f"{80 - x:.1f},{y}")
    for y in range(10, 200, 20):
        x = 40 - 30 * math.cos(2 * math.pi * y / 200)
        rungs.append(f"<line x1='{x:.1f}' y1='{y}' x2='{80 - x:.1f}' y2='{y}'/>")
    svg = (
        "<svg xmlns='http://www.w3.org/2000/svg' width='80' height='200'>"
        "<g fill='none' stroke='rgb(129,140,248)' stroke-width='1.4' stroke-linecap='round'>"
        f"<polyline points='{' '.join(a)}'/><polyline points='{' '.join(b)}'/></g>"
        f"<g stroke='rgb(34,211,238)' stroke-width='1' opacity='.7'>{''.join(rungs)}</g></svg>"
    )
    return 'url("data:image/svg+xml;utf8,' + quote(svg) + '")'


_CSS = """
@import url('https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:opsz,wght@12..96,500;12..96,700;12..96,800&family=Inter:wght@400;500;600&display=swap');

:root{
  --void:#05030d; --midnight:#0b0720; --violet:#7c5cff; --indigo:#6366f1;
  --blue:#38bdf8; --cyan:#22d3ee; --text:#e6e8ff; --muted:#8f94c4;
  --glass:rgba(18,14,44,.55); --edge:rgba(140,150,255,.16);
}
html, body, .stApp{font-family:'Inter',system-ui,sans-serif; color:var(--text);}
.stApp{
  background:
    radial-gradient(900px 600px at 12% -10%, rgba(99,102,241,.22), transparent 60%),
    radial-gradient(800px 600px at 100% 10%, rgba(34,211,238,.10), transparent 60%),
    radial-gradient(900px 700px at 50% 120%, rgba(124,92,255,.18), transparent 60%),
    linear-gradient(180deg,#070415 0%, #05030d 100%);
}
.stApp::before{
  content:""; position:fixed; inset:0; pointer-events:none; z-index:0; opacity:.16;
  background-image:__HELIX__, __HELIX__;
  background-repeat:repeat-y, repeat-y;
  background-size:80px 200px, 80px 200px;
  background-position:1.2% 0, 98.8% 0;
  animation:st-drift 70s linear infinite;
}
@keyframes st-drift{ to{ background-position:1.2% 800px, 98.8% -800px; } }
@media (prefers-reduced-motion: reduce){ .stApp::before{ animation:none; } }

#MainMenu, footer{visibility:hidden;}
[data-testid="stHeader"]{background:transparent;}
[data-testid="stSidebar"]{background:rgba(8,5,22,.92); border-right:1px solid var(--edge);}
.block-container{position:relative; z-index:1; padding-top:1.6rem; max-width:1240px;}

h1,h2,h3,h4{font-family:'Bricolage Grotesque','Inter',sans-serif; letter-spacing:-.02em; color:#fff;}
p, li, label, span{color:var(--text);}
a{color:var(--cyan);}

/* Brand + nav */
.st-brand{display:flex; align-items:center; gap:.65rem; padding:.35rem 0;}
.st-brand svg{width:30px; height:30px;}
.st-brand b{font-family:'Bricolage Grotesque',sans-serif; font-size:1.45rem; letter-spacing:-.03em;
  background:linear-gradient(90deg,#fff,#a5b4fc 60%,#67e8f9); -webkit-background-clip:text; background-clip:text; color:transparent;}
div[role="radiogroup"]{gap:.35rem; justify-content:flex-end; flex-wrap:wrap;}
div[role="radiogroup"] > label{background:rgba(255,255,255,.03); border:1px solid var(--edge);
  padding:.42rem 1rem; border-radius:999px; transition:all .2s ease; cursor:pointer;}
div[role="radiogroup"] > label:hover{border-color:rgba(124,92,255,.7); background:rgba(124,92,255,.12);}
div[role="radiogroup"] > label > div:first-child{display:none;}
div[role="radiogroup"] > label:has(input:checked){
  background:linear-gradient(135deg,rgba(124,92,255,.55),rgba(34,211,238,.30));
  border-color:rgba(124,92,255,.9); box-shadow:0 0 22px rgba(124,92,255,.35);}

/* Glass cards */
.st-card{background:var(--glass); border:1px solid var(--edge); border-radius:18px; padding:1.25rem 1.4rem;
  backdrop-filter:blur(14px); -webkit-backdrop-filter:blur(14px);
  box-shadow:0 10px 40px rgba(0,0,0,.45), inset 0 1px 0 rgba(255,255,255,.05);
  transition:border-color .25s ease, box-shadow .25s ease, transform .25s ease;}
.st-card:hover{border-color:rgba(124,92,255,.55); box-shadow:0 14px 50px rgba(99,102,241,.22), inset 0 1px 0 rgba(255,255,255,.07); transform:translateY(-2px);}
.st-card h4{margin:.1rem 0 .6rem; font-size:1.18rem;}
.st-sec{margin:1.6rem 0 .9rem;}
.st-sec h2{margin:0; font-size:1.9rem;}
.st-sec p{margin:.35rem 0 0; color:var(--muted); max-width:70ch;}
.st-sec .tag{display:inline-block; font-size:.82rem; color:var(--cyan); margin-bottom:.35rem;}

/* Career card */
.career{display:flex; gap:1.1rem; align-items:flex-start; margin-bottom:.8rem;}
.career .rank{font-family:'Bricolage Grotesque',sans-serif; font-weight:800; font-size:2rem; line-height:1;
  background:linear-gradient(180deg,#a5b4fc,#22d3ee); -webkit-background-clip:text; background-clip:text; color:transparent; min-width:2.6rem;}
.career .body{flex:1; min-width:0;}
.career .fam{color:var(--muted); font-size:.85rem;}
.career .bar{height:8px; border-radius:99px; background:rgba(255,255,255,.07); overflow:hidden; margin:.2rem 0 .55rem;}
.career .bar i{display:block; height:100%; border-radius:99px;
  background:linear-gradient(90deg,#7c5cff,#38bdf8,#22d3ee); box-shadow:0 0 14px rgba(56,189,248,.65);}
.career .meta{display:flex; justify-content:space-between; gap:1rem; flex-wrap:wrap; font-size:.88rem; color:var(--muted);}
.career .meta b{color:#fff; font-size:1.05rem;}

/* Chips */
.st-chips{display:flex; flex-wrap:wrap; gap:.4rem; margin-top:.6rem;}
.st-chip{font-size:.8rem; padding:.22rem .65rem; border-radius:99px; border:1px solid var(--edge); color:var(--muted); background:rgba(255,255,255,.03);}
.st-chip.on{color:#d9fbff; border-color:rgba(34,211,238,.55); background:rgba(34,211,238,.10);}
.st-chip.warn{color:#ffd9a8; border-color:rgba(251,191,36,.45); background:rgba(251,191,36,.08);}

/* Score ring */
.st-ring-wrap{display:flex; flex-direction:column; align-items:center; gap:.5rem;}
.st-ring{--p:0; width:176px; height:176px; border-radius:50%; position:relative; display:grid; place-items:center;
  background:conic-gradient(#22d3ee, #6366f1, #a855f7 calc(var(--p) * 1%), rgba(255,255,255,.07) 0);
  box-shadow:0 0 38px rgba(99,102,241,.35);}
.st-ring::after{content:""; position:absolute; inset:11px; border-radius:50%; background:#080519;}
.st-ring div{position:relative; z-index:1; text-align:center;}
.st-ring b{font-family:'Bricolage Grotesque',sans-serif; font-size:2.6rem; color:#fff; letter-spacing:-.04em;}
.st-ring span{font-size:1.1rem; color:var(--muted);}
.st-ring-label{font-size:.85rem; color:var(--muted); text-align:center; max-width:18ch;}

/* Dimension bars */
.st-dim{margin:.55rem 0;}
.st-dim .row{display:flex; justify-content:space-between; font-size:.9rem; margin-bottom:.25rem;}
.st-dim .row b{color:#fff;}
.st-dim .track{height:7px; border-radius:99px; background:rgba(255,255,255,.07); overflow:hidden;}
.st-dim .track i{display:block; height:100%; border-radius:99px; background:linear-gradient(90deg,#6366f1,#22d3ee);}

/* Metric tile */
.st-tile{text-align:left;}
.st-tile b{display:block; font-family:'Bricolage Grotesque',sans-serif; font-size:2rem; color:#fff; letter-spacing:-.03em;}
.st-tile span{color:var(--muted); font-size:.88rem;}

/* Streamlit widgets */
.stButton>button, .stDownloadButton>button{
  background:linear-gradient(135deg,#7c5cff,#38bdf8); color:#fff; border:0; border-radius:12px;
  padding:.65rem 1.5rem; font-weight:600; box-shadow:0 8px 28px rgba(99,102,241,.4); transition:transform .2s ease, box-shadow .2s ease;}
.stButton>button:hover, .stDownloadButton>button:hover{transform:translateY(-2px); box-shadow:0 12px 36px rgba(34,211,238,.38); color:#fff;}
.stButton>button:focus-visible, .stDownloadButton>button:focus-visible, div[role="radiogroup"] > label:focus-within{outline:2px solid var(--cyan); outline-offset:2px;}
[data-baseweb="select"] > div, .stTextInput input, .stTextArea textarea{
  background:rgba(14,10,36,.7)!important; border:1px solid var(--edge)!important; border-radius:12px!important; color:var(--text)!important;}
[data-baseweb="tag"]{background:rgba(124,92,255,.28)!important; border-radius:99px!important;}
[data-baseweb="tab-list"]{gap:.4rem;}
button[data-baseweb="tab"]{border-radius:10px 10px 0 0;}
[data-baseweb="tab-highlight"]{background:linear-gradient(90deg,#7c5cff,#22d3ee)!important;}
[data-testid="stDataFrame"]{border:1px solid var(--edge); border-radius:14px; overflow:hidden;}
[data-testid="stExpander"]{background:var(--glass); border:1px solid var(--edge); border-radius:14px;}
hr{border-color:var(--edge);}
/* Top bar, CTA, strand labels, bordered containers as glass */
.st-top{display:flex; align-items:center; justify-content:space-between; gap:1rem; flex-wrap:wrap; padding:.55rem 1.1rem; margin-bottom:1rem;
  border-radius:99px; background:rgba(14,10,36,.55); border:1px solid var(--edge);
  backdrop-filter:blur(18px); -webkit-backdrop-filter:blur(18px); box-shadow:0 8px 30px rgba(0,0,0,.35);}
.st-top .brand{display:flex; align-items:center; gap:.6rem;}
.st-top svg{width:26px; height:26px;}
.st-top b{font-family:'Bricolage Grotesque',sans-serif; font-size:1.3rem; letter-spacing:-.03em;
  background:linear-gradient(90deg,#fff,#a5b4fc 60%,#67e8f9); -webkit-background-clip:text; background-clip:text; color:transparent;}
.st-top nav{display:flex; gap:.25rem; flex-wrap:wrap;}
.st-top nav a{color:var(--text); text-decoration:none; font-size:.9rem; padding:.35rem .85rem; border-radius:99px; transition:background .2s ease;}
.st-top nav a:hover{background:rgba(124,92,255,.25);}
.st-cta{display:inline-block; margin:.6rem 0 0; padding:.7rem 1.6rem; border-radius:12px; color:#fff!important; text-decoration:none; font-weight:600;
  background:linear-gradient(135deg,#7c5cff,#38bdf8); box-shadow:0 8px 28px rgba(99,102,241,.4); transition:transform .2s ease, box-shadow .2s ease;}
.st-cta:hover{transform:translateY(-2px); box-shadow:0 12px 36px rgba(34,211,238,.38);}
div[data-testid="stVerticalBlockBorderWrapper"]{background:var(--glass); border-radius:18px; backdrop-filter:blur(14px); -webkit-backdrop-filter:blur(14px);}
@media (max-width:760px){ .career{flex-direction:column; gap:.4rem;} .st-sec h2{font-size:1.5rem;} .st-top{border-radius:22px;} }
"""


def inject_theme() -> None:
    """Call once, right after st.set_page_config()."""
    st.markdown(f"<style>{_CSS.replace('__HELIX__', _helix_tile())}</style>", unsafe_allow_html=True)


# --------------------------------------------------------------------------
# Canvas helix engine (shared by hero, skill helix and loader)
# --------------------------------------------------------------------------
_ENGINE_JS = r"""
function Helix(cv,o){
  const ctx=cv.getContext('2d'),dpr=Math.min(window.devicePixelRatio||1,2);
  const RM=matchMedia('(prefers-reduced-motion: reduce)').matches;
  let W=0,H=0;
  function resize(){W=cv.clientWidth;H=cv.clientHeight;cv.width=Math.max(1,W*dpr);cv.height=Math.max(1,H*dpr);ctx.setTransform(dpr,0,0,dpr,0,0);}
  resize();addEventListener('resize',resize);
  const COL={A:[56,189,248],T:[167,139,250],G:[34,211,238],C:[99,102,241]};
  const SP={};
  function sprite(c){const k=c.join(',');if(SP[k])return SP[k];
    const s=document.createElement('canvas');s.width=s.height=64;const x=s.getContext('2d');
    const g=x.createRadialGradient(32,32,0,32,32,32);
    g.addColorStop(0,'rgba(255,255,255,.95)');g.addColorStop(.16,'rgba('+k+',.95)');
    g.addColorStop(.5,'rgba('+k+',.26)');g.addColorStop(1,'rgba('+k+',0)');
    x.fillStyle=g;x.fillRect(0,0,64,64);return SP[k]=s;}
  let seed=o.seed||7;function rnd(){seed=(seed*16807)%2147483647;return seed/2147483647;}
  const PAIRS=['AT','TA','GC','CG'],SEQ=[];for(let i=0;i<400;i++)SEQ.push(PAIRS[Math.floor(rnd()*4)]);
  let mx=0;if(o.interactive)addEventListener('mousemove',e=>{mx=e.clientX/innerWidth-.5;});
  const t0=performance.now(),BB=[170,200,255];
  function frame(now){
    const t=RM?0:(now-t0)/1000*o.speed;
    ctx.clearRect(0,0,W,H);
    const R=o.R(W,H),dz=o.dz(W,H,R),n=Math.min(399,o.n?o.n:Math.ceil(Math.hypot(W,H)*1.15/dz)+4);
    const cx=W*o.cx,cy=H*o.cy,phi=o.phi+mx*.1,ax=Math.cos(phi),ay=Math.sin(phi),px=-ay,py=ax;
    const N=[];
    for(let i=0;i<n;i++){
      const u=(i-n/2)*dz,ph=i*o.twist+t,row=[];
      [ph,ph+2.4].forEach(a=>{const x=R*Math.cos(a),z=R*Math.sin(a),k=1+z/(R*6);
        row.push({X:cx+ax*u+px*x*k,Y:cy+ay*u+py*x*k,z:z,k:k});});
      N.push(row);}
    const L=[];
    const dn=z=>(z+R)/(2*R);
    for(let i=0;i<n;i++){
      const A=N[i][0],B=N[i][1],lit=o.lit?o.lit(i):{on:true,v:1},b=SEQ[i%400];
      const c1=lit.on?COL[b[0]]:[110,114,150],c2=lit.on?COL[b[1]]:[110,114,150];
      const mxp=(A.X+B.X)/2,myp=(A.Y+B.Y)/2,bz=(A.z+B.z)/2,al=(.18+.7*dn(bz))*(lit.on?(.55+.45*lit.v):.4);
      L.push({z:bz,d(){
        ctx.lineCap='round';
        if(lit.on&&o.glow){ctx.lineWidth=7*((A.k+B.k)/2);ctx.strokeStyle='rgba('+c1.join(',')+','+(al*.18)+')';
          ctx.beginPath();ctx.moveTo(A.X,A.Y);ctx.lineTo(B.X,B.Y);ctx.stroke();}
        ctx.lineWidth=2.1*A.k;ctx.strokeStyle='rgba('+c1.join(',')+','+al+')';
        ctx.beginPath();ctx.moveTo(A.X,A.Y);ctx.lineTo(mxp,myp);ctx.stroke();
        ctx.lineWidth=2.1*B.k;ctx.strokeStyle='rgba('+c2.join(',')+','+al+')';
        ctx.beginPath();ctx.moveTo(mxp,myp);ctx.lineTo(B.X,B.Y);ctx.stroke();
        ctx.globalAlpha=Math.min(1,al*1.2);
        const r=o.node*.9;
        ctx.drawImage(sprite(c1),A.X+(mxp-A.X)*.55-r,A.Y+(myp-A.Y)*.55-r,2*r,2*r);
        ctx.drawImage(sprite(c2),B.X+(mxp-B.X)*.55-r,B.Y+(myp-B.Y)*.55-r,2*r,2*r);
        ctx.globalAlpha=1;}});
      [0,1].forEach(s=>{const P=N[i][s];
        L.push({z:P.z,d(){const r=o.node*1.5*P.k;ctx.globalAlpha=.25+.75*dn(P.z);
          ctx.drawImage(sprite(BB),P.X-r,P.Y-r,2*r,2*r);ctx.globalAlpha=1;}});
        if(i<n-1){const Q=N[i+1][s];
          L.push({z:(P.z+Q.z)/2,d(){ctx.lineWidth=2.4*P.k;ctx.strokeStyle='rgba(165,180,255,'+(.2+.6*dn((P.z+Q.z)/2))+')';
            ctx.beginPath();ctx.moveTo(P.X,P.Y);ctx.lineTo(Q.X,Q.Y);ctx.stroke();}});}});
    }
    L.sort((a,b)=>a.z-b.z);for(const e of L)e.d();
    requestAnimationFrame(frame);}
  requestAnimationFrame(frame);
}
"""


def _page(body: str, script: str, extra_css: str = "") -> str:
    return (
        "<!doctype html><html><head><meta charset='utf-8'>"
        "<meta name='viewport' content='width=device-width,initial-scale=1'>"
        "<link rel='preconnect' href='https://fonts.googleapis.com'>"
        "<link href='https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:opsz,wght@12..96,500;12..96,800&"
        "family=Inter:wght@400;500;600&display=swap' rel='stylesheet'>"
        "<style>html,body{margin:0;height:100%;background:transparent;font-family:Inter,system-ui,sans-serif;color:#e6e8ff;overflow:hidden}"
        "canvas{position:absolute;inset:0;width:100%;height:100%}"
        + extra_css
        + "</style></head><body>"
        + body
        + "<script>"
        + _ENGINE_JS
        + script
        + "</script></body></html>"
    )


# --------------------------------------------------------------------------
# Landing hero
# --------------------------------------------------------------------------
_HERO_CSS = """
.hero{position:relative;height:100%;border-radius:26px;overflow:hidden;border:1px solid rgba(140,150,255,.18);
  background:radial-gradient(900px 520px at 78% 40%,rgba(99,102,241,.30),transparent 62%),
             radial-gradient(700px 500px at 10% 100%,rgba(34,211,238,.12),transparent 60%),
             linear-gradient(160deg,#0b0720,#05030d)}
#back{filter:blur(2.5px);opacity:.38}
.vig{position:absolute;inset:0;background:linear-gradient(90deg,rgba(5,3,13,.92) 0%,rgba(5,3,13,.55) 38%,transparent 62%)}
.copy{position:absolute;left:clamp(24px,5vw,64px);top:50%;transform:translateY(-50%);max-width:min(560px,86%);z-index:2}
.kicker{font-size:.95rem;color:#67e8f9;margin:0 0 .9rem}
h1{font-family:'Bricolage Grotesque',sans-serif;font-weight:800;font-size:clamp(3.4rem,10vw,7.4rem);line-height:.92;
  letter-spacing:-.05em;margin:0;background:linear-gradient(100deg,#fff 5%,#c7d2fe 45%,#67e8f9 100%);
  -webkit-background-clip:text;background-clip:text;color:transparent;filter:drop-shadow(0 0 30px rgba(99,102,241,.45))}
.lede{font-family:'Bricolage Grotesque',sans-serif;font-size:clamp(1.15rem,2.3vw,1.7rem);margin:1.1rem 0 .7rem;color:#fff;letter-spacing:-.01em}
.sub{font-size:1rem;line-height:1.6;color:#aeb4e6;margin:0 0 1.4rem;max-width:46ch}
.facts{display:flex;gap:.55rem;flex-wrap:wrap}
.facts span{font-size:.84rem;padding:.35rem .8rem;border-radius:99px;border:1px solid rgba(140,150,255,.28);background:rgba(10,8,30,.55);backdrop-filter:blur(8px)}
.reveal{animation:rise 1.1s cubic-bezier(.2,.7,.2,1) both}
@keyframes rise{from{opacity:0;transform:translateY(18px)}to{opacity:1;transform:none}}
@media (prefers-reduced-motion:reduce){.reveal{animation:none}}
@media(max-width:700px){.vig{background:linear-gradient(180deg,rgba(5,3,13,.35),rgba(5,3,13,.85))}}
"""

_HERO_BODY = """
<div class="hero">
  <canvas id="back"></canvas><canvas id="front"></canvas><div class="vig"></div>
  <div class="copy reveal">
    <p class="kicker">Career genomics built on the O*NET occupational database</p>
    <h1>SkillTwin</h1>
    <p class="lede">Decode your career DNA.</p>
    <p class="sub">Your skills, knowledge and activities are the sequence. SkillTwin reads it against every occupation across all industries and shows where it aligns most closely.</p>
    <div class="facts"><span>5 occupational dimensions</span><span>All industries</span><span>Skill relevance alignment scoring</span></div>
  </div>
</div>
"""

_HERO_JS = """
new Helix(document.getElementById('back'),{speed:.22,seed:3,cx:.80,cy:.55,phi:-.78,twist:.598,glow:false,node:5,
  R:(w,h)=>Math.min(w,h)*.21,dz:(w,h,R)=>R*.34});
new Helix(document.getElementById('front'),{speed:.45,seed:11,cx:.76,cy:.5,phi:-1.02,twist:.598,glow:true,node:7,interactive:true,
  R:(w,h)=>Math.min(w,h)*.155,dz:(w,h,R)=>R*.34});
"""


def render_hero(height: int = 640) -> None:
    """Landing hero: tilted, slowly rotating B-form double helix with the SkillTwin wordmark."""
    components.html(_page(_HERO_BODY, _HERO_JS, _HERO_CSS), height=height, scrolling=False)


# --------------------------------------------------------------------------
# Skill helix (output visual) and loader
# --------------------------------------------------------------------------
def render_skill_helix(items: list[dict], height: int = 560, title: str = "Your skill helix") -> None:
    """
    Each rung of the helix is one of the user's inputs.
    items: [{"label": str, "value": 0-100 or None, "matched": bool}, ...]
    Matched rungs glow with their base-pair colours; unmatched rungs stay dim grey.
    """
    clean = []
    for it in items[:28]:
        v = _clamp(it.get("value") or (100 if it.get("matched") else 0)) / 100
        clean.append({"label": str(it.get("label", "")), "v": v, "on": bool(it.get("matched"))})
    if not clean:
        st.info("Add skills to see your helix.")
        return
    rows = "".join(
        f"<div class='r {'on' if c['on'] else ''}'><span>{_e(c['label'])}</span>"
        f"<i><u style='width:{c['v'] * 100:.0f}%'></u></i></div>"
        for c in sorted(clean, key=lambda c: (not c["on"], -c["v"]))
    )
    css = (
        ".wrap{position:relative;height:100%;display:grid;grid-template-columns:minmax(220px,42%) 1fr;gap:1rem;"
        "border:1px solid rgba(140,150,255,.18);border-radius:22px;overflow:hidden;"
        "background:linear-gradient(160deg,rgba(14,10,36,.85),rgba(5,3,13,.9))}"
        ".cv{position:relative}.list{padding:1.2rem 1.2rem 1.2rem 0;overflow:auto}"
        "h3{font-family:'Bricolage Grotesque',sans-serif;margin:.2rem 0 .8rem;font-size:1.25rem;color:#fff}"
        ".r{display:grid;grid-template-columns:1fr 90px;gap:.6rem;align-items:center;padding:.32rem 0;font-size:.86rem;color:#7d82ad}"
        ".r.on{color:#e6fbff}.r i{height:5px;border-radius:9px;background:rgba(255,255,255,.07);overflow:hidden}"
        ".r u{display:block;height:100%;background:#4b4f78}.r.on u{background:linear-gradient(90deg,#6366f1,#22d3ee);box-shadow:0 0 10px #22d3ee88}"
        "@media(max-width:620px){.wrap{grid-template-columns:1fr;grid-template-rows:45% 55%}.list{padding:0 1rem 1rem}}"
    )
    body = (
        f"<div class='wrap'><div class='cv'><canvas id='c'></canvas></div>"
        f"<div class='list'><h3>{_e(title)}</h3>{rows}</div></div>"
    )
    data = json.dumps(clean)
    script = (
        f"const D={data};"
        "new Helix(document.getElementById('c'),{speed:.5,seed:5,n:D.length,cx:.5,cy:.5,phi:Math.PI/2,"
        "twist:2*Math.PI*2.2/Math.max(D.length,8),glow:true,node:6,interactive:true,"
        "R:(w,h)=>Math.min(w*.3,h*.2),dz:(w,h,R)=>(h*.86)/Math.max(D.length,8),lit:i=>D[i]||{on:false,v:0}});"
    )
    components.html(_page(body, script, css), height=height, scrolling=False)


def render_dna_loader(message: str = "Sequencing your skill profile", height: int = 210) -> None:
    """Use inside st.empty() while the engine runs, then clear it."""
    css = (
        ".w{height:100%;display:flex;align-items:center;justify-content:center;gap:1.4rem}"
        ".c{position:relative;width:120px;height:100%}p{font-family:'Bricolage Grotesque',sans-serif;font-size:1.15rem;color:#c7d2fe;margin:0}"
    )
    body = f"<div class='w'><div class='c'><canvas id='c'></canvas></div><p>{_e(message)}</p></div>"
    script = (
        "new Helix(document.getElementById('c'),{speed:1.6,seed:2,n:22,cx:.5,cy:.5,phi:Math.PI/2,twist:.62,glow:true,node:5,"
        "R:(w,h)=>Math.min(w*.34,h*.17),dz:(w,h,R)=>h*.82/22});"
    )
    components.html(_page(body, script, css), height=height, scrolling=False)


# --------------------------------------------------------------------------
# Layout and result components
# --------------------------------------------------------------------------
def render_nav(pages: list[str], key: str = "skilltwin_nav") -> str:
    """Brand mark on the left, pill navigation on the right. Returns the selected page."""
    left, right = st.columns([1, 3])
    with left:
        st.markdown(
            "<div class='st-brand'><svg viewBox='0 0 32 32' fill='none' stroke-linecap='round'>"
            "<path d='M8 2c0 9 16 9 16 14S8 23 8 30' stroke='#818cf8' stroke-width='2.4'/>"
            "<path d='M24 2c0 9-16 9-16 14s16 7 16 14' stroke='#22d3ee' stroke-width='2.4'/>"
            "<path d='M10 8h12M9 16h14M10 24h12' stroke='#c7d2fe' stroke-width='1.4' opacity='.7'/></svg>"
            "<b>SkillTwin</b></div>",
            unsafe_allow_html=True,
        )
    with right:
        return st.radio("Navigate", pages, horizontal=True, label_visibility="collapsed", key=key)


def section_header(title: str, text: str = "", tag: str = "") -> None:
    tag_html = f"<span class='tag'>{_e(tag)}</span><br>" if tag else ""
    text_html = f"<p>{_e(text)}</p>" if text else ""
    st.markdown(f"<div class='st-sec'>{tag_html}<h2>{_e(title)}</h2>{text_html}</div>", unsafe_allow_html=True)


def metric_tile(value, label: str) -> None:
    st.markdown(f"<div class='st-card st-tile'><b>{_e(value)}</b><span>{_e(label)}</span></div>", unsafe_allow_html=True)


def score_ring(pct: float, label: str = SCORE_LABEL) -> None:
    p = _clamp(pct)
    st.markdown(
        f"<div class='st-ring-wrap'><div class='st-ring' style='--p:{p:.1f}'><div><b>{p:.0f}</b><span>%</span></div></div>"
        f"<div class='st-ring-label'>{_e(label)}</div></div>",
        unsafe_allow_html=True,
    )


def career_card(rank: int, title: str, family: str, pct: float, matched=(), total_inputs: int | None = None,
                note: str | None = None) -> None:
    p = _clamp(pct)
    matched = list(matched)
    chips = "".join(f"<span class='st-chip on'>{_e(m)}</span>" for m in matched[:4])
    if len(matched) > 4:
        chips += f"<span class='st-chip'>+{len(matched) - 4} more</span>"
    cov = note or (f"{len(matched)} of {total_inputs} inputs matched" if total_inputs else f"{len(matched)} matched")
    st.markdown(
        f"<div class='st-card career'><div class='rank'>{rank:02d}</div><div class='body'>"
        f"<div class='fam'>{_e(family)}</div><h4>{_e(title)}</h4>"
        f"<div class='bar'><i style='width:{p:.1f}%'></i></div>"
        f"<div class='meta'><span><b>{p:.1f}%</b> {SCORE_LABEL}</span><span>{_e(cov)}</span></div>"
        f"<div class='st-chips'>{chips}</div></div></div>",
        unsafe_allow_html=True,
    )


def dimension_bars(dims: dict[str, float]) -> None:
    rows = "".join(
        f"<div class='st-dim'><div class='row'><span>{_e(k)}</span><b>{_clamp(v):.0f}%</b></div>"
        f"<div class='track'><i style='width:{_clamp(v):.1f}%'></i></div></div>"
        for k, v in dims.items()
    )
    st.markdown(f"<div class='st-card'>{rows}</div>", unsafe_allow_html=True)


def chips(items, kind: str = "on") -> None:
    """kind: 'on' (matched, cyan), 'warn' (unmatched, amber) or '' (neutral)."""
    html_chips = "".join(f"<span class='st-chip {kind}'>{_e(i)}</span>" for i in items)
    st.markdown(f"<div class='st-chips'>{html_chips}</div>", unsafe_allow_html=True)


def disclaimer() -> None:
    st.markdown(f"<div class='st-card' style='font-size:.9rem;color:#8f94c4'>{_e(SCORE_NOTE)}</div>", unsafe_allow_html=True)


# --------------------------------------------------------------------------
# Plotly
# --------------------------------------------------------------------------
def style_fig(fig: go.Figure, height: int | None = None) -> go.Figure:
    fig.update_layout(
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Inter, sans-serif", color="#c7d2fe"),
        colorway=["#22d3ee", "#7c5cff", "#38bdf8", "#a855f7", "#6366f1"],
        margin=dict(l=10, r=10, t=50, b=10),
        legend=dict(bgcolor="rgba(0,0,0,0)"),
    )
    fig.update_xaxes(gridcolor="rgba(140,150,255,.12)", zerolinecolor="rgba(140,150,255,.2)")
    fig.update_yaxes(gridcolor="rgba(140,150,255,.12)", zerolinecolor="rgba(140,150,255,.2)")
    if height:
        fig.update_layout(height=height)
    return fig


def dna_radar(dims: dict[str, float], name: str = "") -> go.Figure:
    """Dimension-wise alignment radar. dims: {"Essential Skills": 0-100, ...}."""
    labels, vals = list(dims), [_clamp(v) for v in dims.values()]
    fig = go.Figure(
        go.Scatterpolar(
            r=vals + vals[:1],
            theta=labels + labels[:1],
            fill="toself",
            name=name,
            line=dict(color="#22d3ee", width=2.5),
            fillcolor="rgba(99,102,241,.32)",
        )
    )
    fig.update_layout(
        polar=dict(
            bgcolor="rgba(0,0,0,0)",
            radialaxis=dict(range=[0, 100], gridcolor="rgba(140,150,255,.18)", tickfont=dict(size=10)),
            angularaxis=dict(gridcolor="rgba(140,150,255,.18)"),
        ),
        showlegend=False,
    )
    return style_fig(fig, 380)


# --------------------------------------------------------------------------
# One-page layout helpers and the per-career DNA strand
# --------------------------------------------------------------------------
SOC_FAMILIES = {
    "11": "Management", "13": "Business and Financial Operations", "15": "Computer and Mathematical",
    "17": "Architecture and Engineering", "19": "Life, Physical and Social Science",
    "21": "Community and Social Service", "23": "Legal", "25": "Education, Training and Library",
    "27": "Arts, Design, Entertainment, Sports and Media", "29": "Healthcare Practitioners and Technical",
    "31": "Healthcare Support", "33": "Protective Service", "35": "Food Preparation and Serving",
    "37": "Building and Grounds Maintenance", "39": "Personal Care and Service", "41": "Sales and Related",
    "43": "Office and Administrative Support", "45": "Farming, Fishing and Forestry",
    "47": "Construction and Extraction", "49": "Installation, Maintenance and Repair", "51": "Production",
    "53": "Transportation and Material Moving", "55": "Military Specific",
}

_BRAND_SVG = (
    "<svg viewBox='0 0 32 32' fill='none' stroke-linecap='round'>"
    "<path d='M8 2c0 9 16 9 16 14S8 23 8 30' stroke='#818cf8' stroke-width='2.4'/>"
    "<path d='M24 2c0 9-16 9-16 14s16 7 16 14' stroke='#22d3ee' stroke-width='2.4'/>"
    "<path d='M10 8h12M9 16h14M10 24h12' stroke='#c7d2fe' stroke-width='1.4' opacity='.7'/></svg>"
)


def family_name(code) -> str:
    return SOC_FAMILIES.get(str(code), str(code))


def anchor(name: str) -> None:
    st.markdown(f"<div id='{_e(name)}' style='position:relative;top:-24px'></div>", unsafe_allow_html=True)


def render_topbar(links: list[tuple[str, str]]) -> None:
    """links: [(label, anchor_name), ...] for a one-page layout."""
    items = "".join(f"<a href='#{_e(h)}' target='_self'>{_e(t)}</a>" for t, h in links)
    st.markdown(
        f"<div class='st-top'><div class='brand'>{_BRAND_SVG}<b>SkillTwin</b></div><nav>{items}</nav></div>",
        unsafe_allow_html=True,
    )


def cta(label: str, target: str) -> None:
    st.markdown(f"<a class='st-cta' href='#{_e(target)}' target='_self'>{_e(label)}</a>", unsafe_allow_html=True)


def render_career_strand(dims: dict, height: int = 270) -> None:
    """
    Horizontal DNA strand for one career. Each dimension owns an equal stretch of base pairs.
    dims: {"Essential": 72.4, "Software": None, ...}. None means the dimension was not scored.
    Segments at or above 35% alignment glow in base-pair colours; weaker or unscored ones stay grey.
    """
    labels = list(dims)
    vals = [None if v is None else _clamp(v) / 100 for v in dims.values()]
    if not labels:
        return
    cells = "".join(
        f"<div class='{'off' if v is None else ''}'><b>{'n/a' if v is None else f'{v * 100:.0f}%'}</b>"
        f"<span>{_e(k)}</span></div>"
        for k, v in zip(labels, vals)
    )
    css = (
        ".box{position:relative;height:100%;border:1px solid rgba(140,150,255,.18);border-radius:22px;overflow:hidden;"
        "background:linear-gradient(160deg,rgba(14,10,36,.85),rgba(5,3,13,.9))}"
        ".cv{position:absolute;left:0;right:0;top:0;bottom:84px}"
        f".segs{{position:absolute;left:0;right:0;bottom:8px;display:grid;grid-template-columns:repeat({len(labels)},1fr);"
        "padding:0 2%;text-align:center}"
        ".segs b{display:block;font-family:'Bricolage Grotesque',sans-serif;font-size:1.5rem;color:#fff;letter-spacing:-.03em}"
        ".segs span{font-size:.8rem;color:#8f94c4}.segs .off b{color:#5d6290}"
    )
    body = f"<div class='box'><div class='cv'><canvas id='c'></canvas></div><div class='segs'>{cells}</div></div>"
    script = (
        "const D=__D__;"
        "new Helix(document.getElementById('c'),{speed:.35,seed:9,n:60,cx:.5,cy:.5,phi:0,twist:.598,glow:true,node:6,"
        "R:(w,h)=>Math.min(h*.3,w*.06),dz:(w,h,R)=>(w*.96)/59,"
        "lit:i=>{const s=Math.min(D.length-1,Math.floor(i/(60/D.length)));const v=D[s];"
        "return v===null?{on:false,v:0}:{on:v>=.35,v:Math.max(.15,v)};}});"
    ).replace("__D__", json.dumps(vals))
    components.html(_page(body, script, css), height=height, scrolling=False)
