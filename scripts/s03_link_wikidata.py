"""Step 3 - Interlinking (5-star linked data).

Reconciles every poet, city, country and movement with Wikidata, derives DBpedia URIs from the
English Wikipedia sitelinks, and caches the external facts used for enrichment/validation.

Matching strategy for poets (recorded per poet as provenance):
  1. exact   - Wikidata item whose 'Rekhta author ID' (P9459) equals our Rekhta slug
  2. search  - wbsearchentities on the poet's name, accepted only if the candidate is a human (Q5)
               who is a poet/writer/lyricist or has *some* Rekhta author ID (slug drift)
  3. manual  - data/curated/wikidata_overrides.csv (human-reviewed corrections)

Outputs (data/processed/): wikidata_links.csv, wikidata_facts.json, dbpedia_abstracts.json,
                           place_links.csv
"""
import csv
import io
import json
import time

import requests

import config as C
from poets import load_poets, load_cities

S = requests.Session()
S.headers["User-Agent"] = C.USER_AGENT

POET_OCCUPATIONS = {"Q49757", "Q36180", "Q822146", "Q753110", "Q6625963", "Q1930187", "Q4964182",
                    "Q201788", "Q1622272", "Q214917", "Q333634", "Q15980158", "Q11774202", "Q12144794"}
COUNTRY_QIDS = {"india": "Q668", "pakistan": "Q843", "myanmar": "Q836", "united-kingdom": "Q145",
                "united-states": "Q30", "bangladesh": "Q902"}


def wdq(query, retries=6):
    for i in range(retries):
        r = S.get(C.WIKIDATA_SPARQL, params={"query": query, "format": "json"}, timeout=90)
        if r.status_code == 200:
            try:
                return r.json()["results"]["bindings"]
            except ValueError:  # truncated/streamed error page from the query service
                pass
        time.sleep(5 * (i + 1))
    raise RuntimeError(f"Wikidata query failed (HTTP {r.status_code}): {r.text[1000:1400]!r}")


_CACHE_P = C.PROCESSED / "wbsearch_cache.json"
_CACHE = json.loads(_CACHE_P.read_text(encoding="utf8")) if _CACHE_P.exists() else {}


def search(name, limit=7):
    key = f"{name}|{limit}"
    if key in _CACHE:
        return _CACHE[key]
    for i in range(6):
        r = S.get("https://www.wikidata.org/w/api.php", params={
            "action": "wbsearchentities", "search": name, "language": "en", "type": "item",
            "limit": limit, "format": "json"}, timeout=30)
        if r.status_code == 429:
            time.sleep(10 * (i + 1)); continue
        r.raise_for_status()
        break
    _CACHE[key] = [h["id"] for h in r.json().get("search", [])]
    _CACHE_P.write_text(json.dumps(_CACHE, indent=0), encoding="utf8")
    time.sleep(1.0)
    return _CACHE[key]


def load_variants():
    p = C.CURATED / "name_variants.csv"
    out = {}
    if p.exists():
        with open(p, encoding="utf8") as f:
            for r in csv.DictReader(f):
                out.setdefault(r["slug"], []).append(r["variant"])
    return out


def describe(qids):
    """Return {qid: {'human':bool,'occ':set,'rekhta':set,'label':str}} for candidate checking."""
    if not qids:
        return {}
    vals = " ".join(f"wd:{q}" for q in qids)
    try:
        rows = _describe_rows(vals)
    except RuntimeError as e:
        print("      describe batch failed, retrying item by item:", str(e)[:200])
        rows = []
        for q in qids:
            try:
                rows += _describe_rows(f"wd:{q}")
            except RuntimeError:
                pass
    out = {q: {"human": False, "occ": set(), "rekhta": set(), "label": ""} for q in qids}
    for b in rows:
        q = b["i"]["value"].rsplit("/", 1)[-1]
        if "h" in b: out[q]["human"] = True
        if "occ" in b: out[q]["occ"].add(b["occ"]["value"].rsplit("/", 1)[-1])
        if "rk" in b: out[q]["rekhta"].add(b["rk"]["value"])
        if "l" in b: out[q]["label"] = b["l"]["value"]
    return out


