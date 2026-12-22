"""Step 8 - Figures for the report (matplotlib / networkx).

  fig_conceptual_model.png   T-Box conceptual model with reused vocabularies
  fig_class_hierarchy.png    asserted subclass tree + defined (equivalent) classes
  fig_lineage.png            ustad -> shagird network, layered by birth year, coloured by school
  fig_abox_ghalib.png        A-Box example: Ghalib's neighbourhood in the KG
  fig_works_by_form.png      works per poet and form (top 20)
  fig_lifespans.png          lifespans of all poets with known years, by era
  fig_inferred_classes.png   members per defined class after reasoning
  fig_linking.png            Wikidata linking by method + year agreement with Wikidata
"""
import csv
import json
from collections import defaultdict

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import FancyBboxPatch, Patch  # noqa: E402
import networkx as nx  # noqa: E402
from rdflib import Graph, URIRef  # noqa: E402
from rdflib.namespace import RDF, RDFS, OWL  # noqa: E402

import config as C  # noqa: E402

BLUE, ORANGE, AQUA, YELLOW, MAGENTA, GREEN, VIOLET, RED = (
    "#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647")
GRAY, INK, MUTED = "#9a9a9a", "#191919", "#666666"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9, "axes.edgecolor": "#bbbbbb",
                     "axes.labelcolor": INK, "xtick.color": MUTED, "ytick.color": MUTED,
                     "axes.spines.top": False, "axes.spines.right": False, "savefig.dpi": 220})
U = str(C.UPKG)
F = C.FIGURES


