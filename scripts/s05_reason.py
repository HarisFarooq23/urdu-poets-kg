"""Step 5 - Automated reasoning in Python.

Two complementary reasoners are used, mirroring the expressivity / scalability trade-off of OWL 2:

  A. OWL 2 DL (complete) with HermiT via Owlready2 on the *poet module* of the KG: the T-Box plus
     every poet, place, lineage edge, link and enrichment fact (everything except the 4,581
     individual works). HermiT handles the constructs outside OWL 2 RL: qualified min-cardinality
     (Ustad, GreatUstad), datatype facets (ClassicalPoet), complements (ModernPoet, DiedAbroadPoet)
     and enumerations.
  B. OWL 2 RL (sound, rule-based forward chaining) with the `owlrl` package over the *full* KG,
     i.e. the same kind of materialisation GraphDB performs with its OWL2-RL ruleset. It classifies
     every work (Ghazal/Nazm/Sher via hasValue), infers wrote (inverse), practisesForm (property
     chain), GhazalGo / NazmNigar / MultiFormPoet (someValuesFrom) and the transitive silsila.
  C. SWRL rules R1-R3 with Pellet (supports SWRL built-ins such as swrlb:lessThan).
  D. Inconsistency scenarios: deliberately broken copies that HermiT must reject.
  E. Open-world assumption: NonGhazalPoet is inferred only after a closure axiom.

The union of asserted + A + B + C inferences is written to kg/upkg-inferred.ttl, which the SPARQL
scripts and the web application query.
Outputs: kg/upkg-inferred.ttl, results/reasoning_report.md, results/reasoning_summary.json

Pellet needs a recent JVM (Java 25). With `--reuse-swrl` step C is not run: the SWRL inferences are taken
from the existing outputs. Only valid if the data and properties used by rules R1-R3 are unchanged.
"""
import json
import os
import sys
import tempfile
import time
from collections import defaultdict

import owlready2
import owlrl
from owlready2 import (World, sync_reasoner_hermit, sync_reasoner_pellet, OwlReadyInconsistentOntologyError,
                       AllDifferent, OneOf)
from rdflib import Graph, URIRef, Literal, BNode
from rdflib.namespace import RDF, OWL, XSD

import config as C

owlready2.reasoning.JAVA_MEMORY = 1500
U = C.ONTOLOGY_IRI + "#"
POETNS = C.BASE + "poet/"
REPORT = []
TMP = tempfile.gettempdir()


def log(s=""):
    print(s, flush=True)
    REPORT.append(s)


def short(x):
    s = x.iri if hasattr(x, "iri") else str(x)
    return s.rsplit("/", 1)[-1].rsplit("#", 1)[-1]


# ------------------------------------------------------------------ module construction
def graphs():
    tb = Graph().parse(C.ONTO_DIR / "upkg-ontology.ttl")
    data = Graph().parse(C.KG_DIR / "upkg-data.ttl")
    links = Graph().parse(C.KG_DIR / "upkg-links.ttl")
    enr = Graph().parse(C.KG_DIR / "upkg-enrichment.ttl")
    return tb, data, links, enr


def una(g, poets):
    ad, lst = BNode(), BNode()
    g.add((ad, RDF.type, OWL.AllDifferent))
    g.add((ad, OWL.distinctMembers, lst))
    from rdflib.collection import Collection
    Collection(g, lst, list(poets))


def poet_module(tb, data, links, enr, with_links=True, keep_works_of=()):
    works = set(data.subjects(RDF.type, C.UPKG.LiteraryWork))
    keep = {w for w in works for k in keep_works_of if (w, C.UPKG.writtenBy, C.POET[k]) in data}
    g = Graph()
    g += tb
    g += enr
    if with_links:
        g += links
    for t in data:
        if (t[0] in works and t[0] not in keep) or (t[2] in works and t[2] not in keep):
            continue
        g.add(t)
    una(g, set(data.subjects(RDF.type, C.UPKG.Poet)))
    return g


