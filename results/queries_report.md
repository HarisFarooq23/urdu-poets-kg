# Competency questions answered with SPARQL (RDFLib)

Graph: kg/upkg-inferred.ttl (68787 triples). Federated queries call query.wikidata.org and dbpedia.org at run time.

## CQ1  Which poets belong to the Delhi school, and which to the Lucknow school?   [local]

`sparql/cq01_schools.rq` - 40 rows in 0.1s (ok)

```sparql
# CQ1  Which poets belong to the Delhi school, and which to the Lucknow school?   [local]
SELECT ?school ?poet ?name ?born ?died WHERE {
  ?poet a upkg:Poet ; upkg:belongsToSchool ?s ; foaf:name ?name .
  ?s rdfs:label ?school FILTER(lang(?school) = "en")
  OPTIONAL { ?poet upkg:birthYear ?born }
  OPTIONAL { ?poet upkg:deathYear ?died }
} ORDER BY ?school ?born
```

| school         | poet                          | name                          |   born |   died |
|:---------------|:------------------------------|:------------------------------|-------:|-------:|
| Delhi school   | poet:khan-e-arzu              | Siraj-ud-Din Ali Khan Arzu    |   1687 |   1756 |
| Delhi school   | poet:shaikh-zahooruddin-hatim | Shah Hatim                    |   1699 |   1783 |
| Delhi school   | poet:mohammad-rafi-sauda      | Mohammad Rafi Sauda           |   1713 |   1781 |
| Delhi school   | poet:khwaja-meer-dard         | Khwaja Mir Dard               |   1721 |   1785 |
| Delhi school   | poet:meer-taqi-meer           | Meer Taqi Meer                |   1723 |   1810 |
| Delhi school   | poet:shah-naseer              | Shah Naseer                   |   1756 |   1838 |
| Delhi school   | poet:bahadur-shah-zafar       | Bahadur Shah Zafar            |   1775 |   1862 |
| Delhi school   | poet:sheikh-ibrahim-zauq      | Sheikh Ibrahim Zauq           |   1789 |   1854 |
| Delhi school   | poet:naseem-dehlvi            | Asghar Ali Khan Naseem Dehlvi |   1794 |   1864 |
| Delhi school   | poet:mirza-ghalib             | Mirza Ghalib                  |   1797 |   1869 |
| Delhi school   | poet:hargopal-tafta           | Munshi Hargopal Tafta         |   1799 |   1879 |
| Delhi school   | poet:momin-khan-momin         | Momin Khan Momin              |   1800 |   1852 |
| Delhi school   | poet:shefta-mustafa-khan      | Nawab Mustafa Khan Shefta     |   1809 |   1869 |
| Delhi school   | poet:zaheer-dehlvi            | Zaheer Dehlvi                 |   1825 |   1911 |
| Delhi school   | poet:mohammad-husain-azad     | Muhammad Husain Azad          |   1830 |   1910 |
| Delhi school   | poet:dagh-dehlvi              | Dagh Dehlvi                   |   1831 |   1905 |
| Delhi school   | poet:mir-mehdi-majrooh        | Mir Mehdi Majrooh             |   1833 |   1903 |
| Delhi school   | poet:altaf-hussain-hali       | Altaf Hussain Hali            |   1837 |   1914 |
| Delhi school   | poet:bekhud-dehlvi            | Bekhud Dehlvi                 |   1863 |   1955 |
| Delhi school   | poet:nooh-narvi               | Nooh Narvi                    |   1879 |   1962 |
| Delhi school   | poet:seemab-akbarabadi        | Seemab Akbarabadi             |   1882 |   1951 |
| Lucknow school | poet:meer-hasan               | Mir Hasan                     |   1727 |   1786 |
| Lucknow school | poet:jurat-qalandar-bakhsh    | Qalandar Bakhsh Jurat         |   1748 |   1809 |
| Lucknow school | poet:mushafi-ghulam-hamdani   | Ghulam Hamdani Mushafi        |   1750 |   1824 |
| Lucknow school | poet:insha-allah-khan-insha   | Insha Allah Khan Insha        |   1752 |   1817 |

... 15 more rows in results/queries/cq01_schools.csv


## CQ2  Who was the ustad of a given poet (Dagh Dehlvi), and who were that poet's shagirds?   [local]

`sparql/cq02_ustad_shagird.rq` - 6 rows in 0.0s (ok)

```sparql
# CQ2  Who was the ustad of a given poet (Dagh Dehlvi), and who were that poet's shagirds?   [local]
SELECT ?relation ?name WHERE {
  { poet:dagh-dehlvi upkg:hasUstad ?x . BIND("ustad" AS ?relation) }
  UNION
  { ?x upkg:hasUstad poet:dagh-dehlvi . BIND("shagird" AS ?relation) }
  ?x foaf:name ?name .
} ORDER BY ?relation ?name
```

| relation   | name                |
|:-----------|:--------------------|
| shagird    | Allama Iqbal        |
| shagird    | Bekhud Dehlvi       |
| shagird    | Jigar Moradabadi    |
| shagird    | Nooh Narvi          |
| shagird    | Seemab Akbarabadi   |
| ustad      | Sheikh Ibrahim Zauq |


## CQ3  What is the full teaching lineage (silsila) above a given poet (Majrooh Sultanpuri)?   [local]

`sparql/cq03_silsila.rq` - 4 rows in 0.0s (ok)

```sparql
# CQ3  What is the full teaching lineage (silsila) above a given poet (Majrooh Sultanpuri)?   [local]
# hasUstad+ is a SPARQL 1.1 property path; the distance is the number of intermediate hops.
SELECT ?ancestor ?name (COUNT(DISTINCT ?mid) AS ?generationsUp) WHERE {
  poet:majrooh-sultanpuri upkg:hasUstad* ?mid .
  ?mid upkg:hasUstad+ ?ancestor .
  ?ancestor foaf:name ?name .
} GROUP BY ?ancestor ?name ORDER BY ?generationsUp
```

