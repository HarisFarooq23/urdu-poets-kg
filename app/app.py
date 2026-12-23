"""Silsila Explorer - an end-user application on top of the Urdu Poets Knowledge Graph.

Run:   python app/app.py          then open http://127.0.0.1:5000
       (set UPKG_ENDPOINT=http://localhost:7200/repositories/upkg to use GraphDB as the back-end)

Features
  /                      search poets, KG statistics
  /poet/<slug>           poet profile: forms, school, movement, era, places, inferred classes,
                         full ustad-shagird silsila (interactive), works, Wikidata/DBpedia links.
                         Content negotiation: Accept: text/turtle (or ?format=ttl) returns RDF, so
                         https://w3id.org/upkg/poet/<slug> dereferences as Linked Data.
  /api/poet/<slug>/live  federated SPARQL (SERVICE) to Wikidata, run at request time
  /silsila               the whole lineage network
  /explore               members of every reasoner-defined class
  /sparql                SPARQL 1.1 Protocol endpoint (GET/POST ?query=) + query editor
  /work/<slug>, /sher/<slug>, /city/<slug>   generic Linked Data pages
  /ontology              the T-Box in Turtle
"""
import json
import re
import sys
import time
from pathlib import Path

from flask import Flask, Response, abort, jsonify, render_template, request

sys.path.insert(0, str(Path(__file__).resolve().parent))
from backend import Backend, C, QueryTimeout, ServerBusy, ServiceNotAllowed  # noqa: E402

app = Flask(__name__)
t0 = time.time()
DB = Backend()
print(f"[silsila] back-end: {DB.description} (loaded in {time.time() - t0:.1f}s)")

U = str(C.UPKG)
RDF_TYPES = {"text/turtle": "turtle", "application/rdf+xml": "xml", "application/n-triples": "nt",
             "application/ld+json": "json-ld"}


def wants_rdf():
    fmt = request.args.get("format")
    if fmt in ("ttl", "turtle"):
        return "text/turtle"
    best = request.accept_mimetypes.best_match(list(RDF_TYPES) + ["text/html"], default="text/html")
    return best if best in RDF_TYPES and request.accept_mimetypes[best] > request.accept_mimetypes["text/html"] else None


def check_slug(slug):
    """Slugs are pasted into SPARQL, so anything but a plain slug is a 404."""
    if not re.fullmatch(r"[A-Za-z0-9_-]+", slug):
        abort(404)


def rdf_response(uri, mime):
    ttl = DB.describe_turtle(uri)
    if ttl is None:
        abort(404)
    if mime == "text/turtle":
        return Response(ttl, content_type="text/turtle; charset=utf-8")
    from rdflib import Graph
    g = Graph().parse(data=ttl, format="turtle")
    return Response(g.serialize(format=RDF_TYPES[mime]), mimetype=mime)


STATIC = Path(__file__).resolve().parent / "static"
PORTRAITS = json.loads((STATIC / "img" / "raw" / "credits.json").read_text(encoding="utf-8")) \
    if (STATIC / "img" / "raw" / "credits.json").exists() else {}
for _c in PORTRAITS.values():  # Commons "Artist" is HTML; keep plain text only
    _c["artist"] = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", _c.get("artist") or "")).strip()[:80]
HERO = ["mirza-ghalib", "allama-iqbal", "faiz-ahmad-faiz"]
QUICK = ["mirza-ghalib", "allama-iqbal", "faiz-ahmad-faiz", "dagh-dehlvi", "meer-taqi-meer"]


def one(rows):
    return rows[0] if rows else {}


@app.context_processor
def inject():
    return {"backend": DB.description}


