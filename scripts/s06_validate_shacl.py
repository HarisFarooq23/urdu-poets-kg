"""Step 6 - Closed-world validation of the KG with SHACL (pySHACL).

OWL reasoning (open world) answers "what follows?"; SHACL (closed world) answers "is the data
complete and well-formed?". Both are needed: e.g. a poet with no name is perfectly consistent in
OWL but is a data-quality error.
Outputs: results/shacl_report.txt, results/shacl_summary.json
"""
import json

from pyshacl import validate
from rdflib import Graph, Literal, URIRef
from rdflib.namespace import RDF, XSD

import config as C


def run(data_graph, label):
    shapes = Graph().parse(C.ROOT / "shapes" / "upkg-shapes.ttl", format="turtle")
    ont = Graph().parse(C.ONTO_DIR / "upkg-ontology.ttl", format="turtle")
    conforms, rg, text = validate(data_graph, shacl_graph=shapes, ont_graph=ont, inference="rdfs",
                                  allow_warnings=True, advanced=True)
    n = len(list(rg.subjects(RDF.type, URIRef("http://www.w3.org/ns/shacl#ValidationResult"))))
    print(f"[{label}] conforms={conforms} violations={n}")
    return conforms, n, text


def main():
    g = Graph()
    for f in ("upkg-data.ttl", "upkg-links.ttl", "upkg-enrichment.ttl"):
        g.parse(C.KG_DIR / f, format="turtle")
    conforms, n, text = run(g, "real KG")

    # negative tests: every known error is injected into its own copy, so that one error with many
    # violations cannot hide another that slips through; then all of them together
    P, year = C.POET, lambda v: Literal(v, datatype=XSD.integer)
    errors = {
        "Ghalib given a second death year, 1700": [(P["mirza-ghalib"], C.UPKG.deathYear, year(1700))],
        "poet with no name and no slug": [(P["test-poet"], RDF.type, C.UPKG.Poet)],
        "Faiz (b. 1911) made ustad of Iqbal (b. 1877)": [(P["allama-iqbal"], C.UPKG.hasUstad, P["faiz-ahmad-faiz"])],
    }
    injected = {}
    for title, triples in errors.items():
        bad = Graph()
        bad += g
        for t in triples:
            bad.add(t)
        c, k, _ = run(bad, title)
        injected[title] = {"caught": not c, "violations": k}
    bad = Graph()
    bad += g
    for triples in errors.values():
        for t in triples:
            bad.add(t)
    bconf, bn, btext = run(bad, f"all {len(errors)} injected errors")

    (C.RESULTS / "shacl_report.txt").write_text(
        "=== Real KG ===\n" + text + "\n\n=== KG with injected errors ===\n" + btext, encoding="utf8")
    summary = {"real": {"conforms": conforms, "violations": n},
               "injected": {"conforms": bconf, "violations": bn}, "injected_separately": injected}
    (C.RESULTS / "shacl_summary.json").write_text(json.dumps(summary, indent=1), encoding="utf8")
    missed = [t for t, r in injected.items() if not r["caught"]]
    if not conforms or missed:
        raise SystemExit(f"SHACL check failed: real KG conforms={conforms}, injected errors missed={missed}")


if __name__ == "__main__":
    main()
