# Protégé guide – ontology visualisation, graph validation and reasoning

Rubric items 5, 6 and 9 ask for work *in Protégé*. Everything below uses the files in `ontology/`
and takes about 20 minutes. Take a screenshot at every 📸 and paste them into the report appendix / slides.

Tested target: **Protégé 5.6.x** (bundles the HermiT reasoner and OntoGraf). Download from
https://protege.stanford.edu/ and run `run.bat`.

## Files

| File | Content | Use |
|---|---|---|
| `upkg-ontology.owl` | T-Box only (36 classes, 21 object + 9 datatype properties in `upkg:`) plus the enumerated nominals the class definitions need | "ontology without individuals" |
| `upkg-full.owl` | T-Box + the whole knowledge graph (102 poets, 4,581 works, 66 cities, links) | "ontology with individuals" |
| `upkg-annotated-individuals.owl` | 18 hand-annotated test individuals; imports the T-Box (resolved via `catalog-v001.xml`) | testing defined classes |
| `upkg-rules.owl` | SWRL rules R1–R3; imports the T-Box | SWRLTab |

## 1. Ontology visualisation (rubric 5)

1. *File → Open* `ontology/upkg-ontology.owl`.
2. **Entities → Classes**: expand `owl:Thing`. 📸 the asserted class tree.
3. Select `Ustad`; the *Description* pane shows `Poet and (hasShagird min 1 Poet)`. 📸
   Do the same for `Genre` (enumeration `{GhazalForm, NazmForm, SherForm}`), `LiteraryCollective` (union),
   `LineageLink` (intersection), `ModernPoet` (complement) and `ClassicalPoet` (datatype facet `birthYear some xsd:integer[< 1857]`).
4. **Object properties**: select `hasUstad` → characteristics *Asymmetric, Irreflexive*, super-property
   `hasLineageAncestor` (*Transitive*), equivalent `wdt:P1066`. Select `hasDadaUstad` → property chain
   `hasUstad o hasUstad`. 📸
5. *Window → Tabs → OntoGraf* (or *OWLViz* if installed): show `Poet` with all relations. 📸
6. Optional: upload `upkg-ontology.ttl` to **WebVOWL** (https://service.tib.eu/webvowl/) → 📸.

## 2. Reasoning and classification (rubric 9)

1. *Reasoner → HermiT* then *Reasoner → Start reasoner*. The ontology is consistent.
2. Classes tab, switch the hierarchy view to **Inferred**: HermiT places
   `LineageLink ⊑ Ustad`, `LineageLink ⊑ Shagird`, `GrandUstad ⊑ Ustad`, `GreatUstad ⊑ Ustad`,
   `MultiFormPoet ⊑ GhazalGo`, `ProgressivePoet ⊑ MovementPoet`, … 📸
3. *File → Open* `upkg-annotated-individuals.owl` (same window; the T-Box import is resolved by the catalog).
   Start the reasoner and click each individual – inferred types appear with a yellow background. Expected:

| Individual | Inferred types (yellow) |
|---|---|
| Shah Naseer | Ustad, GrandUstad, ClassicalPoet, DelhiSchoolPoet, IndiaBornPoet |
| Zauq | Ustad, Shagird, **LineageLink**, GrandUstad, ClassicalPoet |
| Dagh Dehlvi | Ustad, Shagird, LineageLink, ClassicalPoet, DelhiSchoolPoet |
| Allama Iqbal | Shagird, ModernPoet, PakistanBornPoet; property *hasDadaUstad Zauq* (chain), *hasLineageAncestor* Dagh/Zauq/Shah Naseer |
| Bahadur Shah Zafar | Shagird, ClassicalPoet, **DiedAbroadPoet** (Yangon ∈ Myanmar ∉ {India, Pakistan}) |
| Faiz | **ModernPoet** (complement), ProgressivePoet, GhazalGo, NazmNigar, MultiFormPoet |
| Josh Malihabadi | **CrossBorderPoet**, ProgressivePoet |
| N. M. Rashid | NazmNigar, **NonGhazalPoet** (because of the closure axiom `wrote only {afsaana-e-shahr}`) |
| the three works | Ghazal / Nazm (hasValue on the functional `hasGenre`) |

   📸 at least Zauq, Faiz, Zafar and Rashid. Click the **?** next to an inferred type for the explanation. 📸
4. **Open-world demo**: delete the `wrote only {…}` type from N. M. Rashid, re-run the reasoner:
   NonGhazalPoet disappears. 📸 before/after.
5. **Inconsistency demo**: give Atish the extra type `DelhiSchoolPoet` (he belongs to the Lucknow school,
   `belongsToSchool` is functional and the two schools are different) → *Start reasoner* → Protégé reports
   the ontology is inconsistent; click *Explain*. 📸. Undo.
   Other quick ones: make Ghalib `hasUstad` Ghalib (irreflexive), or give Faiz type `ClassicalPoet`.

## 3. Graph generation and validation in Protégé (rubric 6)

1. Open `upkg-full.owl` (≈ 34k triples; allow Protégé 2–4 GB: edit `Protege.l4j.ini` → `-Xmx4G`).
2. **Individuals by class** tab: select `Poet` → 102 individuals; select one (e.g. `mirza-ghalib`) and show
   its object/data property assertions and `owl:sameAs` links. 📸
3. *Window → Tabs → SPARQL Query* and run, e.g.
   ```sparql
   PREFIX upkg: <https://w3id.org/upkg/ontology#>
   PREFIX foaf: <http://xmlns.com/foaf/0.1/>
   SELECT ?s ?u WHERE { ?x upkg:hasUstad ?y . ?x foaf:name ?s . ?y foaf:name ?u }
   ```
   📸
4. For reasoning over the *full* file prefer the poet-level reasoning in `scripts/s05_reason.py` (HermiT needs
   > 15 min to realise all 4,700 individuals on an 8 GB laptop – see report §VII). In Protégé you can still run
   **ELK** or **HermiT** on `upkg-full.owl` if the machine has the memory.

## 4. SWRL (bonus)

*Window → Tabs → SWRLTab*, open `upkg-rules.owl`: rules R1 (school inheritance), R2 (contemporaries, uses
`swrlb:lessThan`) and R3 (cross-school shagird). Run with the Drools engine (*OWL+SWRL → Drools → Run*). 📸