| ancestor                 | name                |   generationsUp |
|:-------------------------|:--------------------|----------------:|
| poet:jigar-moradabadi    | Jigar Moradabadi    |               1 |
| poet:dagh-dehlvi         | Dagh Dehlvi         |               2 |
| poet:sheikh-ibrahim-zauq | Sheikh Ibrahim Zauq |               3 |
| poet:shah-naseer         | Shah Naseer         |               4 |


## CQ4  Which poets were both an ustad and a shagird?   [local, uses the reasoner's LineageLink class]

`sparql/cq04_ustad_and_shagird.rq` - 9 rows in 0.0s (ok)

```sparql
# CQ4  Which poets were both an ustad and a shagird?   [local, uses the reasoner's LineageLink class]
SELECT ?name (GROUP_CONCAT(DISTINCT ?uName; separator=", ") AS ?ustads)
             (GROUP_CONCAT(DISTINCT ?sName; separator=", ") AS ?shagirds) WHERE {
  ?p a upkg:LineageLink ; foaf:name ?name ;
     upkg:hasUstad/foaf:name ?uName ; upkg:hasShagird/foaf:name ?sName .
} GROUP BY ?name ORDER BY ?name
```

| name                          | ustads                        | shagirds                                                                     |
|:------------------------------|:------------------------------|:-----------------------------------------------------------------------------|
| Ameer Minai                   | Muzaffar Ali Khan Aseer       | Muztar Khairabadi, Jaleel Manikpuri, Riyaz Khairabadi                        |
| Ameerullah Tasleem            | Asghar Ali Khan Naseem Dehlvi | Hasrat Mohani                                                                |
| Asghar Ali Khan Naseem Dehlvi | Momin Khan Momin              | Ameerullah Tasleem                                                           |
| Dagh Dehlvi                   | Sheikh Ibrahim Zauq           | Allama Iqbal, Bekhud Dehlvi, Jigar Moradabadi, Nooh Narvi, Seemab Akbarabadi |
| Jigar Moradabadi              | Dagh Dehlvi                   | Majrooh Sultanpuri                                                           |
| Khwaja Haidar Ali Atish       | Ghulam Hamdani Mushafi        | Pandit Daya Shankar Naseem                                                   |
| Mir Mustahsan Khaleeq         | Ghulam Hamdani Mushafi        | Mir Babar Ali Anees                                                          |
| Muzaffar Ali Khan Aseer       | Ghulam Hamdani Mushafi        | Ameer Minai                                                                  |
| Sheikh Ibrahim Zauq           | Shah Naseer                   | Bahadur Shah Zafar, Dagh Dehlvi, Muhammad Husain Azad, Zaheer Dehlvi         |


## CQ5  Which poets wrote in two or more forms?   [local]

`sparql/cq05_multiform.rq` - 42 rows in 0.7s (ok)

```sparql
# CQ5  Which poets wrote in two or more forms?   [local]
SELECT ?name (COUNT(DISTINCT ?form) AS ?forms) (GROUP_CONCAT(DISTINCT ?formLabel; separator=", ") AS ?formList) WHERE {
  ?w upkg:writtenBy ?p ; upkg:hasGenre ?form .
  ?form rdfs:label ?formLabel FILTER(lang(?formLabel) = "en")
  ?p foaf:name ?name .
} GROUP BY ?name HAVING (COUNT(DISTINCT ?form) >= 2) ORDER BY DESC(?forms) ?name
```

| name               |   forms | formList           |
|:-------------------|--------:|:-------------------|
| Adil Mansuri       |       3 | sher, nazm, ghazal |
| Ahmad Faraz        |       3 | sher, nazm, ghazal |
| Ahmad Nadeem Qasmi |       3 | sher, nazm, ghazal |
| Aitbar Sajid       |       3 | sher, nazm, ghazal |
| Akbar Allahabadi   |       3 | sher, nazm, ghazal |
| Ali Sardar Jafri   |       3 | sher, nazm, ghazal |
| Allama Iqbal       |       3 | sher, nazm, ghazal |
| Asrarul Haq Majaz  |       3 | sher, nazm, ghazal |
| Bashar Nawaz       |       3 | sher, nazm, ghazal |
| Faiz Ahmad Faiz    |       3 | sher, nazm, ghazal |
| Firaq Gorakhpuri   |       3 | sher, nazm, ghazal |
| Gulzar             |       3 | sher, nazm, ghazal |
| Hasrat Mohani      |       3 | sher, nazm, ghazal |
| Jaun Eliya         |       3 | sher, nazm, ghazal |
| Jigar Moradabadi   |       3 | sher, nazm, ghazal |
| Kaifi Azmi         |       3 | sher, nazm, ghazal |
| Meer Taqi Meer     |       3 | sher, nazm, ghazal |
| Munawwar Rana      |       3 | sher, nazm, ghazal |
| Muneer Niyazi      |       3 | sher, nazm, ghazal |
| Nida Fazli         |       3 | sher, nazm, ghazal |
| Noon Meem Rashid   |       3 | sher, nazm, ghazal |
| Parveen Shakir     |       3 | sher, nazm, ghazal |
| Pirzada Qasim      |       3 | sher, nazm, ghazal |
| Qateel Shifai      |       3 | sher, nazm, ghazal |
| Sahir Ludhianvi    |       3 | sher, nazm, ghazal |

... 17 more rows in results/queries/cq05_multiform.csv


## CQ6  How many ghazals, nazms and shers does each poet have?   [local]

`sparql/cq06_form_counts.rq` - 43 rows in 0.6s (ok)

```sparql
# CQ6  How many ghazals, nazms and shers does each poet have?   [local]
SELECT ?name (SUM(IF(?g = upkg:GhazalForm, 1, 0)) AS ?ghazals)
             (SUM(IF(?g = upkg:NazmForm, 1, 0)) AS ?nazms)
             (SUM(IF(?g = upkg:SherForm, 1, 0)) AS ?shers)
             (COUNT(?w) AS ?total) WHERE {
  ?w upkg:writtenBy ?p ; upkg:hasGenre ?g . ?p foaf:name ?name .
} GROUP BY ?name ORDER BY DESC(?total)
```

