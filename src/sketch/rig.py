"""Rigged stick characters for the sketch kit: real joints and continuous life.

The old kit.person() is a paper doll: each arm is one fixed line and nothing moves unless a whole group pops or
wobbles. A rig has a joint at every shoulder, elbow, hip, knee and the neck, so poses can be animated, and a render
pass that keeps every character alive on every frame (breathing, blinking, idle sway, talking mouth).

Python side builds the SVG; RIG_JS (add it to a scene's js before your cues) holds the state and the helpers:

    svg  = rig("jfk", 600, 700, 1.4, "jfk")                 # placed like kit.person()
    js   = RIG_JS + '''
      rigInit("jfk", {face: 1});
      walk("jfk", 0.2, 500, 2.4);           // walk 500 px in 2.4 s, legs, arms and bob in step
      wave("jfk", 3.0, 3);                  // raise arm, wave 3 times with follow-through, lower
      talk("jfk", 3.2, 1.6);                // mouth moves (talk(id, t, dur) - later fed by word timings)
      pose("jfk", {head: -8, brow: 10}, 5, 0.3);
      rigDone();                            // last line: hooks the render pass onto the timeline
    '''

Every joint value is an angle in degrees (rest pose = arms hanging, legs straight). Facing right is face: 1;
face: -1 mirrors the body (a quick tween through 0 reads as turning round). Labels never mirror.
"""
from kit import INK, SKIN, US, SU, CU, GOLD, USD, SUD, CUD, _tie, HAIR_JFK, HAIR_RFK, HAIR_STICK, HAIR_SIDE, \
    CASTRO_HEAD, HELMET, NAVY_CAP, FUR_HAT

# joint positions in the character's own frame (feet on y = 158, head centre y = -118)
SHOULDER = {"L": (-27, -30), "R": (27, -30)}
UPPER, FORE = 44, 40
HIP = {"L": (-11, 78), "R": (11, 78)}
THIGH, SHIN = 40, 40
NECK = (0, -58)
GROUND = 158

PRESETS = {
    "jfk": dict(torso=US, hair=HAIR_JFK, extra=_tie(SU), mouth="flat", lab=("JFK", USD)),
    "rfk": dict(torso="#5a83c4", hair=HAIR_RFK, extra=_tie(US), mouth="flat", lab=("Robert Kennedy", USD)),
    "khrushchev": dict(torso=SU, extra=_tie(GOLD), mouth="frown", lab=("Khrushchev", SUD)),
    "castro": dict(torso=CU, hair=CASTRO_HEAD, mouth="smile", lab=("Castro", CUD)),
    "general": dict(torso="#6f7d4f", hair=HELMET, mouth="frown", lab=("The Generals", "#4f5a35")),
    "soldier": dict(torso="#6f7d4f", hair=FUR_HAT, mouth="flat", lab=("", INK)),
    "officer": dict(torso="#30475e", hair=NAVY_CAP, mouth="flat", lab=("", INK)),
    "stick": dict(torso="#E9E2D4", hair=HAIR_STICK, glasses=True, mouth="smile", lab=("", INK)),
}

MOUTHS = {  # name -> (path, filled)
    "smile": ("M-16,-112 Q0,-100 16,-112", False),
    "flat": ("M-13,-108 L13,-108", False),
    "frown": ("M-16,-102 Q0,-114 16,-102", False),
    "open": ("M-11,-106 a11,7 0 1,0 22,0 a11,7 0 1,0 -22,0 Z", True),      # neutral talking shapes
    "wide": ("M-13,-105 a13,11 0 1,0 26,0 a13,11 0 1,0 -26,0 Z", True),
    "o": ("M-7,-106 a7,9 0 1,0 14,0 a7,9 0 1,0 -14,0 Z", True),
    "shout": ("M-17,-98 Q0,-124 17,-98 Q0,-92 -17,-98 Z", True),           # downturned open mouth: anger
    "grin": ("M-18,-114 Q0,-94 18,-114 Z", True),                          # laughing
}


def _limb(cls, origin, length, child=""):
    x, y = origin
    return (f'<g class="{cls}" data-o="{x},{y}"><path d="M{x},{y} L{x},{y + length}" fill="none"/>{child}</g>')