def to_world(g, name):
    p = os.path.join(TMP, f"upkg_{name}.owl")
    g.serialize(p, format="xml")
    w = World()
    onto = w.get_ontology("file://" + p.replace("\\", "/")).load()
    return w, onto


def ours(inds, ns=POETNS):
    return sorted({short(i) for i in inds if hasattr(i, "iri") and i.iri.startswith(ns)})


# ------------------------------------------------------------------ A. HermiT
DL_CLASSES = ["Ustad", "Shagird", "LineageLink", "GrandUstad", "GreatUstad", "ClassicalPoet", "ModernPoet",
              "DeceasedPoet", "DelhiSchoolPoet", "LucknowSchoolPoet", "ProgressivePoet", "MovementPoet",
              "PakistanBornPoet", "IndiaBornPoet", "CrossBorderPoet", "DiedAbroadPoet", "NonGhazalPoet"]


def part_a(tb, data, links, enr):
    log("## A. OWL 2 DL reasoning with HermiT (poet module)\n")
    g = poet_module(tb, data, links, enr)
    log(f"Module: T-Box + poets, places, lineage, links and enrichment = {len(g)} triples "
        f"(works excluded; they are handled in B).\n")
    w, onto = to_world(g, "poetmodule")
    t = time.time()
    with onto:
        sync_reasoner_hermit(w, infer_property_values=True, debug=0)
    dt = time.time() - t
    log(f"HermiT: **consistent**, classified and realised in {dt:.1f}s.\n")
    log(f"Unsatisfiable classes: {[short(c) for c in w.inconsistent_classes()] or 'none'}\n")
    asserted = {c: len(set(data.subjects(RDF.type, URIRef(U + c)))) for c in DL_CLASSES}
    log("| Defined class (DL) | Asserted | Inferred | Members (sample) |")
    log("|---|---:|---:|---|")
    summ = {"hermit_seconds": round(dt, 1), "module_triples": len(g), "classes": {}}
    for c in DL_CLASSES:
        m = ours(w[U + c].instances())
        summ["classes"][c] = {"asserted": asserted[c], "inferred": len(m), "members": m}
        log(f"| {c} | {asserted[c]} | {len(m)} | {', '.join(m[:7])}{' ...' if len(m) > 7 else ''} |")
    P = lambda n: w[U + n]  # noqa: E731
    poet = lambda s: w[POETNS + s]  # noqa: E731
    ind = lambda s, prop: list(getattr(poet(s), "INDIRECT_" + prop))  # values incl. sub-properties  # noqa: E731
    ex = {
        "hasLineageAncestor(majrooh-sultanpuri)  [hasUstad ⊑ transitive hasLineageAncestor]": ours(ind("majrooh-sultanpuri", "hasLineageAncestor")),
        "hasShagird(dagh-dehlvi)  [inverse of hasUstad]": ours(ind("dagh-dehlvi", "hasShagird")),
        "hasDadaUstad(allama-iqbal)  [chain hasUstad o hasUstad]": ours(ind("allama-iqbal", "hasDadaUstad")),
        "hasDadaUstad(majrooh-sultanpuri)  [chain hasUstad o hasUstad]": ours(ind("majrooh-sultanpuri", "hasDadaUstad")),
        "hasLineageDescendant(shah-naseer)  [inverse + transitive]": ours(ind("shah-naseer", "hasLineageDescendant")),
        "bornInCountry(faiz-ahmad-faiz)  [chain bornIn o locatedIn]": sorted({short(x) for x in ind("faiz-ahmad-faiz", "bornInCountry") if hasattr(x, "iri") and x.iri.startswith(U)}),
        "diedInCountry(bahadur-shah-zafar)  [chain diedIn o locatedIn]": sorted({short(x) for x in ind("bahadur-shah-zafar", "diedInCountry") if hasattr(x, "iri") and x.iri.startswith(U)}),
    }
    log("\n### Inferred property values (examples)\n")
    for k, v in ex.items():
        log(f"- **{k}**: {', '.join(v)}")
    summ["property_examples"] = ex

    # harvest DL inferences about our own resources (types + object property values)
    inf = Graph()
    # types: ask every named UPKG class for its (inferred) instances; this also covers
    # memberships Owlready2 keeps only in the reasoner's inference graph
    for cls in w.classes():
        if not (hasattr(cls, "iri") and cls.iri.startswith(U)):
            continue
        for i in cls.instances():
            if hasattr(i, "iri") and i.iri.startswith(C.BASE):
                inf.add((URIRef(i.iri), RDF.type, URIRef(cls.iri)))
    for pname in ("hasShagird", "hasLineageAncestor", "hasLineageDescendant", "hasDadaUstad", "bornInCountry",
                  "diedInCountry"):
        prop = P(pname)
        for s, o in prop.get_relations():
            if s.iri.startswith(C.BASE) and o.iri.startswith(C.BASE):
                inf.add((URIRef(s.iri), URIRef(prop.iri), URIRef(o.iri)))
    log(f"\nHarvested {len(inf)} DL-entailed triples about UPKG resources.\n")
    return summ, inf