def _describe_rows(vals):
    return wdq(f"""SELECT ?i ?h ?occ ?rk ?l WHERE {{ VALUES ?i {{ {vals} }}
      OPTIONAL {{ ?i wdt:P31 ?h FILTER(?h = wd:Q5) }} OPTIONAL {{ ?i wdt:P106 ?occ }}
      OPTIONAL {{ ?i wdt:P9459 ?rk }} OPTIONAL {{ ?i rdfs:label ?l FILTER(lang(?l)='en') }} }}""")


def load_overrides():
    p = C.CURATED / "wikidata_overrides.csv"
    if not p.exists():
        return {}
    with open(p, encoding="utf8") as f:
        return {r["slug"]: r["qid"] for r in csv.DictReader(f)}


def link_poets(poets):
    print("[1/5] exact match on Rekhta author ID (P9459) ...")
    rows = wdq("SELECT ?i ?id WHERE { ?i wdt:P9459 ?id }")
    by_slug = {}
    for b in rows:
        by_slug.setdefault(b["id"]["value"], b["i"]["value"].rsplit("/", 1)[-1])
    overrides = load_overrides()
    links = {}
    for slug, p in poets.items():
        if slug in overrides:
            links[slug] = {"qid": overrides[slug], "method": "manual", "confidence": "high", "candidate_label": ""}
        elif slug in by_slug:
            links[slug] = {"qid": by_slug[slug], "method": "exact-P9459", "confidence": "high", "candidate_label": ""}
    print(f"      exact/manual: {len(links)} / {len(poets)}")

    print("[2/5] name search for the remaining poets ...")
    variants = load_variants()
    for slug, p in poets.items():
        if slug in links:
            continue
        names = [p["name"]]
        if p["takhallus"] and p["takhallus"] not in p["name"]:
            names.append(f"{p['takhallus']} {p['name']}")
        names = variants.get(slug, []) + names
        chosen = None
        for nm in names:
            cands = search(nm)
            info = describe(cands)
            for q in cands:
                d = info[q]
                if d["human"] and (d["occ"] & POET_OCCUPATIONS or d["rekhta"]):
                    chosen = (q, d)
                    break
            if chosen:
                break
        if chosen:
            q, d = chosen
            links[slug] = {"qid": q, "method": "name-search", "confidence": "medium",
                           "candidate_label": d["label"],
                           "wikidata_rekhta_id": ";".join(sorted(d["rekhta"]))}
            print(f"      {slug:40s} -> {q} ({d['label']})")
        else:
            print(f"      {slug:40s} -> NO MATCH")
    return links


def fetch_facts(qids):
    print("[3/5] fetching biographical facts for", len(qids), "items ...")
    facts = {}
    qids = sorted(qids)
    for i in range(0, len(qids), 40):
        vals = " ".join(f"wd:{q}" for q in qids[i:i + 40])
        rows = wdq(f"""SELECT ?i ?en ?ur ?birth ?death ?bp ?bpLabel ?bpc ?bpcLabel ?dp ?dpLabel ?dpc ?dpcLabel
              ?bcoord ?mov ?movLabel ?teacher ?student ?rk ?wiki WHERE {{
          VALUES ?i {{ {vals} }}
          OPTIONAL {{ ?i rdfs:label ?en FILTER(lang(?en)='en') }}
          OPTIONAL {{ ?i rdfs:label ?ur FILTER(lang(?ur)='ur') }}
          OPTIONAL {{ ?i wdt:P569 ?birth }} OPTIONAL {{ ?i wdt:P570 ?death }}
          OPTIONAL {{ ?i wdt:P19 ?bp . OPTIONAL {{ ?bp wdt:P17 ?bpc }} OPTIONAL {{ ?bp wdt:P625 ?bcoord }} }}
          OPTIONAL {{ ?i wdt:P20 ?dp . OPTIONAL {{ ?dp wdt:P17 ?dpc }} }}
          OPTIONAL {{ ?i wdt:P135 ?mov }} OPTIONAL {{ ?i wdt:P1066 ?teacher }} OPTIONAL {{ ?i wdt:P802 ?student }}
          OPTIONAL {{ ?i wdt:P9459 ?rk }}
          OPTIONAL {{ ?wiki schema:about ?i ; schema:isPartOf <https://en.wikipedia.org/> }}
          SERVICE wikibase:label {{ bd:serviceParam wikibase:language "en". }} }}""")
        for b in rows:
            q = b["i"]["value"].rsplit("/", 1)[-1]
            f = facts.setdefault(q, {k: set() for k in (
                "birth", "death", "birth_place", "death_place", "movement", "teacher", "student", "rekhta")})
            v = lambda k: b[k]["value"] if k in b else None  # noqa: E731
            f["label_en"] = v("en") or f.get("label_en")
            f["label_ur"] = v("ur") or f.get("label_ur")
            f["enwiki"] = v("wiki") or f.get("enwiki")
            if v("birth"): f["birth"].add(v("birth")[:10])
            if v("death"): f["death"].add(v("death")[:10])
            if v("bp"): f["birth_place"].add((v("bp").rsplit("/", 1)[-1], v("bpLabel"), (v("bpc") or "").rsplit("/", 1)[-1], v("bpcLabel"), v("bcoord")))
            if v("dp"): f["death_place"].add((v("dp").rsplit("/", 1)[-1], v("dpLabel"), (v("dpc") or "").rsplit("/", 1)[-1], v("dpcLabel"), None))
            if v("mov"): f["movement"].add((v("mov").rsplit("/", 1)[-1], v("movLabel")))
            if v("teacher"): f["teacher"].add(v("teacher").rsplit("/", 1)[-1])
            if v("student"): f["student"].add(v("student").rsplit("/", 1)[-1])
            if v("rk"): f["rekhta"].add(v("rk"))
        time.sleep(1)
    return {q: {k: (sorted(map(list, x)) if isinstance(x, set) and x and isinstance(next(iter(x)), tuple)
                    else sorted(x) if isinstance(x, set) else x) for k, x in f.items()} for q, f in facts.items()}


