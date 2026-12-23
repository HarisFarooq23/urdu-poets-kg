<div align="center">

<img src=".github/readme/hero.svg" width="100%" alt="Urdu Poets Knowledge Graph: a hand-painted road scene with an info board and an Urdu warning sign reading سلسلہ اُستاد سے شاگرد تک؟">

<br>

<a href="https://urdu-poets-kg.vercel.app"><img src="https://img.shields.io/badge/%E2%9A%A0%20LIVE%20DEMO-urdu--poets--kg.vercel.app-f7c21b?style=for-the-badge&labelColor=33204e" alt="Live demo"></a>
<a href="https://urdu-poets-kg.vercel.app/sparql"><img src="https://img.shields.io/badge/SPARQL-endpoint-f39a1a?style=for-the-badge&labelColor=33204e" alt="SPARQL endpoint"></a>

<img src="https://img.shields.io/badge/OWL%202-DL-cdc6f3?style=flat-square&labelColor=33204e" alt="OWL 2 DL">
<img src="https://img.shields.io/badge/reasoner-HermiT%20%C2%B7%20Pellet%20%C2%B7%20owlrl-cdc6f3?style=flat-square&labelColor=33204e" alt="Reasoners">
<img src="https://img.shields.io/badge/rules-SWRL-cdc6f3?style=flat-square&labelColor=33204e" alt="SWRL">
<img src="https://img.shields.io/badge/validation-SHACL-cdc6f3?style=flat-square&labelColor=33204e" alt="SHACL">
<img src="https://img.shields.io/badge/linked%20to-Wikidata%20%C2%B7%20DBpedia-cdc6f3?style=flat-square&labelColor=33204e" alt="Linked data">
<img src="https://img.shields.io/badge/Python-Flask%20%C2%B7%20rdflib-cdc6f3?style=flat-square&labelColor=33204e&logo=python&logoColor=f7c21b" alt="Python">
<img src="https://img.shields.io/badge/deployed%20on-Vercel-cdc6f3?style=flat-square&labelColor=33204e&logo=vercel&logoColor=f7c21b" alt="Vercel">

### ⚠️ Caution: poets ahead. Every ustad is a road to another.

*An OWL 2 knowledge graph of Urdu poetry: who wrote what, who belonged to which school,<br>
and who taught whom, three centuries back, with a reasoner filling in what nobody wrote down.*

</div>

<img src=".github/readme/divider.svg" width="100%" alt="">

<div align="center">
<img src=".github/readme/stats.svg" width="100%" alt="102 poets · 4,581 works · 33 lineage links · 66 cities · 33,770 triples">
</div>

## 🚧 The question that started it

> **“Which poets descend from Zauq’s line, and where was each of them born?”**

