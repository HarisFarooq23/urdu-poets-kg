# Urdu Poets Knowledge Graph (UPKG) · اردو شعرا کا علمی گراف

AI311 Knowledge Representation & Problem Solving, semester project (Fall 2026).
Team: Haris Farooq (2024395), Saad Hassan Ellahie (2024545), Abdul Rafay (2024017). Instructor: Engr. Aneeqa Ramzan.

An OWL 2 ontology and linked-data knowledge graph of Urdu poets, their ghazals, nazms and shers, schools
(dabistans), movements, eras, places and **ustad–shagird lineages (silsilas)**, built from the Rekhta
catalogue (JSON on Hugging Face) and linked to **Wikidata** and **DBpedia**, with HermiT/Pellet/OWL 2 RL
reasoning, SHACL validation, local + federated SPARQL, and the **Silsila Explorer** web application.

## Quick start

```powershell
pip install -r requirements.txt
python run_all.py --offline      # rebuild everything from data/ (no internet needed except federated queries)
python app\app.py                # Silsila Explorer on http://127.0.0.1:5000
```

`python run_all.py` (without `--offline`) also re-downloads the dataset and re-runs Wikidata/DBpedia linking.
The reasoners need Java; Pellet (SWRL) needs Java ≥ 25 – set `UPKG_JAVA` to its `java.exe`
(a portable Temurin JRE in `~/tools/jre25` is picked up automatically).

## Repository layout

| Path | What |
|---|---|
| `data/raw/` | source JSON from Hugging Face `Pranjalya/ghazals-nazms-shers-rekhta` (MIT) |
| `data/curated/` | hand-curated poets (schools, movements, eras, cities), 33 ustad→shagird edges, cities, Wikidata overrides |
| `data/processed/` | Wikidata links, cached Wikidata/DBpedia facts |
| `ontology/upkg-ontology.owl/.ttl` | **T-Box** (ontology without individuals) |
| `ontology/upkg-full.owl` | **T-Box + A-Box** (ontology with individuals) |
| `ontology/upkg-annotated-individuals.owl` | 18 hand-annotated test individuals (Protégé) |
| `ontology/upkg-rules.owl` | SWRL rules |
| `kg/` | `upkg-data.ttl`, `upkg-links.ttl`, `upkg-enrichment.ttl`, merged `upkg-kg.ttl/.nt`, reasoned `upkg-inferred.ttl`, `void.ttl` |
| `shapes/upkg-shapes.ttl` | SHACL shapes |
| `sparql/` | 14 competency questions + 5 extra queries (`graphdb/` = ready-to-paste versions with prefixes) |
| `scripts/` | pipeline `s01`…`s09` |
| `results/` | reasoning, SHACL, query and data-quality reports |
| `figures/` | figures used in the report |
| `app/` | Silsila Explorer (Flask; SPARQL endpoint + linked-data dereferencing) |
| `graphdb/` | GraphDB repository config; `scripts/s09_publish_graphdb.py` loads it |
| `publish/w3id/.htaccess` | persistent-URI redirects for w3id.org |
| `report/` | IEEE-format report (`UPKG_IEEE_Report.tex` → `.pdf`) |
| `docs/` | step-by-step Protégé and GraphDB guides (for the screenshots/viva) |

## URI scheme

`https://w3id.org/upkg/poet/{rekhta-slug}` · `…/work/{rekhta-work-slug}` · `…/sher/{poet}-{nnnn}` ·
`…/city/{slug}` · ontology terms `https://w3id.org/upkg/ontology#Term`.

## Deployment (Vercel)

`vercel.json` deploys Silsila Explorer as a single Python function (`api/index.py` wraps `app/app.py`).
Only the app, `kg/upkg-inferred.ttl`, the T-Box and the queries are uploaded (`.vercelignore`);
`api/requirements.txt` lists the app's runtime dependencies. The Vercel project is linked to the GitHub
repository: every push to `main` deploys to production and other branches get preview URLs (`vercel --prod` still works by hand).
Set `UPKG_ENDPOINT` in the Vercel project to serve from a remote SPARQL endpoint (e.g. GraphDB) instead of the bundled graph.