def save(fig, name):
    fig.savefig(F / name, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print("wrote", name)


def q(g, query):
    return [[None if v is None else str(v) for v in r] for r in g.query(C.SPARQL_PREFIXES + query)]


# ------------------------------------------------------------------ conceptual model
def conceptual_model():
    fig, ax = plt.subplots(figsize=(11, 7.2))
    ax.set_xlim(0, 110); ax.set_ylim(0, 72); ax.axis("off")
    boxes = {
        "Poet": (40, 34, 30, 15, "upkg:Poet\n⊑ foaf:Person, schema:Person\nfoaf:name · upkg:takhallus\nupkg:nameUrdu@ur · birthYear · deathYear\nrekhtaSlug · wikidataID", "#fdf1e4"),
        "Work": (2, 36, 24, 11, "upkg:LiteraryWork\n⊑ schema:CreativeWork\ndct:title · firstLineUrdu@ur", "#ffffff"),
        "Forms": (2, 20, 24, 8, "Ghazal  ·  Nazm  ·  Sher\n≡ LiteraryWork ⊓ ∃hasGenre.{form}\npairwise disjoint", "#ffffff"),
        "Genre": (2, 4, 24, 9, "upkg:Genre ⊑ skos:Concept\n≡ {GhazalForm, NazmForm,\nSherForm}", "#ffffff"),
        "School": (80, 55, 28, 10, "upkg:LiterarySchool\n≡ {DelhiSchool, LucknowSchool}", "#ffffff"),
        "Movement": (80, 41, 28, 10, "upkg:LiteraryMovement\nProgressive · Halqa · Aligarh\n· Jadeediyat", "#ffffff"),
        "Collective": (80, 66, 28, 5, "LiteraryCollective ≡ School ⊔ Movement", "#f3f3f3"),
        "Era": (80, 27, 28, 9, "upkg:Era ≡ {Deccani, Mughal,\nColonial, PostIndependence}", "#ffffff"),
        "City": (42, 12, 22, 8, "upkg:City ⊑ schema:Place", "#ffffff"),
        "Country": (42, 0.5, 22, 6, "upkg:Country", "#ffffff"),
        "Rekhta": (2, 58, 26, 9, "rekhta.org/poets/{slug}\nupkg:RekhtaProfilePage\n⊑ foaf:Document", "#eef5fd"),
        "WD": (78, 12, 30, 9, "wd:Q… (Wikidata)\nP569 P570 P19 P20 P135 P1066 P802", "#eef5fd"),
        "DBR": (78, 1, 30, 8, "dbr:… (DBpedia)\ndbo:thumbnail · dbo:abstract", "#eef5fd"),
    }
    for k, (x, y, w, h, t, fc) in boxes.items():
        ext = k in ("Rekhta", "WD", "DBR")
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.4", fc=fc,
                                    ec=BLUE if ext else INK, lw=1.2, ls="--" if ext else "-"))
        ax.text(x + w / 2, y + h / 2, t, ha="center", va="center", fontsize=7.6 if k != "Poet" else 8.2,
                color=INK, fontweight="bold" if k == "Poet" else "normal")

    def arrow(a, b, label, rad=0.0, color=INK, ls="-", lx=0, ly=0):
        ax.annotate("", xy=b, xytext=a, arrowprops=dict(arrowstyle="-|>", color=color, lw=1.1, ls=ls,
                                                         connectionstyle=f"arc3,rad={rad}"))
        mx, my = (a[0] + b[0]) / 2 + lx, (a[1] + b[1]) / 2 + ly
        ax.text(mx, my, label, fontsize=7, color=color, ha="center", va="center",
                bbox=dict(fc="white", ec="none", pad=0.6))
    arrow((40, 43), (26.4, 43), "wrote ⇄ writtenBy\n(inv. functional / functional)", ly=3.5)
    arrow((14, 36), (14, 28.4), "subclass (defined)", color=MUTED, ls=":")
    arrow((14, 20), (14, 13.4), "hasGenre (functional)")
    arrow((70.4, 47), (80, 59), "belongsToSchool (functional)", ly=1)
    arrow((70.4, 44), (80, 46), "memberOfMovement", ly=1.5)
    arrow((70.4, 38), (80, 31), "flourishedIn", ly=-1)
    arrow((50, 34), (50, 20.4), "bornIn / diedIn\n(functional)", lx=-6)
    arrow((53, 12), (53, 6.9), "locatedIn", lx=5)
    arrow((60, 34), (78, 17), "owl:sameAs", color=BLUE, ls="--", lx=4, ly=1)
    arrow((64, 34), (84, 9.4), "owl:sameAs", color=BLUE, ls="--", lx=8, ly=-2)
    arrow((44, 49.4), (28.4, 61), "hasRekhtaProfile ⊑ foaf:page\n(inverse functional)", color=BLUE, ls="--", ly=2)
    ax.annotate("", xy=(62, 49.6), xytext=(48, 49.6), arrowprops=dict(arrowstyle="-|>", color=RED, lw=1.3,
                connectionstyle="arc3,rad=-1.6"))
    ax.text(55, 61.5, "hasUstad ⇄ hasShagird  (≡ wdt:P1066 / P802; asymmetric, irreflexive)\n"
            "⊑ hasLineageAncestor (transitive) · hasUstad∘hasUstad ⊑ hasDadaUstad",
            fontsize=7.2, color=RED, ha="center")
    ax.text(0, -3, "Solid boxes: UPKG T-Box classes. Dashed blue: external linked-data resources and reused vocabularies.",
            fontsize=7.2, color=MUTED)
    save(fig, "fig_conceptual_model.png")


# ------------------------------------------------------------------ class hierarchy
def class_hierarchy(tbox):
    G = nx.DiGraph()
    label = lambda u: str(u).rsplit("#", 1)[-1].rsplit("/", 1)[-1]  # noqa: E731
    named = {s for s in tbox.subjects(RDF.type, OWL.Class) if isinstance(s, URIRef) and str(s).startswith(U)}
    defined = {s for s in named if (s, OWL.equivalentClass, None) in tbox}
    for s in named:
        sups = [o for o in tbox.objects(s, RDFS.subClassOf) if isinstance(o, URIRef) and str(o).startswith(U)]
        for o in sups:
            G.add_edge(label(o), label(s))
        if not sups:
            G.add_edge("owl:Thing", label(s))
    # tidy tree layout
    order, pos, depth = [], {}, {}

    def dfs(n, d):
        depth[n] = d
        kids = sorted(G.successors(n))
        if not kids:
            order.append(n)
        for k in kids:
            if k not in depth:
                dfs(k, d + 1)
    dfs("owl:Thing", 0)
    leaves_y = {n: i for i, n in enumerate(order)}

    def y(n):
        if n in leaves_y:
            return leaves_y[n]
        ks = [k for k in G.successors(n) if depth.get(k) == depth[n] + 1]
        return sum(y(k) for k in ks) / len(ks)
    for n in depth:
        pos[n] = (depth[n], -y(n))
    fig, ax = plt.subplots(figsize=(10, 9))
    for a, b in G.edges():
        if a in pos and b in pos:
            ax.plot([pos[a][0], pos[b][0]], [pos[a][1], pos[b][1]], color="#cccccc", lw=0.8, zorder=1)
    dnames = {label(d) for d in defined}
    for n, (x, yy) in pos.items():
        isdef = n in dnames
        ax.text(x, yy, n, ha="left", va="center", fontsize=7.8, color=INK,
                bbox=dict(boxstyle="round,pad=0.25", fc="#fdf1e4" if isdef else "white",
                          ec=ORANGE if isdef else "#999999", lw=0.9), zorder=2)
    ax.set_xlim(-0.2, max(d for d in depth.values()) + 1.4)
    ax.axis("off")
    ax.text(0, 1.5, "Asserted subclass hierarchy of the UPKG ontology. Orange = defined class (owl:equivalentClass), "
            "populated by the reasoner.", fontsize=8, color=MUTED)
    save(fig, "fig_class_hierarchy.png")


