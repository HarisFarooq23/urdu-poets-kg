"""Generate the animated SVG banners for the GitHub README (road-sign theme).

Every SVG embeds a subset of the fonts it uses (WOFF, base64), so GitHub's
<img> rendering shows the right typefaces. Animations are CSS (and one SMIL
animateMotion), both of which run inside an <img>-embedded SVG.
"""
import base64, io, os, sys
from html import escape
from fontTools import subset
from fontTools.ttLib import TTFont

FONTS = sys.argv[1]
OUT = sys.argv[2]
os.makedirs(OUT, exist_ok=True)

INK, YEL, SKY, CLOUD, HILL, HILL2 = "#33204e", "#f7c21b", "#cdc6f3", "#a197de", "#4f8b2c", "#3e7623"
PAPER, ROAD, ROAD2, ORG, BLK, LAV = "#fff6d8", "#8d8c8a", "#57565a", "#f39a1a", "#1b1622", "#e2ddfa"
FILES = {"G": "GochiHand-Regular.ttf", "I": "Itim-Regular.ttf", "U": "Lalezar-Regular.ttf"}


class Svg:
    def __init__(self, w, h, label):
        self.w, self.h, self.label = w, h, label
        self.parts, self.css, self.defs = [], [], []
        self.chars = {"G": set(), "I": set(), "U": set()}

    def t(self, font, txt, x, y, size, fill=INK, anchor="start", extra=""):
        self.chars[font] |= set(txt)
        d = ' direction="rtl"' if font == "U" else ""
        return (f'<text class="{font}" x="{x}" y="{y}" font-size="{size}" fill="{fill}" '
                f'text-anchor="{anchor}"{d} {extra}>{escape(txt)}</text>')

    def add(self, s):
        self.parts.append(s)

    def font_css(self):
        out = []
        fam = {"G": "'Gochi Hand',cursive", "I": "Itim,sans-serif", "U": "Lalezar,sans-serif"}
        for k, chars in self.chars.items():
            if not chars:
                continue
            opts = subset.Options()
            opts.flavor = "woff"
            opts.layout_features = ["*"]
            opts.name_IDs = []
            opts.notdef_outline = True
            f = TTFont(os.path.join(FONTS, FILES[k]))
            s = subset.Subsetter(opts)
            s.populate(text="".join(sorted(chars)) + " ")
            s.subset(f)
            buf = io.BytesIO()
            f.flavor = "woff"
            f.save(buf)
            b64 = base64.b64encode(buf.getvalue()).decode()
            out.append(f"@font-face{{font-family:f{k};src:url(data:font/woff;base64,{b64}) format('woff')}}"
                       f".{k}{{font-family:f{k},{fam[k]}}}")
        return "".join(out)

    def save(self, name):
        css = (self.font_css() + "".join(self.css) +
               "@media (prefers-reduced-motion:reduce){*{animation:none!important}}")
        svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {self.w} {self.h}" '
               f'width="{self.w}" height="{self.h}" role="img" aria-label="{escape(self.label)}">'
               f'<title>{escape(self.label)}</title><defs>{"".join(self.defs)}</defs>'
               f'<style>{css}</style>{"".join(self.parts)}</svg>')
        with open(os.path.join(OUT, name), "w", encoding="utf-8") as fh:
            fh.write(svg)
        print(name, round(len(svg) / 1024), "KB")


