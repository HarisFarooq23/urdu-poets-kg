# Reasoning report - Urdu Poets KG

Owlready2 0.51 (HermiT 1.4.x, Pellet 2.x bundled), owlrl 7.6.2.

## A. OWL 2 DL reasoning with HermiT (poet module)

Module: T-Box + poets, places, lineage, links and enrichment = 3527 triples (works excluded; they are handled in B).

HermiT: **consistent**, classified and realised in 39.4s.

Unsatisfiable classes: none

| Defined class (DL) | Asserted | Inferred | Members (sample) |
|---|---:|---:|---|
| Ustad | 0 | 17 | ahmad-nadeem-qasmi, ameer-minai, dagh-dehlvi, jalal-lakhnavi, jigar-moradabadi, khan-e-arzu, khwaja-haidar-ali-aatish ... |
| Shagird | 0 | 31 | allama-iqbal, altaf-hussain-hali, ameer-minai, arzoo-lakhnavi, bahadur-shah-zafar, bekhud-dehlvi, dagh-dehlvi ... |
| LineageLink | 0 | 9 | ameer-minai, dagh-dehlvi, jigar-moradabadi, khwaja-haidar-ali-aatish, meer-khaleeq, muzaffar-ali-aseer, naseem-dehlvi ... |
| GrandUstad | 0 | 7 | dagh-dehlvi, momin-khan-momin, mushafi-ghulam-hamdani, muzaffar-ali-aseer, naseem-dehlvi, shah-naseer, sheikh-ibrahim-zauq |
| GreatUstad | 0 | 5 | ameer-minai, dagh-dehlvi, mirza-ghalib, mushafi-ghulam-hamdani, sheikh-ibrahim-zauq |
| ClassicalPoet | 0 | 38 | akbar-allahabadi, altaf-hussain-hali, ameer-minai, bahadur-shah-zafar, dagh-dehlvi, hargopal-tafta, imam-bakhsh-nasikh ... |
| ModernPoet | 0 | 64 | ada-jafarey, adil-mansuri, ahmad-faraz, ahmad-mushtaq, ahmad-nadeem-qasmi, aitbar-sajid, akhtar-shirani ... |
| DeceasedPoet | 0 | 92 | ada-jafarey, adil-mansuri, ahmad-faraz, ahmad-nadeem-qasmi, akbar-allahabadi, akhtar-shirani, akhtarul-iman ... |
| DelhiSchoolPoet | 0 | 21 | altaf-hussain-hali, bahadur-shah-zafar, bekhud-dehlvi, dagh-dehlvi, hargopal-tafta, khan-e-arzu, khwaja-meer-dard ... |
| LucknowSchoolPoet | 0 | 19 | ameer-minai, arzoo-lakhnavi, chakbast-brij-narayan, iftikhar-husain-muztar-khairabadi, imam-bakhsh-nasikh, insha-allah-khan-insha, jalal-lakhnavi ... |
| ProgressivePoet | 0 | 13 | ahmad-nadeem-qasmi, ali-sardar-jafri, asrarul-haq-majaz, faiz-ahmad-faiz, firaq-gorakhpuri, hasrat-mohani, jan-nisar-akhtar ... |
| MovementPoet | 0 | 22 | adil-mansuri, ahmad-mushtaq, ahmad-nadeem-qasmi, ali-sardar-jafri, altaf-hussain-hali, asrarul-haq-majaz, bashar-nawaz ... |
| PakistanBornPoet | 0 | 12 | ahmad-faraz, ahmad-nadeem-qasmi, allama-iqbal, faiz-ahmad-faiz, gulzar, majeed-amjad, mohsin-naqvi ... |
| IndiaBornPoet | 0 | 85 | ada-jafarey, adil-mansuri, ahmad-mushtaq, akbar-allahabadi, akhtar-shirani, akhtarul-iman, ali-sardar-jafri ... |
| CrossBorderPoet | 0 | 15 | ada-jafarey, akhtar-shirani, arzoo-lakhnavi, fahmida-riaz, habib-jalib, hafeez-jalandhari, jaun-eliya ... |
| DiedAbroadPoet | 0 | 3 | bahadur-shah-zafar, ibn-e-insha, noon-meem-rashid |
| NonGhazalPoet | 0 | 0 |  |

