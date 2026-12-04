"""Quiklee channel branding: profile picture and banner, rendered at YouTube's sizes.

    python3 channel/branding/build_branding.py
    node src/render/screenshot.cjs channel/branding/profile.html channel/branding/quiklee-profile.png 800 800
    node src/render/screenshot.cjs channel/branding/banner.html  channel/branding/quiklee-banner.png 2048 1152

YouTube limits (checked 2026): profile picture 800x800 recommended (shown as a circle, as small as 98x98),
JPG/PNG/BMP/GIF, 4 MB max. Banner 2048x1152 recommended (min 1024x576, 16:9), 6 MB max; text and logo must sit
inside the centre 1235x338 safe area, which every device shows. Desktop shows the full width x the middle ~338-423 px.
"""
import base64
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
FONT = {w: base64.b64encode((ROOT / f"assets/fonts/Caveat-{w}.ttf").read_bytes()).decode() for w in (400, 700)}

INK = "#16181c"; BOARD = "#22252b"; CHALK = "#f3efe6"; RED = "#d23b2c"; TAPE = "#f2c230"; PAPER = "#efe8dc"; MUTED = "#8b8f98"

CSS = (f"@font-face{{font-family:Cav;src:url(data:font/ttf;base64,{FONT[700]}) format('truetype');font-weight:700}}"
       f"@font-face{{font-family:Cav;src:url(data:font/ttf;base64,{FONT[400]}) format('truetype');font-weight:400}}"
       "*{margin:0;padding:0}body{overflow:hidden}svg{display:block}")

ROUGH = ('<filter id="rough"><feTurbulence type="fractalNoise" baseFrequency="0.035" numOctaves="2" seed="7"/>'
         '<feDisplacementMap in="SourceGraphic" scale="3"/></filter>'
         '<filter id="grain"><feTurbulence type="fractalNoise" baseFrequency="0.9" numOctaves="2" seed="2"/>'
         '<feColorMatrix values="0 0 0 0 1  0 0 0 0 1  0 0 0 0 1  0 0 0 0.05 0"/></filter>')


def q_mark(cx, cy, r, sw):
    """The Quiklee mark: a magnifying glass drawn as a Q, a masked stick-figure face in the lens."""
    k = r / 100  # face drawn for r = 100
    return f'''<g filter="url(#rough)">
  <circle cx="{cx}" cy="{cy}" r="{r}" fill="{PAPER}" stroke="{CHALK}" stroke-width="{sw}"/>
  <circle cx="{cx}" cy="{cy}" r="{r - sw * 0.5}" fill="none" stroke="{INK}" stroke-width="{sw * 0.18}" opacity="0.25"/>
  <g transform="translate({cx},{cy}) scale({k})">
    <circle cx="0" cy="8" r="56" fill="#fbf6ee" stroke="{INK}" stroke-width="9"/>
    <path d="M-66,-6 C-40,-22 40,-22 66,-6 L60,18 C30,8 -30,8 -60,18 Z" fill="{INK}"/>
    <circle cx="-22" cy="2" r="9" fill="#fbf6ee"/><circle cx="22" cy="2" r="9" fill="#fbf6ee"/>
    <circle cx="-17" cy="3" r="5" fill="{INK}"/><circle cx="27" cy="3" r="5" fill="{INK}"/>
    <path d="M-18,34 Q6,48 26,30" fill="none" stroke="{INK}" stroke-width="7" stroke-linecap="round"/>
    <path d="M-30,-48 L-26,-70 M0,-50 L2,-74 M28,-48 L34,-70" stroke="{INK}" stroke-width="8" stroke-linecap="round"/>
  </g>
  <path d="M{cx + r * 0.62},{cy + r * 0.62} L{cx + r * 1.32},{cy + r * 1.32}" stroke="{RED}" stroke-width="{sw * 1.7}" stroke-linecap="round"/>
  <path d="M{cx + r * 0.62},{cy + r * 0.62} L{cx + r * 1.32},{cy + r * 1.32}" stroke="{INK}" stroke-width="{sw * 0.25}" stroke-linecap="round" opacity="0.35"/>
</g>'''