def common_defs(s, seed=3):
    s.defs.append(
        f'<filter id="cloud" x="-20%" y="-50%" width="140%" height="200%"><feTurbulence type="fractalNoise" baseFrequency="0.012" numOctaves="3" seed="{seed}"/>'
        '<feDisplacementMap in="SourceGraphic" scale="60" xChannelSelector="R" yChannelSelector="G"/><feGaussianBlur stdDeviation="2"/></filter>'
        f'<filter id="paint" x="-2%" y="-5%" width="104%" height="110%"><feTurbulence type="fractalNoise" baseFrequency="0.006 0.06" numOctaves="3" seed="{seed+4}" result="t"/>'
        '<feColorMatrix in="t" type="matrix" values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  0 0 0 -1.1 0.55" result="dk"/>'
        '<feComposite in="dk" in2="SourceGraphic" operator="in" result="st"/><feMerge result="m"><feMergeNode in="SourceGraphic"/><feMergeNode in="st"/></feMerge>'
        f'<feTurbulence type="fractalNoise" baseFrequency="0.02" numOctaves="2" seed="{seed+9}" result="w"/><feDisplacementMap in="m" in2="w" scale="12" xChannelSelector="R" yChannelSelector="G"/></filter>'
        f'<filter id="wob" x="-4%" y="-4%" width="108%" height="108%"><feTurbulence type="fractalNoise" baseFrequency="0.03" numOctaves="2" seed="{seed+2}"/>'
        '<feDisplacementMap in="SourceGraphic" scale="6" xChannelSelector="R" yChannelSelector="G"/></filter>'
        f'<pattern id="pole" width="30" height="44" patternUnits="userSpaceOnUse" patternTransform="skewY(-25)"><rect width="30" height="44" fill="{INK}"/><rect width="30" height="18" fill="{YEL}"/></pattern>')


def scene(s, hill_y, road_top, clouds=True):
    """Sky, drifting clouds, painted hill, road with a hazard barrier and blinking lamps."""
    w, h = s.w, s.h
    s.add(f'<rect width="{w}" height="{h}" fill="{SKY}"/>')
    if clouds:
        s.css.append("@keyframes drift{from{transform:translateX(-30px)}to{transform:translateX(30px)}}"
                     ".c1{animation:drift 9s ease-in-out infinite alternate}.c2{animation:drift 13s ease-in-out infinite alternate-reverse}")
        s.add(f'<g class="c1"><g fill="{CLOUD}" filter="url(#cloud)"><ellipse cx="{w*.2}" cy="10" rx="{w*.28}" ry="70"/>'
              f'<ellipse cx="{w*.62}" cy="-10" rx="{w*.25}" ry="60"/><ellipse cx="{w*.98}" cy="30" rx="{w*.22}" ry="80"/></g></g>')
        s.add(f'<g class="c2"><g fill="#b6adec" filter="url(#cloud)"><ellipse cx="{w*.42}" cy="{hill_y-150}" rx="120" ry="22"/>'
              f'<ellipse cx="{w*.8}" cy="{hill_y-110}" rx="140" ry="24"/></g></g>')
    s.add(f'<path d="M-20 {hill_y} C {w*.22} {hill_y-60} {w*.47} {hill_y-40} {w*.67} {hill_y} S {w*.92} {hill_y+40} {w+20} {hill_y+20} L{w+20} {h+20} L-20 {h+20} Z" fill="{HILL}" filter="url(#paint)"/>')
    rt = road_top
    curve = f"M-20 {rt+70} C {w*.33} {rt+30} {w*.66} {rt+20} {w+20} {rt}"
    s.add(f'<path d="{curve} L{w+20} {h+20} L-20 {h+20} Z" fill="{ROAD}" filter="url(#wob)"/>')
    s.css.append("@keyframes lane{to{stroke-dashoffset:-120}}.lane{animation:lane 1.6s linear infinite}")
    s.add(f'<path class="lane" d="M-20 {rt+70+ (h-rt-70)*.55} C {w*.33} {rt+30+(h-rt)*.5} {w*.66} {rt+20+(h-rt)*.5} {w+20} {rt+(h-rt)*.55}" '
          f'fill="none" stroke="{PAPER}" stroke-width="8" stroke-dasharray="60 60" opacity=".85"/>')
    s.add(f'<g fill="none" filter="url(#wob)"><path d="{curve}" stroke="{INK}" stroke-width="22"/><path d="{curve}" stroke="{ORG}" stroke-width="13"/>'
          f'<path d="{curve}" stroke="{BLK}" stroke-width="13" stroke-dasharray="20 20"/></g>')
    s.css.append("@keyframes blink{0%,45%{fill:#ffcf4a;opacity:1}50%,100%{fill:#7a5a10;opacity:.7}}"
                 ".lamp{animation:blink 1.2s steps(1) infinite}.lamp.b{animation-delay:.6s}")
    for i, fx in enumerate((.25, .58, .9)):
        x = w * fx
        t = fx  # rough y on the cubic for the lamp posts
        y = (1 - t) ** 3 * (rt + 70) + 3 * (1 - t) ** 2 * t * (rt + 30) + 3 * (1 - t) * t * t * (rt + 20) + t ** 3 * rt
        s.add(f'<rect x="{x-4}" y="{y-36}" width="8" height="30" fill="{INK}"/>'
              f'<circle class="lamp{" b" if i % 2 else ""}" cx="{x}" cy="{y-42}" r="11" stroke="{INK}" stroke-width="4"/>')