def _arm(side):
    sx, sy = SHOULDER[side]
    hand = f'<circle cx="{sx}" cy="{sy + UPPER + FORE}" r="7" fill="{SKIN}" stroke-width="4"/>'
    fore = _limb(f"fore{side}", (sx, sy + UPPER), FORE, hand)
    return _limb(f"upper{side}", (sx, sy), UPPER, fore)


def _leg(side):
    hx, hy = HIP[side]
    foot = f'<path d="M{hx},{hy + THIGH + SHIN} h18" fill="none"/>'
    shin = _limb(f"shin{side}", (hx, hy + THIGH), SHIN, foot)
    return _limb(f"thigh{side}", (hx, hy), THIGH, shin)


def rig(pid, x, y, s, who, label=None, lc=None, hidden=False):
    """A rigged character standing with its feet at (x, y + 158*s), same placement as kit.person()."""
    P = PRESETS[who]
    lab, col = (P["lab"] if label is None else (label, P["lab"][1]))
    col = lc or col
    mouths = "".join(f'<path class="m m-{k}" d="{d}" fill="{INK if f else "none"}" stroke-width="4" display="none"/>'
                     for k, (d, f) in MOUTHS.items())
    gl = ('<circle cx="-18" cy="-122" r="16" fill="none" stroke-width="4"/><circle cx="18" cy="-122" r="16" fill="none" stroke-width="4"/>'
          '<path d="M-2,-122 h4" stroke-width="4"/>') if P.get("glasses") else ""
    head = f'''<g class="head">
      <circle cx="0" cy="-118" r="52" fill="{SKIN}"/>
      <g class="eyes"><circle class="pupil" cx="-17" cy="-124" r="5.5" fill="{INK}" stroke="none"/><circle class="pupil" cx="17" cy="-124" r="5.5" fill="{INK}" stroke="none"/></g>
      <path class="browL" d="M-28,-149 L-8,-149" fill="none" stroke-width="4.5"/><path class="browR" d="M8,-149 L28,-149" fill="none" stroke-width="4.5"/>
      {mouths}{gl}{P.get("hair", "")}</g>'''
    torso = f'''<g class="torso">
      {_arm("L")}
      <path d="M-34,-40 C-40,10 -34,70 -24,84 L24,84 C34,70 40,10 34,-40 C20,-56 -20,-56 -34,-40 Z" fill="{P["torso"]}"/>
      {P.get("extra", "")}{head}{_arm("R")}</g>'''
    body = (f'<g class="dyn" filter="url(#boil)" stroke="{INK}" stroke-width="5" stroke-linecap="round" stroke-linejoin="round">'
            f'{_leg("L")}{torso}{_leg("R")}</g>')
    text = (f'<g class="lab"><text x="0" y="205" text-anchor="middle" font-family="Cav" font-size="42" font-weight="700" '
            f'fill="{col}">{lab}</text></g>') if lab else ""
    op = ' opacity="0"' if hidden else ""
    return (f'<g id="{pid}" class="rig" data-mouth="{P["mouth"]}" transform="translate({x},{y}) scale({s})"{op}>'
            f'<ellipse class="shadow" cx="0" cy="{GROUND + 2}" rx="46" ry="7" fill="{INK}" opacity="0.12"/>{body}{text}</g>')


BOIL_DEFS = ('<filter id="boil"><feTurbulence id="boilT" type="fractalNoise" baseFrequency="0.03" numOctaves="2" seed="1"/>'
             '<feDisplacementMap in="SourceGraphic" scale="2.2"/></filter>')

