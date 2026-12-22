"""Graph back-end for Silsila Explorer.

By default the app loads the reasoned knowledge graph (kg/upkg-inferred.ttl) into RDFLib in memory.
Set the environment variable UPKG_ENDPOINT to a SPARQL endpoint URL (e.g. the GraphDB repository
http://localhost:7200/repositories/upkg) and every query is sent there instead - the app code does
not change, because all page data is fetched with SPARQL.
"""
import os
import sys
import threading
from functools import wraps
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import config as C  # noqa: E402

_op = urllib.request.build_opener()
_op.addheaders = [("User-Agent", C.USER_AGENT)]
urllib.request.install_opener(_op)


# RDFLib's SPARQL parser (pyparsing) and the shared SPARQLWrapper object are not thread-safe, and
# Flask serves requests on several threads, so every query is serialised through one lock.
_LOCK = threading.RLock()


def _locked(fn):
    @wraps(fn)
    def inner(*a, **kw):
        with _LOCK:
            return fn(*a, **kw)
    return inner


class Backend:
    def __init__(self):
        self.endpoint = os.environ.get("UPKG_ENDPOINT")
        if self.endpoint:
            from SPARQLWrapper import SPARQLWrapper, JSON
            self._sw = SPARQLWrapper(self.endpoint, agent=C.USER_AGENT)
            self._sw.setReturnFormat(JSON)
            self.graph = None
            self.description = f"remote SPARQL endpoint {self.endpoint}"
        else:
            from rdflib import Graph
            path = C.KG_DIR / "upkg-inferred.ttl"
            if not path.exists():
                path = C.KG_DIR / "upkg-kg.ttl"
            self.graph = C.bind_all(Graph())
            self.graph.parse(path, format="turtle")
            self.description = f"in-memory RDFLib graph ({len(self.graph):,} triples from {path.name})"

    # --------------------------------------------------------------- queries
    @_locked
    def select(self, query, prefixes=True):
        q = (C.SPARQL_PREFIXES + query) if prefixes else query
        if self.graph is None:
            self._sw.setQuery(q)
            res = self._sw.query().convert()
            return [{k: v["value"] for k, v in b.items()} for b in res["results"]["bindings"]]
        out = []
        for row in self.graph.query(q):
            out.append({str(k): (None if v is None else str(v)) for k, v in row.asdict().items()})
        return out

    @_locked
    def raw(self, query):
        """Run a user query and return a SPARQL 1.1 JSON results document (for the /sparql endpoint)."""
        if self.graph is None:
            self._sw.setQuery(query)
            return self._sw.query().convert()
        res = self.graph.query(query)
        if res.type == "ASK":
            return {"head": {}, "boolean": bool(res.askAnswer)}
        if res.type in ("CONSTRUCT", "DESCRIBE"):
            return {"turtle": res.graph.serialize(format="turtle")}
        import json
        return json.loads(res.serialize(format="json"))

    @_locked
    def describe_turtle(self, uri):
        q = f"CONSTRUCT {{ <{uri}> ?p ?o . ?s ?p2 <{uri}> }} WHERE {{ {{ <{uri}> ?p ?o }} UNION {{ ?s ?p2 <{uri}> }} }}"
        if self.graph is None:
            from SPARQLWrapper import TURTLE
            self._sw.setQuery(q); self._sw.setReturnFormat(TURTLE)
            data = self._sw.query().convert()
            from SPARQLWrapper import JSON
            self._sw.setReturnFormat(JSON)
            return data.decode() if isinstance(data, bytes) else data
        g = C.bind_all(self.graph.query(q).graph)
        return g.serialize(format="turtle")