# ------------------------------------------------------------------ B. OWL 2 RL closure
RL_CLASSES = ["Ghazal", "Nazm", "Sher", "GhazalGo", "NazmNigar", "MultiFormPoet", "DelhiSchoolPoet",
              "LucknowSchoolPoet", "ProgressivePoet", "MovementPoet", "PakistanBornPoet", "Ustad", "ClassicalPoet"]


def part_b(tb, data, links, enr):
    log("## B. OWL 2 RL materialisation with owlrl (full KG, all works)\n")
    g = Graph()
    for x in (tb, data, links, enr):
        g += x
    n0 = len(g)
    t = time.time()
    owlrl.DeductiveClosure(owlrl.OWLRL_Semantics, axiomatic_triples=False, datatype_axioms=False).expand(g)
    dt = time.time() - t
    log(f"owlrl closure: {n0} -> {len(g)} triples in {dt:.1f}s (includes owl:sameAs copies onto Wikidata/DBpedia IRIs).\n")
    log("| Class | Members after OWL 2 RL closure (UPKG IRIs only) |")
    log("|---|---:|")
    summ = {"owlrl_seconds": round(dt, 1), "triples_before": n0, "triples_after": len(g), "classes": {}}
    for c in RL_CLASSES:
        n = len({s for s in g.subjects(RDF.type, URIRef(U + c)) if str(s).startswith(C.BASE)})
        summ["classes"][c] = n
        log(f"| {c} | {n} |")
    log("\nNote: OWL 2 RL cannot populate Ustad (min-cardinality), ClassicalPoet (datatype facet) or the "
        "complement classes; those come from HermiT in A. This is exactly why a DL reasoner is still needed "
        "next to a rule-based triple store.\n")
    # keep only inferred triples about our own resources (drop sameAs-duplicates on external IRIs)
    # external IRIs that are aliases of our own resources (wd:Q.., dbr:..): the closure copies every
    # edge onto them (poet:a hasUstad wd:Qb), which would double-count joins in SPARQL
    aliases = {o for s, o in g.subject_objects(OWL.sameAs)
               if str(s).startswith(C.BASE) and isinstance(o, URIRef) and not str(o).startswith(C.BASE)}
    keep = Graph()
    for s, p, o in g:
        if not str(s).startswith(C.BASE) or isinstance(s, BNode):
            continue
        if p == OWL.sameAs and str(o).startswith(C.BASE):
            continue                       # reflexive / alias sameAs produced by the closure
        if o in aliases and p != OWL.sameAs:
            continue                       # sameAs copy of an internal edge onto an external alias
        if p == RDF.type and o == OWL.Thing:
            continue
        keep.add((s, p, o))
    return summ, keep