def warning_sign(s, cx, top, size, lines, sway_id):
    """A swaying triangular warning sign on a striped pole; lines = [(urdu, px, y_offset)]."""
    half = size * .6
    base = top + size
    pole_bot = base + size * .45
    s.css.append(f"@keyframes sway{{from{{transform:rotate(-1.6deg)}}to{{transform:rotate(1.6deg)}}}}"
                 f"#{sway_id}{{transform-box:view-box;transform-origin:{cx}px {pole_bot}px;animation:sway 3.2s ease-in-out infinite alternate}}")
    g = [f'<g id="{sway_id}">',
         f'<rect x="{cx-14}" y="{base-20}" width="28" height="{pole_bot-base+20}" fill="url(#pole)" stroke="{INK}" stroke-width="6"/>',
         f'<path d="M{cx} {top} L{cx+half} {base} L{cx-half} {base} Z" fill="{YEL}" stroke="{INK}" stroke-width="{size*.07:.0f}" stroke-linejoin="round" filter="url(#wob)"/>']
    for txt, px, dy in lines:
        g.append(s.t("U", txt, cx, top + dy, px, anchor="middle"))
    g.append("</g>")
    s.add("".join(g))


# ---------------------------------------------------------------- hero
s = Svg(1200, 560, "Urdu Poets Knowledge Graph: a hand-painted road scene with an info board and an Urdu warning sign")
common_defs(s, 3)
scene(s, 330, 400)
# board
s.add(f'<g transform="translate(64 58) rotate(-2)">'
      f'<rect x="110" y="330" width="26" height="170" fill="url(#pole)" stroke="{INK}" stroke-width="5"/>'
      f'<rect x="470" y="330" width="26" height="170" fill="url(#pole)" stroke="{INK}" stroke-width="5"/>'
      f'<rect x="12" y="14" width="600" height="350" rx="26" fill="{INK}"/>'
      f'<rect x="0" y="0" width="600" height="350" rx="26" fill="{PAPER}" stroke="{INK}" stroke-width="8"/>'
      f'<rect x="34" y="28" width="300" height="42" rx="12" fill="{YEL}" stroke="{INK}" stroke-width="4" transform="rotate(-2 34 28)"/>'
      + s.t("G", "AI311 · KRR · FALL 2026", 50, 58, 24) +
      s.t("G", "Urdu Poets", 34, 138, 78, extra='textLength="345" lengthAdjust="spacingAndGlyphs"'))
s.css.append("@keyframes swipe{0%{transform:scaleX(0)}12%,100%{transform:scaleX(1)}}"
             ".hl{transform-box:fill-box;transform-origin:left center;animation:swipe 6s cubic-bezier(.6,0,.3,1) infinite}")
s.add(f'<rect class="hl" x="30" y="190" width="540" height="34" rx="10" fill="{YEL}" opacity=".95"/>'
      + s.t("G", "Knowledge Graph", 34, 216, 78, extra='textLength="530" lengthAdjust="spacingAndGlyphs"')
      + s.t("U", "اردو شعرا کا علمی گراف", 300, 278, 38, anchor="middle"))
phrases = ["102 poets · 4,581 works · 33,770 triples", "OWL 2 DL · SWRL · SHACL · federated SPARQL",
           "linked to Wikidata & DBpedia", "ustad → shagird, inferred by a reasoner"]
n = len(phrases)
s.css.append(f"@keyframes tick{{0%{{opacity:0;transform:translateY(10px)}}4%,{100/n-4:.1f}%{{opacity:1;transform:none}}{100/n:.1f}%,100%{{opacity:0;transform:translateY(-10px)}}}}"
             f".tk{{opacity:0;animation:tick {n*2.6}s infinite}}")