### Inferred property values (examples)

- **hasLineageAncestor(majrooh-sultanpuri)  [hasUstad ⊑ transitive hasLineageAncestor]**: dagh-dehlvi, jigar-moradabadi, shah-naseer, sheikh-ibrahim-zauq
- **hasShagird(dagh-dehlvi)  [inverse of hasUstad]**: allama-iqbal, bekhud-dehlvi, jigar-moradabadi, nooh-narvi, seemab-akbarabadi
- **hasDadaUstad(allama-iqbal)  [chain hasUstad o hasUstad]**: sheikh-ibrahim-zauq
- **hasDadaUstad(majrooh-sultanpuri)  [chain hasUstad o hasUstad]**: dagh-dehlvi
- **hasLineageDescendant(shah-naseer)  [inverse + transitive]**: allama-iqbal, bahadur-shah-zafar, bekhud-dehlvi, dagh-dehlvi, jigar-moradabadi, majrooh-sultanpuri, mohammad-husain-azad, nooh-narvi, seemab-akbarabadi, sheikh-ibrahim-zauq, zaheer-dehlvi
- **bornInCountry(faiz-ahmad-faiz)  [chain bornIn o locatedIn]**: Pakistan
- **diedInCountry(bahadur-shah-zafar)  [chain diedIn o locatedIn]**: Myanmar

Harvested 1008 DL-entailed triples about UPKG resources.

## B. OWL 2 RL materialisation with owlrl (full KG, all works)

owlrl closure: 33564 -> 135785 triples in 113.3s (includes owl:sameAs copies onto Wikidata/DBpedia IRIs).

| Class | Members after OWL 2 RL closure (UPKG IRIs only) |
|---|---:|
| Ghazal | 1858 |
| Nazm | 900 |
| Sher | 1823 |
| GhazalGo | 42 |
| NazmNigar | 32 |
| MultiFormPoet | 32 |
| DelhiSchoolPoet | 21 |
| LucknowSchoolPoet | 19 |
| ProgressivePoet | 13 |
| MovementPoet | 22 |
| PakistanBornPoet | 12 |
| Ustad | 0 |
| ClassicalPoet | 0 |

Note: OWL 2 RL cannot populate Ustad (min-cardinality), ClassicalPoet (datatype facet) or the complement classes; those come from HermiT in A. This is exactly why a DL reasoner is still needed next to a rule-based triple store.

## C. SWRL rules with Pellet

_Pellet was not re-run for this report: the results below are reused from the previous full run._

- R1 school inheritance: a shagird stands in the tradition of the ustad's school: `hasUstad(?x, ?y), belongsToSchool(?y, ?s) -> inTraditionOf(?x, ?s)`
- R2 contemporaries: lifespans overlap: `Poet(?a), Poet(?b), birthYear(?a, ?ba), deathYear(?a, ?da), birthYear(?b, ?bb), deathYear(?b, ?db), lessThan(?ba, ?db), lessThan(?bb, ?da), DifferentFrom(?a, ?b) -> contemporaryOf(?a, ?b)`
- R3 cross-school shagird: trained by an ustad of the other dabistan: `hasUstad(?x, ?y), belongsToSchool(?x, ?s1), belongsToSchool(?y, ?s2), DifferentFrom(?s1, ?s2) -> CrossSchoolShagird(?x)`

Pellet finished in 599.6s.