| name               |   ghazals |   nazms |   shers |   total |
|:-------------------|----------:|--------:|--------:|--------:|
| Allama Iqbal       |        50 |      50 |      50 |     150 |
| Faiz Ahmad Faiz    |        50 |      50 |      50 |     150 |
| Muneer Niyazi      |        50 |      50 |      50 |     150 |
| Sahir Ludhianvi    |        50 |      50 |      50 |     150 |
| Shahryar           |        50 |      50 |      50 |     150 |
| Nida Fazli         |        50 |      48 |      50 |     148 |
| Parveen Shakir     |        50 |      39 |      50 |     139 |
| Ahmad Faraz        |        50 |      38 |      50 |     138 |
| Ahmad Nadeem Qasmi |        50 |      43 |      45 |     138 |
| Gulzar             |        38 |      50 |      50 |     138 |
| Qateel Shifai      |        50 |      29 |      50 |     129 |
| Asrarul Haq Majaz  |        39 |      50 |      39 |     128 |
| Adil Mansuri       |        38 |      42 |      47 |     127 |
| Saleem Kausar      |        50 |      19 |      49 |     118 |
| Jaun Eliya         |        50 |      17 |      50 |     117 |
| Waseem Barelvi     |        50 |      10 |      50 |     110 |
| Firaq Gorakhpuri   |        50 |       8 |      50 |     108 |
| Shakeel Badayuni   |        50 |       8 |      50 |     108 |
| Akbar Allahabadi   |        50 |       7 |      50 |     107 |
| Ali Sardar Jafri   |        46 |      40 |      21 |     107 |
| Jigar Moradabadi   |        50 |       7 |      50 |     107 |
| Munawwar Rana      |        45 |       9 |      50 |     104 |
| Meer Taqi Meer     |        50 |       2 |      50 |     102 |
| Hasrat Mohani      |        50 |       1 |      50 |     101 |
| Ahmad Mushtaq      |        50 |       0 |      50 |     100 |

... 18 more rows in results/queries/cq06_form_counts.csv


## CQ7  Which poets does the reasoner classify as classical (born before 1857)?   [federated]

`sparql/cq07_classical_federated.rq` - 38 rows in 59.1s (ok)

```sparql
# CQ7  Which poets does the reasoner classify as classical (born before 1857)?   [federated]
# upkg:ClassicalPoet is a *defined* class (Poet and birthYear some integer[< 1857]); the reasoner
# populates it. One row per poet: several Wikidata dates are joined with " | ".
# Wikidata's exact birth date (P569) is fetched live to cross-check the year.
SELECT ?name ?kgBirthYear (GROUP_CONCAT(DISTINCT STR(?wdBirth); separator=" | ") AS ?wikidataBirth) WHERE {
  ?p a upkg:ClassicalPoet ; foaf:name ?name ; upkg:birthYear ?kgBirthYear .
  OPTIONAL {
    ?p upkg:wikidataID ?qid .
    BIND(IRI(CONCAT("http://www.wikidata.org/entity/", ?qid)) AS ?wd)
    SERVICE <https://query.wikidata.org/sparql> { ?wd wdt:P569 ?wdBirth . }
  }
} GROUP BY ?p ?name ?kgBirthYear ORDER BY ?kgBirthYear
```

| name                          |   kgBirthYear | wikidataBirth                                         |
|:------------------------------|--------------:|:------------------------------------------------------|
| Wali Dakhani                  |          1667 | 1667-01-01T00:00:00+00:00                             |
| Siraj-ud-Din Ali Khan Arzu    |          1687 | 1688-01-01T00:00:00+00:00 | 1689-01-01T00:00:00+00:00 |
| Shah Hatim                    |          1699 |                                                       |
| Siraj Aurangabadi             |          1712 | 1712-03-11T00:00:00+00:00                             |
| Mohammad Rafi Sauda           |          1713 | 1713-01-01T00:00:00+00:00                             |
| Khwaja Mir Dard               |          1721 | 1721-01-01T00:00:00+00:00                             |
| Meer Taqi Meer                |          1723 | 1723-05-28T00:00:00+00:00                             |
| Mir Hasan                     |          1727 | 1727-01-01T00:00:00+00:00                             |
| Nazeer Akbarabadi             |          1735 | 1735-01-01T00:00:00+00:00                             |
| Qalandar Bakhsh Jurat         |          1748 | 1748-01-01T00:00:00+00:00                             |
| Ghulam Hamdani Mushafi        |          1750 | 1748-01-01T00:00:00+00:00                             |
| Insha Allah Khan Insha        |          1752 | 1752-01-01T00:00:00+00:00 | 1756-01-01T00:00:00+00:00 |
| Shah Naseer                   |          1756 | 1756-01-01T00:00:00+00:00                             |
| Mir Mustahsan Khaleeq         |          1766 |                                                       |
| Imam Bakhsh Nasikh            |          1772 |                                                       |
| Bahadur Shah Zafar            |          1775 | 1775-10-24T00:00:00+00:00                             |
| Khwaja Haidar Ali Atish       |          1778 | 1764-01-01T00:00:00+00:00                             |
| Sheikh Ibrahim Zauq           |          1789 | 1790-08-22T00:00:00+00:00                             |
| Asghar Ali Khan Naseem Dehlvi |          1794 |                                                       |
| Mirza Ghalib                  |          1797 | 1797-12-27T00:00:00+00:00                             |
| Munshi Hargopal Tafta         |          1799 | 1799-01-01T00:00:00+00:00                             |
| Muzaffar Ali Khan Aseer       |          1800 |                                                       |
| Momin Khan Momin              |          1800 | 1801-01-01T00:00:00+00:00                             |
| Mirza Salaamat Ali Dabeer     |          1803 | 1803-08-29T00:00:00+00:00 | 1803-01-01T00:00:00+00:00 |
| Mir Babar Ali Anees           |          1803 | 1800-01-01T00:00:00+00:00                             |

