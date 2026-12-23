"""Silsila Explorer: pages, linked-data responses and the limits of the public SPARQL endpoint."""
import threading
import time

import pytest

import backend

U = "https://w3id.org/upkg/ontology#"
CROSS_PRODUCT = (f"SELECT (COUNT(*) AS ?n) WHERE {{ ?a a <{U}LiteraryWork> . ?b a <{U}Poet> . ?c a <{U}City> . "
                 f"?d a <{U}Poet> }}")


@pytest.mark.parametrize("path", ["/", "/silsila", "/explore", "/sparql", "/ontology", "/poet/dagh-dehlvi",
                                  "/poet/tahzeeb-hafi", "/city/taunsa", "/sher/mirza-ghalib-0001"])
def test_pages(client, path):
    assert client.get(path).status_code == 200


@pytest.mark.parametrize("path", ["/poet/nobody", "/poet/nobody?format=ttl", "/poet/a%20b", "/poet/x%3E%20%3Fa",
                                  "/city/x%3E%20?format=ttl", "/city/nowhere?format=ttl", "/api/poet/a%20b/live"])
def test_unknown_or_malformed_is_404(client, path):
    assert client.get(path).status_code == 404


def test_turtle(client):
    r = client.get("/poet/dagh-dehlvi", headers={"Accept": "text/turtle"})
    assert r.content_type == "text/turtle; charset=utf-8"
    assert "hasUstad" in r.text


def test_birthplace_link_uses_the_city_iri(client):
    assert 'href="/city/taunsa"' in client.get("/poet/tahzeeb-hafi").text


def test_select_ask_construct(client):
    q = lambda s: client.get("/sparql", query_string={"query": s})  # noqa: E731
    assert len(q("SELECT ?p WHERE { ?p a upkg:Poet }").json["results"]["bindings"]) == 102
    assert q("ASK { poet:dagh-dehlvi upkg:hasUstad poet:sheikh-ibrahim-zauq }").json["boolean"] is True
    assert "turtle" in q("CONSTRUCT { ?s a ?o } WHERE { ?s a ?o } LIMIT 1").content_type
    assert q("SELECT nonsense").status_code == 400


@pytest.mark.parametrize("target", ["<http://127.0.0.1:9/x>", "SILENT <http://169.254.169.254/latest>", "?where",
                                    "<https://query.wikidata.org.evil.example/sparql>"])
def test_service_only_to_allowed_endpoints(client, monkeypatch, target):
    monkeypatch.setattr(backend._opener, "open", lambda *a, **k: pytest.fail("a request was sent"))
    q = f"SELECT * WHERE {{ {{ SELECT * WHERE {{ SERVICE {target} {{ ?s ?p ?o }} }} }} }}"
    assert client.post("/sparql", data={"query": q}).status_code == 403


def test_service_allowed_endpoint_is_called(client, monkeypatch):
    seen = []

    def fake(req, timeout):
        seen.append(req.full_url)
        raise OSError("offline test")
    monkeypatch.setattr(backend._opener, "open", fake)
    client.post("/sparql", data={"query": "SELECT * WHERE { SERVICE <https://query.wikidata.org/sparql> { ?s ?p ?o } }"})
    assert seen and seen[0].split("?")[0] == "https://query.wikidata.org/sparql"


def test_rows_are_capped(client, monkeypatch):
    monkeypatch.setattr(backend, "MAX_ROWS", 5)
    r = client.get("/sparql", query_string={"query": "SELECT ?p WHERE { ?p a upkg:Poet }"})
    assert len(r.json["results"]["bindings"]) == 5 and r.headers["X-Result-Truncated"] == "true"


def test_slow_query_is_stopped_and_does_not_block_pages(app_module, monkeypatch):
    monkeypatch.setattr(backend, "QUERY_TIMEOUT", 4)
    out = {}

    def heavy():
        out["status"] = app_module.app.test_client().post("/sparql", data={"query": CROSS_PRODUCT}).status_code
    th = threading.Thread(target=heavy)
    th.start()
    time.sleep(0.5)
    t = time.time()
    assert app_module.app.test_client().get("/poet/mirza-ghalib").status_code == 200
    assert "status" not in out, "the page should finish while the heavy query is still running"
    assert time.time() - t < 3.5
    th.join(15)
    assert out["status"] == 504
    for _ in range(50):   # the worker thread must really end and give its slot back
        if backend._SLOTS._value == backend.MAX_USER_QUERIES:
            break
        time.sleep(0.1)
    assert backend._SLOTS._value == backend.MAX_USER_QUERIES