**R1 inTraditionOf** (a shagird stands in the ustad's dabistan, even if not assigned one):
- DelhiSchool: allama-iqbal, altaf-hussain-hali, bahadur-shah-zafar, bekhud-dehlvi, dagh-dehlvi, hargopal-tafta, jigar-moradabadi, meer-taqi-meer, mir-mehdi-majrooh, mohammad-husain-azad, mohammad-rafi-sauda, naseem-dehlvi, nooh-narvi, seemab-akbarabadi, shefta-mustafa-khan, sheikh-ibrahim-zauq, tasleem-lakhnavi, zaheer-dehlvi
- LucknowSchool: ameer-minai, arzoo-lakhnavi, hasrat-mohani, iftikhar-husain-muztar-khairabadi, jaleel-manikpuri, khwaja-haidar-ali-aatish, meer-anees, meer-khaleeq, muzaffar-ali-aseer, pandit-daya-shankar-naseem-lakhnawi, riyaz-khairabadi

**R2 contemporaryOf**: 2099 symmetric pairs. Contemporaries of Ghalib (CQ11, local): akbar-allahabadi, altaf-hussain-hali, ameer-minai, bahadur-shah-zafar, bekhud-dehlvi, dagh-dehlvi, hargopal-tafta, iftikhar-husain-muztar-khairabadi, imam-bakhsh-nasikh, insha-allah-khan-insha, jalal-lakhnavi, jaleel-manikpuri, jurat-qalandar-bakhsh, khwaja-haidar-ali-aatish, meer-anees, meer-khaleeq, meer-taqi-meer, mir-mehdi-majrooh, mirza-salaamat-ali-dabeer, mohammad-husain-azad, momin-khan-momin, mushafi-ghulam-hamdani, muzaffar-ali-aseer, naseem-dehlvi, nazeer-akbarabadi, pandit-daya-shankar-naseem-lakhnawi, riyaz-khairabadi, shad-azimabadi, shah-naseer, shefta-mustafa-khan, sheikh-ibrahim-zauq, shibli-nomani, tasleem-lakhnavi, zaheer-dehlvi

**R3 CrossSchoolShagird**: tasleem-lakhnavi

## D. Consistency-checking scenarios (deliberately broken copies, HermiT)

| # | Scenario | Expected | HermiT | Check | Note |
|---|---|---|---|---|---|
| S1 | a Ghalib sher is also given the form nazm (functional hasGenre, distinct forms) | inconsistent | inconsistent | pass |  |
| S2 | Ghalib born in Agra and Delhi; cities NOT declared different | consistent | consistent | pass | consistent: functional bornIn entails agra owl:sameAs delhi |
| S3 | as S2, plus AllDifferent(agra, delhi) | inconsistent | inconsistent | pass |  |
| S4 | Ghalib is his own ustad (irreflexive hasUstad) | inconsistent | inconsistent | pass |  |
| S5 | Zauq made shagird of his own shagird Dagh (asymmetric hasUstad) | inconsistent | inconsistent | pass |  |
| S6 | Iqbal typed as a City (Poet and Place disjoint) | inconsistent | inconsistent | pass |  |
| S7 | Ghalib given a second birth year 1798 (functional birthYear) | inconsistent | inconsistent | pass |  |
| S8 | Faiz (b. 1911) asserted to be a ClassicalPoet (facet < 1857) | inconsistent | inconsistent | pass |  |
| S9 | linking error: Ghalib owl:sameAs Mir (UNA over poets) | inconsistent | inconsistent | pass |  |
| S10 | a Ghalib sher typed as Nazm (Ghazal, Nazm, Sher pairwise disjoint) | inconsistent | inconsistent | pass |  |
| S11 | Lucknow-school poet asserted to be DelhiSchoolPoet (functional belongsToSchool) | inconsistent | inconsistent | pass |  |

## E. Open-world assumption and closure axioms

- **noon-meem-rashid**: 59 catalogued works {'NazmForm': 51, 'GhazalForm': 5, 'SherForm': 3}; GhazalGo = True; NonGhazalPoet before closure = **False**; after adding `wrote only {these 59 works}` = **False**.
- **mirza-ghalib**: 50 catalogued works {'SherForm': 50}; GhazalGo = False; NonGhazalPoet before closure = **False**; after adding `wrote only {these 50 works}` = **True**.

Without closure the reasoner never concludes NonGhazalPoet (open world: an unrecorded ghazal may exist). The closure axiom is only as good as the completeness of the data: the scraped Rekhta sample contains no ghazals for Ghalib (only shers), so closing his catalogue makes the reasoner conclude that the greatest ghazal poet is a NonGhazalPoet - a correct entailment from a false completeness assumption. This is why the KG keeps the open-world default.

## Materialised graph

kg/upkg-inferred.ttl: 68787 triples (33564 asserted + 35223 inferred).

Total reasoning time: 221s