# ------------------------------------------------------------------ lineage
def lineage(g):
    rows = q(g, """SELECT ?s ?sn ?u ?un ?ss ?us ?sb ?ub WHERE { ?sp upkg:hasUstad ?up .
        ?sp upkg:rekhtaSlug ?s ; foaf:name ?sn . ?up upkg:rekhtaSlug ?u ; foaf:name ?un .
        OPTIONAL { ?sp upkg:belongsToSchool ?ss } OPTIONAL { ?up upkg:belongsToSchool ?us }
        OPTIONAL { ?sp upkg:birthYear ?sb } OPTIONAL { ?up upkg:birthYear ?ub } }""")
    G = nx.DiGraph()
    info = {}
    for s, sn, u, un, ss, us, sb, ub in rows:
        G.add_edge(u, s)
        info[s] = (sn, ss, int(sb) if sb else None)
        info[u] = (un, us, int(ub) if ub else None)
    # layered tree layout: column = generation (longest ustad chain above the poet), rows ordered
    # by the mean row of the poet's ustads so silsilas read left -> right without crossings
    gen = {}
    for n in nx.topological_sort(G):
        gen[n] = max((gen[p] + 1 for p in G.predecessors(n)), default=0)
    comps = sorted(nx.weakly_connected_components(G), key=lambda c: (-len(c), min(info[n][2] or 9999 for n in c)))
    pos, yoff = {}, 0.0
    for comp in comps:
        layers = defaultdict(list)
        for n in comp:
            layers[gen[n]].append(n)
        row = {}
        for k in sorted(layers):
            ns = layers[k]
            key = lambda n: (sum(row[p] for p in G.predecessors(n)) / max(1, G.in_degree(n))  # noqa: E731
                             if k else 0, info[n][2] or 0)
            ns.sort(key=key)
            # spread around the parents' barycentre, keeping one row of spacing
            used = -1e9
            for n in ns:
                want = key(n)[0] if k else (used + 1 if used > -1e9 else 0)
                r = max(want, used + 1)
                row[n] = r
                used = r
        lo = min(row.values())
        for n, r in row.items():
            pos[n] = (gen[n], -(yoff + r - lo))
        yoff += max(row.values()) - lo + 1.6
    fig, ax = plt.subplots(figsize=(12, max(6, 0.36 * yoff + 1)))
    for a, b in G.edges():
        ax.annotate("", xy=pos[b], xytext=pos[a], arrowprops=dict(arrowstyle="-|>", color="#a8a8a8", lw=0.9,
                    shrinkA=7, shrinkB=7, connectionstyle="arc3,rad=0.0"))
    col = lambda s: BLUE if s and s.endswith("DelhiSchool") else ORANGE if s and s.endswith("LucknowSchool") else GRAY  # noqa: E731
    for n, (x, y) in pos.items():
        name, sc, b = info[n]
        ax.scatter([x], [y], s=70, color=col(sc), edgecolor="white", linewidth=1.5, zorder=3)
        ax.text(x + 0.07, y + 0.18, f"{name}" + (f" ({b})" if b else ""), ha="left", va="bottom",
                fontsize=6.6, color=INK, zorder=4)
    ax.set_xlim(-0.3, max(gen.values()) + 0.9)
    ax.set_xticks(range(max(gen.values()) + 1))
    ax.set_xticklabels([f"generation {k}" for k in range(max(gen.values()) + 1)])
    ax.set_yticks([]); ax.spines["left"].set_visible(False)
    for c, l in ((BLUE, "Delhi school"), (ORANGE, "Lucknow school"), (GRAY, "no school assigned")):
        ax.scatter([], [], color=c, s=50, label=l)
    ax.legend(loc="lower right", frameon=False, fontsize=8)
    ax.set_title("Ustad \u2192 shagird lineages (silsilas): arrows point from ustad to shagird; "
                 "label = birth year", loc="left", fontsize=10, color=INK)
    save(fig, "fig_lineage.png")