[Rekhta](https://www.rekhta.org) knows the poets and their works, but its catalogue is a flat list of titles.
[Wikidata](https://www.wikidata.org) knows birthplaces, but almost none of the *ustad–shagird* (master–disciple) links.
Neither can answer the question. **This graph joins all three:** the Rekhta catalogue, Wikidata/DBpedia facts,
and a hand-curated *silsila* (lineage) of 33 teacher→student links, all under one OWL 2 ontology.

<div align="center">
<img src=".github/readme/silsila.svg" width="100%" alt="Animated lineage: Shah Naseer taught Zauq, Zauq taught Dagh, Dagh taught Iqbal, Seemab and Jigar, Jigar taught Majrooh. A SPARQL property path walks it back up.">
</div>

<img src=".github/readme/divider.svg" width="100%" alt="">

## 🛣️ Nine stops from JSON to a reasoned graph

<div align="center">
<img src=".github/readme/pipeline.svg" width="100%" alt="A truck carrying RDF drives past nine pipeline signs: fetch, ontology, link, build KG, reason, validate, query, visualise, publish">
</div>

| Stop | Script | What happens |
|:---:|---|---|
| 01 | `s01_fetch_dataset.py` | Rekhta catalogue JSON from Hugging Face (`Pranjalya/ghazals-nazms-shers-rekhta`, MIT) |
| 02 | `s02_build_ontology.py` | OWL 2 T-Box: 36 classes, 21 object + 9 datatype properties, real axioms |
| 03 | `s03_link_wikidata.py` | 73 poets matched on Rekhta author ID (P9459), 2 by hand, 17 by name search: **92 / 102 linked** |
| 04 | `s04_build_kg.py` | RDF A-Box, links and enrichment: **33,770 triples** (33,564 facts and axioms + 206 for the unique-name axiom over the poets) |
| 05 | `s05_reason.py` | HermiT (DL), owlrl (OWL 2 RL), Pellet + SWRL |
| 06 | `s06_validate_shacl.py` | SHACL on the real graph **and** on deliberately broken copies |
| 07 | `s07_run_queries.py` | 14 competency questions + 5 extras, local and federated |
| 08 | `s08_visualize.py` | Figures for the report |
| 09 | `s09_publish_graphdb.py` | GraphDB repository, w3id.org URIs, Silsila Explorer |

```mermaid
%%{init: {'theme':'base','themeVariables':{'primaryColor':'#f7c21b','primaryTextColor':'#33204e','primaryBorderColor':'#33204e','lineColor':'#33204e','secondaryColor':'#cdc6f3','tertiaryColor':'#fff6d8','fontFamily':'Trebuchet MS'}}}%%
flowchart LR
    R[(Rekhta JSON<br/>Hugging Face)] --> KG{{Urdu Poets KG<br/>OWL 2 + RDF}}
    C[/Curated silsila<br/>33 ustad → shagird/] --> KG
    W[(Wikidata)] -. owl:sameAs .-> KG
    D[(DBpedia)] -. owl:sameAs .-> KG
    KG --> H[HermiT · owlrl · Pellet+SWRL]
    H --> I[(Reasoned graph<br/>upkg-inferred.ttl)]
    S[SHACL shapes] --> I
    I --> Q[SPARQL<br/>local + SERVICE]
    I --> A[[Silsila Explorer<br/>Flask on Vercel]]
```

<img src=".github/readme/divider.svg" width="100%" alt="">

## 🧠 The reasoner does the heavy lifting

Not a single poet is *typed* as an Ustad, a Shagird or a ClassicalPoet. The classes are **defined**, and the reasoner fills them in:

<div align="center">
<img src=".github/readme/reasoner.svg" width="100%" alt="Bars growing in: ModernPoet 64, ClassicalPoet 38, Shagird 31, DelhiSchoolPoet 21, Ustad 17, CrossBorderPoet 15, ProgressivePoet 13, LineageLink 9, GrandUstad 7, GreatUstad 5. HermiT: consistent, 1,008 new triples.">
</div>

### 🟨 Axioms that actually reason

| Course rule | Our axiom |
|---|---|
| Enumeration | `Genre ≡ {ghazal, nazm, sher}` |
| Cardinality | `Ustad ≡ Poet ⊓ ≥1 hasShagird.Poet` |
| Existential | `GhazalGo ≡ Poet ⊓ ∃wrote.Ghazal` |
| Intersection | `LineageLink ≡ Ustad ⊓ Shagird` |
| Complement | `NonGhazalPoet ≡ Poet ⊓ ¬GhazalGo` |
| Property chain | `hasUstad ∘ hasUstad ⊑ hasDadaUstad` |
| Transitive | `hasUstad ⊑ hasLineageAncestor` |


### 🟧 SWRL rules (Pellet, 599.6 s)

- **R1** a shagird stands in the ustad’s school → **29 poets** placed (18 Delhi, 11 Lucknow)
- **R2** overlapping lifespans → **2,099** contemporary pairs, 34 of them Ghalib’s
- **R3** trained across schools → exactly one: **Tasleem Lakhnavi**

### 🟪 Property chains in action

- `hasDadaUstad(Iqbal)` = **Zauq**
- `bornInCountry(Faiz)` = **Pakistan**
- `diedInCountry(Bahadur Shah Zafar)` = **Myanmar**


<details>
<summary><b>💥 We broke the graph on purpose (click)</b></summary>
<br>

**SHACL:** 4 node shapes, 16 property constraints. The real graph conforms with **0 violations**; each of the **3 planted errors is caught** in its own copy (9 violations when combined).

**HermiT:** eleven test copies, all with the expected outcome: ten errors caught, and one (Ghalib born in two cities, with the
cities not declared different) correctly left consistent, because OWL then concludes that the two cities are the same:

| Planted error | Caught by |
|---|---|
| Ghalib is his own ustad | irreflexive `hasUstad` |
| Zauq made shagird of his own shagird Dagh | asymmetric `hasUstad` |
| Faiz (b. 1911) asserted a ClassicalPoet | datatype facet `< 1857` |
| Ghalib `owl:sameAs` Mir | unique-name assumption over poets |
| Iqbal typed as a City | `Poet` and `Place` disjoint |
| a Ghalib sher typed as Nazm | Ghazal, Nazm, Sher pairwise disjoint |
| … and four more | see `results/reasoning_report.md` |

**Open world, kept on purpose.** Close Ghalib’s catalogue (our sample only has his shers) and the reasoner concludes that
the greatest ghazal poet is a **NonGhazalPoet**: correct logic, false completeness assumption.

</details>

<img src=".github/readme/divider.svg" width="100%" alt="">

## ❓ 14 competency questions, all answered

<details open>
<summary><b>The questions</b> (🏠 local · 🌐 federated with Wikidata/DBpedia · 🧠 needs the reasoner)</summary>
<br>

| # | Question | Rows | |
|:---:|---|---:|:---:|
| CQ1 | Delhi vs Lucknow school poets | 40 | 🏠 |
| CQ2 | Ustad and shagirds of Dagh | 6 | 🏠 |
| CQ3 | The whole silsila above Majrooh Sultanpuri | 4 | 🏠 |
| CQ4 | Poets who were both ustad and shagird | 9 | 🧠 |
| CQ5 | Wrote in two or more forms | 42 | 🏠 |
| CQ6 | Ghazal / nazm / sher counts per poet | 43 | 🏠 |
| CQ7 | Classical poets (born before 1857) | 38 | 🌐 |
| CQ8 | Progressive Writers’ Movement members | 13 | 🌐 |
| CQ9 | Born in one city, died in another | 65 | 🌐 |
| CQ10 | Born in present-day Pakistan (12) vs India (85); 5 unknown | 3 | 🧠 |
| CQ11 | Ghalib’s contemporaries | 27 | 🌐 |
| CQ12 | Lucknow poets, described by Wikidata | 14 | 🌐 |
| CQ13 | Ustads whose shagirds became ustads | 18 | 🧠 |
| CQ14 | Poets with no Wikidata match yet | 10 | 🏠 |

</details>

The one in the animation above, **CQ3**, is a single SPARQL 1.1 property path:

```sparql
SELECT ?ancestor ?name (COUNT(DISTINCT ?mid) AS ?generationsUp) WHERE {
  poet:majrooh-sultanpuri upkg:hasUstad* ?mid .
  ?mid upkg:hasUstad+ ?ancestor .
  ?ancestor foaf:name ?name .
} GROUP BY ?ancestor ?name ORDER BY ?generationsUp
```

```text
Jigar Moradabadi      1
Dagh Dehlvi           2
Sheikh Ibrahim Zauq   3
Shah Naseer           4      ← 4 rows in 0.01 s
```

> [!TIP]
> **The graph knows something Wikidata doesn’t.** A federated query (`x02`) shows that **23 of our 33** ustad–shagird links
> are missing from Wikidata’s *student of* (P1066).

<img src=".github/readme/divider.svg" width="100%" alt="">

## 🗺️ Silsila Explorer

Every page is a SPARQL query over the reasoned graph. Search 102 poets, open a profile with its **inferred** classes,
walk the lineage map, fetch live facts from Wikidata, or write your own query.

<table>
<tr>
<td><img src="figures/app_home.jpg" alt="Silsila Explorer home page"></td>
<td><img src="figures/app_poet_dagh.jpg" alt="Dagh Dehlvi's profile page"></td>
</tr>
<tr>
<td><img src="figures/app_silsila_map.jpg" alt="Lineage map"></td>
<td><img src="figures/app_sparql.jpg" alt="SPARQL page"></td>
</tr>
</table>

<div align="center">

**[🚦 Open it live → urdu-poets-kg.vercel.app](https://urdu-poets-kg.vercel.app)**

</div>

<img src=".github/readme/divider.svg" width="100%" alt="">

## ⚡ Quick start

```powershell
pip install -r requirements.txt
python run_all.py --offline      # rebuild everything from data/ (internet only for federated queries)
python app\app.py                # Silsila Explorer on http://127.0.0.1:5000
```

`python run_all.py` (without `--offline`) also re-downloads the dataset and re-runs Wikidata/DBpedia linking.
The reasoners need Java; Pellet (SWRL) needs Java ≥ 25. Without it, `python scripts/s05_reason.py --reuse-swrl` keeps the
existing SWRL results and re-runs the rest. Set `UPKG_JAVA` to its `java.exe`
(a portable Temurin JRE in `~/tools/jre25` is picked up automatically).

<details>
<summary><b>📁 Repository layout</b></summary>
<br>

| Path | What |
|---|---|
| `data/raw/` | source JSON from Hugging Face `Pranjalya/ghazals-nazms-shers-rekhta` (MIT) |
| `data/curated/` | hand-curated poets (schools, movements, eras, cities), 33 ustad→shagird edges (`source` column: 3 confirmed by Wikidata, **30 still need a citation**), cities, Wikidata overrides |
| `data/processed/` | Wikidata links, cached Wikidata/DBpedia facts |
| `ontology/upkg-ontology.owl/.ttl` | **T-Box** (ontology without individuals) |
| `ontology/upkg-full.owl` | **T-Box + A-Box** (ontology with individuals) |
| `ontology/upkg-annotated-individuals.owl` | 18 hand-annotated test individuals (Protégé) |
| `ontology/upkg-rules.owl` | SWRL rules |
| `kg/` | `upkg-data.ttl`, `upkg-links.ttl`, `upkg-enrichment.ttl`, merged `upkg-kg.ttl/.nt`, reasoned `upkg-inferred.ttl`, `void.ttl` |
| `shapes/upkg-shapes.ttl` | SHACL shapes |
| `sparql/` | 14 competency questions + 6 extra queries (`graphdb/` = ready-to-paste versions with prefixes) |
| `scripts/` | pipeline `s01`…`s09` |
| `tests/` | app, graph and README-number checks (`python -m pytest tests`), run by GitHub Actions |
| `results/` | reasoning, SHACL, query and data-quality reports |
| `figures/` | figures used in the report |
| `app/` | Silsila Explorer (Flask; SPARQL endpoint + linked-data dereferencing) |
| `graphdb/` | GraphDB repository config; `scripts/s09_publish_graphdb.py` loads it |
| `publish/w3id/.htaccess` | persistent-URI redirects for w3id.org (**not registered yet**) |
| `report/` | IEEE-format report (`UPKG_IEEE_Report.tex` → `.pdf`) |
| `docs/` | step-by-step Protégé and GraphDB guides |
| `.github/readme/` | the animated SVGs on this page (`make_svgs.py` regenerates them) |

</details>

<details>
<summary><b>🔗 URI scheme</b></summary>
<br>

`https://w3id.org/upkg/poet/{rekhta-slug}` · `…/work/{rekhta-work-slug}` · `…/sher/{poet}-{nnnn}` ·
`…/city/{slug}` · ontology terms `https://w3id.org/upkg/ontology#Term`.

These IRIs do not resolve yet: the redirects in `publish/w3id/.htaccess` must first be accepted by
[perma-id/w3id.org](https://github.com/perma-id/w3id.org). Until then use the same paths on the live site,
[urdu-poets-kg.vercel.app](https://urdu-poets-kg.vercel.app), for example
[/poet/mirza-ghalib](https://urdu-poets-kg.vercel.app/poet/mirza-ghalib) or [/city/delhi](https://urdu-poets-kg.vercel.app/city/delhi).

</details>

<details>
<summary><b>☁️ Deployment (Vercel)</b></summary>
<br>

`vercel.json` deploys Silsila Explorer as a single Python function (`api/index.py` wraps `app/app.py`).
Only the app, `kg/upkg-inferred.ttl`, the T-Box and the queries are uploaded (`.vercelignore`);
`api/requirements.txt` lists the app's runtime dependencies. The Vercel project is linked to the GitHub
repository: every push to `main` deploys to production and other branches get preview URLs (`vercel --prod` still works by hand).
Set `UPKG_ENDPOINT` in the Vercel project to serve from a remote SPARQL endpoint (e.g. GraphDB) instead of the bundled graph.

</details>

<img src=".github/readme/divider.svg" width="100%" alt="">

## 👷 The road crew

<div align="center">

| | Name | Reg. No. |
|:---:|---|:---:|
| <a href="https://github.com/HarisFarooq23"><img src="https://github.com/HarisFarooq23.png?size=120" width="60" alt="Haris Farooq"></a> | **Haris Farooq**<br>[@HarisFarooq23](https://github.com/HarisFarooq23) | 2024395 |
| <a href="https://github.com/Sel68"><img src="https://github.com/Sel68.png?size=120" width="60" alt="Saad Hasan Ellahie"></a> | **Saad Hasan Ellahie**<br>[@Sel68](https://github.com/Sel68) | 2024545 |
| <a href="https://github.com/Abdul-Rafay-246"><img src="https://github.com/Abdul-Rafay-246.png?size=120" width="60" alt="Abdul Rafay"></a> | **Abdul Rafay**<br>[@Abdul-Rafay-246](https://github.com/Abdul-Rafay-246) | 2024017 |

AI311 Knowledge Representation & Reasoning · BS (AI), Section A · Fall 2026<br>
Instructor: **Engr. Aneeqa Ramzan**

<sub>Data: Rekhta catalogue via Hugging Face (MIT) · Wikidata (CC0) · DBpedia (CC BY-SA). Portraits: Wikimedia Commons.</sub>

<br>

<img src=".github/readme/footer.svg" width="100%" alt="شکریہ: thanks for reading">

</div>
