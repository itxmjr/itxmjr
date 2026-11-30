#!/usr/bin/env python3
"""Build the profile's SVG cards (name card, About hub, Products hub).

    uv run --no-project --with fonttools python scripts/build_cards.py

All text is converted to vector paths with fontTools, so the cards look the
same on every device (GitHub's <img> sandbox can't load web fonts).
Edit the CONTENT section below, re-run, and preview with scripts/preview.py.
"""
import base64
import math
from pathlib import Path

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
SANS_FILE = "/usr/share/fonts/Adwaita/AdwaitaSans-Regular.ttf"  # Inter-based, variable
MONO_FILE = "/usr/share/fonts/TTF/JetBrainsMonoNerdFont-Medium.ttf"

# ───────────────────────────── CONTENT ─────────────────────────────
NAME = "M Jawad ur Rehman"
STATUS = "Co-Founder & CEO · InferaCode"
BIO = "Applied AI Engineer building LLM, RAG & agentic AI products, plus Rust tools for Linux."
PILLS = ["Applied AI", "LLMs & RAG", "AI Agents", "Rust TUIs"]
MONOGRAM = "MJR"

ABOUT = [
    ("Ventures", "Co-Founder & CEO of InferaCode (inferacode.com). Also building a second startup that is still in stealth.",
     ["InferaCode", "Co-Founder", "CEO"]),
    ("Experience", "Applied AI Engineer and Associate Software Engineer, building LLM, RAG and agentic AI systems. Previously AI/ML intern at DeveloperHub and CodeAlpha.",
     ["LLMs", "RAG", "AI Agents"]),
    ("Education", "Computer Science at the University of Central Punjab, Lahore, with a CGPA of 3.80 / 4.0.",
     ["UCP", "Computer Science", "CGPA 3.80"]),
    ("Achievements", "Riphah RC3 competition: 1st place in Speed Programming and 2nd place in Mobile App Development.",
     ["1st Speed Programming", "2nd App Dev"]),
]
ABOUT_CORE = ("APPLIED AI", "& FOUNDER")

PRODUCTS = [
    ("LazyPkg", "A lazygit-style TUI that lists every globally installed CLI tool across cargo, npm, pip, pacman, AUR, Homebrew and more, and exports your toolchain.",
     ["Rust", "Ratatui", "crates.io"]),
    ("MiniLM", "A GPT-style language model built from scratch in PyTorch: BPE tokenizer, causal multi-head attention, Transformer blocks, pretraining and generation.",
     ["PyTorch", "Transformers", "BPE"]),
    ("MediCare AI", "Autonomous clinical intelligence: an AI assistant for clinical decision support, served by a FastAPI backend and deployed on Hugging Face Spaces.",
     ["FastAPI", "LLMs", "Docker"]),
    ("TrackLive", "Real-time object detection and multi-object tracking from a webcam or video: YOLO and Faster R-CNN, with persistent IDs from Deep SORT.",
     ["YOLO", "Faster R-CNN", "Deep SORT"]),
]

# ───────────────────────────── PALETTE ─────────────────────────────
BG0, BG1 = "#0b0914", "#100c1b"
SURF0, SURF1 = "#120e1f", "#0b0913"
STROKE, DIVIDER = "#261e3a", "#1d172b"
TRACK = "#2a2142"
ACCENT, ACCENT_HI, DEEP = "#a78bfa", "#c4b5fd", "#7c3aed"
TEXT, MUTED, DIM = "#f5f3ff", "#b3abc9", "#6b6385"


# ───────────────────────────── TEXT → PATH ─────────────────────────
def _fmt(v):
    s = f"{v:.1f}"
    return s[:-2] if s.endswith(".0") else s