# ------------------------------------------------------------------ A-Box example
def abox_ghalib(g):
    """Hand-placed radial layout: Ghalib in the centre, one sector per kind of relation."""
    import math
    p = C.POET["mirza-ghalib"]
    lab = lambda u: short(u).replace("https://www.rekhta.org/poets/", "rekhta:")  # noqa: E731
    nodes = {"poet:mirza-ghalib": (0, 0, ORANGE)}
    edges = []

    def put(name, ang, r, color):
        nodes[name] = (r * math.cos(math.radians(ang)), r * math.sin(math.radians(ang)), color)

    # shagirds (incoming hasUstad) - left
    shag = sorted(lab(s) for s in g.subjects(C.UPKG.hasUstad, p))
    for k, n in enumerate(shag):
        put(n, 130 + k * 19, 3.1, "#d9d9d9"); edges.append((n, "poet:mirza-ghalib", "hasUstad"))
    # places - bottom
    for pred, name, ang in ((C.UPKG.bornIn, "bornIn", 250), (C.UPKG.diedIn, "diedIn", 290)):
        for o in (x for x in g.objects(p, pred) if str(x).startswith(C.BASE)):
            put(lab(o), ang, 2.6, AQUA); edges.append(("poet:mirza-ghalib", lab(o), name))
            nodes.setdefault("upkg:India", (0, -4.3, AQUA)); edges.append((lab(o), "upkg:India", "locatedIn"))
    # school, era - top
    for pred, name, ang in ((C.UPKG.belongsToSchool, "belongsToSchool", 62), (C.UPKG.flourishedIn, "flourishedIn", 88)):
        for o in (x for x in g.objects(p, pred) if str(x).startswith(U)):
            put(lab(o), ang, 2.7, AQUA); edges.append(("poet:mirza-ghalib", lab(o), name))
    # external links - right
    ext = [o for o in g.objects(p, OWL.sameAs) if not str(o).startswith(C.BASE)]
    ext += list(g.objects(p, C.UPKG.hasRekhtaProfile))
    for k, o in enumerate(sorted(ext, key=str)):
        name = "hasRekhtaProfile" if "rekhta" in str(o) else "owl:sameAs"
        put(lab(o), 20 - k * 22, 3.2, BLUE); edges.append(("poet:mirza-ghalib", lab(o), name))
    # two of his shers - lower left; their form
    for k, x in enumerate(sorted(g.subjects(C.UPKG.writtenBy, p))[:2]):
        n = lab(x)
        n = n if len(n) < 30 else n[:28] + "..."
        put(n, 212 + k * 19, 3.3, "#eeeeee"); edges.append((n, "poet:mirza-ghalib", "writtenBy"))
    fig, ax = plt.subplots(figsize=(11, 8))
    for a, b, l in edges:
        (x1, y1, _), (x2, y2, _) = nodes[a], nodes[b]
        ax.annotate("", xy=(x2, y2), xytext=(x1, y1), arrowprops=dict(arrowstyle="-|>", color="#a8a8a8", lw=1,
                    shrinkA=14, shrinkB=14))
        ax.text((x1 + x2) / 2, (y1 + y2) / 2, l, fontsize=7, color=MUTED, ha="center", va="center",
                bbox=dict(fc="white", ec="none", pad=0.4))
    for n, (x, y, c) in nodes.items():
        big = n == "poet:mirza-ghalib"
        ax.scatter([x], [y], s=520 if big else 200, color=c, edgecolor="white", linewidth=2, zorder=3)
        ax.text(x, y - (0.42 if big else 0.3), n, ha="center", va="top", fontsize=9 if big else 7.4,
                color=INK, weight="bold" if big else "normal", zorder=4)
    types = sorted(short(t) for t in g.objects(p, RDF.type) if str(t).startswith(U) and not str(t).endswith("#Poet"))
    ax.text(-4.5, 3.25, "types inferred by HermiT: " + ", ".join(t.replace("upkg:", "") for t in types), ha="left", fontsize=8.5,
            color=ORANGE, style="italic")
    ax.set_xlim(-4.6, 4.9); ax.set_ylim(-4.9, 3.4); ax.set_aspect("equal"); ax.axis("off")
    ax.set_title("A-Box example: the neighbourhood of poet:mirza-ghalib (grey = poets and works, green = "
                 "places/collectives, blue = external links)", loc="left", fontsize=9.5)
    save(fig, "fig_abox_ghalib.png")


