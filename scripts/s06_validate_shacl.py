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

    # negative test: inject three known errors and make sure SHACL catches them
    bad = Graph()
    bad += g
    P = C.POET
    bad.add((P["mirza-ghalib"], C.UPKG.deathYear, Literal(1700, datatype=XSD.integer)))     # death < birth, 2nd value
    bad.add((P["test-poet"], RDF.type, C.UPKG.Poet))                                         # no name, no slug
    bad.add((P["allama-iqbal"], C.UPKG.hasUstad, P["faiz-ahmad-faiz"]))                      # anachronistic ustad
    bconf, bn, btext = run(bad, "with 3 injected errors")

    (C.RESULTS / "shacl_report.txt").write_text(
        "=== Real KG ===\n" + text + "\n\n=== KG with injected errors ===\n" + btext, encoding="utf8")
    summary = {"real": {"conforms": conforms, "violations": n},
               "injected": {"conforms": bconf, "violations": bn}}
    (C.RESULTS / "shacl_summary.json").write_text(json.dumps(summary, indent=1), encoding="utf8")


if __name__ == "__main__":
    main()