# ------------------------------------------------------------------ C. SWRL with Pellet
def part_c(tb, data, links, enr):
    log("## C. SWRL rules with Pellet\n")
    g = poet_module(tb, data, links, enr, with_links=False)
    w, onto = to_world(g, "swrl")
    w.get_ontology("file://" + str(C.ONTO_DIR / "upkg-rules.owl").replace("\\", "/")).load()
    for r in w.rules():
        log(f"- {r.label.first() if r.label else ''}: `{r}`")
    t = time.time()
    with onto:
        sync_reasoner_pellet(w, infer_property_values=True, infer_data_property_values=False, debug=0)
    dt = time.time() - t
    log(f"\nPellet finished in {dt:.1f}s.\n")
    P = lambda n: w[U + n]  # noqa: E731
    res = {"pellet_seconds": round(dt, 1)}
    inf = Graph()
    trad = defaultdict(list)
    for s, o in P("inTraditionOf").get_relations():
        trad[short(o)].append(short(s))
        inf.add((URIRef(s.iri), URIRef(U + "inTraditionOf"), URIRef(o.iri)))
    res["R1_inTraditionOf"] = {k: sorted(v) for k, v in trad.items()}
    log("**R1 inTraditionOf** (a shagird stands in the ustad's dabistan, even if not assigned one):")
    for k, v in res["R1_inTraditionOf"].items():
        log(f"- {k}: {', '.join(v)}")
    pairs = set()
    for s, o in P("contemporaryOf").get_relations():
        if s.iri.startswith(POETNS) and o.iri.startswith(POETNS):
            pairs.add(tuple(sorted((short(s), short(o)))))
            inf.add((URIRef(s.iri), URIRef(U + "contemporaryOf"), URIRef(o.iri)))
    gh = sorted({b if a == "mirza-ghalib" else a for a, b in pairs if "mirza-ghalib" in (a, b)})
    res["R2_contemporary_pairs"] = len(pairs)
    res["R2_contemporaries_of_ghalib"] = gh
    log(f"\n**R2 contemporaryOf**: {len(pairs)} symmetric pairs. Contemporaries of Ghalib (CQ11, local): "
        f"{', '.join(gh)}")
    xs = ours(w[U + "CrossSchoolShagird"].instances())
    for x in xs:
        inf.add((C.POET[x], RDF.type, URIRef(U + "CrossSchoolShagird")))
    res["R3_cross_school"] = xs
    log(f"\n**R3 CrossSchoolShagird**: {', '.join(xs) or 'none'}\n")
    return res, inf


def part_c_reused():
    """SWRL results of the previous full run (see --reuse-swrl in the module docstring)."""
    old = Graph().parse(C.KG_DIR / "upkg-inferred.ttl")
    inf = Graph()
    for p in (C.UPKG.inTraditionOf, C.UPKG.contemporaryOf):
        for t in old.triples((None, p, None)):
            inf.add(t)
    for t in old.triples((None, RDF.type, C.UPKG.CrossSchoolShagird)):
        inf.add(t)
    if not len(inf):
        sys.exit("--reuse-swrl: no SWRL inferences in kg/upkg-inferred.ttl; run without the flag")
    text = (C.RESULTS / "reasoning_report.md").read_text(encoding="utf8")
    note = "_Pellet was not re-run for this report: the results below are reused from the previous full run._"
    section = text[text.index("## C. SWRL"):text.index("## D. Consistency")].replace(note + "\n\n", "").rstrip()
    head, body = section.split("\n\n", 1)
    log(f"{head}\n\n{note}\n\n{body}\n")
    return json.loads((C.RESULTS / "reasoning_summary.json").read_text(encoding="utf8"))["C"], inf