class Face:
    def __init__(self, path, **loc):
        self.font = TTFont(path)
        self.gs = self.font.getGlyphSet(location=loc) if loc else self.font.getGlyphSet()
        self.cmap = self.font.getBestCmap()
        self.upm = self.font["head"].unitsPerEm

    def _glyph(self, ch):
        return self.cmap.get(ord(ch), ".notdef")

    def width(self, s, size, ls=0.0):
        adv = sum(self.gs[self._glyph(c)].width for c in s) * size / self.upm
        return adv + ls * max(len(s) - 1, 0)

    def d(self, s, size, x, y, ls=0.0):
        pen = SVGPathPen(self.gs, ntos=_fmt)
        k = size / self.upm
        for c in s:
            g = self._glyph(c)
            self.gs[g].draw(TransformPen(pen, (k, 0, 0, -k, x, y)))
            x += self.gs[g].width * k + ls
        return pen.getCommands()

    def text(self, s, size, x, y, fill, anchor="start", ls=0.0):
        w = self.width(s, size, ls)
        if anchor == "middle":
            x -= w / 2
        elif anchor == "end":
            x -= w
        return f'<path d="{self.d(s, size, x, y, ls)}" fill="{fill}"/>'

    def wrap(self, s, size, maxw):
        lines, cur = [], ""
        for word in s.split():
            trial = f"{cur} {word}".strip()
            if cur and self.width(trial, size) > maxw:
                lines.append(cur)
                cur = word
            else:
                cur = trial
        return lines + ([cur] if cur else [])


SANS = Face(SANS_FILE, wght=400, opsz=14)
SANS_MED = Face(SANS_FILE, wght=500, opsz=14)
SANS_SEMI = Face(SANS_FILE, wght=620, opsz=20)
SANS_BOLD = Face(SANS_FILE, wght=760, opsz=32)
MONO = Face(MONO_FILE)


def svg(w, h, body):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="100%" '
            f'role="img" fill="none">\n{body}\n</svg>\n')


def _arc(r, deg_from, deg_to):
    p = lambda d: (r * math.cos(math.radians(d)), r * math.sin(math.radians(d)))
    (x1, y1), (x2, y2) = p(deg_from), p(deg_to)
    return f"M {x1:.1f} {y1:.1f} A {r} {r} 0 0 1 {x2:.1f} {y2:.1f}"


