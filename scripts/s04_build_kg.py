"""Step 4 - Convert the Rekhta JSON + curated CSVs into an RDF knowledge graph (RDFLib).

URI scheme (https://w3id.org/upkg/ ...):
  poet/{rekhta-slug}            e.g. poet/mirza-ghalib
  work/{rekhta-work-slug}       ghazals and nazms keep Rekhta's own slug
  sher/{poet-slug}-{nnnn}       standalone couplets have no Rekhta URL, so they are numbered per poet
  city/{city-slug}
  ontology#{Term}               classes, properties and the closed sets (forms, schools, eras ...)

Outputs
  kg/upkg-data.ttl          A-Box derived from the dataset + curation (source data)
  kg/upkg-links.ttl         owl:sameAs linksets to Wikidata / DBpedia (5-star links)
  kg/upkg-enrichment.ttl    facts imported from Wikidata/DBpedia (gap filling, with provenance)
  kg/upkg-kg.ttl / .nt      T-Box + all A-Box files merged (load this into GraphDB)
  kg/void.ttl               VoID description of the dataset and its linksets
  ontology/upkg-full.owl    T-Box + A-Box in RDF/XML for Protege ("ontology with individuals")
  results/data_quality_years.csv  curated/Rekhta years vs Wikidata years
"""
import csv
import json
import re
from collections import Counter

from rdflib import Graph, Literal, URIRef, BNode
from rdflib.collection import Collection
from rdflib.namespace import RDF, RDFS, OWL, XSD, FOAF, DCTERMS

import config as C
from config import UPKG, POET, WORK, SHER, CITY, WD, DBO, PROV, VOID, SCHEMA
from poets import load_poets, load_lineage, load_cities, load_json

INT = XSD.integer


def first_line(text):
    if not text:
        return None
    for line in text.splitlines():
        line = line.strip()
        if line:
            return line
    return None


def work_title(url, poet_slug):
    slug = url.rstrip("/").split("/")[-1]
    stem = re.sub(rf"-{re.escape(poet_slug)}-(ghazals|nazms)$", "", slug)
    stem = re.sub(r"-(ghazals|nazms)$", "", stem)
    return slug, stem.replace("-", " ").strip()