# ------------------------------------------------------------------ pages
@app.route("/")
def index():
    poets = DB.select("""
      SELECT ?slug ?name ?tk ?ur ?b ?d ?school ?era WHERE {
        ?p a upkg:Poet ; upkg:rekhtaSlug ?slug ; foaf:name ?name .
        OPTIONAL { ?p upkg:takhallus ?tk } OPTIONAL { ?p upkg:nameUrdu ?ur }
        OPTIONAL { ?p upkg:birthYear ?b } OPTIONAL { ?p upkg:deathYear ?d }
        OPTIONAL { ?p upkg:belongsToSchool ?s . ?s rdfs:label ?school FILTER(lang(?school) = "en") }
        OPTIONAL { ?p upkg:flourishedIn ?e . ?e rdfs:label ?era FILTER(lang(?era) = "en") }
      } ORDER BY ?b""")
    stats = one(DB.select("""
      SELECT (COUNT(DISTINCT ?p) AS ?poets) (COUNT(DISTINCT ?w) AS ?works) (COUNT(DISTINCT ?l) AS ?links)
             (COUNT(DISTINCT ?c) AS ?cities) WHERE {
        { ?p a upkg:Poet } UNION { ?w a upkg:LiteraryWork } UNION { ?l upkg:hasUstad ?x }
        UNION { ?c a upkg:City } }"""))
    nlinks = one(DB.select("SELECT (COUNT(*) AS ?n) WHERE { ?s upkg:hasUstad ?o }"))
    nsame = one(DB.select("SELECT (COUNT(*) AS ?n) WHERE { ?s owl:sameAs ?o . FILTER(STRSTARTS(STR(?s), 'https://w3id.org/upkg/') && !STRSTARTS(STR(?o), 'https://w3id.org/upkg/')) }"))
    stats.update({"lineage": nlinks.get("n"), "sameas": nsame.get("n")})
    by_slug = {str(p["slug"]): p for p in poets}
    def card(slug, **extra):
        p = by_slug.get(slug, {})
        return {"slug": slug, "name": p.get("name", slug), "tk": p.get("tk"), "b": p.get("b"), "d": p.get("d"),
                "school": p.get("school"), **extra}
    hero = [card(s) for s in HERO if (STATIC / "img" / "hero" / f"{s}.jpg").exists()]
    quick = [dict(card(s), label=by_slug[s].get("tk") or by_slug[s]["name"],
                  years=f"{by_slug[s].get('b') or '?'}–{by_slug[s].get('d') or ''}") for s in QUICK if s in by_slug]
    faces = sorted((card(s, **c) for s, c in PORTRAITS.items() if (STATIC / "img" / "poets" / f"{s}.jpg").exists()),
                   key=lambda f: int(f["b"] or 9999))
    return render_template("index.html", poets=poets, stats=stats, hero=hero, quick=quick, faces=faces)