# ───────────────────────────── NAME CARD ───────────────────────────
def hero():
    W, H = 1200, 296
    photo = base64.b64encode((ASSETS / "mjr-cutout.webp").read_bytes()).decode()
    o = [f"""<defs>
  <linearGradient id="heroBg" x1="0%" y1="0%" x2="100%" y2="100%"><stop offset="0%" stop-color="{BG0}"/><stop offset="100%" stop-color="{BG1}"/></linearGradient>
  <linearGradient id="topHi" x1="0%" y1="0%" x2="100%" y2="0%"><stop offset="0%" stop-color="#fff" stop-opacity="0.02"/><stop offset="35%" stop-color="{ACCENT}" stop-opacity="0.5"/><stop offset="70%" stop-color="#fff" stop-opacity="0.08"/><stop offset="100%" stop-color="#fff" stop-opacity="0.02"/></linearGradient>
  <linearGradient id="titleGrad" x1="0%" y1="0%" x2="100%" y2="0%"><stop offset="0%" stop-color="#ffffff"/><stop offset="100%" stop-color="#ddd6fe"/></linearGradient>
  <radialGradient id="ambient" cx="18%" cy="0%" r="65%"><stop offset="0%" stop-color="{DEEP}" stop-opacity="0.16"/><stop offset="100%" stop-color="{DEEP}" stop-opacity="0"/></radialGradient>
  <radialGradient id="ambientR" cx="86%" cy="50%" r="30%"><stop offset="0%" stop-color="{DEEP}" stop-opacity="0.14"/><stop offset="100%" stop-color="{DEEP}" stop-opacity="0"/></radialGradient>
  <radialGradient id="disc" cx="50%" cy="35%" r="65%"><stop offset="0%" stop-color="#5b21b6"/><stop offset="70%" stop-color="#2e1065"/><stop offset="100%" stop-color="#1a0f33"/></radialGradient>
  <pattern id="dots" width="24" height="24" patternUnits="userSpaceOnUse"><circle cx="2" cy="2" r="0.8" fill="#fff" fill-opacity="0.06"/></pattern>
  <clipPath id="heroClip"><rect x="1" y="1" width="1198" height="294" rx="20"/></clipPath>
  <clipPath id="photoClip"><circle cx="0" cy="0" r="78"/><rect x="-62" y="-140" width="124" height="140"/></clipPath>
  <filter id="glow" x="-30%" y="-30%" width="160%" height="160%"><feGaussianBlur stdDeviation="2.4" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>
</defs>
<style>
  .dot {{ animation: pulse 2.6s ease-in-out infinite; }}
  .pg1 {{ opacity: 0; animation: hp 10s ease-in-out 0s infinite; }}
  .pg2 {{ opacity: 0; animation: hp 10s ease-in-out 2.5s infinite; }}
  .pg3 {{ opacity: 0; animation: hp 10s ease-in-out 5s infinite; }}
  .pg4 {{ opacity: 0; animation: hp 10s ease-in-out 7.5s infinite; }}
  @keyframes pulse {{ 0%, 100% {{ opacity: 1; }} 50% {{ opacity: 0.35; }} }}
  @keyframes hp {{ 0%, 100% {{ opacity: 0; }} 8%, 22% {{ opacity: 0.9; }} 30% {{ opacity: 0; }} }}
</style>
<g clip-path="url(#heroClip)">
  <rect width="{W}" height="{H}" fill="url(#heroBg)"/>
  <rect width="{W}" height="{H}" fill="url(#dots)"/>
  <rect width="{W}" height="{H}" fill="url(#ambient)"/>
  <rect width="{W}" height="{H}" fill="url(#ambientR)"/>"""]

    sw = SANS_MED.width(STATUS, 14.5)
    o.append(f'  <rect x="64" y="45" width="{sw + 44:.0f}" height="30" rx="15" fill="#140f22" stroke="{STROKE}"/>')
    o.append(f'  <circle cx="79" cy="60" r="3.5" fill="{ACCENT}" class="dot"/>')
    o.append("  " + SANS_MED.text(STATUS, 14.5, 92, 65, ACCENT_HI))
    o.append("  " + SANS_BOLD.text(NAME, 62, 62, 152, "url(#titleGrad)", ls=-0.6))
    o.append("  " + SANS.text(BIO, 19, 64, 190, MUTED))
    x = 64
    for i, p in enumerate(PILLS, 1):
        w = MONO.width(p, 14) + 36
        o.append(f'  <rect x="{x}" y="214" width="{w:.0f}" height="34" rx="9" fill="#140f22" stroke="{STROKE}"/>')
        o.append(f'  <rect x="{x}" y="214" width="{w:.0f}" height="34" rx="9" fill="{DEEP}" fill-opacity="0.08" stroke="{ACCENT}" stroke-width="1.2" class="pg{i}"/>')
        o.append("  " + MONO.text(p, 14, x + w / 2, 236, "#ddd6fe", anchor="middle"))
        x += w + 12

    ring = f'stroke="{ACCENT}" stroke-opacity="0.7" stroke-width="1.4"'
    o.append(f"""  <g transform="translate(1036 150)">
    <circle r="112" stroke="#211a33"/>
    <circle r="112" stroke="{ACCENT}" stroke-opacity="0.55" stroke-width="1.3" stroke-dasharray="52 652" stroke-linecap="round">
      <animateTransform attributeName="transform" type="rotate" from="0" to="360" dur="18s" repeatCount="indefinite"/>
    </circle>
    <circle r="96" stroke="#2a2140" stroke-dasharray="4 6"/>
    <g>
      <animateTransform attributeName="transform" type="rotate" from="360" to="0" dur="26s" repeatCount="indefinite"/>
      <circle cx="96" cy="0" r="3.2" fill="{ACCENT}" filter="url(#glow)"/>
      <circle cx="-96" cy="0" r="2.5" fill="{DIM}"/>
    </g>
    <circle r="78" fill="url(#disc)"/>
    <image href="data:image/webp;base64,{photo}" x="-100" y="-122" width="200" height="197" clip-path="url(#photoClip)" preserveAspectRatio="xMidYMax meet"/>
    <path d="M -78 0 A 78 78 0 0 0 78 0" {ring}/>
    <path d="{_arc(78, 180, 218)}" {ring}/>
    <path d="{_arc(78, 322, 360)}" {ring}/>
    <rect x="-34" y="66" width="68" height="24" rx="12" fill="{DEEP}" stroke="{ACCENT_HI}" stroke-opacity="0.6"/>
    {MONO.text(MONOGRAM, 13, 0, 83, "#ffffff", anchor="middle", ls=2.5)}
  </g>
</g>
<rect x="1" y="1" width="1198" height="294" rx="20" stroke="#211a33" stroke-width="1.2"/>
<line x1="80" y1="1.2" x2="1120" y2="1.2" stroke="url(#topHi)" stroke-width="1.2"/>""")
    return svg(W, H, "\n".join(o))