def dbpedia_uri(enwiki):
    return "http://dbpedia.org/resource/" + enwiki.rsplit("/wiki/", 1)[-1] if enwiki else None


def fetch_dbpedia(qids):
    """DBpedia lags behind Wikipedia renames, so we look DBpedia resources up through DBpedia's own
    owl:sameAs links to Wikidata, following one wikiPageRedirects hop. We cache abstract (if the
    endpoint still serves it), thumbnail, notable works and category count."""
    print("[4/5] looking up DBpedia resources for", len(qids), "Wikidata items ...")
    out = {}
    qids = sorted(qids)
    def dbq(q):
        # Virtuoso sometimes emits malformed JSON for odd literals, so we use the CSV results format
        r = S.get(C.DBPEDIA_SPARQL, params={"query": q, "format": "text/csv"}, timeout=60)
        r.raise_for_status()
        rows = list(csv.DictReader(io.StringIO(r.content.decode("utf8"))))
        return [{k: {"value": v} for k, v in row.items() if v != ""} for row in rows]
    for i in range(0, len(qids), 30):
        vals = " ".join(f"<http://www.wikidata.org/entity/{q}>" for q in qids[i:i + 30])
        try:
            # (a) DBpedia resource for each Wikidata item
            for b in dbq(f"""SELECT ?wd ?s0 WHERE {{ VALUES ?wd {{ {vals} }} ?s0 <http://www.w3.org/2002/07/owl#sameAs> ?wd .
                             FILTER(STRSTARTS(STR(?s0), "http://dbpedia.org/resource/")) }}"""):
                out.setdefault(b["wd"]["value"].rsplit("/", 1)[-1], {"dbpedia": b["s0"]["value"]})
        except Exception as e:
            print("      DBpedia batch failed:", e)
        time.sleep(1)
    def batched(prop_query, key):
        res = list(out.items())
        for i in range(0, len(res), 40):
            vals = " ".join(f"<{d['dbpedia']}>" for _, d in res[i:i + 40])
            try:
                for b in dbq(prop_query.replace("%VALUES%", vals)):
                    for qid, d in res[i:i + 40]:
                        if d["dbpedia"] == b["s"]["value"] and key not in d:
                            d[key] = b["o"]["value"]
            except Exception as e:
                print("      DBpedia batch failed:", e)
            time.sleep(0.5)
    # (b) follow one redirect hop, then (c) fetch optional properties - one simple query per property
    batched("SELECT ?s ?o WHERE { VALUES ?s { %VALUES% } ?s <http://dbpedia.org/ontology/wikiPageRedirects> ?o }", "redirect")
    for d in out.values():
        if d.get("redirect"):
            d["dbpedia"] = d.pop("redirect")
    batched("SELECT ?s ?o WHERE { VALUES ?s { %VALUES% } ?s <http://dbpedia.org/ontology/abstract> ?o FILTER(lang(?o)='en') }", "abs")
    batched("SELECT ?s ?o WHERE { VALUES ?s { %VALUES% } ?s <http://dbpedia.org/ontology/thumbnail> ?o }", "thumb")
    batched("SELECT ?s ?o WHERE { VALUES ?s { %VALUES% } ?s <http://dbpedia.org/property/notableWorks> ?o FILTER(isLiteral(?o)) }", "works")
    return out