@app.route("/poet/<slug>")
def poet(slug):
    check_slug(slug)
    uri = C.POET[slug]
    mime = wants_rdf()
    if mime:
        return rdf_response(uri, mime)
    p = f"<{uri}>"
    info = one(DB.select(f"""
      SELECT ?name ?tk ?ur ?b ?d ?bc ?bornL ?bornC ?dc ?diedL ?diedC ?school ?era ?profile ?loc ?comment ?thumb ?qid ?wiki ?note WHERE {{
        {p} foaf:name ?name .
        OPTIONAL {{ {p} upkg:takhallus ?tk }} OPTIONAL {{ {p} upkg:nameUrdu ?ur }}
        OPTIONAL {{ {p} upkg:birthYear ?b }} OPTIONAL {{ {p} upkg:deathYear ?d }}
        OPTIONAL {{ {p} upkg:bornIn ?bc . ?bc rdfs:label ?bornL .
                   OPTIONAL {{ ?bc upkg:locatedIn ?bk . ?bk rdfs:label ?bornC FILTER(lang(?bornC) = "en") }} }}
        OPTIONAL {{ {p} upkg:diedIn ?dc . ?dc rdfs:label ?diedL .
                   OPTIONAL {{ ?dc upkg:locatedIn ?dk . ?dk rdfs:label ?diedC FILTER(lang(?diedC) = "en") }} }}
        OPTIONAL {{ {p} upkg:belongsToSchool ?s . ?s rdfs:label ?school FILTER(lang(?school) = "en") }}
        OPTIONAL {{ {p} upkg:flourishedIn ?e . ?e rdfs:label ?era FILTER(lang(?era) = "en") }}
        OPTIONAL {{ {p} upkg:hasRekhtaProfile ?profile }} OPTIONAL {{ {p} upkg:rekhtaLocation ?loc }}
        OPTIONAL {{ {p} rdfs:comment ?comment }} OPTIONAL {{ {p} dbo:thumbnail ?thumb }}
        OPTIONAL {{ {p} upkg:wikidataID ?qid }} OPTIONAL {{ {p} foaf:isPrimaryTopicOf ?wiki }}
        OPTIONAL {{ {p} skos:note ?note }}
      }} LIMIT 1"""))
    if not info:
        abort(404)
    movements = DB.select(f"""SELECT ?label ?m WHERE {{ {p} upkg:memberOfMovement ?m .
                                 ?m rdfs:label ?label FILTER(lang(?label) = "en") }}""")
    classes = DB.select(f"""SELECT DISTINCT ?c ?label WHERE {{ {p} a ?c . ?c rdfs:label ?label .
        FILTER(lang(?label) = "en" && STRSTARTS(STR(?c), "{U}") && ?c != upkg:Poet) }} ORDER BY ?label""")
    same = DB.select(f"""SELECT ?o WHERE {{ {p} owl:sameAs ?o FILTER(!STRSTARTS(STR(?o), "https://w3id.org/upkg/")) }}""")
    ustads = DB.select(f"SELECT ?slug ?name WHERE {{ {p} upkg:hasUstad ?u . ?u upkg:rekhtaSlug ?slug ; foaf:name ?name }}")
    shagirds = DB.select(f"SELECT ?slug ?name WHERE {{ ?s upkg:hasUstad {p} . ?s upkg:rekhtaSlug ?slug ; foaf:name ?name }}")
    silsila = DB.select(f"""SELECT ?slug ?name (COUNT(DISTINCT ?mid) AS ?depth) WHERE {{
        {p} upkg:hasUstad* ?mid . ?mid upkg:hasUstad+ ?a . ?a upkg:rekhtaSlug ?slug ; foaf:name ?name }}
        GROUP BY ?slug ?name ORDER BY ?depth""")
    descendants = DB.select(f"""SELECT DISTINCT ?slug ?name WHERE {{ ?x upkg:hasUstad+ {p} .
        ?x upkg:rekhtaSlug ?slug ; foaf:name ?name }} ORDER BY ?name""")
    counts = one(DB.select(f"""SELECT (SUM(IF(?g = upkg:GhazalForm, 1, 0)) AS ?ghazals)
        (SUM(IF(?g = upkg:NazmForm, 1, 0)) AS ?nazms) (SUM(IF(?g = upkg:SherForm, 1, 0)) AS ?shers)
        WHERE {{ ?w upkg:writtenBy {p} ; upkg:hasGenre ?g }}"""))
    works = DB.select(f"""SELECT ?w ?title ?ur ?form ?page WHERE {{ ?w upkg:writtenBy {p} ; dct:title ?title ;
        upkg:hasGenre ?g . ?g rdfs:label ?form FILTER(lang(?form) = "en")
        OPTIONAL {{ ?w upkg:firstLineUrdu ?ur }} OPTIONAL {{ ?w foaf:page ?page }} }} ORDER BY ?form ?title LIMIT 60""")
    contemporaries = DB.select(f"""SELECT ?slug ?name WHERE {{ {p} upkg:contemporaryOf ?c .
        ?c upkg:rekhtaSlug ?slug ; foaf:name ?name }} ORDER BY ?name""")
    tradition = DB.select(f"""SELECT ?label WHERE {{ {p} upkg:inTraditionOf ?s .
        ?s rdfs:label ?label FILTER(lang(?label) = "en") }}""")
    graph = lineage_graph(focus=slug)
    if (STATIC / "img" / "poets" / f"{slug}.jpg").exists():
        info["thumb"] = f"/static/img/poets/{slug}.jpg"
    return render_template("poet.html", slug=slug, uri=str(uri), i=info, movements=movements, classes=classes,
                           same=same, ustads=ustads, shagirds=shagirds, silsila=silsila, descendants=descendants,
                           counts=counts, works=works, contemporaries=contemporaries, tradition=tradition,
                           graph=graph)