# ───────────────────────────── SHARED HUB PARTS ────────────────────
HUB_W, HUB_H = 1200, 524
CARDS = [(8, 12), (724, 12), (8, 288), (724, 288)]


def hub_defs():
    return f"""<defs>
  <linearGradient id="cardSurf" x1="0%" y1="0%" x2="0%" y2="100%"><stop offset="0%" stop-color="{SURF0}"/><stop offset="100%" stop-color="{SURF1}"/></linearGradient>
  <radialGradient id="centerGlow" cx="50%" cy="50%" r="50%"><stop offset="0%" stop-color="{DEEP}" stop-opacity="0.28"/><stop offset="100%" stop-color="{DEEP}" stop-opacity="0"/></radialGradient>
  <filter id="glow" x="-30%" y="-30%" width="160%" height="160%"><feGaussianBlur stdDeviation="2.4" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>
</defs>
<circle cx="600" cy="262" r="120" fill="url(#centerGlow)"/>"""


def card(x0, y0, idx, title, body, tags):
    o = [f'<rect x="{x0}" y="{y0}" width="468" height="224" rx="18" fill="url(#cardSurf)" stroke="{STROKE}" stroke-width="1.3"/>',
         f'<line x1="{x0 + 26}" y1="{y0 + 1.2}" x2="{x0 + 180}" y2="{y0 + 1.2}" stroke="{ACCENT}" stroke-opacity="0.55" stroke-width="1.3"/>',
         f'<circle cx="{x0 + 30}" cy="{y0 + 34}" r="4" fill="{ACCENT}"/>',
         SANS_SEMI.text(title, 22, x0 + 46, y0 + 42, TEXT),
         MONO.text(f"{idx:02d}", 12, x0 + 442, y0 + 40, DIM, anchor="end")]
    for i, line in enumerate(SANS.wrap(body, 16, 412)[:4]):
        o.append(SANS.text(line, 16, x0 + 26, y0 + 78 + i * 25, MUTED))
    o.append(f'<line x1="{x0 + 26}" y1="{y0 + 168}" x2="{x0 + 442}" y2="{y0 + 168}" stroke="{DIVIDER}"/>')
    o.append(MONO.text("  ·  ".join(tags), 13, x0 + 26, y0 + 199, ACCENT))
    return "\n".join(o)


def cards(items):
    return "\n".join(card(x, y, i + 1, *items[i]) for i, (x, y) in enumerate(CARDS))