def profile():
    W = 800
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{W}" viewBox="0 0 {W} {W}"><defs>{ROUGH}</defs>
<rect width="{W}" height="{W}" fill="{BOARD}"/><rect width="{W}" height="{W}" filter="url(#grain)"/>
<circle cx="400" cy="400" r="372" fill="none" stroke="{TAPE}" stroke-width="16" stroke-dasharray="46 26" opacity="0.9"/>
{q_mark(352, 346, 222, 36)}
</svg>'''
    (HERE / "profile.html").write_text(f"<!DOCTYPE html><html><head><meta charset='utf-8'><style>{CSS}</style></head><body>{svg}</body></html>")


def tape(x1, y1, x2, y2, w=70, text="CRIME SCENE - DO NOT CROSS - "):
    import math
    L = math.hypot(x2 - x1, y2 - y1); a = math.degrees(math.atan2(y2 - y1, x2 - x1))
    words = (text * 20)[: int(L / 17)]
    return (f'<g transform="translate({x1},{y1}) rotate({a:.2f})"><rect x="0" y="{-w / 2}" width="{L}" height="{w}" fill="{TAPE}"/>'
            f'<text x="20" y="{w * 0.2}" font-family="Cav" font-weight="700" font-size="{w * 0.62}" fill="{INK}" letter-spacing="2">{words}</text></g>')


def chalk_outline(x, y, s):
    return (f'<g transform="translate({x},{y}) rotate(-78) scale({s})" fill="none" stroke="{CHALK}" stroke-width="7" stroke-linecap="round" '
            f'stroke-linejoin="round" filter="url(#rough)" opacity="0.85">'
            '<circle cx="0" cy="-120" r="46"/><path d="M0,-74 L6,40 M6,40 L-50,130 M6,40 L70,120 M2,-40 L-80,-90 M2,-40 L90,-10 L120,-60"/></g>')


def polaroid(x, y, rot, inner):
    return (f'<g transform="translate({x},{y}) rotate({rot})"><rect x="-90" y="-100" width="180" height="210" fill="{PAPER}" stroke="{INK}" stroke-width="4"/>'
            f'<rect x="-74" y="-84" width="148" height="140" fill="#3a3e46"/>{inner}'
            f'<circle cx="0" cy="-92" r="11" fill="{RED}" stroke="{INK}" stroke-width="3"/></g>')


def banner():
    W, H = 2048, 1152
    sx0, sy0, sw_, sh_ = (W - 1235) / 2, (H - 338) / 2, 1235, 338  # safe area
    q = q_mark(sx0 + 165, sy0 + 150, 100, 20)
    suspect = ('<g stroke="#fbf6ee" stroke-width="5" fill="none" stroke-linecap="round"><circle cx="0" cy="-30" r="26"/>'
               '<path d="M0,-4 L0,40 M0,8 L-26,30 M0,8 L26,30"/></g><text x="0" y="-12" text-anchor="middle" font-family="Cav" font-weight="700" font-size="44" fill="' + TAPE + '">?</text>')
    loot = (f'<g><rect x="-44" y="-30" width="88" height="56" rx="8" fill="#6b7a3a" stroke="#fbf6ee" stroke-width="4"/>'
            f'<text x="0" y="12" text-anchor="middle" font-family="Cav" font-weight="700" font-size="40" fill="#fbf6ee">$</text></g>')
    fp = "".join(f'<path d="M0,{-r} a{r * 0.8},{r} 0 1,1 -0.1,0" fill="none" stroke="{MUTED}" stroke-width="4" opacity="0.5"/>' for r in (14, 26, 38, 50))
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}"><defs>{ROUGH}</defs>
<rect width="{W}" height="{H}" fill="{BOARD}"/><rect width="{W}" height="{H}" filter="url(#grain)"/>
<!-- decoration outside the safe area: seen on TV and partly on desktop, cropped on phones -->
{chalk_outline(205, 900, 1.15)}
<g transform="translate(1800,420) rotate(8)"><rect x="-150" y="-46" width="300" height="88" rx="10" fill="none" stroke="{RED}" stroke-width="7"/>
<text x="0" y="20" text-anchor="middle" font-family="Cav" font-weight="700" font-size="64" fill="{RED}">CASE FILE</text></g>
{polaroid(1790, 700, 6, f'<g transform="translate(0,0)">{loot}</g>')}
{polaroid(250, 330, -7, f'<g transform="translate(0,-10)">{suspect}</g>')}
<path d="M250,240 C600,170 1450,150 1790,610" fill="none" stroke="{RED}" stroke-width="5" opacity="0.8"/>
{tape(-60, 120, 820, -40, 64)}{tape(1300, 1190, 2120, 900, 64)}
<!-- safe area: logo, name, tagline -->
{q}
<text x="{sx0 + 278}" y="{sy0 + 222}" font-family="Cav" font-weight="700" font-size="250" fill="{CHALK}" filter="url(#rough)">uiklee</text>
<text x="{sx0 + 830}" y="{sy0 + 150}" font-family="Cav" font-weight="700" font-size="70" fill="{TAPE}">Crime stories,</text>
<text x="{sx0 + 830}" y="{sy0 + 228}" font-family="Cav" font-weight="700" font-size="70" fill="{TAPE}">told quickly.</text>
<text x="{sx0 + 832}" y="{sy0 + 292}" font-family="Cav" font-weight="400" font-size="44" fill="{MUTED}">a new case every day</text>
</svg>'''
    (HERE / "banner.html").write_text(f"<!DOCTYPE html><html><head><meta charset='utf-8'><style>{CSS}</style></head><body>{svg}</body></html>")
    # a copy with the safe area marked, for checking
    marked = svg.replace("</svg>", f'<rect x="{sx0}" y="{sy0}" width="{sw_}" height="{sh_}" fill="none" stroke="#00e5ff" stroke-width="4" stroke-dasharray="16 10"/>'
                                    f'<rect x="0" y="{(H - 423) / 2}" width="{W}" height="423" fill="none" stroke="#ff00e5" stroke-width="3" stroke-dasharray="8 8"/></svg>')
    (HERE / "banner-check.html").write_text(f"<!DOCTYPE html><html><head><meta charset='utf-8'><style>{CSS}</style></head><body>{marked}</body></html>")