for i, p in enumerate(phrases):
    s.add(f'<g class="tk" style="animation-delay:{i*2.6}s">' + s.t("I", p, 300, 326, 26, anchor="middle") + "</g>")
s.add("</g>")
warning_sign(s, 930, 48, 380, [("سلسلہ", 62, 222), ("اُستاد سے", 44, 284), ("شاگرد تک؟", 44, 340)], "hs")
s.save("hero.svg")

# ---------------------------------------------------------------- divider
s = Svg(1200, 26, "hazard stripe divider")
s.css.append("@keyframes roll{to{transform:translateX(-56px)}}.rl{animation:roll 1.4s linear infinite}")
stripes = "".join(f'<path d="M{x} 26 L{x+28} 0 L{x+56} 0 L{x+28} 26 Z" fill="{BLK}"/>' for x in range(-56, 1260, 56))
s.add(f'<rect width="1200" height="26" fill="{ORG}"/><g class="rl">{stripes}</g>'
      f'<rect width="1200" height="26" fill="none" stroke="{INK}" stroke-width="4"/>')
s.save("divider.svg")

# ---------------------------------------------------------------- stats
s = Svg(1200, 320, "Five diamond road signs: 102 poets, 4,581 works, 33 lineage links, 66 cities, 33,770 triples")
common_defs(s, 5)
s.add(f'<rect width="1200" height="320" fill="{SKY}"/>')
s.add(f'<rect x="0" y="110" width="1200" height="110" fill="{ROAD2}"/>')
s.add(f'<path class="lane" d="M-60 165 L1260 165" stroke="{PAPER}" stroke-width="8" stroke-dasharray="60 60"/>')
s.css.append("@keyframes lane{to{stroke-dashoffset:-120}}.lane{animation:lane 1.4s linear infinite}")
for y in (98, 210):
    s.add(f'<rect x="0" y="{y}" width="1200" height="14" fill="{ORG}"/>' +
          "".join(f'<path d="M{x} {y+14} L{x+14} {y} L{x+28} {y} L{x+14} {y+14} Z" fill="{BLK}"/>' for x in range(0, 1200, 28)))
s.css.append("@keyframes pop{0%{transform:scale(0) rotate(-20deg)}60%{transform:scale(1.12) rotate(4deg)}100%{transform:scale(1)}}"
             "@keyframes bob{0%,100%{transform:translateY(0)}50%{transform:translateY(-8px)}}"
             ".pop{transform-box:fill-box;transform-origin:center;animation:pop .8s cubic-bezier(.3,1.4,.5,1) both}"
             ".bob{animation:bob 2.8s ease-in-out infinite}")
stats = [("102", "poets"), ("4,581", "works"), ("33", "lineage links"), ("66", "cities"), ("33,770", "triples")]
for i, (num, lbl) in enumerate(stats):
    cx = 130 + i * 235
    fill = YEL if i % 2 == 0 else PAPER
    s.add(f'<g class="bob" style="animation-delay:{i*.35}s"><g class="pop" style="animation-delay:{.2+i*.18}s">'
          f'<rect x="{cx-80+10}" y="{165-80+12}" width="160" height="160" rx="18" fill="{INK}" transform="rotate(45 {cx+10} {177})"/>'
          f'<rect x="{cx-80}" y="85" width="160" height="160" rx="18" fill="{fill}" stroke="{INK}" stroke-width="8" transform="rotate(45 {cx} 165)"/>'
          + s.t("G", num, cx, 172, 48 if len(num) < 5 else 38, anchor="middle") + s.t("I", lbl, cx, 200, 20, anchor="middle") + "</g></g>")
s.save("stats.svg")

# ---------------------------------------------------------------- silsila
s = Svg(1200, 510, "Animated ustad-shagird lineage: Shah Naseer to Zauq to Dagh, then Iqbal, Seemab and Jigar, then Majrooh")
common_defs(s, 7)
s.add(f'<rect width="1200" height="510" rx="28" fill="{SKY}"/>')
nodes = {"naseer": ("Shah Naseer", "شاہ نصیر", 120, 244, YEL), "zauq": ("Zauq", "ذوق", 345, 244, YEL),
         "dagh": ("Dagh", "داغ", 570, 244, YEL), "iqbal": ("Iqbal", "اقبال", 810, 124, YEL),
         "seemab": ("Seemab", "سیماب", 810, 244, YEL), "jigar": ("Jigar", "جگر", 810, 364, YEL),
         "majrooh": ("Majrooh", "مجروح", 1065, 364, LAV)}