... 13 more rows in results/queries/cq07_classical_federated.csv


## CQ8  Which Progressive Writers' Movement members are in the graph, and when were they born?   [federated]

`sparql/cq08_progressives_federated.rq` - 13 rows in 39.3s (ok)

```sparql
# CQ8  Which Progressive Writers' Movement members are in the graph, and when were they born?   [federated]
SELECT ?name (GROUP_CONCAT(DISTINCT STR(?birth); separator=" | ") AS ?birthDate)
             (GROUP_CONCAT(DISTINCT STR(?place); separator=" | ") AS ?birthPlaceLabel) WHERE {
  ?p a upkg:ProgressivePoet ; foaf:name ?name ; owl:sameAs ?wd .
  FILTER(STRSTARTS(STR(?wd), "http://www.wikidata.org/entity/"))
  SERVICE <https://query.wikidata.org/sparql> {
    ?wd wdt:P569 ?birth .
    OPTIONAL { ?wd wdt:P19 ?bp . ?bp rdfs:label ?place FILTER(lang(?place) = "en") }
  }
} GROUP BY ?p ?name ORDER BY MIN(?birth)
```

| name               | birthDate                 | birthPlaceLabel                         |
|:-------------------|:--------------------------|:----------------------------------------|
| Hasrat Mohani      | 1875-01-01T00:00:00+00:00 | Mohan                                   |
| Firaq Gorakhpuri   | 1896-08-28T00:00:00+00:00 | Gorakhpur                               |
| Josh Malihabadi    | 1898-12-05T00:00:00+00:00 | Uttar Pradesh | Malihabad | British Raj |
| Makhdoom Mohiuddin | 1908-02-04T00:00:00+00:00 | Medak                                   |
| Faiz Ahmad Faiz    | 1911-02-13T00:00:00+00:00 | Sialkot                                 |
| Asrarul Haq Majaz  | 1911-10-19T00:00:00+00:00 | Barabanki district                      |
| Moin Ahsan Jazbi   | 1912-08-21T00:00:00+00:00 | Mubarakpur                              |
| Ali Sardar Jafri   | 1913-11-29T00:00:00+00:00 | Balrampur                               |
| Jan Nisar Akhtar   | 1914-02-14T00:00:00+00:00 | Gwalior                                 |
| Ahmad Nadeem Qasmi | 1916-11-20T00:00:00+00:00 | Angah                                   |
| Kaifi Azmi         | 1919-01-14T00:00:00+00:00 | Azamgarh                                |
| Majrooh Sultanpuri | 1919-10-01T00:00:00+00:00 | Sultanpur                               |
| Sahir Ludhianvi    | 1921-03-08T00:00:00+00:00 | Ludhiana                                |


## CQ9  Which poets were born in one city and died in another?   [federated: places from Wikidata]

`sparql/cq09_born_died_federated.rq` - 65 rows in 334.2s (ok)

```sparql
# CQ9  Which poets were born in one city and died in another?   [federated: places from Wikidata]
SELECT ?name (GROUP_CONCAT(DISTINCT STR(?born); separator=" | ") AS ?bornIn)
             (GROUP_CONCAT(DISTINCT STR(?died); separator=" | ") AS ?diedIn) WHERE {
  ?p a upkg:Poet ; foaf:name ?name ; owl:sameAs ?wd .
  FILTER(STRSTARTS(STR(?wd), "http://www.wikidata.org/entity/"))
  SERVICE <https://query.wikidata.org/sparql> {
    ?wd wdt:P19 ?b ; wdt:P20 ?d . FILTER(?b != ?d)
    ?b rdfs:label ?born FILTER(lang(?born) = "en")
    ?d rdfs:label ?died FILTER(lang(?died) = "en")
  }
} GROUP BY ?p ?name ORDER BY ?name
```

| name                   | bornIn                  | diedIn          |
|:-----------------------|:------------------------|:----------------|
| Ada Jafri              | Budaun                  | Karachi         |
| Adil Mansuri           | Ahmedabad               | New Jersey      |
| Ahmad Faraz            | Kohat                   | Islamabad       |
| Ahmad Nadeem Qasmi     | Angah                   | Lahore          |
| Akhtar Shirani         | Tonk State              | Lahore          |
| Akhtarul Iman          | Garhwal division        | Mumbai          |
| Ali Sardar Jafri       | Balrampur               | Mumbai          |
| Allama Iqbal           | Sialkot                 | Lahore          |
| Ameer Minai            | Lucknow                 | Hyderabad State |
| Arzoo Lakhnavi         | North-Western Provinces | Karachi         |
| Asghar Gondvi          | Gorakhpur               | Gonda           |
| Asrarul Haq Majaz      | Barabanki district      | Lucknow         |
| Bahadur Shah Zafar     | Delhi                   | Yangon          |
| Bekhud Dehlvi          | British Raj | Bharatpur | Delhi           |
| Dagh Dehlvi            | Delhi | British Raj     | Hyderabad       |
| Fahmida Riaz           | Meerut                  | Lahore          |
| Faiz Ahmad Faiz        | Sialkot                 | Lahore          |
| Fani Badayuni          | Budaun                  | Hyderabad       |
| Firaq Gorakhpuri       | Gorakhpur               | New Delhi       |
| Ghulam Hamdani Mushafi | Amroha                  | Lucknow         |
| Habib Jalib            | Hoshiarpur | Punjab     | Lahore          |
| Hafeez Jalandhari      | Jalandhar               | Lahore          |
| Hasrat Mohani          | Mohan                   | Lucknow         |
| Ibn-e-Insha            | Phillaur                | London          |
| Insha Allah Khan Insha | Murshidabad             | Lucknow         |

... 40 more rows in results/queries/cq09_born_died_federated.csv


## CQ10  How many poets were born in places now in Pakistan vs India?   [local, property chain bornInCountry]