# ───────────────────────────── ABOUT HUB (heartbeat lifeline) ──────
def about_hub():
    ecg = [(0, 0), (20, 0), (27, -8), (34, 12), (42, -24), (49, 18), (56, -6), (62, 0), (74, 0), (90, 92)]
    o = [hub_defs(), cards(ABOUT)]
    for i, (sx, sy) in enumerate([(1, 1), (-1, 1), (1, -1), (-1, -1)]):
        px = 476 if sx == 1 else 724
        py = 136 if sy == 1 else 388
        pts = [(dx * sx, dy * sy) for dx, dy in ecg]
        absd = "M " + " L ".join(f"{px + dx:g} {py + dy:g}" for dx, dy in pts)
        reld = "M " + " L ".join(f"{dx:.1f} {dy:.1f}" for dx, dy in pts)
        b = f"{i * 0.6:.1f}s"
        o.append(f"""<circle cx="{px}" cy="{py}" r="4" fill="{SURF1}" stroke="{ACCENT}" stroke-width="1.6"/>
<path d="{absd}" stroke="{TRACK}" stroke-width="1.6" stroke-linejoin="round" stroke-linecap="round"/>
<path d="{absd}" pathLength="270" stroke="{ACCENT}" stroke-width="2.2" stroke-linejoin="round" stroke-linecap="round" stroke-dasharray="50 220" filter="url(#glow)">
  <animate attributeName="stroke-dashoffset" from="270" to="0" dur="2.6s" begin="{b}" repeatCount="indefinite"/>
</path>
<circle cx="{px}" cy="{py}" r="3.2" fill="#f5f3ff" filter="url(#glow)">
  <animateMotion path="{reld}" dur="2.6s" begin="{b}" repeatCount="indefinite"/>
</circle>""")
    l1, l2 = ABOUT_CORE
    o.append(f"""<g>
  <circle cx="600" cy="262" r="62" stroke="{ACCENT}" stroke-opacity="0.22" stroke-width="1.2">
    <animate attributeName="r" values="56;68;56" dur="2.6s" repeatCount="indefinite"/>
    <animate attributeName="stroke-opacity" values="0.4;0.08;0.4" dur="2.6s" repeatCount="indefinite"/>
  </circle>
  <circle cx="600" cy="262" r="55" stroke="#2f2547" stroke-width="1.2" stroke-dasharray="6 5">
    <animateTransform attributeName="transform" type="rotate" from="0 600 262" to="360 600 262" dur="22s" repeatCount="indefinite"/>
  </circle>
  <circle cx="600" cy="262" r="46" fill="#0f0b1a" stroke="{ACCENT}" stroke-width="1.8" filter="url(#glow)"/>
  <circle cx="600" cy="262" r="40" stroke="#241c38"/>
  {MONO.text(l1, 9.5, 600, 257, ACCENT, anchor="middle", ls=1.2)}
  {SANS_BOLD.text(l2, 14.5, 600, 276, TEXT, anchor="middle")}
</g>""")
    return svg(HUB_W, HUB_H, "\n".join(o))