edges = [("naseer", "zauq"), ("zauq", "dagh"), ("dagh", "iqbal"), ("dagh", "seemab"), ("dagh", "jigar"), ("jigar", "majrooh")]
W2, H2 = 84, 44  # half sizes of a node
cyc = 12.0
order = {"naseer": 0, "zauq": 1, "dagh": 2, "iqbal": 3, "seemab": 3, "jigar": 3, "majrooh": 4}
s.css.append(f"@keyframes nodein{{0%{{transform:scale(0)}}6%{{transform:scale(1.15)}}9%,92%{{transform:scale(1)}}97%,100%{{transform:scale(0)}}}}"
             f".nd{{transform-box:fill-box;transform-origin:center;transform:scale(0);animation:nodein {cyc}s cubic-bezier(.3,1.4,.5,1) infinite}}"
             f"@keyframes draw{{0%{{stroke-dashoffset:1}}8%,92%{{stroke-dashoffset:0}}97%,100%{{stroke-dashoffset:1;opacity:0}}}}"
             f".ed{{stroke-dasharray:1;stroke-dashoffset:1;animation:draw {cyc}s ease-in-out infinite}}")
for a, b in edges:
    xa, ya = nodes[a][2] + W2, nodes[a][3]
    xb, yb = nodes[b][2] - W2 - 12, nodes[b][3]
    mx = (xa + xb) / 2
    d = f"M{xa} {ya} C {mx} {ya} {mx} {yb} {xb} {yb}"
    delay = order[a] * 1.1 + .5
    s.add(f'<path class="ed" pathLength="1" d="{d}" fill="none" stroke="{INK}" stroke-width="5" style="animation-delay:{delay}s"/>'
          f'<g class="nd" style="animation-delay:{delay+.6}s"><path d="M{xb+12} {yb} l-16 -10 v20 Z" fill="{INK}"/></g>')
for k, (en, ur, x, y, fill) in nodes.items():
    delay = order[k] * 1.1 + (0 if k == "naseer" else .9)
    s.add(f'<g class="nd" style="animation-delay:{delay}s">'
          f'<rect x="{x-W2+6}" y="{y-H2+7}" width="{2*W2}" height="{2*H2}" rx="16" fill="{INK}"/>'
          f'<rect x="{x-W2}" y="{y-H2}" width="{2*W2}" height="{2*H2}" rx="16" fill="{fill}" stroke="{INK}" stroke-width="5"/>'
          + s.t("G", en, x, y - 2, 30 if len(en) < 9 else 26, anchor="middle") + s.t("U", ur, x, y + 30, 24, anchor="middle") + "</g>")
# the query walking up the lineage: a glowing dot from Majrooh back to Shah Naseer
walk = (f"M{nodes['majrooh'][2]} {nodes['majrooh'][3]} L{nodes['jigar'][2]} {nodes['jigar'][3]} "
        f"L{nodes['dagh'][2]} {nodes['dagh'][3]} L{nodes['zauq'][2]} {nodes['zauq'][3]} L{nodes['naseer'][2]} {nodes['naseer'][3]}")
s.css.append(f"@keyframes dotfade{{0%,55%{{opacity:0}}58%,88%{{opacity:1}}92%,100%{{opacity:0}}}}.dot{{animation:dotfade {cyc}s infinite}}")
s.add(f'<g class="dot"><circle r="16" fill="{ORG}" stroke="{INK}" stroke-width="5">'
      f'<animateMotion dur="{cyc}s" repeatCount="indefinite" keyPoints="0;0;1;1" keyTimes="0;0.58;0.88;1" calcMode="linear" path="{walk}"/></circle></g>')
