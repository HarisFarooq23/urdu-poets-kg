"""Step 2b - Hand-annotated test individuals for Protege (course requirement: >= 10 individuals in a
separate file). The file imports the T-Box; each individual carries an rdfs:comment that states
which defined classes the reasoner should infer, so the classification can be checked in Protege
(Reasoner > HermiT > Start reasoner, then look at the yellow "inferred" types).

Outputs: ontology/upkg-annotated-individuals.owl (+ .ttl), ontology/catalog-v001.xml
"""
from rdflib import BNode, Graph, Literal, URIRef
from rdflib.collection import Collection
from rdflib.namespace import OWL, RDF, RDFS, XSD, FOAF

import config as C

T = Namespace = None
U, P, W, CI = C.UPKG, C.POET, C.WORK, C.CITY
IRI = URIRef(C.BASE + "test-individuals")
g = C.bind_all(Graph())
g.add((IRI, RDF.type, OWL.Ontology))
g.add((IRI, OWL.imports, URIRef(C.ONTOLOGY_IRI)))
g.add((IRI, RDFS.comment, Literal("Eighteen hand-annotated individuals (10 poets, 4 cities, 4 works) for testing the UPKG defined classes in Protege.", lang="en")))
I = lambda v: Literal(v, datatype=XSD.integer)  # noqa: E731


def ind(u, cls, label, comment, **facts):
    g.add((u, RDF.type, OWL.NamedIndividual))
    g.add((u, RDF.type, cls))
    g.add((u, RDFS.label, Literal(label, lang="en")))
    g.add((u, RDFS.comment, Literal(comment, lang="en")))
    for p, vals in facts.items():
        for v in vals if isinstance(vals, list) else [vals]:
            g.add((u, U[p] if p not in ("name",) else FOAF.name, v))


# --- cities (4)
ind(CI.delhi, U.City, "Delhi", "Expected: nothing new; located in India.", locatedIn=U.India)
ind(CI.agra, U.City, "Agra", "Expected: nothing new.", locatedIn=U.India)
ind(CI.lahore, U.City, "Lahore", "Expected: nothing new.", locatedIn=U.Pakistan)
ind(CI.yangon, U.City, "Yangon (Rangoon)", "Expected: nothing new.", locatedIn=U.Myanmar)

# --- poets (10)
ind(P["shah-naseer"], U.Poet, "Shah Naseer", "Expected: Ustad, GrandUstad, ClassicalPoet, DelhiSchoolPoet.",
    birthYear=I(1756), deathYear=I(1838), belongsToSchool=U.DelhiSchool, bornIn=CI.delhi)
ind(P["sheikh-ibrahim-zauq"], U.Poet, "Zauq", "Expected: Ustad, Shagird, LineageLink, GrandUstad, ClassicalPoet; "
    "hasLineageAncestor Shah Naseer.", birthYear=I(1789), deathYear=I(1854), belongsToSchool=U.DelhiSchool,
    hasUstad=P["shah-naseer"], bornIn=CI.delhi, diedIn=CI.delhi)
ind(P["dagh-dehlvi"], U.Poet, "Dagh Dehlvi", "Expected: Ustad, Shagird, LineageLink, ClassicalPoet (b. 1831).",
    birthYear=I(1831), deathYear=I(1905), hasUstad=P["sheikh-ibrahim-zauq"], belongsToSchool=U.DelhiSchool)
ind(P["allama-iqbal"], U.Poet, "Allama Iqbal", "Expected: Shagird, ModernPoet, PakistanBornPoet; "
    "hasDadaUstad Zauq (property chain); hasLineageAncestor Dagh, Zauq, Shah Naseer (transitive); "
    "bornInCountry Pakistan (chain).", birthYear=I(1877), deathYear=I(1938), hasUstad=P["dagh-dehlvi"],
    bornIn=URIRef(C.BASE + "city/sialkot"), diedIn=CI.lahore)
g.add((URIRef(C.BASE + "city/sialkot"), RDF.type, U.City))
g.add((URIRef(C.BASE + "city/sialkot"), U.locatedIn, U.Pakistan))
ind(P["mirza-ghalib"], U.Poet, "Mirza Ghalib", "Expected: GhazalGo, ClassicalPoet, DelhiSchoolPoet, Ustad.",
    birthYear=I(1797), deathYear=I(1869), belongsToSchool=U.DelhiSchool, bornIn=CI.agra, diedIn=CI.delhi)
ind(P["bahadur-shah-zafar"], U.Poet, "Bahadur Shah Zafar", "Expected: Shagird, ClassicalPoet, DiedAbroadPoet "
    "(died in Myanmar = complement of {India, Pakistan}); GreatUstad is NOT expected for anyone here.",
    birthYear=I(1775), deathYear=I(1862), hasUstad=[P["shah-naseer"], P["sheikh-ibrahim-zauq"], P["mirza-ghalib"]],
    bornIn=CI.delhi, diedIn=CI.yangon)