# ------------------------------------------------------------------ D. inconsistency scenarios
def part_d(tb, data, links, enr):
    log("## D. Consistency-checking scenarios (deliberately broken copies, HermiT)\n")
    log("| # | Scenario | Expected | HermiT | Check | Note |")
    log("|---|---|---|---|---|---|")
    base = poet_module(tb, data, links, enr, with_links=False, keep_works_of=("mirza-ghalib",))
    # Ghalib has only shers in the dataset sample, so the clash scenarios use one of his shers.
    ghazal = next(iter(sorted(s for s in base.subjects(C.UPKG.writtenBy, C.POET["mirza-ghalib"])
                              if (s, C.UPKG.hasGenre, C.UPKG.SherForm) in base)))
    P, CT = C.POET, C.CITY
    I = lambda v: Literal(v, datatype=XSD.integer)  # noqa: E731
    scen = [
        ("S1", "a Ghalib sher is also given the form nazm (functional hasGenre, distinct forms)",
         [(ghazal, C.UPKG.hasGenre, C.UPKG.NazmForm)], True, None),
        ("S2", "Ghalib born in Agra and Delhi; cities NOT declared different",
         [(P["mirza-ghalib"], C.UPKG.bornIn, CT["delhi"])], False, "agra-delhi"),
        ("S3", "as S2, plus AllDifferent(agra, delhi)",
         [(P["mirza-ghalib"], C.UPKG.bornIn, CT["delhi"]), "UNA-cities"], True, None),
        ("S4", "Ghalib is his own ustad (irreflexive hasUstad)",
         [(P["mirza-ghalib"], C.UPKG.hasUstad, P["mirza-ghalib"])], True, None),
        ("S5", "Zauq made shagird of his own shagird Dagh (asymmetric hasUstad)",
         [(P["sheikh-ibrahim-zauq"], C.UPKG.hasUstad, P["dagh-dehlvi"])], True, None),
        ("S6", "Iqbal typed as a City (Poet and Place disjoint)",
         [(P["allama-iqbal"], RDF.type, C.UPKG.City)], True, None),
        ("S7", "Ghalib given a second birth year 1798 (functional birthYear)",
         [(P["mirza-ghalib"], C.UPKG.birthYear, I(1798))], True, None),
        ("S8", "Faiz (b. 1911) asserted to be a ClassicalPoet (facet < 1857)",
         [(P["faiz-ahmad-faiz"], RDF.type, C.UPKG.ClassicalPoet)], True, None),
        ("S9", "linking error: Ghalib owl:sameAs Mir (UNA over poets)",
         [(P["mirza-ghalib"], OWL.sameAs, P["meer-taqi-meer"])], True, None),
        ("S10", "a Ghalib sher typed as Nazm (Ghazal, Nazm, Sher pairwise disjoint)",
         [(ghazal, RDF.type, C.UPKG.Nazm)], True, None),
        ("S11", "Lucknow-school poet asserted to be DelhiSchoolPoet (functional belongsToSchool)",
         [(P["khwaja-haidar-ali-aatish"], RDF.type, C.UPKG.DelhiSchoolPoet)], True, None),
    ]
    out = []
    for sid, title, adds, expect_bad, probe in scen:
        g = Graph()
        g += base
        for a in adds:
            if a == "UNA-cities":
                ad, lst = BNode(), BNode()
                g.add((ad, RDF.type, OWL.AllDifferent)); g.add((ad, OWL.distinctMembers, lst))
                from rdflib.collection import Collection
                Collection(g, lst, [CT["agra"], CT["delhi"]])
            else:
                g.add(a)
        w, onto = to_world(g, "scenario")
        try:
            with onto:
                sync_reasoner_hermit(w, infer_property_values=True, debug=0)
            outcome = "consistent"
        except OwlReadyInconsistentOntologyError:
            outcome = "inconsistent"
        note = ""
        if probe == "agra-delhi" and outcome == "consistent":
            agra = w[C.BASE + "city/agra"]
            same = [short(x) for x in agra.equivalent_to]
            note = ("consistent: functional bornIn entails agra owl:sameAs delhi"
                    + (f" (reported: {', '.join(same)})" if same else ""))
        ok = (outcome == "inconsistent") == expect_bad
        out.append({"id": sid, "scenario": title, "expected": "inconsistent" if expect_bad else "consistent",
                    "outcome": outcome, "pass": ok, "note": note})
        log(f"| {sid} | {title} | {'inconsistent' if expect_bad else 'consistent'} | {outcome} | "
            f"{'pass' if ok else 'FAIL'} | {note} |")
    log("")
    return out