s.add(f'<rect x="40" y="440" width="1120" height="52" rx="14" fill="{INK}"/>')
s.add(s.t("I", "poet:majrooh-sultanpuri  upkg:hasUstad+  ?ancestor   →   Jigar · Dagh · Zauq · Shah Naseer", 600, 474, 24, fill=YEL, anchor="middle"))
s.add(s.t("G", "one SPARQL property path walks the whole silsila", 600, 48, 30, anchor="middle"))
s.save("silsila.svg")

# ---------------------------------------------------------------- pipeline
s = Svg(1200, 380, "A truck carrying RDF drives along a road past nine pipeline signs: fetch, ontology, link, build, reason, validate, query, visualise, publish")
common_defs(s, 11)
s.add(f'<rect width="1200" height="380" rx="28" fill="{SKY}"/>')
s.add(f'<path d="M-20 250 C 300 215 700 235 1220 210 L1220 400 L-20 400 Z" fill="{HILL}" filter="url(#paint)"/>')
s.add(f'<rect x="0" y="262" width="1200" height="78" fill="{ROAD2}"/>')
s.add(f'<path d="M0 302 L1200 302" stroke="{PAPER}" stroke-width="6" stroke-dasharray="40 40"/>')
s.add(f'<rect x="0" y="252" width="1200" height="12" fill="{ORG}"/>' +
      "".join(f'<path d="M{x} 264 L{x+12} 252 L{x+24} 252 L{x+12} 264 Z" fill="{BLK}"/>' for x in range(0, 1200, 24)))
steps = ["Fetch", "Ontology", "Link", "Build KG", "Reason", "Validate", "Query", "Visualise", "Publish"]
T = 14.0
x0, travel = -170, 1540  # truck x from -170 to 1370
s.css.append(f"@keyframes drive{{from{{transform:translateX({x0}px)}}to{{transform:translateX({x0+travel}px)}}}}"
             f".truck{{animation:drive {T}s linear infinite}}"
             "@keyframes spin{to{transform:rotate(360deg)}}.wh{transform-box:fill-box;transform-origin:center;animation:spin .6s linear infinite}"
             "@keyframes rumble{0%,100%{transform:translateY(0)}50%{transform:translateY(-2px)}}.rb{animation:rumble .25s linear infinite}")
for i, name in enumerate(steps):
    x = 75 + i * 131
    front = 150  # truck front offset inside its group
    p = (x - 30 - x0 - front) / travel * 100
    kid = f"lit{i}"
    s.css.append(f"@keyframes {kid}{{0%,{p:.1f}%{{fill:{PAPER}}}{p+1.5:.1f}%,97%{{fill:{YEL}}}100%{{fill:{PAPER}}}}}"
                 f"@keyframes b{kid}{{0%,{p:.1f}%{{transform:scale(1)}}{p+1.2:.1f}%{{transform:scale(1.22)}}{p+3:.1f}%,100%{{transform:scale(1)}}}}"
                 f".{kid}{{animation:{kid} {T}s linear infinite}}.b{kid}{{transform-box:fill-box;transform-origin:center;animation:b{kid} {T}s ease-out infinite}}")
    s.add(f'<rect x="{x-6}" y="128" width="12" height="128" fill="url(#pole)" stroke="{INK}" stroke-width="4"/>'
          f'<g class="b{kid}"><rect class="{kid}" x="{x-40}" y="88" width="80" height="80" rx="10" fill="{PAPER}" stroke="{INK}" stroke-width="6" transform="rotate(45 {x} 128)"/>'
          + s.t("G", f"{i+1:02d}", x, 140, 34, anchor="middle") + "</g>"
          + s.t("G", name, x, 52 if i % 2 == 0 else 30, 26, anchor="middle"))
s.add(f'<g class="truck"><g class="rb">'
      f'<rect x="0" y="232" width="110" height="62" rx="8" fill="{INK}"/>'
      + s.t("G", "RDF", 55, 274, 30, fill=YEL, anchor="middle") +
      f'<path d="M112 250 h22 l18 22 v22 h-40 Z" fill="{ORG}" stroke="{INK}" stroke-width="5" stroke-linejoin="round"/>'
      f'<rect x="120" y="256" width="14" height="12" fill="{LAV}" stroke="{INK}" stroke-width="3"/></g>'
      + "".join(f'<g class="wh"><circle cx="{cx}" cy="300" r="15" fill="{BLK}" stroke="{INK}" stroke-width="4"/>'
                f'<path d="M{cx-9} 300 h18 M{cx} 291 v18" stroke="{PAPER}" stroke-width="3"/></g>' for cx in (28, 86, 132))
      + "</g>")