def short(u):
    u = str(u)
    for p, ns in C.PREFIXES.items():
        if u.startswith(str(ns)):
            return f"{p}:{u[len(str(ns)):]}"
    return u


# ------------------------------------------------------------------ charts
def works_by_form(g):
    rows = q(g, open(C.SPARQL_DIR / "cq06_form_counts.rq", encoding="utf8").read())
    rows = sorted(rows, key=lambda r: -int(r[4]))[:20][::-1]
    names = [r[0] for r in rows]
    vals = [[int(r[i]) for r in rows] for i in (1, 2, 3)]
    fig, ax = plt.subplots(figsize=(8, 6.5))
    left = [0] * len(rows)
    for v, c, l in zip(vals, (BLUE, ORANGE, AQUA), ("ghazals", "nazms", "shers")):
        ax.barh(names, v, left=left, color=c, label=l, height=0.62, edgecolor="white", linewidth=1.5)
        left = [a + b for a, b in zip(left, v)]
    for i, t in enumerate(left):
        ax.text(t + 2, i, str(t), va="center", fontsize=7.5, color=MUTED)
    ax.legend(frameon=False, loc="lower right")
    ax.set_xlabel("works in the Rekhta catalogue sample")
    ax.grid(axis="x", color="#eeeeee"); ax.set_axisbelow(True)
    ax.set_title("Works per poet by form (top 20 of 43 catalogued poets) - CQ6", loc="left", fontsize=10)
    save(fig, "fig_works_by_form.png")


def lifespans(g):
    rows = q(g, """SELECT ?name ?b ?d ?era WHERE { ?p a upkg:Poet ; foaf:name ?name ; upkg:birthYear ?b .
        OPTIONAL { ?p upkg:deathYear ?d } OPTIONAL { ?p upkg:flourishedIn ?era } } ORDER BY ?b""")
    seen, data = set(), []
    for n, b, d, e in rows:
        if n not in seen:
            seen.add(n); data.append((n, int(b), int(d) if d else 2026, (e or "").rsplit("#", 1)[-1], d is None))
    eras = {"DeccaniEra": (VIOLET, "Deccani"), "MughalEra": (BLUE, "Late Mughal"),
            "ColonialEra": (ORANGE, "Colonial"), "PostIndependenceEra": (AQUA, "Post-1947")}
    fig, ax = plt.subplots(figsize=(9, 13))
    for i, (n, b, d, e, alive) in enumerate(data):
        c = eras.get(e, (GRAY, ""))[0]
        ax.plot([b, d], [i, i], color=c, lw=3.2, solid_capstyle="round", alpha=0.55 if alive else 1)
        ax.text(b - 3, i, n, ha="right", va="center", fontsize=6.2, color=INK)
    for x, l in ((1857, "1857 revolt"), (1947, "Partition")):
        ax.axvline(x, color="#cccccc", lw=1, ls="--")
        ax.text(x + 2, len(data) + 0.5, l, fontsize=7.5, color=MUTED)
    for k, (c, l) in eras.items():
        ax.plot([], [], color=c, lw=4, label=l)
    ax.legend(frameon=False, loc="upper right", title="flourishedIn", fontsize=8)
    ax.set_yticks([]); ax.spines["left"].set_visible(False)
    ax.set_xlim(1560, 2035); ax.invert_yaxis()
    ax.set_title("Lifespans of the poets (faded = living)", loc="left", fontsize=10)
    save(fig, "fig_lifespans.png")


