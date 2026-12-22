# GraphDB guide – publishing, SPARQL endpoint, visualisation

Rubric items 8, 11 and 12. GraphDB Free/Desktop is free but needs a registration e-mail to download,
so install it yourself from https://graphdb.ontotext.com/ (GraphDB Desktop for Windows bundles its own Java).

## 1. Create the repository and load the graph

**Option A – script (recommended)**: start GraphDB (it listens on http://localhost:7200), then

```powershell
python scripts\s09_publish_graphdb.py
```

It creates the repository `upkg` from `graphdb/upkg-repo-config.ttl` (ruleset **OWL2-RL**,
consistency checks on) and loads each file into its own named graph:

| Named graph | File |
|---|---|
| `https://w3id.org/upkg/graph/ontology` | `ontology/upkg-ontology.ttl` |
| `https://w3id.org/upkg/graph/data` | `kg/upkg-data.ttl` |
| `https://w3id.org/upkg/graph/links` | `kg/upkg-links.ttl` (owl:sameAs linksets) |
| `https://w3id.org/upkg/graph/enrichment` | `kg/upkg-enrichment.ttl` |
| `https://w3id.org/upkg/graph/void` | `kg/void.ttl` |
| `https://w3id.org/upkg/graph/inferred` | `kg/upkg-inferred.ttl` (adds HermiT + SWRL results OWL 2 RL cannot derive) |

**Option B – Workbench**: *Setup → Repositories → Create new → GraphDB repository*, id `upkg`,
ruleset *OWL2-RL*; then *Import → Upload RDF files* and pick the files above. 📸 the import screen.

The SPARQL endpoint is now `http://localhost:7200/repositories/upkg` (rubric 11). 📸 *Setup → Repositories*.

## 2. SPARQL queries in GraphDB (rubric 12)

`sparql/graphdb/*.rq` contain every competency question with its PREFIX block. Open *SPARQL*,
paste a file, *Run*. 📸 at least CQ1, CQ3, CQ4, CQ6, CQ13 (local) and CQ8, CQ9, CQ11 (federated — GraphDB
evaluates `SERVICE <https://query.wikidata.org/sparql>` natively).
Tip: toggle *Include inferred data* (the >> icon) off and on for `cq04` to show that `LineageLink`
membership is not asserted.

## 3. Visual graph (rubric 8)

*Explore → Visual graph* → search `https://w3id.org/upkg/poet/majrooh-sultanpuri`, expand
`hasUstad` repeatedly to reveal Majrooh → Jigar → Dagh → Zauq → Shah Naseer. 📸
Also try `poet:mirza-ghalib` (shagirds, sameAs links, cities) and *Explore → Class hierarchy* (bubble chart
of class sizes). 📸

## 4. Use GraphDB as the application back-end

```powershell
$env:UPKG_ENDPOINT = "http://localhost:7200/repositories/upkg"; python app\app.py
```
The footer of Silsila Explorer then reads "back-end: remote SPARQL endpoint …".