RIG_JS = r"""
var RIGS = {};
var JOINTS = ["upperL","foreL","upperR","foreR","thighL","shinL","thighR","shinR"];
function _h(s){ var h=0; for (var i=0;i<s.length;i++) h=(h*31+s.charCodeAt(i))%9973; return h; }
function rigInit(id, o) {
  var el = document.getElementById(id), seed = _h(id);
  var st = Object.assign({ x:0, y:0, face:1, sx:1, sy:1, lean:0, head:0, look:0, brow:0,
    upperL:10, foreL:-6, upperR:-10, foreR:6, thighL:2, shinL:0, thighR:-2, shinR:0,
    walk:0, walkAmt:0, talk:0, blink:0, idle:1, mouth: el.dataset.mouth, seed: seed }, o || {});
  var q = function (c) { return el.querySelector("." + c); };
  st._el = { dyn:q("dyn"), torso:q("torso"), head:q("head"), eyes:q("eyes"), browL:q("browL"), browR:q("browR"),
             lab:q("lab"), shadow:q("shadow"), mouths:el.querySelectorAll(".m"), pupils:el.querySelectorAll(".pupil"), j:{} };
  JOINTS.forEach(function (n) { var g = q(n); st._el.j[n] = { g:g, o:g.dataset.o }; });
  RIGS[id] = st; return st;
}
var _TALK = ["open","o","flat","wide","open","flat","o"], _SHOUT = ["shout","wide","shout","o","shout"];
function _rigRender() {
  var T = tl.time();
  var t8 = Math.floor(T * 8);
  var bt = document.getElementById("boilT"); if (bt) bt.setAttribute("seed", 1 + t8 % 4);
  for (var id in RIGS) {
    var s = RIGS[id], e = s._el, off = s.seed / 997;
    var a = s.walkAmt, p = s.walk, sw = Math.sin(p);
    // walk cycle: legs and arms swing opposite, knee bends on the back swing, body bobs twice per cycle
    var th = 26 * a * sw, kneeL = 38 * a * Math.max(0, Math.sin(p + 0.9)), kneeR = 38 * a * Math.max(0, -Math.sin(p + 0.9));
    var ang = { upperL: s.upperL + 20 * a * sw, foreL: s.foreL - 14 * a, upperR: s.upperR - 20 * a * sw, foreR: s.foreR - 14 * a,
                thighL: s.thighL - th, shinL: s.shinL + kneeL, thighR: s.thighR + th, shinR: s.shinR + kneeR };
    for (var n in ang) { var j = e.j[n]; j.g.setAttribute("transform", "rotate(" + ang[n].toFixed(2) + "," + j.o + ")"); }
    var bob = -6 * a * Math.cos(2 * p);
    // idle life: breathing, a slow sway and blinking, always on unless idle is set to 0
    var br = s.idle * Math.sin(T * 2.3 + off * 6) * 1.6, sway = s.idle * Math.sin(T * 0.9 + off * 3) * 1.2;
    var lean = s.lean + sway + 6 * a;      // walking leans slightly into the step
    e.torso.setAttribute("transform", "translate(0," + br.toFixed(2) + ") rotate(" + lean.toFixed(2) + ",0,80)");
    var nod = s.talk * Math.sin(T * 9 + off) * 2.5;
    e.head.setAttribute("transform", "rotate(" + (s.head + nod).toFixed(2) + "," + NECK + ")");
    var per = 3.4 + (s.seed % 7) * 0.25, ph = (T + off * 5) % per;
    var shut = Math.max(s.blink, ph > per - 0.13 ? 1 : 0);
    e.eyes.setAttribute("transform", "translate(" + (s.look * 7).toFixed(2) + ",-124) scale(1," + (1 - 0.9 * shut).toFixed(2) + ") translate(0,124)");
    e.browL.setAttribute("transform", "translate(0," + (-s.brow * 0.25).toFixed(2) + ") rotate(" + s.brow.toFixed(2) + ",-18,-148)");
    e.browR.setAttribute("transform", "translate(0," + (-s.brow * 0.25).toFixed(2) + ") rotate(" + (-s.brow).toFixed(2) + ",18,-148)");
    var set = s.brow > 8 ? _SHOUT : _TALK;  // angry characters shout, they do not smile mid-sentence
    var m = s.talk > 0.5 ? set[(Math.floor(T * 11) + s.seed) % set.length] : s.mouth;
    e.mouths.forEach(function (el) { el.setAttribute("display", el.classList.contains("m-" + m) ? "inline" : "none"); });
    e.dyn.setAttribute("transform", "translate(" + s.x.toFixed(2) + "," + (s.y + bob).toFixed(2) + ") translate(0,158) scale(" +
      (s.face * s.sx).toFixed(3) + "," + s.sy.toFixed(3) + ") translate(0,-158)");
    if (e.lab) e.lab.setAttribute("transform", "translate(" + s.x.toFixed(2) + ",0)");
    var hy = Math.max(0, -s.y);
    e.shadow.setAttribute("transform", "translate(" + s.x.toFixed(2) + ",0) translate(0,160) scale(" + (1 / (1 + hy / 150)).toFixed(3) + ",1) translate(0,-160)");
  }
}
var NECK = "0,-58";
function rigDone() { tl.eventCallback("onUpdate", _rigRender); _rigRender(); }

// ------------------------------------------------------------ motion helpers (t = start time in seconds)
function pose(id, props, t, d, ease) {
  props = Object.assign({}, props);
  if ("mouth" in props) { tl.set(RIGS[id], { mouth: props.mouth }, t); delete props.mouth; }  // mouth shapes switch, they do not tween
  tl.to(RIGS[id], Object.assign({ duration: d || 0.35, ease: ease || "power2.inOut" }, props), t);
}
function walk(id, t, dx, d, steps) {
  var s = RIGS[id]; steps = steps || Math.max(2, Math.round(Math.abs(dx) / 110));
  tl.to(s, { walkAmt: 1, duration: 0.2, ease: "power1.in" }, t);
  tl.to(s, { x: "+=" + dx, walk: "+=" + (steps * Math.PI), duration: d, ease: "power1.inOut" }, t);
  tl.to(s, { walkAmt: 0, duration: 0.25, ease: "power1.out" }, t + d - 0.25);
  // settle: a small forward lean on stopping, then back (follow-through)
  tl.to(s, { lean: 5, duration: 0.15, ease: "power2.out" }, t + d - 0.05);
  tl.to(s, { lean: 0, duration: 0.5, ease: "elastic.out(1,0.45)" }, t + d + 0.1);
}
function run(id, t, dx, d, steps) {
  var s = RIGS[id]; steps = steps || Math.max(3, Math.round(Math.abs(dx) / 150));
  tl.to(s, { lean: 14, foreL: -70, foreR: -70, duration: 0.15 }, t);
  tl.to(s, { walkAmt: 1.6, duration: 0.15 }, t);
  tl.to(s, { x: "+=" + dx, walk: "+=" + (steps * Math.PI), duration: d, ease: "power2.in" }, t);
}
function turn(id, t, face) { tl.to(RIGS[id], { face: face, duration: 0.22, ease: "power2.inOut" }, t); }
function talk(id, t, d) { tl.set(RIGS[id], { talk: 1 }, t); tl.set(RIGS[id], { talk: 0 }, t + d); }
function blinkAt(id, t) { tl.to(RIGS[id], { blink: 1, duration: 0.06 }, t); tl.to(RIGS[id], { blink: 0, duration: 0.08 }, t + 0.12); }
function nod(id, t, n) { tl.to(RIGS[id], { head: 9, duration: 0.14, yoyo: true, repeat: (n || 2) * 2 - 1, ease: "sine.inOut" }, t); }
function wave(id, t, n, side) {
  side = side || "R"; var s = RIGS[id], u = "upper" + side, f = "fore" + side, sg = side === "R" ? -1 : 1;
  var up = {}; up[u] = 160 * sg; up[f] = 25 * sg;  // arm up (anticipation dip first)
  var dip = {}; dip[u] = (s[u] - 15 * sg);
  pose(id, dip, t, 0.12, "power1.in");
  pose(id, up, t + 0.12, 0.28, "back.out(2)");
  var w = {}; w[f] = -25 * sg;
  tl.to(s, Object.assign({ duration: 0.17, yoyo: true, repeat: (n || 3) * 2 - 1, ease: "sine.inOut" }, w), t + 0.4);
  var down = {}; down[u] = 10 * sg; down[f] = -6 * sg;  // back to the rest pose
  pose(id, down, t + 0.4 + 0.34 * (n || 3), 0.45, "power2.inOut");
}
function point(id, t, angle, side) { // angle: 0 = straight out in front, 45 = up and out
  side = side || "R"; var sg = side === "R" ? -1 : 1, o = {};
  o["upper" + side] = (90 + angle) * sg; o["fore" + side] = 4 * sg; pose(id, o, t, 0.3, "back.out(1.6)");
}
function gesture(id, t, n) { // open-hand explaining beats
  var s = RIGS[id];
  pose(id, { upperR: -40, foreR: -70, upperL: 30, foreL: 60 }, t, 0.25, "power2.out");
  tl.to(s, { foreR: -40, upperR: -55, duration: 0.2, yoyo: true, repeat: (n || 2) * 2 - 1, ease: "sine.inOut" }, t + 0.25);
}
function rest(id, t, d) { pose(id, { upperL: 10, foreL: -6, upperR: -10, foreR: 6, thighL: 2, shinL: 0, thighR: -2, shinR: 0, lean: 0, head: 0 }, t, d || 0.4); }
function jump(id, t, h) {
  var s = RIGS[id];
  tl.to(s, { sy: 0.84, sx: 1.12, thighL: -25, shinL: 45, thighR: -25, shinR: 45, upperL: 30, upperR: -30, duration: 0.16, ease: "power2.out" }, t);   // anticipation
  tl.to(s, { sy: 1.14, sx: 0.9, y: -h, thighL: 6, shinL: 0, thighR: -6, shinR: 0, upperL: 150, upperR: -150, foreL: 20, foreR: -20, duration: 0.3, ease: "power2.out" }, t + 0.16);
  tl.to(s, { sy: 1, sx: 1, thighL: -20, shinL: 35, thighR: 10, shinR: 30, duration: 0.15 }, t + 0.46);
  tl.to(s, { y: 0, duration: 0.26, ease: "power2.in" }, t + 0.46);
  tl.to(s, { sy: 0.85, sx: 1.12, thighL: -20, shinL: 40, thighR: -20, shinR: 40, duration: 0.07 }, t + 0.72);              // land squash
  tl.to(s, { sy: 1, sx: 1, thighL: 2, shinL: 0, thighR: -2, shinR: 0, upperL: 10, upperR: -10, foreL: -6, foreR: 6, duration: 0.5, ease: "elastic.out(1,0.4)" }, t + 0.79);
}

// ------------------------------------------------------------ non-character motion
function dropIn(sel, t, h) { tl.fromTo(sel, { opacity: 1, y: "-=" + (h || 500) }, { y: "+=" + (h || 500), duration: 0.7, ease: "bounce.out" }, t); tl.set(sel, { opacity: 1 }, t); }
function popAnt(sel, t) { tl.fromTo(sel, { opacity: 0, scale: 0, transformOrigin: "50% 100%" }, { opacity: 1, scale: 1, duration: 0.5, ease: "elastic.out(1,0.5)" }, t); }
function grow(sel, t, d, stagger) { tl.fromTo(sel, { scaleY: 0, transformOrigin: "50% 100%" }, { scaleY: 1, duration: d || 0.6, ease: "back.out(1.7)", stagger: stagger || 0.12 }, t); }
function iris(t, cx, cy) { // ink iris wipe: closes on (cx,cy), opens again 0.25 s later
  var c = document.getElementById("iris"); if (!c) return;
  tl.fromTo("#irisHole", { attr: { r: 2300 } }, { attr: { r: 0 }, duration: 0.5, ease: "power3.in" }, t);
  tl.to("#irisHole", { attr: { r: 2300 }, duration: 0.6, ease: "power3.in" }, t + 0.7);
  tl.set("#irisHole", { attr: { cx: cx || 960, cy: cy || 540 } }, t);
}
function along(sel, pathId, t, d, ease, rotate) { // move a group along an SVG path (no plugin needed)
  var path = document.getElementById(pathId), L = path.getTotalLength(), o = { p: 0 }, el = document.querySelector(sel);
  var place = function () { var a = path.getPointAtLength(o.p * L), b = path.getPointAtLength(Math.min(L, o.p * L + 2));
    var r = rotate ? Math.atan2(b.y - a.y, b.x - a.x) * 180 / Math.PI : 0;
    el.setAttribute("transform", "translate(" + a.x.toFixed(1) + "," + a.y.toFixed(1) + ") rotate(" + r.toFixed(1) + ")"); };
  place(); tl.to(o, { p: 1, duration: d, ease: ease || "power1.inOut", onUpdate: place }, t);
}
"""

IRIS = ('<defs><mask id="irisMask"><rect width="1920" height="1080" fill="#fff"/>'
        '<circle id="irisHole" cx="960" cy="540" r="2300" fill="#000"/></mask></defs>'
        '<rect id="iris" width="1920" height="1080" fill="#1A1A1A" mask="url(#irisMask)"/>')
