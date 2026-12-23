"""Graph back-end for Silsila Explorer.

By default the app loads the reasoned knowledge graph (kg/upkg-inferred.ttl) into RDFLib in memory.
Set the environment variable UPKG_ENDPOINT to a SPARQL endpoint URL (e.g. the GraphDB repository
http://localhost:7200/repositories/upkg) and every query is sent there instead - the app code does
not change, because all page data is fetched with SPARQL.
"""
import ctypes
import json
import os
import sys
import threading
import urllib.request
from itertools import islice
from pathlib import Path
from urllib.parse import urlsplit

import rdflib.plugins.sparql.evaluate as sparql_evaluate
from rdflib import Graph, URIRef, Variable
from rdflib.plugins.sparql import prepareQuery
from rdflib.plugins.sparql.parserutils import CompValue
from rdflib.query import Result

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import config as C  # noqa: E402

# ---------------------------------------------------------------- limits of the public endpoint
SERVICE_ENDPOINTS = {C.WIKIDATA_SPARQL, C.DBPEDIA_SPARQL}   # the only SERVICE targets we will call
SERVICE_TIMEOUT = 15        # seconds per remote call
QUERY_TIMEOUT = 20          # seconds per user query
MAX_ROWS = 10_000           # rows returned to a user query
MAX_QUERY_CHARS = 10_000
MAX_USER_QUERIES = 2        # user queries evaluated at the same time


class ServiceNotAllowed(Exception):
    """SERVICE clause pointing anywhere but the allow-listed endpoints."""


class QueryTimeout(Exception):
    """The query ran longer than QUERY_TIMEOUT."""


class ServerBusy(Exception):
    """MAX_USER_QUERIES user queries are already running."""


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise ServiceNotAllowed(f"SERVICE endpoint redirected to {newurl}")


_opener = urllib.request.build_opener(_NoRedirect)


def _guarded_urlopen(req, *_a, **_kw):
    """Replaces the urlopen RDFLib uses for SERVICE, so no query can reach another host."""
    u = urlsplit(req.full_url)
    if f"{u.scheme}://{u.netloc}{u.path}" not in SERVICE_ENDPOINTS:
        raise ServiceNotAllowed("SERVICE is limited to " + ", ".join(sorted(SERVICE_ENDPOINTS)))
    req.add_header("User-Agent", C.USER_AGENT)
    return _opener.open(req, timeout=SERVICE_TIMEOUT)


sparql_evaluate.urlopen = _guarded_urlopen


def _check_services(node):
    """Reject disallowed SERVICE clauses before running anything (also protects a remote back-end)."""
    if isinstance(node, CompValue):
        if node.name == "ServiceGraphPattern" and str(node.term) not in SERVICE_ENDPOINTS:
            raise ServiceNotAllowed("SERVICE is limited to " + ", ".join(sorted(SERVICE_ENDPOINTS)))
        for v in node.values():
            _check_services(v)
    elif isinstance(node, (list, tuple)):
        for v in node:
            _check_services(v)


def _run_with_timeout(fn, seconds):
    """Run fn in its own thread; on timeout raise QueryTimeout inside that thread to stop it.

    RDFLib has no query timeout. The slot is released only when the thread has really ended.
    """
    if not _SLOTS.acquire(blocking=False):
        raise ServerBusy("too many queries are running, try again in a few seconds")
    box = {}

    def work():
        try:
            box["value"] = fn()
        except BaseException as e:  # noqa: BLE001 - re-raised in the calling thread
            box["error"] = e
        finally:
            _SLOTS.release()

    th = threading.Thread(target=work, daemon=True)
    th.start()
    th.join(seconds)
    if th.is_alive():
        ctypes.pythonapi.PyThreadState_SetAsyncExc(ctypes.c_ulong(th.ident), ctypes.py_object(QueryTimeout))
        raise QueryTimeout(f"query stopped after {seconds} s")
    if "error" in box:
        raise box["error"]
    return box["value"]


