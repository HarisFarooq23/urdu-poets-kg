"""The committed graph, queries and published numbers agree with each other."""
import csv
import json
import re

import pytest
from rdflib import OWL, RDF, RDFS, Graph, Literal
from rdflib.namespace import XSD

import config as C
from poets import load_lineage, load_poets

U, P = C.UPKG, C.POET


@pytest.fixture(scope="module")
def inferred():
    return C.bind_all(Graph().parse(C.KG_DIR / "upkg-inferred.ttl"))


def rows(name):
    with open(C.RESULTS / "queries" / f"{name}.csv", encoding="utf8", newline="") as f:
        return list(csv.DictReader(f))


def test_lineage_refers_to_known_poets():
    poets = load_poets()
    edges = load_lineage()
    assert len(edges) == len({e[:2] for e in edges}) == 33
    assert all(a in poets and b in poets for a, b, _ in edges)


def test_published_numbers(inferred):
    stats = json.loads((C.RESULTS / "kg_stats.json").read_text(encoding="utf8"))
    readme = (C.ROOT / "README.md").read_text(encoding="utf8")
    assert len(Graph().parse(C.KG_DIR / "upkg-kg.ttl")) == stats["triples_total"]
    assert f"{stats['triples_total']:,}" in readme
    total = json.loads((C.RESULTS / "reasoning_summary.json").read_text(encoding="utf8"))["materialised"]["total"]
    assert len(inferred) == total


def test_wikidata_properties_are_superproperties():
    g = Graph().parse(C.ONTO_DIR / "upkg-ontology.ttl")
    assert (U.hasUstad, RDFS.subPropertyOf, C.WDT.P1066) in g
    assert not list(g.triples((None, OWL.equivalentProperty, None)))


def test_country_question(inferred):
    q = C.SPARQL_PREFIXES + (C.SPARQL_DIR / "cq10_country.rq").read_text(encoding="utf8")
    got = {str(r.country): int(r.poets) for r in inferred.query(q)}
    assert got == {"India": 85, "Pakistan": 12, "(birthplace unknown)": 5}


@pytest.mark.parametrize("name", ["cq07_classical_federated", "cq08_progressives_federated",
                                  "cq09_born_died_federated", "cq11_ghalib_contemporaries_federated"])
def test_one_row_per_poet(name):
    names = [r["name"] for r in rows(name)]
    assert names and len(names) == len(set(names))


def test_readme_row_counts():
    readme = (C.ROOT / "README.md").read_text(encoding="utf8")
    summary = json.loads((C.RESULTS / "queries_summary.json").read_text(encoding="utf8"))
    table = dict(re.findall(r"^\| CQ(\d+) \|.*?\| (\d+) \|", readme, re.M))
    assert len(table) == 14
    for stem, s in summary.items():
        if stem.startswith("cq"):
            assert int(table[str(int(stem[2:4]))]) == s["rows"], stem


def shacl(extra):
    pyshacl = pytest.importorskip("pyshacl")
    data = Graph().parse(C.KG_DIR / "upkg-data.ttl")
    works = set(data.subjects(RDF.type, U.LiteraryWork))
    g = Graph()
    for t in data:
        if t[0] not in works:      # poets and places only: fast
            g.add(t)
    for t in extra:
        g.add(t)
    return pyshacl.validate(g, shacl_graph=Graph().parse(C.ROOT / "shapes" / "upkg-shapes.ttl"),
                            ont_graph=Graph().parse(C.ONTO_DIR / "upkg-ontology.ttl"),
                            inference="rdfs", advanced=True)[0]


@pytest.mark.parametrize("extra,ok", [
    ([], True),
    ([(P["mirza-ghalib"], U.deathYear, Literal(1700, datatype=XSD.integer))], False),
    ([(P["test-poet"], RDF.type, U.Poet)], False),
    ([(P["allama-iqbal"], U.hasUstad, P["faiz-ahmad-faiz"])], False),
])
def test_shacl(extra, ok):
    assert shacl(extra) is ok