def lineage_graph(focus=None):
    rows = DB.select("""SELECT ?s ?sn ?u ?un ?ss ?us ?sb ?ub WHERE {
        ?sp upkg:hasUstad ?up . ?sp upkg:rekhtaSlug ?s ; foaf:name ?sn . ?up upkg:rekhtaSlug ?u ; foaf:name ?un .
        OPTIONAL { ?sp upkg:belongsToSchool ?ss } OPTIONAL { ?up upkg:belongsToSchool ?us }
        OPTIONAL { ?sp upkg:birthYear ?sb } OPTIONAL { ?up upkg:birthYear ?ub } }""")
    nodes, edges = {}, []
    for r in rows:
        for k, n, sc, b in ((r["s"], r["sn"], r.get("ss"), r.get("sb")), (r["u"], r["un"], r.get("us"), r.get("ub"))):
            nodes[k] = {"id": k, "label": n, "school": (sc or "").rsplit("#", 1)[-1], "born": int(b) if b else None}
        edges.append({"from": r["u"], "to": r["s"]})
    if focus:
        keep = {focus}
        changed = True
        while changed:  # connected component of the focus poet
            changed = False
            for e in edges:
                if (e["from"] in keep) != (e["to"] in keep):
                    keep |= {e["from"], e["to"]}; changed = True
        nodes = {k: v for k, v in nodes.items() if k in keep}
        edges = [e for e in edges if e["from"] in keep]
    return {"nodes": list(nodes.values()), "edges": edges, "focus": focus}


@app.route("/silsila")
def silsila():
    return render_template("silsila.html", graph=lineage_graph())


@app.route("/explore")
def explore():
    rows = DB.select(f"""SELECT ?c ?label ?comment ?slug ?name WHERE {{
        ?c a owl:Class ; rdfs:label ?label . FILTER(lang(?label) = "en" && STRSTARTS(STR(?c), "{U}"))
        ?c rdfs:subClassOf upkg:Poet ; owl:equivalentClass ?def . FILTER(isBlank(?def) && ?c != upkg:Poet)
        OPTIONAL {{ ?c rdfs:comment ?comment FILTER(lang(?comment) = "en") }}
        OPTIONAL {{ ?x a ?c ; upkg:rekhtaSlug ?slug ; foaf:name ?name }} }} ORDER BY ?label ?name""")
    classes = {}
    for r in rows:
        c = classes.setdefault(r["c"], {"label": r["label"], "comment": r.get("comment"), "members": []})
        if r.get("slug") and (r["slug"], r["name"]) not in c["members"]:
            c["members"].append((r["slug"], r["name"]))
    works = DB.select("""SELECT ?c (COUNT(?w) AS ?n) WHERE { VALUES ?c { upkg:Ghazal upkg:Nazm upkg:Sher }
                         ?w a ?c } GROUP BY ?c""")
    return render_template("explore.html", classes=classes, works={r["c"].rsplit("#", 1)[-1]: r["n"] for r in works})


