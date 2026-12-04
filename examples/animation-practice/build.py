"""Silent animation practice scenes for the rigged characters (src/sketch/rig.py).

    python examples/animation-practice/build.py            # writes projects/animation-practice/compositions/*.html
Then render each with:  node src/render/capture.cjs <html> <mp4> 30
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src" / "sketch"))
from kit import *  # noqa
from rig import rig, RIG_JS, BOIL_DEFS, IRIS

OUT = ROOT / "projects" / "animation-practice" / "compositions"
GROUND_Y = 900


def feet(s):  # rig y so that the feet stand on the ground line
    return GROUND_Y - 158 * s


GROUND = (f'<path d="M-200,{GROUND_Y + 2} C400,{GROUND_Y - 4} 1200,{GROUND_Y + 6} 2200,{GROUND_Y}" stroke="{INK}" stroke-width="5" fill="none" filter="url(#boil)"/>'
          + "".join(f'<path d="M{x},{GROUND_Y + 2} l8,-16 m4,16 l6,-12" stroke="{INK}" stroke-width="3" fill="none"/>' for x in (180, 640, 1150, 1610)))


def dust(did, x, y, n=3):
    return f'<g id="{did}" opacity="0">' + "".join(
        f'<circle cx="{x + i * 26 - 26}" cy="{y - (i % 2) * 10}" r="{14 - i * 2}" fill="#d8ccb6" stroke="{INK}" stroke-width="3"/>' for i in range(n)) + "</g>"


def build(name, dur, svg, js, overlay=""):
    (OUT / f"{name}.html").write_text(page(name, dur, f"<defs>{BOIL_DEFS}</defs>" + svg, RIG_JS + js + "\nrigDone();", overlay=overlay),
                                      encoding="utf-8")
    print("built", name)


# ------------------------------------------------------------------ 1. walk in, settle, wave
def p1():
    s = 2.0
    svg = f'''{GROUND}
{rig("stick", 0, feet(s), s, "stick")}
{bubble("hi", 900, 330, "Hi! I'm Stick.", 56)}'''
    js = '''
rigInit("stick", { x: -130 });
walk("stick", 0.3, 510, 3.0, 8);
pose("stick", { look: 0.2, head: -6 }, 3.5, 0.3);
wave("stick", 3.9, 3);
talk("stick", 4.1, 1.4);
popAnt("#hi", 4.2);
tl.to("#hi", { opacity: 0, scale: 0.6, transformOrigin: "0% 100%", duration: 0.25, ease: "back.in(2)" }, 6.6);
pose("stick", { head: 7, brow: 8, mouth: "smile" }, 6.9, 0.35);
'''
    build("p1-walk-wave", 8.0, svg, js)


# ------------------------------------------------------------------ 2. conversation with a reaction
def p2():
    s = 2.0
    svg = f'''{GROUND}
{table("table", 960, GROUND_Y - 196, 1.4, hidden=False)}
{rig("jfk", 600, feet(s), s, "jfk")}
{rig("khr", 1320, feet(s), s, "khrushchev")}
{dust("slam", 1210, GROUND_Y - 250, 3)}'''
    js = '''
rigInit("jfk", { look: 0.6 });
rigInit("khr", { face: -1, look: 0.6 });
zoom(960, 560, 1.1, 0, 10);
// JFK explains, Khrushchev listens
talk("jfk", 0.4, 2.6); gesture("jfk", 0.5, 3); nod("jfk", 1.8, 1);
blinkAt("khr", 1.2); nod("khr", 2.0, 1);
pose("jfk", { upperR: -10, foreR: 6, upperL: 10, foreL: -6 }, 3.0, 0.4);
// Khrushchev winds up (anticipation) and slams the table
pose("khr", { brow: 16, mouth: "frown", lean: -8 }, 3.2, 0.3);
pose("khr", { upperR: -175, foreR: -30 }, 3.4, 0.35, "back.out(1.4)");
pose("khr", { upperR: -40, foreR: -5, lean: 10 }, 3.85, 0.12, "power3.in");
tl.to("#table", { y: "+=8", duration: 0.05, yoyo: true, repeat: 3 }, 3.97); shake(3.97, 3);
tl.fromTo("#slam", { opacity: 1, scale: 0.4, transformOrigin: "50% 100%" }, { opacity: 0, scale: 1.6, duration: 0.6, ease: "power2.out" }, 3.97);
talk("khr", 4.1, 2.5);
tl.to(RIGS["khr"], { foreR: -60, duration: 0.18, yoyo: true, repeat: 5, ease: "sine.inOut" }, 4.3);
// JFK recoils, then recovers calmly
pose("jfk", { lean: -12, sy: 0.96, brow: -10, mouth: "o", look: 0.9 }, 4.0, 0.18, "power2.out");
pose("khr", { lean: 0, upperR: -10, foreR: 6 }, 6.6, 0.4);
pose("jfk", { lean: 0, sy: 1, brow: 0, mouth: "smile", upperL: -25, foreL: -95, upperR: -25, foreR: -95 }, 6.8, 0.45);
talk("jfk", 7.2, 1.7); nod("jfk", 7.4, 2);
pose("khr", { brow: 4, mouth: "flat" }, 7.6, 0.4); blinkAt("khr", 8.3); pose("khr", { head: -6 }, 8.6, 0.5);
'''
    build("p2-conversation", 10.0, svg, js)


# ------------------------------------------------------------------ 3. surprise, jump, run
def p3():
    s = 2.0
    crate = (f'<g id="crate" transform="translate(1350,{GROUND_Y})" opacity="0"><g filter="url(#boil)">'
             f'<rect x="-150" y="-230" width="300" height="230" fill="{WOOD}" stroke="{INK}" stroke-width="6"/>'
             f'<path d="M-150,-230 L150,0 M150,-230 L-150,0" stroke="#8a6a3a" stroke-width="8"/></g>'
             f'<g transform="translate(0,-115) rotate(-8)"><rect x="-120" y="-38" width="240" height="70" rx="8" fill="none" stroke="{SU}" stroke-width="7"/>'
             f'<text y="16" text-anchor="middle" font-family="Cav" font-weight="700" font-size="52" fill="{SU}">TOP SECRET</text></g></g>')
    svg = f'''{GROUND}
{crate}
{rig("stick", 600, feet(s), s, "stick")}
<text id="bang" x="760" y="250" text-anchor="middle" font-family="Cav" font-weight="700" font-size="120" fill="{SU}" opacity="0">!</text>
{dust("d1", 1320, GROUND_Y, 4)}{dust("d2", 560, GROUND_Y, 3)}'''
    js = '''
rigInit("stick", { look: 0.8 });
blinkAt("stick", 0.5);
dropIn("#crate", 0.9, 700);
tl.fromTo("#d1", { opacity: 1, scale: 0.3, transformOrigin: "50% 100%" }, { opacity: 0, scale: 1.8, duration: 0.6 }, 1.55); shake(1.55, 3);
popAnt("#bang", 1.6); tl.to("#bang", { opacity: 0, duration: 0.2 }, 2.6);
pose("stick", { mouth: "o", brow: 14 }, 1.6, 0.1);
jump("stick", 1.7, 160);
pose("stick", { look: 1, head: 8 }, 2.8, 0.3);
walk("stick", 3.1, 140, 1.0, 3);
pose("stick", { lean: 10, head: 14 }, 4.2, 0.3); // peers at the crate
tl.to("#crate", { rotation: 4, transformOrigin: "50% 100%", duration: 0.07, yoyo: true, repeat: 5 }, 4.7);
pose("stick", { mouth: "wide", brow: 18, lean: -10, sy: 1.06 }, 4.75, 0.12, "power2.out");
turn("stick", 5.05, -1);
run("stick", 5.3, -900, 1.3, 6);
tl.fromTo("#d2", { opacity: 1, x: 140, scale: 0.4, transformOrigin: "50% 100%" }, { opacity: 0, scale: 1.4, duration: 0.5 }, 5.35);
'''
    build("p3-surprise-run", 7.0, svg, js)


# ------------------------------------------------------------------ 4. explainer + iris transition + map
def p4():
    s = 2.0
    bars = "".join(f'<rect class="bar" x="{1010 + i * 170}" y="{780 - h}" width="110" height="{h}" fill="{c}" stroke="{INK}" stroke-width="5"/>'
                   f'<text class="blab" x="{1065 + i * 170}" y="830" text-anchor="middle" font-family="Cav" font-weight="700" font-size="40" fill="{INK}" opacity="0">{l}</text>'
                   for i, (h, c, l) in enumerate([(120, US, "1959"), (230, US, "1960"), (300, SU, "1961"), (470, SU, "1962")]))
    partA = f'''<g id="partA">{GROUND}
  <rect x="930" y="230" width="780" height="620" rx="16" fill="#fbf8f0" stroke="{INK}" stroke-width="6" filter="url(#boil)"/>
  <text id="btitle" x="1320" y="300" text-anchor="middle" font-family="Cav" font-weight="700" font-size="54" fill="{INK}" opacity="0">Tension, year by year</text>
  {bars}
  <path id="trend" d="M1065,640 C1250,600 1420,520 1575,280" stroke="{SU}" stroke-width="8" fill="none" stroke-linecap="round" opacity="0"/>
  {rig("stick", 360, feet(s), s, "stick")}</g>'''
    route = '<path id="route" d="M1990,560 C1800,640 1640,700 1520,730 C1480,740 1450,748 1420,752" fill="none"/>'
    partB = f'''<g id="partB" opacity="0">{caribbean_map()}{route}
  <path id="wake" d="M1990,560 C1800,640 1640,700 1520,730 C1480,740 1450,748 1420,752" stroke="#fff" stroke-width="7" stroke-linecap="round" fill="none" opacity="0.8"/>
  <g id="boat">{ship("bt", 0, 0, SU, 1.3, flip=True, cargo=True, hidden=False)}</g>
  {missile("mm1", 900, 800, 1.0)}{missile("mm2", 1000, 812, 1.0)}{missile("mm3", 1100, 830, 1.0)}</g>'''
    js = '''
rigInit("stick", { look: 0.8 });
tl.set(".bar", { scaleY: 0 }, 0);
fadeIn("#btitle", 0.3, 0.4);
talk("stick", 0.5, 3.6);
point("stick", 0.7, 15);
grow(".bar", 0.9, 0.6, 0.22);
tl.to(".blab", { opacity: 1, duration: 0.3, stagger: 0.22 }, 1.1);
(function () { var p = document.getElementById("trend"), L = p.getTotalLength();
  tl.set(p, { opacity: 1, strokeDasharray: L, strokeDashoffset: L }, 2.0);
  tl.to(p, { strokeDashoffset: 0, duration: 0.9, ease: "power2.inOut" }, 2.0); })();
point("stick", 2.0, 45);
pose("stick", { look: 0, head: -6 }, 3.1, 0.3); nod("stick", 3.3, 2);
rest("stick", 3.9, 0.4);
iris(4.5, 1320, 520);
tl.set("#partA", { opacity: 0 }, 4.96); tl.set("#partB", { opacity: 1 }, 4.96);
tl.set("#map, #maplabels, #seanames", { opacity: 1 }, 4.96);
along("#boat", "route", 5.1, 3.4, "power1.inOut", false);
tl.to("#bt", { rotation: 3, transformOrigin: "50% 100%", duration: 0.45, yoyo: true, repeat: 7, ease: "sine.inOut" }, 5.1);
(function () { var p = document.getElementById("wake"), L = p.getTotalLength();  // wake drawn behind the boat
  tl.set(p, { strokeDasharray: L, strokeDashoffset: L }, 0);
  tl.to(p, { strokeDashoffset: 0, duration: 3.4, ease: "power1.inOut" }, 5.1); })();
tl.fromTo("#mm1, #mm2, #mm3", { opacity: 0, scale: 0, transformOrigin: "50% 100%" }, { opacity: 1, scale: 1, duration: 0.6, stagger: 0.18, ease: "elastic.out(1,0.5)" }, 8.3);
zoom(1150, 780, 1.5, 7.8, 1.6);
'''
    build("p4-explainer-map", 10.0, partA + partB, js, overlay=IRIS)


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    for f in (p1, p2, p3, p4):
        f()
