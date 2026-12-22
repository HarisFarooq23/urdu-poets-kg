"""Step 9 - Publish the KG to a local GraphDB instance through its REST API.

Prerequisite: GraphDB Desktop / Free 10.x running on http://localhost:7200 (see docs/GRAPHDB_GUIDE.md).
  python scripts/s09_publish_graphdb.py            # create repo 'upkg' and load all files
  python scripts/s09_publish_graphdb.py --test     # only run a test query

Each file goes into its own named graph so the provenance of every triple stays visible:
  https://w3id.org/upkg/graph/ontology | data | links | enrichment | inferred-dl
"""
import sys
import requests

import config as C

GDB = "http://localhost:7200"
REPO = "upkg"
FILES = [
    ("upkg-ontology.ttl", C.ONTO_DIR, "ontology"),
    ("upkg-data.ttl", C.KG_DIR, "data"),
    ("upkg-links.ttl", C.KG_DIR, "links"),
    ("upkg-enrichment.ttl", C.KG_DIR, "enrichment"),
    ("void.ttl", C.KG_DIR, "void"),
    ("upkg-inferred.ttl", C.KG_DIR, "inferred"),   # includes the HermiT/SWRL results that OWL2-RL cannot derive
]


def main():
    try:
        requests.get(f"{GDB}/rest/repositories", timeout=5).raise_for_status()
    except Exception:
        sys.exit("GraphDB is not reachable on http://localhost:7200 - start GraphDB first.")
    if "--test" not in sys.argv:
        repos = [r["id"] for r in requests.get(f"{GDB}/rest/repositories").json()]
        if REPO not in repos:
            with open(C.ROOT / "graphdb" / "upkg-repo-config.ttl", "rb") as f:
                r = requests.post(f"{GDB}/rest/repositories", files={"config": f})
            r.raise_for_status()
            print("created repository", REPO)
        for name, folder, graph in FILES:
            ctx = f"<{C.BASE}graph/{graph}>"
            with open(folder / name, "rb") as f:
                r = requests.post(f"{GDB}/repositories/{REPO}/statements", params={"context": ctx},
                                  data=f, headers={"Content-Type": "text/turtle"})
            r.raise_for_status()
            print(f"loaded {name:24s} -> {ctx}")
        for p, ns in C.PREFIXES.items():
            requests.put(f"{GDB}/repositories/{REPO}/namespaces/{p}", data=str(ns))
    q = C.SPARQL_PREFIXES + "SELECT (COUNT(*) AS ?n) WHERE { ?s ?p ?o }"
    r = requests.get(f"{GDB}/repositories/{REPO}", params={"query": q},
                     headers={"Accept": "application/sparql-results+json"})
    print("triples visible in repository (explicit + implicit):", r.json()["results"]["bindings"][0]["n"]["value"])
    print(f"SPARQL endpoint: {GDB}/repositories/{REPO}")


if __name__ == "__main__":
    main()