`sparql/cq10_country.rq` - 3 rows in 0.0s (ok)

```sparql
# CQ10  How many poets were born in places now in Pakistan vs India?   [local, property chain bornInCountry]
SELECT ?country (COUNT(DISTINCT ?p) AS ?poets) WHERE {
  ?p a upkg:Poet .
  OPTIONAL { ?p upkg:bornInCountry ?c . ?c rdfs:label ?label FILTER(lang(?label) = "en") }
  BIND(COALESCE(STR(?label), "(birthplace unknown)") AS ?country)
} GROUP BY ?country ORDER BY DESC(?poets)
```

| country              |   poets |
|:---------------------|--------:|
| India                |      85 |
| Pakistan             |      12 |
| (birthplace unknown) |       5 |


## CQ11  Which poets were alive at the same time as Ghalib?   [federated: dates from Wikidata]

`sparql/cq11_ghalib_contemporaries_federated.rq` - 27 rows in 759.5s (ok)

```sparql
# CQ11  Which poets were alive at the same time as Ghalib?   [federated: dates from Wikidata]
SELECT ?name (GROUP_CONCAT(DISTINCT STR(?b); separator=" | ") AS ?birth)
             (GROUP_CONCAT(DISTINCT STR(?d); separator=" | ") AS ?death) WHERE {
  poet:mirza-ghalib owl:sameAs ?gwd . FILTER(STRSTARTS(STR(?gwd), "http://www.wikidata.org/entity/"))
  ?p a upkg:Poet ; foaf:name ?name ; owl:sameAs ?wd . FILTER(?p != poet:mirza-ghalib)
  FILTER(STRSTARTS(STR(?wd), "http://www.wikidata.org/entity/"))
  SERVICE <https://query.wikidata.org/sparql> {
    ?gwd wdt:P569 ?gb ; wdt:P570 ?gd .
    ?wd  wdt:P569 ?b ; wdt:P570 ?d .
    FILTER(?b < ?gd && ?d > ?gb)
  }
} GROUP BY ?p ?name ORDER BY MIN(?b)
```

| name                       | birth                                                 | death                                                 |
|:---------------------------|:------------------------------------------------------|:------------------------------------------------------|
| Meer Taqi Meer             | 1723-05-28T00:00:00+00:00                             | 1810-09-20T00:00:00+00:00                             |
| Nazeer Akbarabadi          | 1735-01-01T00:00:00+00:00                             | 1830-08-16T00:00:00+00:00                             |
| Qalandar Bakhsh Jurat      | 1748-01-01T00:00:00+00:00                             | 1810-01-01T00:00:00+00:00 | 1809-01-01T00:00:00+00:00 |
| Ghulam Hamdani Mushafi     | 1748-01-01T00:00:00+00:00                             | 1824-01-01T00:00:00+00:00                             |
| Insha Allah Khan Insha     | 1752-01-01T00:00:00+00:00 | 1756-01-01T00:00:00+00:00 | 1817-05-19T00:00:00+00:00                             |
| Shah Naseer                | 1756-01-01T00:00:00+00:00                             | 1837-11-23T00:00:00+00:00                             |
| Khwaja Haidar Ali Atish    | 1764-01-01T00:00:00+00:00                             | 1847-01-13T00:00:00+00:00                             |
| Bahadur Shah Zafar         | 1775-10-24T00:00:00+00:00                             | 1862-11-07T00:00:00+00:00                             |
| Sheikh Ibrahim Zauq        | 1790-08-22T00:00:00+00:00                             | 1854-11-16T00:00:00+00:00                             |
| Munshi Hargopal Tafta      | 1799-01-01T00:00:00+00:00                             | 1879-01-01T00:00:00+00:00                             |
| Mir Babar Ali Anees        | 1800-01-01T00:00:00+00:00                             | 1874-01-01T00:00:00+00:00 | 1874-12-10T00:00:00+00:00 |
| Momin Khan Momin           | 1801-01-01T00:00:00+00:00                             | 1852-05-14T00:00:00+00:00                             |
| Mirza Salaamat Ali Dabeer  | 1803-01-01T00:00:00+00:00 | 1803-08-29T00:00:00+00:00 | 1875-03-06T00:00:00+00:00 | 1875-01-01T00:00:00+00:00 |
| Nawab Mustafa Khan Shefta  | 1809-12-27T00:00:00+00:00                             | 1869-07-11T00:00:00+00:00                             |
| Pandit Daya Shankar Naseem | 1811-01-01T00:00:00+00:00                             | 1845-01-01T00:00:00+00:00                             |
| Ameer Minai                | 1828-02-21T00:00:00+00:00                             | 1900-10-13T00:00:00+00:00                             |
| Muhammad Husain Azad       | 1830-06-10T00:00:00+00:00                             | 1910-01-22T00:00:00+00:00                             |
| Dagh Dehlvi                | 1831-05-25T00:00:00+00:00                             | 1905-03-17T00:00:00+00:00                             |
| Jalal Lakhnavi             | 1834-01-01T00:00:00+00:00 | 1832-01-01T00:00:00+00:00 | 1909-10-20T00:00:00+00:00                             |
| Zaheer Dehlvi              | 1835-01-01T00:00:00+00:00                             | 1911-03-18T00:00:00+00:00                             |
| Altaf Hussain Hali         | 1837-01-01T00:00:00+00:00                             | 1914-12-31T00:00:00+00:00                             |
| Shad Azimabadi             | 1846-01-17T00:00:00+00:00                             | 1927-01-07T00:00:00+00:00                             |
| Akbar Allahabadi           | 1846-11-16T00:00:00+00:00                             | 1921-09-09T00:00:00+00:00                             |
| Riyaz Khairabadi           | 1853-01-01T00:00:00+00:00                             | 1934-01-01T00:00:00+00:00                             |
| Shibli Nomani              | 1857-06-03T00:00:00+00:00                             | 1914-11-18T00:00:00+00:00                             |