s.add(s.t("I", "python run_all.py   ·   one command, nine stops, 33,770 triples at the end of the road", 600, 366, 22, fill=PAPER, anchor="middle"))
s.save("pipeline.svg")

# ---------------------------------------------------------------- reasoner
s = Svg(1200, 470, "Bar chart growing in: poets in each class inferred by HermiT, none of them asserted")
common_defs(s, 13)
s.add(f'<rect width="1200" height="470" rx="28" fill="{PAPER}"/>'
      f'<rect x="4" y="4" width="1192" height="462" rx="26" fill="none" stroke="{INK}" stroke-width="8"/>')
s.add(s.t("G", "Asserted members: 0.  After HermiT:", 50, 62, 40))
s.add(s.t("I", "every bar below is inferred from an OWL class definition", 50, 96, 24, fill="#54436f"))
data = [("ModernPoet", 64), ("ClassicalPoet", 38), ("Shagird", 31), ("DelhiSchoolPoet", 21), ("Ustad", 17),
        ("CrossBorderPoet", 15), ("ProgressivePoet", 13), ("LineageLink", 9), ("GrandUstad", 7), ("GreatUstad", 5)]
C = 10.0
s.css.append(f"@keyframes grow{{0%{{transform:scaleX(0)}}14%,90%{{transform:scaleX(1)}}97%,100%{{transform:scaleX(0)}}}}"
             f".br{{transform-box:fill-box;transform-origin:left center;transform:scaleX(0);animation:grow {C}s cubic-bezier(.3,1.2,.5,1) infinite}}"
             f"@keyframes num{{0%,10%{{opacity:0}}16%,90%{{opacity:1}}95%,100%{{opacity:0}}}}.nm{{opacity:0;animation:num {C}s infinite}}")
for i, (name, v) in enumerate(data):
    y = 128 + i * 32
    wbar = v * 9.5
    d = i * .18
    s.add(s.t("I", name, 260, y + 21, 22, anchor="end"))
    s.add(f'<rect class="br" x="278" y="{y+3}" width="{wbar}" height="24" rx="6" fill="{YEL if i % 2 == 0 else ORG}" stroke="{INK}" stroke-width="3" style="animation-delay:{d}s"/>')
    s.add(f'<g class="nm" style="animation-delay:{d}s">' + s.t("G", str(v), 290 + wbar, y + 24, 26) + "</g>")
# side sign
s.add(f'<g transform="translate(940 140) rotate(3)"><rect x="8" y="10" width="220" height="250" rx="20" fill="{INK}"/>'
      f'<rect width="220" height="250" rx="20" fill="{YEL}" stroke="{INK}" stroke-width="6"/>'
      + s.t("G", "HermiT", 110, 56, 40, anchor="middle") + s.t("I", "consistent ✓", 110, 96, 24, anchor="middle")
      + s.t("I", "0 unsatisfiable", 110, 128, 24, anchor="middle") + s.t("G", "1,008", 110, 186, 52, anchor="middle")
      + s.t("I", "new triples", 110, 220, 24, anchor="middle") + "</g>")
s.save("reasoner.svg")

# ---------------------------------------------------------------- footer
s = Svg(1200, 330, "Thank you sign: شکریہ on a swaying warning sign by the road")
common_defs(s, 17)
scene(s, 170, 230)
warning_sign(s, 230, 18, 200, [("شکریہ", 54, 150)], "fs")
s.add(f'<g transform="translate(470 40) rotate(1.5)"><rect x="10" y="12" width="640" height="170" rx="24" fill="{INK}"/>'
      f'<rect width="640" height="170" rx="24" fill="{PAPER}" stroke="{INK}" stroke-width="7"/>'
      + s.t("G", "Thanks for reading!", 320, 78, 60, anchor="middle")
      + s.t("I", "Ask the graph yourself: urdu-poets-kg.vercel.app/sparql", 320, 130, 26, anchor="middle") + "</g>")
s.save("footer.svg")