@app.route("/api/poet/<slug>/live")
def live(slug):
    """Federated query: our graph + Wikidata, evaluated at request time with SERVICE."""
    check_slug(slug)
    q = f"""SELECT ?birth ?death ?birthPlace ?deathPlace ?occupation ?image ?description WHERE {{
      <{C.POET[slug]}> upkg:wikidataID ?qid .
      BIND(IRI(CONCAT("http://www.wikidata.org/entity/", ?qid)) AS ?wd)
      SERVICE <https://query.wikidata.org/sparql> {{
        OPTIONAL {{ ?wd wdt:P569 ?birth }} OPTIONAL {{ ?wd wdt:P570 ?death }}
        OPTIONAL {{ ?wd wdt:P19 ?bp . ?bp rdfs:label ?birthPlace FILTER(lang(?birthPlace) = "en") }}
        OPTIONAL {{ ?wd wdt:P20 ?dp . ?dp rdfs:label ?deathPlace FILTER(lang(?deathPlace) = "en") }}
        OPTIONAL {{ ?wd wdt:P106 ?o . ?o rdfs:label ?occupation FILTER(lang(?occupation) = "en") }}
        OPTIONAL {{ ?wd wdt:P18 ?image }}
        OPTIONAL {{ ?wd <http://schema.org/description> ?description FILTER(lang(?description) = "en") }}
      }} }}"""
    t = time.time()
    try:
        rows = DB.select(q)
    except Exception as e:
        return jsonify({"error": str(e)[:300], "query": q}), 502
    agg = {}
    for r in rows:
        for k, v in r.items():
            if v:
                agg.setdefault(k, [])
                if v not in agg[k]:
                    agg[k].append(v)
    return jsonify({"seconds": round(time.time() - t, 2), "result": agg, "query": q})


@app.route("/sparql", methods=["GET", "POST"])
def sparql():
    q = request.values.get("query")
    if not q:
        examples = []
        for f in sorted(C.SPARQL_DIR.glob("*.rq")):
            body = f.read_text(encoding="utf8")
            examples.append({"id": f.stem, "title": body.splitlines()[0].lstrip("# "), "query": C.SPARQL_PREFIXES + body})
        return render_template("sparql.html", examples=examples, prefixes=C.SPARQL_PREFIXES)
    t = time.time()
    try:
        kind, res, truncated = DB.raw(q)
    except ServiceNotAllowed as e:
        return Response(f"Query refused: {e}", status=403, mimetype="text/plain")
    except QueryTimeout as e:
        return Response(f"Query timeout: {e}", status=504, mimetype="text/plain")
    except ServerBusy as e:
        return Response(f"Server busy: {e}", status=503, mimetype="text/plain", headers={"Retry-After": "5"})
    except Exception as e:
        return Response(f"Query error: {e}", status=400, mimetype="text/plain")
    if kind == "turtle":
        return Response(res, content_type="text/turtle; charset=utf-8")
    resp = jsonify(res)
    if truncated:
        resp.headers["X-Result-Truncated"] = "true"
    resp.headers["Content-Type"] = "application/sparql-results+json"
    resp.headers["X-Query-Seconds"] = f"{time.time() - t:.3f}"
    resp.headers["Access-Control-Allow-Origin"] = "*"
    return resp


@app.route("/<kind>/<slug>")
def resource(kind, slug):
    if kind not in ("work", "sher", "city"):
        abort(404)
    check_slug(slug)
    uri = f"{C.BASE}{kind}/{slug}"
    mime = wants_rdf()
    if mime:
        return rdf_response(uri, mime)
    rows = DB.select(f"""SELECT ?p ?o ?olabel WHERE {{ <{uri}> ?p ?o .
        OPTIONAL {{ ?o rdfs:label|foaf:name ?olabel }} }} ORDER BY ?p""")
    inv = DB.select(f"""SELECT ?s ?p ?slabel WHERE {{ ?s ?p <{uri}> . OPTIONAL {{ ?s foaf:name|dct:title ?slabel }}
        FILTER(?p != owl:sameAs) }} LIMIT 200""")
    if not rows:
        abort(404)
    return render_template("resource.html", uri=uri, kind=kind, rows=rows, inv=inv)


@app.route("/ontology")
def ontology():
    return Response((C.ONTO_DIR / "upkg-ontology.ttl").read_text(encoding="utf8"), mimetype="text/turtle")


@app.template_filter("local")
def local(v):
    v = str(v or "")
    for p, ns in C.PREFIXES.items():
        if v.startswith(str(ns)):
            return f"{p}:{v[len(str(ns)):]}"
    return v


@app.template_filter("internal")
def internal(v):
    v = str(v or "")
    return v.replace(C.BASE, "/") if v.startswith(C.BASE) and not v.startswith(C.ONTOLOGY_IRI) else v


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)