... 2 more rows in results/queries/cq11_ghalib_contemporaries_federated.csv


## CQ12  What is the English description of each Lucknow-school poet?   [federated: Wikidata + DBpedia]

`sparql/cq12_lucknow_descriptions_federated.rq` - 14 rows in 78.7s (ok)

```sparql
# CQ12  What is the English description of each Lucknow-school poet?   [federated: Wikidata + DBpedia]
# DBpedia's public endpoint did not serve dbo:abstract at the time of writing (Dec 2026), so the
# query asks DBpedia for the abstract *optionally* and falls back to the Wikidata description.
SELECT ?name ?description ?abstract ?thumbnail WHERE {
  ?p a upkg:LucknowSchoolPoet ; foaf:name ?name ; upkg:wikidataID ?qid .
  BIND(IRI(CONCAT("http://www.wikidata.org/entity/", ?qid)) AS ?wd)
  SERVICE <https://query.wikidata.org/sparql> {
    OPTIONAL { ?wd <http://schema.org/description> ?description FILTER(lang(?description) = "en") }
  }
  OPTIONAL {
    ?p owl:sameAs ?db . FILTER(STRSTARTS(STR(?db), "http://dbpedia.org/resource/"))
    SERVICE <https://dbpedia.org/sparql> {
      OPTIONAL { ?db dbo:abstract ?abstract FILTER(lang(?abstract) = "en") }
      OPTIONAL { ?db dbo:thumbnail ?thumbnail }
    }
  }
} ORDER BY ?name
```

| name                       | description                                       | abstract   | thumbnail   |
|:---------------------------|:--------------------------------------------------|:-----------|:------------|
| Ameer Minai                | Urdu poet/India                                   |            |             |
| Arzoo Lakhnavi             | Pakistani poet, lyricist                          |            |             |
| Brij Narayan Chakbast      | Indian writer (1882–1926)                         |            |             |
| Ghulam Hamdani Mushafi     | One of the most prolific 18th-century  Urdu poets |            |             |
| Insha Allah Khan Insha     | Indian author                                     |            |             |
| Jalal Lakhnavi             | Urdu poet, writer and scholar                     |            |             |
| Khwaja Haidar Ali Atish    | poet                                              |            |             |
| Mir Babar Ali Anees        | Urdu Poet                                         |            |             |
| Mir Hasan                  | Urdu poet                                         |            |             |
| Mirza Salaamat Ali Dabeer  | Indian writer                                     |            |             |
| Muztar Khairabadi          | Urdu poet                                         |            |             |
| Pandit Daya Shankar Naseem | poet                                              |            |             |
| Qalandar Bakhsh Jurat      | Indian poet                                       |            |             |
| Riyaz Khairabadi           | writer                                            |            |             |


## CQ13  Which ustads had shagirds who themselves became ustads?   [local, reasoner class GrandUstad]

`sparql/cq13_grand_ustads.rq` - 18 rows in 0.0s (ok)

```sparql
# CQ13  Which ustads had shagirds who themselves became ustads?   [local, reasoner class GrandUstad]
SELECT ?grandUstad ?viaShagird ?nextGeneration WHERE {
  ?g a upkg:GrandUstad ; foaf:name ?grandUstad ; upkg:hasShagird ?s .
  ?s a upkg:Ustad ; foaf:name ?viaShagird ; upkg:hasShagird/foaf:name ?nextGeneration .
} ORDER BY ?grandUstad ?viaShagird ?nextGeneration
```

| grandUstad                    | viaShagird                    | nextGeneration             |
|:------------------------------|:------------------------------|:---------------------------|
| Asghar Ali Khan Naseem Dehlvi | Ameerullah Tasleem            | Hasrat Mohani              |
| Dagh Dehlvi                   | Jigar Moradabadi              | Majrooh Sultanpuri         |
| Ghulam Hamdani Mushafi        | Khwaja Haidar Ali Atish       | Pandit Daya Shankar Naseem |
| Ghulam Hamdani Mushafi        | Mir Mustahsan Khaleeq         | Mir Babar Ali Anees        |
| Ghulam Hamdani Mushafi        | Muzaffar Ali Khan Aseer       | Ameer Minai                |
| Momin Khan Momin              | Asghar Ali Khan Naseem Dehlvi | Ameerullah Tasleem         |
| Muzaffar Ali Khan Aseer       | Ameer Minai                   | Jaleel Manikpuri           |
| Muzaffar Ali Khan Aseer       | Ameer Minai                   | Muztar Khairabadi          |
| Muzaffar Ali Khan Aseer       | Ameer Minai                   | Riyaz Khairabadi           |
| Shah Naseer                   | Sheikh Ibrahim Zauq           | Bahadur Shah Zafar         |
| Shah Naseer                   | Sheikh Ibrahim Zauq           | Dagh Dehlvi                |
| Shah Naseer                   | Sheikh Ibrahim Zauq           | Muhammad Husain Azad       |
| Shah Naseer                   | Sheikh Ibrahim Zauq           | Zaheer Dehlvi              |
| Sheikh Ibrahim Zauq           | Dagh Dehlvi                   | Allama Iqbal               |
| Sheikh Ibrahim Zauq           | Dagh Dehlvi                   | Bekhud Dehlvi              |
| Sheikh Ibrahim Zauq           | Dagh Dehlvi                   | Jigar Moradabadi           |
| Sheikh Ibrahim Zauq           | Dagh Dehlvi                   | Nooh Narvi                 |
| Sheikh Ibrahim Zauq           | Dagh Dehlvi                   | Seemab Akbarabadi          |


## CQ14  Which poets have no Wikidata match yet (coverage gap)?   [local]

`sparql/cq14_coverage_gap.rq` - 10 rows in 0.0s (ok)

```sparql
# CQ14  Which poets have no Wikidata match yet (coverage gap)?   [local]
SELECT ?poet ?name ?born WHERE {
  ?poet a upkg:Poet ; foaf:name ?name .
  OPTIONAL { ?poet upkg:birthYear ?born }
  FILTER NOT EXISTS { ?poet upkg:wikidataID ?id }
} ORDER BY ?name
```