def inferred_classes():
    s = json.loads((C.RESULTS / "reasoning_summary.json").read_text(encoding="utf8"))
    dl = {k: v["inferred"] for k, v in s["A"]["classes"].items()}
    rl = s["B"]["classes"]
    items = [(k, dl[k], "HermiT (OWL 2 DL)") for k in dl] + \
            [(k, rl[k], "owlrl (OWL 2 RL)") for k in ("GhazalGo", "NazmNigar", "MultiFormPoet")]
    items.append(("CrossSchoolShagird (SWRL)", len(s["C"]["R3_cross_school"]), "Pellet (SWRL)"))
    items = sorted(items, key=lambda x: x[1])
    fig, ax = plt.subplots(figsize=(8, 6.5))
    cmap = {"HermiT (OWL 2 DL)": BLUE, "owlrl (OWL 2 RL)": ORANGE, "Pellet (SWRL)": AQUA}
    ax.barh([i[0] for i in items], [i[1] for i in items], color=[cmap[i[2]] for i in items], height=0.62)
    for j, i in enumerate(items):
        ax.text(i[1] + 0.8, j, str(i[1]), va="center", fontsize=7.5, color=MUTED)
    ax.legend(handles=[Patch(color=c, label=k) for k, c in cmap.items()], frameon=False, loc="lower right")
    ax.set_xlabel("poets classified (no class membership is asserted in the data)")
    ax.grid(axis="x", color="#eeeeee"); ax.set_axisbelow(True)
    ax.set_title("Members of defined classes after reasoning", loc="left", fontsize=10)
    save(fig, "fig_inferred_classes.png")


def linking():
    rows = list(csv.DictReader(open(C.PROCESSED / "wikidata_links.csv", encoding="utf8")))
    m = defaultdict(int)
    for r in rows:
        m[r["method"]] += 1
    yrs = list(csv.DictReader(open(C.RESULTS / "data_quality_years.csv", encoding="utf8")))
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(10, 3.2), gridspec_kw={"width_ratios": [1.1, 1]})
    order = [("exact-P9459", "exact (Rekhta ID P9459)", BLUE), ("name-search", "name search + type check", ORANGE),
             ("manual", "manual override", AQUA), ("unmatched", "unmatched (CQ14)", GRAY)]
    left = 0
    for k, l, c in order:
        a1.barh([0], [m[k]], left=left, color=c, edgecolor="white", linewidth=2, height=0.5)
        a1.text(left + m[k] / 2, 0, str(m[k]), ha="center", va="center", color="white", fontsize=9, fontweight="bold")
        left += m[k]
    a1.set_yticks([]); a1.set_xlim(0, left); a1.legend(handles=[Patch(color=c, label=l) for _, l, c in order],
                                                         frameon=False, fontsize=7.5, loc="upper center",
                                                         bbox_to_anchor=(0.5, -0.18), ncol=2)
    a1.set_title(f"Poets linked to Wikidata ({left - m['unmatched']}/{left})", loc="left", fontsize=10)
    for j, (k, l) in enumerate((("birth_agree", "birth year"), ("death_agree", "death year"))):
        agree = sum(r[k] == "True" for r in yrs); dis = sum(r[k] == "False" for r in yrs)
        a2.barh([j], [agree], color=BLUE, height=0.5, edgecolor="white", linewidth=2)
        a2.barh([j], [dis], left=[agree], color=RED, height=0.5, edgecolor="white", linewidth=2)
        a2.text(agree / 2, j, f"{agree} agree", ha="center", va="center", color="white", fontsize=8)
        a2.text(agree + dis + 1, j, f"{dis} differ", va="center", color=INK, fontsize=8)
    a2.set_yticks([0, 1]); a2.set_yticklabels(["birth year", "death year"])
    a2.set_title("KG years vs Wikidata (linked poets)", loc="left", fontsize=10)
    a2.set_xlim(0, 105)
    save(fig, "fig_linking.png")


def main():
    g = Graph().parse(C.KG_DIR / "upkg-inferred.ttl")
    tbox = Graph().parse(C.ONTO_DIR / "upkg-ontology.ttl")
    conceptual_model()
    class_hierarchy(tbox)
    lineage(g)
    abox_ghalib(g)
    works_by_form(g)
    lifespans(g)
    inferred_classes()
    linking()


if __name__ == "__main__":
    main()