def link_places(cities, facts):
    print("[5/5] linking cities, countries, movements and schools ...")
    place_index = {}
    for f in facts.values():
        for key in ("birth_place", "death_place"):
            for qid, label, cq, clab, *_ in f.get(key, []):
                if label:
                    place_index.setdefault(label.lower(), (qid, cq))
    rows = []
    for slug, c in cities.items():
        name = c["name"].split(" (")[0]
        want = COUNTRY_QIDS[c["country"]]
        hit = place_index.get(name.lower())
        method = "poet-place"
        if not hit or hit[1] != want:
            hit = None
            cands = search(name)
            if cands:
                vals = " ".join(f"wd:{q}" for q in cands)
                ok = wdq(f"SELECT ?i WHERE {{ VALUES ?i {{ {vals} }} ?i wdt:P17 wd:{want} . "
                         f"?i wdt:P31/wdt:P279* wd:Q486972 }}")
                okset = {b["i"]["value"].rsplit("/", 1)[-1] for b in ok}
                for q in cands:
                    if q in okset:
                        hit, method = (q, want), "search+country"
                        break
            time.sleep(0.3)
        rows.append({"kind": "city", "slug": slug, "qid": hit[0] if hit else "", "method": method if hit else "none"})
    for slug, q in COUNTRY_QIDS.items():
        rows.append({"kind": "country", "slug": slug, "qid": q, "method": "manual"})
    for slug, label in [("progressive-writers-movement", "Progressive Writers' Movement"),
                        ("halqa-e-arbab-e-zauq", "Halqa-e-Arbab-e-Zauq"),
                        ("aligarh-movement", "Aligarh Movement")]:
        c = search(label, 3)
        rows.append({"kind": "movement", "slug": slug, "qid": c[0] if c else "", "method": "search"})
    return rows


def main():
    poets = load_poets()
    links = link_poets(poets)
    facts = fetch_facts({l["qid"] for l in links.values()})
    dbp = fetch_dbpedia({l["qid"] for l in links.values()})
    for slug, l in links.items():
        f = facts.get(l["qid"], {})
        l["dbpedia"] = dbp.get(l["qid"], {}).get("dbpedia") or ""
        l["label_en"] = f.get("label_en")
    abstracts = dbp
    places = link_places(load_cities(), facts)

    with open(C.PROCESSED / "wikidata_links.csv", "w", encoding="utf8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["slug", "qid", "method", "confidence", "label_en",
                                          "candidate_label", "wikidata_rekhta_id", "dbpedia"])
        w.writeheader()
        for slug in poets:
            if slug in links:
                w.writerow({"slug": slug, **{k: links[slug].get(k, "") for k in w.fieldnames if k != "slug"}})
            else:
                w.writerow({"slug": slug, "method": "unmatched"})
    with open(C.PROCESSED / "place_links.csv", "w", encoding="utf8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["kind", "slug", "qid", "method"])
        w.writeheader(); w.writerows(places)
    (C.PROCESSED / "wikidata_facts.json").write_text(json.dumps(facts, ensure_ascii=False, indent=1), encoding="utf8")
    (C.PROCESSED / "dbpedia_facts.json").write_text(json.dumps(abstracts, ensure_ascii=False, indent=1), encoding="utf8")
    n = len(poets)
    by = {}
    for l in links.values():
        by[l["method"]] = by.get(l["method"], 0) + 1
    print(f"\nPoets linked: {len(links)}/{n}  by method: {by}")
    print(f"DBpedia URIs: {sum(1 for l in links.values() if l.get('dbpedia'))}, "
          f"with abstract: {sum(1 for d in abstracts.values() if d.get('abs'))}, "
          f"with thumbnail: {sum(1 for d in abstracts.values() if d.get('thumb'))}")
    print(f"Cities linked: {sum(1 for r in places if r['kind']=='city' and r['qid'])}/"
          f"{sum(1 for r in places if r['kind']=='city')}")


if __name__ == "__main__":
    main()
