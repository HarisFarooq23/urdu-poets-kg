"""Step 7 - Answer the competency questions with SPARQL from Python (RDFLib).

Local questions run against the materialised (reasoned) graph kg/upkg-inferred.ttl.
Federated questions use SPARQL 1.1 SERVICE clauses against the Wikidata and DBpedia endpoints;
RDFLib evaluates SERVICE natively. If a remote endpoint is down the query is reported as failed
(the rest still run).

Also writes sparql/graphdb/*.rq: the same queries with PREFIX headers, ready to paste into the
GraphDB workbench.
Outputs: results/queries/<id>.csv, results/queries_report.md, results/queries_summary.json
"""
import json
import sys
import time
import urllib.request

import pandas as pd
from rdflib import Graph

import config as C

# Wikidata rejects the default Python-urllib User-Agent; RDFLib's SERVICE uses urllib, so install a
# global opener with a descriptive agent string.
_op = urllib.request.build_opener()
_op.addheaders = [("User-Agent", C.USER_AGENT)]
urllib.request.install_opener(_op)

# RDFLib evaluates SERVICE once per incoming solution (a VALUES row is appended to each remote
# call) and hard-codes its own User-Agent, which Wikidata throttles. Wrap its urlopen so every
# call carries our agent, is retried with back-off on 429/5xx, is cached, and is paced politely.
import io  # noqa: E402
import urllib.error  # noqa: E402
import rdflib.plugins.sparql.evaluate as _ev  # noqa: E402

_CACHE = {}


class _Resp(io.BytesIO):
    status = 200


def _polite_urlopen(req, *a, **kw):
    key = (req.full_url, req.data)
    if key in _CACHE:
        return _Resp(_CACHE[key])
    req.headers = {k: v for k, v in req.headers.items() if k.lower() != "user-agent"}
    req.add_header("User-Agent", C.USER_AGENT)
    for attempt in range(6):
        try:
            time.sleep(0.25)
            with urllib.request.urlopen(req, timeout=60) as r:
                body = r.read()
            _CACHE[key] = body
            return _Resp(body)
        except urllib.error.HTTPError as e:
            if e.code in (429, 500, 502, 503, 504) and attempt < 5:
                wait = int(e.headers.get("Retry-After") or 0) or 2 ** (attempt + 1)
                time.sleep(min(wait, 60))
                continue
            raise
        except (urllib.error.URLError, TimeoutError):
            if attempt < 5:
                time.sleep(2 ** (attempt + 1))
                continue
            raise


_ev.urlopen = _polite_urlopen

OUT = C.RESULTS / "queries"
OUT.mkdir(exist_ok=True)
GDB = C.SPARQL_DIR / "graphdb"
GDB.mkdir(exist_ok=True)


def load_graph():
    g = Graph()
    g.parse(C.KG_DIR / "upkg-inferred.ttl", format="turtle")
    return C.bind_all(g)


def run_one(g, path):
    body = path.read_text(encoding="utf8")
    q = C.SPARQL_PREFIXES + body
    (GDB / path.name).write_text(q, encoding="utf8")
    title = body.splitlines()[0].lstrip("# ").strip()
    t = time.time()
    try:
        res = g.query(q)
        cols = [str(v) for v in res.vars]
        rows = [[("" if x is None else str(x)) for x in r] for r in res]
        df = pd.DataFrame(rows, columns=cols)
        status = "ok"
    except Exception as e:  # remote endpoint failures etc.
        df, status = pd.DataFrame(), f"failed: {type(e).__name__}: {str(e)[:160]}"
    dt = time.time() - t
    df.to_csv(OUT / (path.stem + ".csv"), index=False, encoding="utf-8")
    return title, df, status, dt


def short(v):
    v = str(v)
    for p, ns in C.PREFIXES.items():
        if v.startswith(str(ns)):
            return f"{p}:{v[len(str(ns)):]}"
    return v if len(v) < 90 else v[:87] + "..."


def report_section(path, title, df, status, dt):
    md = [f"## {title}\n", f"`sparql/{path.name}` - {len(df)} rows in {dt:.1f}s ({status})\n",
          "```sparql\n" + path.read_text(encoding="utf8").strip() + "\n```\n"]
    if len(df):
        md.append(df.head(25).map(short).to_markdown(index=False))
        if len(df) > 25:
            md.append(f"\n... {len(df) - 25} more rows in results/queries/{path.stem}.csv")
    return md + ["\n"]


def main(only=None):
    g = load_graph()
    print(f"Loaded {len(g)} triples from kg/upkg-inferred.ttl")
    md = ["# Competency questions answered with SPARQL (RDFLib)\n",
          f"Graph: kg/upkg-inferred.ttl ({len(g)} triples). Federated queries call "
          f"query.wikidata.org and dbpedia.org at run time.\n"]
    p = C.RESULTS / "queries_summary.json"
    old = json.loads(p.read_text(encoding="utf8")) if only and p.exists() else {}
    summary = {}
    for path in sorted(C.SPARQL_DIR.glob("*.rq")):
        if only and not any(o in path.stem for o in only):
            # not selected: keep the previous result, so a partial run still writes a complete report
            if path.stem in old and (OUT / f"{path.stem}.csv").exists():
                summary[path.stem] = o = old[path.stem]
                md += report_section(path, o["title"], pd.read_csv(OUT / f"{path.stem}.csv", dtype=str,
                                                                   keep_default_na=False), o["status"], o["seconds"])
            continue
        title, df, status, dt = run_one(g, path)
        summary[path.stem] = {"title": title, "rows": len(df), "status": status, "seconds": round(dt, 2)}
        print(f"{path.stem:42s} rows={len(df):4d}  {dt:6.1f}s  {status}")
        md += report_section(path, title, df, status, dt)
    (C.RESULTS / "queries_report.md").write_text("\n".join(md), encoding="utf8")
    p.write_text(json.dumps(summary, indent=1), encoding="utf8")


if __name__ == "__main__":
    main(sys.argv[1:] or None)