| poet                          | name                          |   born |
|:------------------------------|:------------------------------|-------:|
| poet:aitbar-sajid             | Aitbar Sajid                  |   1948 |
| poet:tasleem-lakhnavi         | Ameerullah Tasleem            |   1819 |
| poet:naseem-dehlvi            | Asghar Ali Khan Naseem Dehlvi |   1794 |
| poet:imam-bakhsh-nasikh       | Imam Bakhsh Nasikh            |   1772 |
| poet:jaleel-manikpuri         | Jaleel Manikpuri              |   1866 |
| poet:mir-mehdi-majrooh        | Mir Mehdi Majrooh             |   1833 |
| poet:meer-khaleeq             | Mir Mustahsan Khaleeq         |   1766 |
| poet:muzaffar-ali-aseer       | Muzaffar Ali Khan Aseer       |   1800 |
| poet:shaikh-zahooruddin-hatim | Shah Hatim                    |   1699 |
| poet:zafar-iqbal              | Zafar Iqbal                   |   1933 |


## X1  Size of every defined (inferred) class - a classification overview.   [local]

`sparql/x01_class_summary.rq` - 21 rows in 0.2s (ok)

```sparql
# X1  Size of every defined (inferred) class - a classification overview.   [local]
SELECT ?class (COUNT(DISTINCT ?x) AS ?members) WHERE {
  VALUES ?class { upkg:Ustad upkg:Shagird upkg:LineageLink upkg:GrandUstad upkg:GreatUstad
                  upkg:ClassicalPoet upkg:ModernPoet upkg:GhazalGo upkg:NazmNigar upkg:MultiFormPoet
                  upkg:DelhiSchoolPoet upkg:LucknowSchoolPoet upkg:ProgressivePoet upkg:MovementPoet
                  upkg:PakistanBornPoet upkg:IndiaBornPoet upkg:CrossBorderPoet upkg:DiedAbroadPoet
                  upkg:Ghazal upkg:Nazm upkg:Sher }
  OPTIONAL { ?x a ?class }
} GROUP BY ?class ORDER BY DESC(?members)
```

| class                  |   members |
|:-----------------------|----------:|
| upkg:Ghazal            |      1858 |
| upkg:Sher              |      1823 |
| upkg:Nazm              |       900 |
| upkg:IndiaBornPoet     |        85 |
| upkg:ModernPoet        |        64 |
| upkg:GhazalGo          |        42 |
| upkg:ClassicalPoet     |        38 |
| upkg:NazmNigar         |        32 |
| upkg:MultiFormPoet     |        32 |
| upkg:Shagird           |        31 |
| upkg:MovementPoet      |        22 |
| upkg:DelhiSchoolPoet   |        21 |
| upkg:LucknowSchoolPoet |        19 |
| upkg:Ustad             |        17 |
| upkg:CrossBorderPoet   |        15 |
| upkg:ProgressivePoet   |        13 |
| upkg:PakistanBornPoet  |        12 |
| upkg:LineageLink       |         9 |
| upkg:GrandUstad        |         7 |
| upkg:GreatUstad        |         5 |
| upkg:DiedAbroadPoet    |         3 |


## X2  Which of our ustad-shagird links are missing from Wikidata (P1066 'student of')?   [federated]

`sparql/x02_lineage_vs_wikidata_federated.rq` - 23 rows in 111.9s (ok)

```sparql
# X2  Which of our ustad-shagird links are missing from Wikidata (P1066 'student of')?   [federated]
# Shows the added value of the curated lineage over the open KG.
SELECT ?shagirdName ?ustadName ?inWikidata WHERE {
  ?s upkg:hasUstad ?u . ?s foaf:name ?shagirdName . ?u foaf:name ?ustadName .
  ?s upkg:wikidataID ?sq . ?u upkg:wikidataID ?uq .
  BIND(IRI(CONCAT("http://www.wikidata.org/entity/", ?sq)) AS ?swd)
  BIND(IRI(CONCAT("http://www.wikidata.org/entity/", ?uq)) AS ?uwd)
  OPTIONAL { SERVICE <https://query.wikidata.org/sparql> { ?swd wdt:P1066 ?uwd . BIND(true AS ?hit) } }
  BIND(BOUND(?hit) AS ?inWikidata)
} ORDER BY ?inWikidata ?ustadName
```

| shagirdName                | ustadName                  | inWikidata   |
|:---------------------------|:---------------------------|:-------------|
| Parveen Shakir             | Ahmad Nadeem Qasmi         | false        |
| Riyaz Khairabadi           | Ameer Minai                | false        |
| Seemab Akbarabadi          | Dagh Dehlvi                | false        |
| Nooh Narvi                 | Dagh Dehlvi                | false        |
| Bekhud Dehlvi              | Dagh Dehlvi                | false        |
| Jigar Moradabadi           | Dagh Dehlvi                | false        |
| Allama Iqbal               | Dagh Dehlvi                | false        |
| Khwaja Haidar Ali Atish    | Ghulam Hamdani Mushafi     | false        |
| Arzoo Lakhnavi             | Jalal Lakhnavi             | false        |
| Majrooh Sultanpuri         | Jigar Moradabadi           | false        |
| Pandit Daya Shankar Naseem | Khwaja Haidar Ali Atish    | false        |
| Munshi Hargopal Tafta      | Mirza Ghalib               | false        |
| Bahadur Shah Zafar         | Mirza Ghalib               | false        |
| Nawab Mustafa Khan Shefta  | Momin Khan Momin           | false        |
| Sheikh Ibrahim Zauq        | Shah Naseer                | false        |
| Bahadur Shah Zafar         | Shah Naseer                | false        |
| Muhammad Husain Azad       | Sheikh Ibrahim Zauq        | false        |
| Dagh Dehlvi                | Sheikh Ibrahim Zauq        | false        |
| Bahadur Shah Zafar         | Sheikh Ibrahim Zauq        | false        |
| Meer Taqi Meer             | Siraj-ud-Din Ali Khan Arzu | false        |
| Muztar Khairabadi          | Ameer Minai                | true         |
| Altaf Hussain Hali         | Mirza Ghalib               | true         |
| Zaheer Dehlvi              | Sheikh Ibrahim Zauq        | true         |