_SLOTS = threading.BoundedSemaphore(MAX_USER_QUERIES)
# RDFLib's SPARQL parser (pyparsing) is not thread-safe, so parsing is serialised. Evaluation only reads
# the graph and runs outside the lock: a slow query does not block the other pages.
_PARSE_LOCK = threading.Lock()


class Backend:
    def __init__(self):
        self.endpoint = os.environ.get("UPKG_ENDPOINT")
        if self.endpoint:
            self.graph = None
            self.ns = dict(C.PREFIXES)
            self.description = f"remote SPARQL endpoint {self.endpoint}"
        else:
            path = C.KG_DIR / "upkg-inferred.ttl"
            if not path.exists():
                path = C.KG_DIR / "upkg-kg.ttl"
            self.graph = C.bind_all(Graph())
            self.graph.parse(path, format="turtle")
            self.ns = dict(self.graph.namespaces())
            self.description = f"in-memory RDFLib graph ({len(self.graph):,} triples from {path.name})"

    # --------------------------------------------------------------- queries
    def _prepare(self, query):
        with _PARSE_LOCK:
            return prepareQuery(query, initNs=self.ns)

    def _remote(self, query, fmt=None):
        from SPARQLWrapper import SPARQLWrapper, JSON
        sw = SPARQLWrapper(self.endpoint, agent=C.USER_AGENT)   # one per call: it is not thread-safe
        sw.setTimeout(QUERY_TIMEOUT)
        sw.setReturnFormat(fmt or JSON)
        sw.setQuery(query)
        return sw.query().convert()

    def select(self, query):
        """Run one of the app's own queries."""
        q = C.SPARQL_PREFIXES + query
        if self.graph is None:
            res = self._remote(q)
            return [{k: v["value"] for k, v in b.items()} for b in res["results"]["bindings"]]
        return [{str(k): (None if v is None else str(v)) for k, v in row.asdict().items()}
                for row in self.graph.query(self._prepare(q))]

    def raw(self, query):
        """Run a user query for the /sparql endpoint.

        Returns ("json", SPARQL 1.1 JSON document, truncated?) or ("turtle", text, False).
        """
        if len(query) > MAX_QUERY_CHARS:
            raise ValueError(f"query longer than {MAX_QUERY_CHARS} characters")
        prepared = self._prepare(query)
        _check_services(prepared.algebra)
        if self.graph is None:
            kind = prepared.algebra.name
            if kind in ("ConstructQuery", "DescribeQuery"):
                from SPARQLWrapper import TURTLE
                data = self._remote(query, TURTLE)
                return "turtle", data.decode() if isinstance(data, bytes) else data, False
            return "json", self._remote(query), False
        return _run_with_timeout(lambda: self._evaluate(prepared), QUERY_TIMEOUT)

    def _evaluate(self, prepared):
        res = self.graph.query(prepared)
        if res.type == "ASK":
            return "json", {"head": {}, "boolean": bool(res.askAnswer)}, False
        if res.type in ("CONSTRUCT", "DESCRIBE"):
            return "turtle", res.graph.serialize(format="turtle"), False
        rows = [{Variable(k): v for k, v in r.asdict().items()} for r in islice(res, MAX_ROWS + 1)]
        out = Result("SELECT")
        out.vars, out.bindings = res.vars, rows[:MAX_ROWS]
        return "json", json.loads(out.serialize(format="json")), len(rows) > MAX_ROWS

    def describe_turtle(self, uri):
        """Turtle description of a resource, or None if the graph does not know it."""
        if self.graph is None:
            from SPARQLWrapper import TURTLE
            u = f"<{uri}>"
            data = self._remote(f"CONSTRUCT {{ {u} ?p ?o . ?s ?p2 {u} }} "
                                f"WHERE {{ {{ {u} ?p ?o }} UNION {{ ?s ?p2 {u} }} }}", TURTLE)
            data = data.decode() if isinstance(data, bytes) else data
            return data if len(Graph().parse(data=data, format="turtle")) else None
        node, g = URIRef(uri), C.bind_all(Graph())
        for t in self.graph.triples((node, None, None)):
            g.add(t)
        for t in self.graph.triples((None, None, node)):
            g.add(t)
        return g.serialize(format="turtle") if len(g) else None