def simple_q(variant):
    """Minimal mark: one bold Q with a single small crime detail. variant: mask | tape | print"""
    W = 800
    if variant == "mask":    # a thief's eye-mask sits inside the Q's bowl
        detail = (f'<path d="M262,360 C330,326 470,326 538,360 L528,418 C470,398 330,398 272,418 Z" fill="{RED}"/>'
                  f'<ellipse cx="352" cy="378" rx="30" ry="20" fill="{BOARD}"/><ellipse cx="448" cy="378" rx="30" ry="20" fill="{BOARD}"/>'
                  f'<circle cx="360" cy="380" r="9" fill="{CHALK}"/><circle cx="456" cy="380" r="9" fill="{CHALK}"/>')
        tail = f'<path d="M455,470 L590,612" stroke="{CHALK}" stroke-width="58" stroke-linecap="round"/>'
    elif variant == "tape":  # the Q's tail is a strip of crime-scene tape
        detail = ""
        tail = (f'<g transform="translate(440,470) rotate(42)"><rect x="0" y="-30" width="230" height="60" fill="{TAPE}" stroke="{INK}" stroke-width="5"/>'
                f'<path d="M40,-30 l-28,60 M95,-30 l-28,60 M150,-30 l-28,60 M205,-30 l-28,60" stroke="{INK}" stroke-width="14"/></g>')
    else:                    # a red fingerprint swirl in the bowl
        detail = "".join(f'<path d="M400,{400 - r} a{r * 0.82},{r} 0 1,1 -0.1,0" fill="none" stroke="{RED}" stroke-width="9" opacity="0.9"/>'
                         for r in (18, 36, 54, 72))
        tail = f'<path d="M455,470 L590,612" stroke="{CHALK}" stroke-width="58" stroke-linecap="round"/>'
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{W}" viewBox="0 0 {W} {W}"><defs>{ROUGH}</defs>'
           f'<rect width="{W}" height="{W}" fill="{BOARD}"/><rect width="{W}" height="{W}" filter="url(#grain)"/>'
           f'<g filter="url(#rough)"><circle cx="400" cy="385" r="200" fill="none" stroke="{CHALK}" stroke-width="64"/>{tail}{detail}</g></svg>')
    (HERE / f"q-{variant}.html").write_text(f"<!DOCTYPE html><html><head><meta charset='utf-8'><style>{CSS}</style></head><body>{svg}</body></html>")