## X3  Poets who died outside India and Pakistan (complement-of-enumeration class).   [local]

`sparql/x03_died_abroad.rq` - 3 rows in 0.0s (ok)

```sparql
# X3  Poets who died outside India and Pakistan (complement-of-enumeration class).   [local]
SELECT ?name ?city ?country WHERE {
  ?p a upkg:DiedAbroadPoet ; foaf:name ?name ; upkg:diedIn ?c .
  ?c rdfs:label ?city ; upkg:locatedIn/rdfs:label ?country FILTER(lang(?country) = "en")
}
```

| name               | city             | country        |
|:-------------------|:-----------------|:---------------|
| Ibn-e-Insha        | London           | United Kingdom |
| Noon Meem Rashid   | London           | United Kingdom |
| Bahadur Shah Zafar | Yangon (Rangoon) | Myanmar        |


## X4  Poets born in present-day India who died in present-day Pakistan, or vice versa.   [local]

`sparql/x04_cross_border.rq` - 15 rows in 0.0s (ok)

```sparql
# X4  Poets born in present-day India who died in present-day Pakistan, or vice versa.   [local]
SELECT ?name ?born ?bornCountry ?died ?diedCountry WHERE {
  ?p a upkg:CrossBorderPoet ; foaf:name ?name ;
     upkg:bornIn/rdfs:label ?born ; upkg:diedIn/rdfs:label ?died ;
     upkg:bornInCountry/rdfs:label ?bornCountry ; upkg:diedInCountry/rdfs:label ?diedCountry .
  FILTER(lang(?bornCountry) = "en" && lang(?diedCountry) = "en")
} ORDER BY ?name
```

| name                 | born       | bornCountry   | died      | diedCountry   |
|:---------------------|:-----------|:--------------|:----------|:--------------|
| Ada Jafri            | Badayun    | India         | Karachi   | Pakistan      |
| Akhtar Shirani       | Tonk       | India         | Lahore    | Pakistan      |
| Arzoo Lakhnavi       | Lucknow    | India         | Karachi   | Pakistan      |
| Fahmida Riaz         | Meerut     | India         | Lahore    | Pakistan      |
| Habib Jalib          | Hoshiarpur | India         | Lahore    | Pakistan      |
| Hafeez Jalandhari    | Jalandhar  | India         | Lahore    | Pakistan      |
| Jaun Eliya           | Amroha     | India         | Karachi   | Pakistan      |
| Josh Malihabadi      | Malihabad  | India         | Islamabad | Pakistan      |
| Muhammad Husain Azad | Delhi      | India         | Lahore    | Pakistan      |
| Muneer Niyazi        | Hoshiarpur | India         | Lahore    | Pakistan      |
| Nasir Kazmi          | Ambala     | India         | Lahore    | Pakistan      |
| Obaidullah Aleem     | Bhopal     | India         | Karachi   | Pakistan      |
| Saghar Siddiqui      | Ambala     | India         | Lahore    | Pakistan      |
| Seemab Akbarabadi    | Agra       | India         | Karachi   | Pakistan      |
| Shakeb Jalali        | Aligarh    | India         | Sargodha  | Pakistan      |


## X5  Data-quality: Rekhta slugs that differ between the source dataset and Wikidata P9459.   [federated]

`sparql/x05_rekhta_slug_drift_federated.rq` - 3 rows in 324.1s (ok)

```sparql
# X5  Data-quality: Rekhta slugs that differ between the source dataset and Wikidata P9459.   [federated]
SELECT ?name ?ourSlug ?wikidataSlug WHERE {
  ?p a upkg:Poet ; foaf:name ?name ; upkg:rekhtaSlug ?ourSlug ; upkg:wikidataID ?qid .
  BIND(IRI(CONCAT("http://www.wikidata.org/entity/", ?qid)) AS ?wd)
  SERVICE <https://query.wikidata.org/sparql> { ?wd wdt:P9459 ?wikidataSlug . }
  FILTER(?ourSlug != ?wikidataSlug)
}
```

| name                       | ourSlug                             | wikidataSlug                        |
|:---------------------------|:------------------------------------|:------------------------------------|
| Pandit Daya Shankar Naseem | pandit-daya-shankar-naseem-lakhnawi | pandit-daya-shankar-naseem-lakhnavi |
| Hafeez Jalandhari          | hafeez-jalandhari                   | hafeez-jalandhari-1                 |
| Mohammad Rafi Sauda        | mohammad-rafi-sauda                 | sauda-mohammad-rafi                 |


## X6  Country of birth according to Wikidata (P19 -> P17), for comparison with CQ10.   [federated]

`sparql/x06_country_wikidata_federated.rq` - 5 rows in 433.5s (ok)

```sparql
# X6  Country of birth according to Wikidata (P19 -> P17), for comparison with CQ10.   [federated]
# P17 is time-dependent, so historical states (British Empire, British Raj) appear next to present-day ones.
SELECT ?country (COUNT(DISTINCT ?p) AS ?poets) WHERE {
  ?p a upkg:Poet ; owl:sameAs ?wd .
  FILTER(STRSTARTS(STR(?wd), "http://www.wikidata.org/entity/"))
  SERVICE <https://query.wikidata.org/sparql> {
    ?wd wdt:P19/wdt:P17 ?c . ?c rdfs:label ?country FILTER(lang(?country) = "en")
  }
} GROUP BY ?country ORDER BY DESC(?poets)
```

| country        |   poets |
|:---------------|--------:|
| India          |      72 |
| Pakistan       |      11 |
| British Empire |       8 |
| British Raj    |       4 |
| United Kingdom |       1 |