ind(P["faiz-ahmad-faiz"], U.Poet, "Faiz Ahmad Faiz", "Expected: ModernPoet (complement of ClassicalPoet, "
    "because birthYear is functional), ProgressivePoet, MovementPoet, NazmNigar, GhazalGo, MultiFormPoet.",
    birthYear=I(1911), deathYear=I(1984), memberOfMovement=U.ProgressiveWritersMovement,
    bornIn=URIRef(C.BASE + "city/sialkot"), diedIn=CI.lahore)
ind(P["josh-malihabadi"], U.Poet, "Josh Malihabadi", "Expected: CrossBorderPoet (born India, died Pakistan), "
    "ProgressivePoet, ModernPoet.", birthYear=I(1898), deathYear=I(1982),
    memberOfMovement=U.ProgressiveWritersMovement, bornIn=URIRef(C.BASE + "city/malihabad"),
    diedIn=URIRef(C.BASE + "city/islamabad"))
for c, k in (("malihabad", U.India), ("islamabad", U.Pakistan)):
    g.add((URIRef(C.BASE + f"city/{c}"), RDF.type, U.City)); g.add((URIRef(C.BASE + f"city/{c}"), U.locatedIn, k))
ind(P["noon-meem-rashid"], U.Poet, "N. M. Rashid", "Expected: NazmNigar and - thanks to the closure axiom "
    "'wrote only {afsaana-e-shahr}' - NonGhazalPoet. Remove the closure axiom and NonGhazalPoet is no longer "
    "inferred (open-world assumption).", birthYear=I(1910), deathYear=I(1975),
    memberOfMovement=U.HalqaEArbabEZauq)
ind(P["khwaja-haidar-ali-aatish"], U.Poet, "Atish", "Expected: LucknowSchoolPoet, ClassicalPoet. "
    "Also try asserting DelhiSchoolPoet: HermiT reports an inconsistency (belongsToSchool is functional).",
    birthYear=I(1778), deathYear=I(1847), belongsToSchool=U.LucknowSchool)

# --- works (4)
ind(W["dil-e-naadaan-tujhe-huaa-kyaa-hai-mirza-ghalib-ghazals"], U.LiteraryWork, "dil-e-nadan tujhe hua kya hai (hand-annotated)",
    "Expected: Ghazal (hasValue GhazalForm); makes Ghalib a GhazalGo (inverse of writtenBy).",
    hasGenre=U.GhazalForm, writtenBy=P["mirza-ghalib"])
ind(W["mujh-se-pahlii-sii-mohabbat-mirii-mahbuub-na-maang-mujh-se-pahlii-sii-mohabbat-mirii-mahbuub-na-maang-faiz-ahmad-faiz-nazms"], U.LiteraryWork,
    "mujh se pahli si mohabbat", "Expected: Nazm.", hasGenre=U.NazmForm, writtenBy=P["faiz-ahmad-faiz"])
ind(W["gulon-men-rang-bhare-baad-e-nau-bahaar-chale-faiz-ahmad-faiz-ghazals"], U.LiteraryWork,
    "gulon mein rang bhare", "Expected: Ghazal.", hasGenre=U.GhazalForm, writtenBy=P["faiz-ahmad-faiz"])
hasan = W["afsaana-e-shahr-noon-meem-rashid-nazms"]
ind(hasan, U.LiteraryWork, "Afsana-e-Shahr", "Expected: Nazm.", hasGenre=U.NazmForm, writtenBy=P["noon-meem-rashid"])

# closure axiom for N. M. Rashid: wrote only {hasan}
r, lst = BNode(), BNode()
g.add((r, RDF.type, OWL.Restriction)); g.add((r, OWL.onProperty, U.wrote))
one = BNode(); g.add((one, RDF.type, OWL.Class)); g.add((one, OWL.oneOf, lst)); Collection(g, lst, [hasan])
g.add((r, OWL.allValuesFrom, one))
g.add((P["noon-meem-rashid"], RDF.type, r))

# unique names for the poets and works in this file
ad, l2 = BNode(), BNode()
g.add((ad, RDF.type, OWL.AllDifferent)); g.add((ad, OWL.distinctMembers, l2))
Collection(g, l2, sorted(set(g.subjects(RDF.type, U.Poet)) | set(g.subjects(RDF.type, U.LiteraryWork))))

n = len(set(g.subjects(RDF.type, OWL.NamedIndividual)))
g.serialize(C.ONTO_DIR / "upkg-annotated-individuals.ttl", format="turtle")
g.serialize(C.ONTO_DIR / "upkg-annotated-individuals.owl", format="xml")
(C.ONTO_DIR / "catalog-v001.xml").write_text(f"""<?xml version="1.0" encoding="UTF-8" standalone="no"?>
<catalog prefer="public" xmlns="urn:oasis:names:tc:entity:xmlns:xml:catalog">
    <uri id="UPKG T-Box" name="{C.ONTOLOGY_IRI}" uri="upkg-ontology.owl"/>
    <uri id="UPKG rules" name="{C.BASE}rules" uri="upkg-rules.owl"/>
</catalog>
""", encoding="utf8")
print(f"annotated individuals: {n} -> ontology/upkg-annotated-individuals.owl")