def main():
    poets = load_poets()
    lineage = load_lineage()
    cities = load_cities()
    links = {r["slug"]: r for r in csv.DictReader(open(C.PROCESSED / "wikidata_links.csv", encoding="utf8"))}
    places = list(csv.DictReader(open(C.PROCESSED / "place_links.csv", encoding="utf8")))
    facts = json.loads((C.PROCESSED / "wikidata_facts.json").read_text(encoding="utf8"))
    dbp = json.loads((C.PROCESSED / "dbpedia_facts.json").read_text(encoding="utf8"))

    data, lk, enr = (C.bind_all(Graph()) for _ in range(3))

    # ------------------------------------------------------------ places
    for slug, c in cities.items():
        u = CITY[slug]
        data.add((u, RDF.type, UPKG.City))
        data.add((u, RDFS.label, Literal(c["name"], lang="en")))
        data.add((u, UPKG.locatedIn, UPKG[C.COUNTRIES[c["country"]]]))
    for r in places:
        if not r["qid"]:
            continue
        if r["kind"] == "city":
            lk.add((CITY[r["slug"]], OWL.sameAs, WD[r["qid"]]))
        elif r["kind"] == "country":
            lk.add((UPKG[C.COUNTRIES[r["slug"]]], OWL.sameAs, WD[r["qid"]]))
        elif r["kind"] == "movement":
            lk.add((UPKG[C.MOVEMENTS[r["slug"]]], OWL.sameAs, WD[r["qid"]]))

    # ------------------------------------------------------------ poets
    year_rows = []
    for slug, p in poets.items():
        u = POET[slug]
        data.add((u, RDF.type, UPKG.Poet))
        data.add((u, FOAF.name, Literal(p["name"], lang="en")))
        data.add((u, RDFS.label, Literal(p["name"], lang="en")))
        data.add((u, UPKG.rekhtaSlug, Literal(slug)))
        if p["takhallus"]:
            data.add((u, UPKG.takhallus, Literal(p["takhallus"])))
        if p["birth_year"]:
            data.add((u, UPKG.birthYear, Literal(p["birth_year"], datatype=INT)))
        if p["death_year"]:
            data.add((u, UPKG.deathYear, Literal(p["death_year"], datatype=INT)))
        if p["birth_city"]:
            data.add((u, UPKG.bornIn, CITY[p["birth_city"]]))
        if p["death_city"]:
            data.add((u, UPKG.diedIn, CITY[p["death_city"]]))
        if p["school"]:
            data.add((u, UPKG.belongsToSchool, UPKG[C.SCHOOLS[p["school"]]]))
        for m in p["movements"]:
            data.add((u, UPKG.memberOfMovement, UPKG[C.MOVEMENTS[m]]))
        if p["era"]:
            data.add((u, UPKG.flourishedIn, UPKG[C.ERAS[p["era"]]]))
        if p["rekhta_location"]:
            data.add((u, UPKG.rekhtaLocation, Literal(p["rekhta_location"])))
            loc = re.sub(r"[^a-z]+", "-", p["rekhta_location"].lower()).strip("-")
            if loc in cities:
                data.add((u, UPKG.basedIn, CITY[loc]))
        if p["rekhta_description"]:
            data.add((u, RDFS.comment, Literal(p["rekhta_description"], lang="en")))
        if p["notes"]:
            data.add((u, SKOS_NOTE, Literal(p["notes"], lang="en")))

        link = links.get(slug, {})
        qid = link.get("qid")
        wd_rekhta = set((link.get("wikidata_rekhta_id") or "").split(";")) - {""}
        f = facts.get(qid, {}) if qid else {}
        verified_profile = p["in_rekhta_dataset"] or link.get("method") == "exact-P9459"
        profile_slug = slug if verified_profile else (sorted(set(f.get("rekhta", [])))[0] if f.get("rekhta") else None)
        if profile_slug:
            page = URIRef(f"https://www.rekhta.org/poets/{profile_slug}")
            data.add((u, UPKG.hasRekhtaProfile, page))
            data.add((page, RDF.type, UPKG.RekhtaProfilePage))
            data.add((page, DCTERMS.publisher, Literal("Rekhta Foundation")))
        data.add((u, DCTERMS.source, URIRef(f"https://huggingface.co/datasets/{C.HF_DATASET}")
                  if p["in_rekhta_dataset"] else URIRef("https://w3id.org/upkg/curation")))

        # ---------------- links
        if qid:
            lk.add((u, OWL.sameAs, WD[qid]))
            lk.add((u, UPKG.wikidataID, Literal(qid)))
            d = dbp.get(qid, {})
            if d.get("dbpedia"):
                lk.add((u, OWL.sameAs, URIRef(d["dbpedia"])))
            # ---------------- enrichment (only fills gaps; never overrides curated data)
            if f.get("label_ur"):
                enr.add((u, UPKG.nameUrdu, Literal(f["label_ur"], lang="ur")))
            if f.get("enwiki"):
                enr.add((u, FOAF.isPrimaryTopicOf, URIRef(f["enwiki"])))
            if d.get("thumb"):
                enr.add((u, DBO.thumbnail, URIRef(d["thumb"].replace(" ", "_"))))
            if d.get("abs"):
                enr.add((u, DBO.abstract, Literal(d["abs"], lang="en")))
            wb = sorted({int(x[:4]) for x in f.get("birth", []) if re.match(r"^\d{4}", x)})
            wdth = sorted({int(x[:4]) for x in f.get("death", []) if re.match(r"^\d{4}", x)})
            if not p["birth_year"] and wb:
                enr.add((u, UPKG.birthYear, Literal(wb[0], datatype=INT)))
            if not p["death_year"] and wdth:
                enr.add((u, UPKG.deathYear, Literal(wdth[0], datatype=INT)))
            year_rows.append({
                "slug": slug, "qid": qid,
                "kg_birth": p["birth_year"] or "", "wikidata_birth": "|".join(map(str, wb)),
                "birth_agree": (p["birth_year"] in wb) if (p["birth_year"] and wb) else "",
                "kg_death": p["death_year"] or "", "wikidata_death": "|".join(map(str, wdth)),
                "death_agree": (p["death_year"] in wdth) if (p["death_year"] and wdth) else "",
                "rekhta_slug_on_wikidata": "|".join(sorted(set(f.get("rekhta", [])))),
            })

    # ------------------------------------------------------------ lineage
    for shagird, ustad, note in lineage:
        assert shagird in poets and ustad in poets, (shagird, ustad)
        data.add((POET[shagird], UPKG.hasUstad, POET[ustad]))

    # ------------------------------------------------------------ works
    poems = load_json("rekhta_top_poets_poems_list.json")
    texts = {"ghazals": load_json("rekhta_top_poets_ghazals.json"), "nazms": load_json("rekhta_top_poets_nazms.json")}
    shers = load_json("rekhta_top_poets_shers.json")
    counts = Counter()
    for poet_href, kinds in poems.items():
        pslug = poet_href.rstrip("/").split("/")[-1]
        if pslug not in poets:
            print("  ! works for unknown poet", pslug); continue
        for kind, urls in kinds.items():
            genre = UPKG.GhazalForm if kind == "ghazals" else UPKG.NazmForm
            for url in urls:
                wslug, title = work_title(url, pslug)
                w = WORK[wslug]
                data.add((w, RDF.type, UPKG.LiteraryWork))
                data.add((w, UPKG.hasGenre, genre))
                data.add((w, UPKG.writtenBy, POET[pslug]))
                data.add((w, DCTERMS.title, Literal(title)))
                data.add((w, FOAF.page, URIRef(url)))
                t = texts[kind].get(poet_href, {}).get(url, {})
                if first_line(t.get("ur")):
                    data.add((w, UPKG.firstLineUrdu, Literal(first_line(t["ur"]), lang="ur")))
                if first_line(t.get("en-rm")):
                    data.add((w, UPKG.firstLineRoman, Literal(first_line(t["en-rm"]))))
                counts[kind] += 1
    for poet_href, items in shers.items():
        pslug = poet_href.rstrip("/").split("/")[-1]
        for i, t in enumerate(items, 1):
            w = SHER[f"{pslug}-{i:04d}"]
            data.add((w, RDF.type, UPKG.LiteraryWork))
            data.add((w, UPKG.hasGenre, UPKG.SherForm))
            data.add((w, UPKG.writtenBy, POET[pslug]))
            fr = first_line(t.get("en-rm"))
            if fr:
                data.add((w, DCTERMS.title, Literal(fr)))
                data.add((w, UPKG.firstLineRoman, Literal(fr)))
            if first_line(t.get("ur")):
                data.add((w, UPKG.firstLineUrdu, Literal(first_line(t["ur"]), lang="ur")))
            counts["shers"] += 1

    # ------------------------------------------------------------ provenance / VoID
    void = C.bind_all(Graph())
    ds = URIRef(C.BASE + "dataset")
    void.add((ds, RDF.type, VOID.Dataset))
    void.add((ds, DCTERMS.title, Literal("Urdu Poets Knowledge Graph", lang="en")))
    void.add((ds, DCTERMS.description, Literal(
        "Urdu poets, their ghazals, nazms and shers (from the Rekhta catalogue), schools, movements, eras, "
        "places and ustad-shagird lineages, linked to Wikidata and DBpedia.", lang="en")))
    void.add((ds, DCTERMS.license, URIRef("https://creativecommons.org/licenses/by/4.0/")))
    void.add((ds, DCTERMS.source, URIRef(f"https://huggingface.co/datasets/{C.HF_DATASET}")))
    void.add((ds, VOID.vocabulary, URIRef(C.ONTOLOGY_IRI)))
    for v in (FOAF, DCTERMS, SCHEMA, URIRef("http://www.w3.org/2004/02/skos/core#")):
        void.add((ds, VOID.vocabulary, URIRef(str(v))))
    void.add((ds, VOID.sparqlEndpoint, URIRef("http://localhost:7200/repositories/upkg")))
    void.add((ds, VOID.uriSpace, Literal(C.BASE)))
    void.add((ds, VOID.exampleResource, POET["mirza-ghalib"]))
    for target, pref in (("wikidata", "http://www.wikidata.org/entity/"), ("dbpedia", "http://dbpedia.org/resource/")):
        ls = URIRef(C.BASE + f"linkset/{target}")
        n = sum(1 for _, _, o in lk.triples((None, OWL.sameAs, None)) if str(o).startswith(pref))
        void.add((ds, VOID.subset, ls))
        void.add((ls, RDF.type, VOID.Linkset))
        void.add((ls, VOID.linkPredicate, OWL.sameAs))
        void.add((ls, VOID.target, URIRef(pref)))
        void.add((ls, VOID.triples, Literal(n, datatype=INT)))
    for g, name in ((data, "data"), (lk, "links"), (enr, "enrichment")):
        void.add((URIRef(C.BASE + f"graph/{name}"), VOID.triples, Literal(len(g), datatype=INT)))
        void.add((ds, VOID.subset, URIRef(C.BASE + f"graph/{name}")))
    enr_act = URIRef(C.BASE + "activity/wikidata-enrichment")
    void.add((enr_act, RDF.type, PROV.Activity))
    void.add((enr_act, PROV.used, URIRef("https://query.wikidata.org/sparql")))
    void.add((enr_act, PROV.used, URIRef("https://dbpedia.org/sparql")))
    void.add((URIRef(C.BASE + "graph/enrichment"), PROV.wasGeneratedBy, enr_act))

    # ------------------------------------------------------------ write
    data.serialize(C.KG_DIR / "upkg-data.ttl", format="turtle")
    lk.serialize(C.KG_DIR / "upkg-links.ttl", format="turtle")
    enr.serialize(C.KG_DIR / "upkg-enrichment.ttl", format="turtle")
    void.serialize(C.KG_DIR / "void.ttl", format="turtle")

    tbox = Graph().parse(C.ONTO_DIR / "upkg-ontology.ttl", format="turtle")
    full = C.bind_all(Graph())
    for g in (tbox, data, lk, enr):
        full += g
    # Unique-name assumption for poets (needed by the qualified cardinality in GreatUstad)
    ad = BNode()
    members = BNode()
    full.add((ad, RDF.type, OWL.AllDifferent))
    full.add((ad, OWL.distinctMembers, members))
    Collection(full, members, [POET[s] for s in poets])
    full.serialize(C.KG_DIR / "upkg-kg.ttl", format="turtle")
    full.serialize(C.KG_DIR / "upkg-kg.nt", format="nt", encoding="utf-8")
    full.serialize(C.ONTO_DIR / "upkg-full.owl", format="xml")

    with open(C.RESULTS / "data_quality_years.csv", "w", encoding="utf8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(year_rows[0].keys()))
        w.writeheader(); w.writerows(year_rows)

    stats = {
        "poets": len(poets), "lineage_edges": len(lineage), "cities": len(cities),
        "ghazals": counts["ghazals"], "nazms": counts["nazms"], "shers": counts["shers"],
        "triples_data": len(data), "triples_links": len(lk), "triples_enrichment": len(enr),
        "triples_tbox": len(tbox), "triples_total": len(full),
        "sameAs_wikidata": sum(1 for _, _, o in lk.triples((None, OWL.sameAs, None)) if "wikidata" in str(o)),
        "sameAs_dbpedia": sum(1 for _, _, o in lk.triples((None, OWL.sameAs, None)) if "dbpedia" in str(o)),
    }
    (C.RESULTS / "kg_stats.json").write_text(json.dumps(stats, indent=1), encoding="utf8")
    print(json.dumps(stats, indent=1))


SKOS_NOTE = URIRef("http://www.w3.org/2004/02/skos/core#note")

if __name__ == "__main__":
    main()