def print_q(cx, cy, k):
    """The chosen mark: chalk Q with a red fingerprint in the bowl. (cx, cy) = bowl centre, k = scale (1 = 800 px icon)."""
    rings = "".join(f'<path d="M{cx},{cy + 15 * k - r * k} a{r * 0.82 * k},{r * k} 0 1,1 -0.1,0" fill="none" stroke="{RED}" '
                    f'stroke-width="{9 * k}" opacity="0.9"/>' for r in (18, 36, 54, 72))
    return (f'<g filter="url(#rough)"><circle cx="{cx}" cy="{cy}" r="{200 * k}" fill="none" stroke="{CHALK}" stroke-width="{64 * k}"/>'
            f'<path d="M{cx + 55 * k},{cy + 85 * k} L{cx + 190 * k},{cy + 227 * k}" stroke="{CHALK}" stroke-width="{58 * k}" stroke-linecap="round"/>'
            f'{rings}</g>')


def banner_print():
    """Banner matching the fingerprint Q: the Q mark is the first letter of the name; quiet decoration outside the safe area."""
    W, H = 2048, 1152
    sx0, sy0 = (W - 1235) / 2, (H - 338) / 2
    smudges = "".join(f'<g transform="translate({x},{y}) rotate({a}) scale({s})" opacity="0.22">'
                      + "".join(f'<path d="M0,{-r} a{r * 0.82},{r} 0 1,1 -0.1,0" fill="none" stroke="{RED}" stroke-width="7"/>' for r in (16, 32, 48, 64, 80))
                      + "</g>" for x, y, a, s in ((210, 300, -20, 1.3), (1860, 860, 25, 1.5), (1780, 250, 10, 0.9), (330, 900, -35, 1.0)))
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}"><defs>{ROUGH}</defs>
<rect width="{W}" height="{H}" fill="{BOARD}"/><rect width="{W}" height="{H}" filter="url(#grain)"/>
{smudges}
{print_q(sx0 + 175, sy0 + 150, 0.5)}
<text x="{sx0 + 298}" y="{sy0 + 228}" font-family="Cav" font-weight="700" font-size="270" fill="{CHALK}" filter="url(#rough)">uiklee</text>
<path d="M{sx0 + 855},{sy0 + 110} v150" stroke="{RED}" stroke-width="6" stroke-linecap="round"/>
<text x="{sx0 + 885}" y="{sy0 + 165}" font-family="Cav" font-weight="700" font-size="62" fill="{CHALK}">Crime stories,</text>
<text x="{sx0 + 885}" y="{sy0 + 238}" font-family="Cav" font-weight="700" font-size="62" fill="{RED}">told quickly.</text>
</svg>'''
    (HERE / "banner-print.html").write_text(f"<!DOCTYPE html><html><head><meta charset='utf-8'><style>{CSS}</style></head><body>{svg}</body></html>")
    marked = svg.replace("</svg>", f'<rect x="{sx0}" y="{sy0}" width="1235" height="338" fill="none" stroke="#00e5ff" stroke-width="4" stroke-dasharray="16 10"/>'
                                    f'<rect x="0" y="{(H - 423) / 2}" width="{W}" height="423" fill="none" stroke="#ff00e5" stroke-width="3" stroke-dasharray="8 8"/></svg>')
    (HERE / "banner-print-check.html").write_text(f"<!DOCTYPE html><html><head><meta charset='utf-8'><style>{CSS}</style></head><body>{marked}</body></html>")


if __name__ == "__main__":
    banner_print()
    profile(); banner()
    for v in ("mask", "tape", "print"):
        simple_q(v)
    print("ok")