# ───────────────────────────── PRODUCTS HUB (MJR chip + circuit bus) ──
def products_hub():
    # Two bus lanes per card, routed from the chip's side pins to the card edge (top-left
    # quadrant); the other quadrants mirror these around the chip centre (600, 262).
    lane_a = [(554, 240), (546, 240), (534, 228), (534, 134), (520, 120), (476, 120)]
    lane_b = [(554, 254), (530, 254), (518, 242), (518, 150), (504, 136), (476, 136)]
    o = [hub_defs(), cards(PRODUCTS)]
    q = 0
    for sx, sy in [(1, 1), (-1, 1), (1, -1), (-1, -1)]:
        for li, lane in enumerate((lane_a, lane_b)):
            pts = [(x if sx == 1 else HUB_W - x, y if sy == 1 else HUB_H - y) for x, y in lane]
            d = "M " + " L ".join(f"{x:g} {y:g}" for x, y in pts)
            ex, ey = pts[-1]
            dur = 2.8 if li == 0 else 3.4
            o.append(f'<path d="{d}" stroke="{TRACK}" stroke-width="2" stroke-linejoin="round"/>')
            o.append(f'<path d="{d}" stroke="{DEEP}" stroke-opacity="0.75" stroke-width="1.2" stroke-dasharray="2 7" stroke-linejoin="round">'
                     f'<animate attributeName="stroke-dashoffset" from="9" to="0" dur="0.6s" repeatCount="indefinite"/></path>')
            for k in range(2):
                b = f"{q * 0.35 + k * dur / 2:.2f}s"
                o.append(f'<rect x="-4" y="-1.6" width="8" height="3.2" rx="1.2" fill="#ede9fe" filter="url(#glow)" opacity="0">'
                         f'<animateMotion path="{d}" dur="{dur}s" begin="{b}" repeatCount="indefinite" rotate="auto"/>'
                         f'<animate attributeName="opacity" values="0;1;1;0" keyTimes="0;0.1;0.85;1" dur="{dur}s" begin="{b}" repeatCount="indefinite"/></rect>')
            o.append(f'<rect x="{ex - 3.5:g}" y="{ey - 3.5:g}" width="7" height="7" rx="1.5" fill="{SURF1}" stroke="{ACCENT}" stroke-width="1.4"/>')
            q += 1

    cx, cy, h = 600, 262, 46
    pins = []
    for t in (-28, -14, 0, 14, 28):
        pins.append(f'<rect x="{cx + t - 2.5}" y="{cy - h - 9}" width="5" height="9" rx="1" fill="#3b2d5e"/>')
        pins.append(f'<rect x="{cx + t - 2.5}" y="{cy + h}" width="5" height="9" rx="1" fill="#3b2d5e"/>')
    for t in (-22, -8, 8, 22):
        pins.append(f'<rect x="{cx - h - 8}" y="{cy + t - 2.5}" width="8" height="5" rx="1" fill="{ACCENT}" fill-opacity="0.85"/>')
        pins.append(f'<rect x="{cx + h}" y="{cy + t - 2.5}" width="8" height="5" rx="1" fill="{ACCENT}" fill-opacity="0.85"/>')
    o.append(f"""<g>
  <rect x="{cx - h - 14}" y="{cy - h - 14}" width="{2 * h + 28}" height="{2 * h + 28}" rx="22" stroke="{ACCENT}" stroke-opacity="0.25">
    <animate attributeName="stroke-opacity" values="0.4;0.05;0.4" dur="2.8s" repeatCount="indefinite"/>
  </rect>
  {''.join(pins)}
  <rect x="{cx - h}" y="{cy - h}" width="{2 * h}" height="{2 * h}" rx="14" fill="#0f0b1a" stroke="{ACCENT}" stroke-width="1.8" filter="url(#glow)"/>
  <rect x="{cx - h + 8}" y="{cy - h + 8}" width="{2 * h - 16}" height="{2 * h - 16}" rx="9" stroke="#2f2547" stroke-dasharray="3 4"/>
  <clipPath id="die"><rect x="{cx - h + 8}" y="{cy - h + 8}" width="{2 * h - 16}" height="{2 * h - 16}" rx="9"/></clipPath>
  <g clip-path="url(#die)">
    <rect x="{cx - h}" y="{cy - h}" width="{2 * h}" height="10" fill="{ACCENT}" fill-opacity="0.12">
      <animate attributeName="y" values="{cy - h};{cy + h};{cy - h}" dur="4s" repeatCount="indefinite"/>
    </rect>
  </g>
  {SANS_BOLD.text(MONOGRAM, 25, cx, cy + 6, TEXT, anchor="middle", ls=1)}
  {MONO.text("BUILDS", 8.5, cx, cy + 22, ACCENT, anchor="middle", ls=2)}
  <circle cx="{cx - h + 15}" cy="{cy - h + 15}" r="2.2" fill="{ACCENT}"><animate attributeName="opacity" values="1;0.25;1" dur="1.4s" repeatCount="indefinite"/></circle>
</g>""")
    return svg(HUB_W, HUB_H, "\n".join(o))


def main():
    out = {"hero-card.svg": hero(), "about-hub.svg": about_hub(), "products-hub.svg": products_hub()}
    for name, data in out.items():
        (ASSETS / name).write_text(data)
        print(f"wrote assets/{name}  ({len(data) // 1024} KB)")


if __name__ == "__main__":
    main()