# ------------------------------------------------------------------ E. OWA and closure
def part_e(tb, data, links, enr):
    log("## E. Open-world assumption and closure axioms\n")
    out = {}
    for who in ("noon-meem-rashid", "mirza-ghalib"):
        g = poet_module(tb, data, links, enr, with_links=False, keep_works_of=(who,))
        w, onto = to_world(g, "owa")
        with onto:
            sync_reasoner_hermit(w, infer_property_values=True, debug=0)
        p = w[POETNS + who]
        works = list(p.INDIRECT_wrote)
        forms = {}
        for wk in works:
            forms[short(wk.hasGenre)] = forms.get(short(wk.hasGenre), 0) + 1
        gg = p in w[U + "GhazalGo"].instances()
        before = p in w[U + "NonGhazalPoet"].instances()
        with onto:
            p.is_a.append(w[U + "wrote"].only(OneOf(works)))   # closure axiom: these are ALL the works
            AllDifferent(works)
            sync_reasoner_hermit(w, infer_property_values=True, debug=0)
        after = p in w[U + "NonGhazalPoet"].instances()
        out[who] = {"works": len(works), "forms": forms, "GhazalGo": gg, "nonghazal_before": before,
                    "nonghazal_after_closure": after}
        log(f"- **{who}**: {len(works)} catalogued works {forms}; GhazalGo = {gg}; NonGhazalPoet before "
            f"closure = **{before}**; after adding `wrote only {{these {len(works)} works}}` = **{after}**.")
    log("\nWithout closure the reasoner never concludes NonGhazalPoet (open world: an unrecorded ghazal may "
        "exist). The closure axiom is only as good as the completeness of the data: the scraped Rekhta "
        "sample contains no ghazals for Ghalib (only shers), so closing his catalogue makes the reasoner "
        "conclude that the greatest ghazal poet is a NonGhazalPoet - a correct entailment from a false "
        "completeness assumption. This is why the KG keeps the open-world default.\n")
    return out


def main():
    t0 = time.time()
    log("# Reasoning report - Urdu Poets KG\n")
    log(f"Owlready2 {owlready2.VERSION} (HermiT 1.4.x, Pellet 2.x bundled), owlrl {owlrl.__version__}.\n")
    tb, data, links, enr = graphs()
    summary = {}
    summary["A"], inf_a = part_a(tb, data, links, enr)
    summary["B"], closure = part_b(tb, data, links, enr)
    summary["C"], inf_c = part_c_reused() if "--reuse-swrl" in sys.argv else part_c(tb, data, links, enr)
    summary["D"] = part_d(tb, data, links, enr)
    summary["E"] = part_e(tb, data, links, enr)

    full = C.bind_all(Graph())
    for x in (tb, data, links, enr, closure, inf_a, inf_c):
        full += x
    full.serialize(C.KG_DIR / "upkg-inferred.ttl", format="turtle")
    asserted = len(tb) + len(data) + len(links) + len(enr)
    summary["materialised"] = {"asserted": asserted, "total": len(full), "inferred": len(full) - asserted}
    log(f"## Materialised graph\n\nkg/upkg-inferred.ttl: {len(full)} triples "
        f"({asserted} asserted + {len(full) - asserted} inferred).\n")
    log(f"Total reasoning time: {time.time() - t0:.0f}s")
    (C.RESULTS / "reasoning_report.md").write_text("\n".join(REPORT), encoding="utf8")
    (C.RESULTS / "reasoning_summary.json").write_text(json.dumps(summary, indent=1, ensure_ascii=False, default=str),
                                                       encoding="utf8")


if __name__ == "__main__":
    main()
