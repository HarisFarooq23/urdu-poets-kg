"""Step 2 - Build the Urdu Poets Knowledge Graph ontology (T-Box) with Owlready2.

Outputs
  ontology/upkg-ontology.owl   RDF/XML, T-Box only (+ the enumerated nominals the class definitions need)
  ontology/upkg-ontology.ttl   same ontology in Turtle (for reading / GraphDB)
  ontology/upkg-rules.owl      SWRL rules (imports the T-Box); kept separate because HermiT
                               does not support SWRL built-ins, Pellet does.
"""
import types
from owlready2 import (
    get_ontology, Thing, ObjectProperty, DataProperty, FunctionalProperty,
    InverseFunctionalProperty, TransitiveProperty, SymmetricProperty, AsymmetricProperty,
    IrreflexiveProperty, AnnotationProperty, OneOf, Not, ConstrainedDatatype, AllDisjoint,
    AllDifferent, PropertyChain, Imp, locstr, default_world,
)
from rdflib import Graph, URIRef, Literal
from rdflib.namespace import OWL, RDF, RDFS, DCTERMS, FOAF

import config as C

onto = get_ontology(C.ONTOLOGY_IRI)
foaf = onto.get_namespace("http://xmlns.com/foaf/0.1/")
schema = onto.get_namespace("https://schema.org/")
dct = onto.get_namespace("http://purl.org/dc/terms/")
skos = onto.get_namespace("http://www.w3.org/2004/02/skos/core#")
dbo = onto.get_namespace("http://dbpedia.org/ontology/")
wdt = onto.get_namespace("http://www.wikidata.org/prop/direct/")


def lab(entity, en, ur=None, comment=None):
    entity.label = [locstr(en, lang="en")] + ([locstr(ur, lang="ur")] if ur else [])
    if comment:
        entity.comment = [locstr(comment, lang="en")]


with onto:
    # ------------------------------------------------ reused external classes
    with foaf:
        class Person(Thing): pass
        class Document(Thing): pass
    with schema:
        class Person(Thing): pass  # noqa: F811  (schema:Person)
        SchemaPerson = Person
        class CreativeWork(Thing): pass
        class Place(Thing): pass
        SchemaPlace = Place
    FoafPerson = foaf.Person
    with skos:
        class Concept(Thing): pass

    # ------------------------------------------------ core classes
    class Poet(Thing): pass
    Poet.is_a.extend([FoafPerson, SchemaPerson])
    lab(Poet, "Poet", "شاعر", "A person who composed Urdu poetry (sha'ir).")

    class LiteraryWork(Thing): pass
    LiteraryWork.is_a.append(schema.CreativeWork)
    lab(LiteraryWork, "Literary work", "تخلیق", "A poem catalogued by Rekhta: a ghazal, nazm or standalone sher.")

    class Genre(Thing): pass
    Genre.is_a.append(skos.Concept)
    lab(Genre, "Poetic form", "صنفِ سخن", "Closed set of Urdu poetic forms handled by the KG.")

    class LiteraryCollective(Thing): pass
    lab(LiteraryCollective, "Literary collective", "ادبی حلقہ", "A school (dabistan) or a movement (tehreek).")
    class LiterarySchool(LiteraryCollective): pass
    lab(LiterarySchool, "Literary school (dabistan)", "دبستان")
    class LiteraryMovement(LiteraryCollective): pass
    lab(LiteraryMovement, "Literary movement (tehreek)", "ادبی تحریک")

    class Era(Thing): pass
    lab(Era, "Era", "دور", "Historical period in which a poet flourished.")

    class Place(Thing): pass
    Place.is_a.append(SchemaPlace)
    lab(Place, "Place", "مقام")
    class City(Place): pass
    lab(City, "City", "شہر")
    class Country(Place): pass
    lab(Country, "Country", "ملک", "A present-day country; used to group birth/death places.")

    class RekhtaProfilePage(Thing): pass
    RekhtaProfilePage.is_a.append(foaf.Document)
    lab(RekhtaProfilePage, "Rekhta profile page", None, "A poet's page on rekhta.org.")

    # ------------------------------------------------ external properties we reuse
    with foaf:
        class name(DataProperty): pass
        FoafName = name
        class page(ObjectProperty): pass
        FoafPage = page
    with dct:
        class title(DataProperty): pass
        DctTitle = title
        class creator(ObjectProperty): pass
        DctCreator = creator
    with dbo:
        class abstract(DataProperty): pass
    # Our properties are *narrower* than Wikidata's (P1066 is any "student of", P19 any place, not only a City),
    # so they are declared sub-properties of the wdt: ones, not equivalents.
    with wdt:
        class P1066(ObjectProperty): pass   # student of  (= has ustad)
        class P802(ObjectProperty): pass    # student     (= has shagird)
        class P19(ObjectProperty): pass     # place of birth
        class P20(ObjectProperty): pass     # place of death
        class P135(ObjectProperty): pass    # movement

    # ------------------------------------------------ object properties
    class wrote(ObjectProperty, InverseFunctionalProperty):
        domain = [Poet]; range = [LiteraryWork]
    lab(wrote, "wrote", "لکھا")
    class writtenBy(ObjectProperty, FunctionalProperty):
        domain = [LiteraryWork]; range = [Poet]
        inverse_property = wrote
    writtenBy.is_a.append(DctCreator)
    lab(writtenBy, "written by", "از")

    class hasLineageAncestor(ObjectProperty, TransitiveProperty):
        domain = [Poet]; range = [Poet]
    lab(hasLineageAncestor, "has lineage ancestor", "سلسلۂ اساتذہ",
        "Transitive closure of hasUstad: every ustad above a poet in the silsila.")
    class hasLineageDescendant(ObjectProperty, TransitiveProperty):
        domain = [Poet]; range = [Poet]
        inverse_property = hasLineageAncestor
    lab(hasLineageDescendant, "has lineage descendant", "سلسلۂ تلامذہ")

    class hasUstad(hasLineageAncestor, AsymmetricProperty, IrreflexiveProperty):
        domain = [Poet]; range = [Poet]
    hasUstad.is_a.append(wdt.P1066)
    lab(hasUstad, "has ustad", "استاد", "The master who corrected (gave islah to) the poet's verse.")
    class hasShagird(hasLineageDescendant):
        domain = [Poet]; range = [Poet]
        inverse_property = hasUstad
    hasShagird.is_a.append(wdt.P802)
    lab(hasShagird, "has shagird", "شاگرد")

    class hasDadaUstad(ObjectProperty):
        domain = [Poet]; range = [Poet]
    hasDadaUstad.property_chain.append(PropertyChain([hasUstad, hasUstad]))
    lab(hasDadaUstad, "has dada-ustad (teacher's teacher)", "دادا استاد")

    class hasRekhtaProfile(ObjectProperty, InverseFunctionalProperty):
        domain = [Poet]; range = [RekhtaProfilePage]
    hasRekhtaProfile.is_a.append(FoafPage)
    lab(hasRekhtaProfile, "has Rekhta profile")

    class bornIn(ObjectProperty, FunctionalProperty):
        domain = [Poet]; range = [City]
    bornIn.is_a.append(wdt.P19)
    lab(bornIn, "born in", "جائے پیدائش")
    class diedIn(ObjectProperty, FunctionalProperty):
        domain = [Poet]; range = [City]
    diedIn.is_a.append(wdt.P20)
    lab(diedIn, "died in", "جائے وفات")
    class basedIn(ObjectProperty):
        domain = [Poet]; range = [Place]
    lab(basedIn, "based in (Rekhta location)", "مقیم")
    class locatedIn(ObjectProperty, FunctionalProperty):
        domain = [City]; range = [Country]
    lab(locatedIn, "located in (present-day country)", "واقع")
    class bornInCountry(ObjectProperty):
        domain = [Poet]; range = [Country]
    bornInCountry.property_chain.append(PropertyChain([bornIn, locatedIn]))
    lab(bornInCountry, "born in country")
    class diedInCountry(ObjectProperty):
        domain = [Poet]; range = [Country]
    diedInCountry.property_chain.append(PropertyChain([diedIn, locatedIn]))
    lab(diedInCountry, "died in country")

    class hasGenre(ObjectProperty, FunctionalProperty):
        domain = [LiteraryWork]; range = [Genre]
    lab(hasGenre, "has form", "صنف")
    class practisesForm(ObjectProperty):
        domain = [Poet]; range = [Genre]
    practisesForm.property_chain.append(PropertyChain([wrote, hasGenre]))
    lab(practisesForm, "practises form")

    class belongsToSchool(ObjectProperty, FunctionalProperty):
        domain = [Poet]; range = [LiterarySchool]
    lab(belongsToSchool, "belongs to school", "دبستان")
    class memberOfMovement(ObjectProperty):
        domain = [Poet]; range = [LiteraryMovement]
    memberOfMovement.is_a.append(wdt.P135)
    lab(memberOfMovement, "member of movement", "تحریک")
    class flourishedIn(ObjectProperty):
        domain = [Poet]; range = [Era]
    lab(flourishedIn, "flourished in", "دور")
    class contemporaryOf(ObjectProperty, SymmetricProperty):
        domain = [Poet]; range = [Poet]
    lab(contemporaryOf, "contemporary of", "ہم عصر", "Lifespans overlap (inferred by SWRL rule R2).")
    class inTraditionOf(ObjectProperty):
        domain = [Poet]; range = [LiterarySchool]
    lab(inTraditionOf, "in tradition of", None, "Poet trained by an ustad of that school (SWRL rule R1).")

    # ------------------------------------------------ datatype properties
    FoafName.domain = [Poet]  # values are @en language-tagged literals, so no xsd:string range
    class takhallus(DataProperty):
        domain = [Poet]; range = [str]
    lab(takhallus, "takhallus (pen name)", "تخلص")
    class nameUrdu(DataProperty):
        domain = [Poet]
    lab(nameUrdu, "name in Urdu script", "اردو نام", "Values are rdf:langString literals tagged @ur.")
    class birthYear(DataProperty, FunctionalProperty):
        domain = [Poet]; range = [int]
    lab(birthYear, "birth year", "سنِ پیدائش")
    class deathYear(DataProperty, FunctionalProperty):
        domain = [Poet]; range = [int]
    lab(deathYear, "death year", "سنِ وفات")
    class rekhtaSlug(DataProperty, FunctionalProperty):
        domain = [Poet]; range = [str]
    lab(rekhtaSlug, "Rekhta slug")
    class wikidataID(DataProperty, FunctionalProperty):
        domain = [Poet]; range = [str]
    lab(wikidataID, "Wikidata ID")
    class rekhtaLocation(DataProperty):
        domain = [Poet]; range = [str]
    lab(rekhtaLocation, "location as given by Rekhta")
    class firstLineUrdu(DataProperty):
        domain = [LiteraryWork]   # @ur language-tagged literal (rdf:langString is outside xsd:string)
    lab(firstLineUrdu, "first line (Urdu script)", "مصرعِ اول")
    class firstLineRoman(DataProperty):
        domain = [LiteraryWork]; range = [str]
    lab(firstLineRoman, "first line (Roman transliteration)")
    DctTitle.domain = [LiteraryWork]; DctTitle.range = [str]

    # ------------------------------------------------ nominals (enumerated individuals)
    GhazalForm, NazmForm, SherForm = Genre("GhazalForm"), Genre("NazmForm"), Genre("SherForm")
    lab(GhazalForm, "ghazal", "غزل", "Chain of couplets sharing qafiya and radif.")
    lab(NazmForm, "nazm", "نظم", "A poem developed around a single theme.")
    lab(SherForm, "sher", "شعر", "A standalone couplet.")
    Genre.equivalent_to.append(OneOf([GhazalForm, NazmForm, SherForm]))
    AllDifferent([GhazalForm, NazmForm, SherForm])

    DelhiSchool, LucknowSchool = LiterarySchool("DelhiSchool"), LiterarySchool("LucknowSchool")
    lab(DelhiSchool, "Delhi school", "دبستانِ دہلی", "Inward, spare, Sufi-inflected diction.")
    lab(LucknowSchool, "Lucknow school", "دبستانِ لکھنؤ", "Ornate diction, wordplay and outward description.")
    LiterarySchool.equivalent_to.append(OneOf([DelhiSchool, LucknowSchool]))
    AllDifferent([DelhiSchool, LucknowSchool])

    PWM = LiteraryMovement("ProgressiveWritersMovement")
    lab(PWM, "Progressive Writers' Movement", "ترقی پسند تحریک", "Founded 1936; literature for social change.")
    Halqa = LiteraryMovement("HalqaEArbabEZauq")
    lab(Halqa, "Halqa-e-Arbab-e-Zauq", "حلقۂ اربابِ ذوق", "Lahore circle (1939) of modernist nazm.")
    Aligarh = LiteraryMovement("AligarhMovement")
    lab(Aligarh, "Aligarh Movement", "علی گڑھ تحریک", "Sir Syed's reformist movement; Hali and Shibli.")
    Jadeed = LiteraryMovement("Jadeediyat")
    lab(Jadeed, "Jadeediyat (Urdu modernism)", "جدیدیت", "1960s-70s modernist turn away from the progressives.")
    AllDifferent([PWM, Halqa, Aligarh, Jadeed])

    eras = {}
    for key, (en, ur, rng) in {
        "DeccaniEra": ("Deccani era", "دکنی دور", "c. 1600-1720"),
        "MughalEra": ("Late Mughal era", "مغلیہ دور", "1720-1857"),
        "ColonialEra": ("Colonial era", "نوآبادیاتی دور", "1857-1947"),
        "PostIndependenceEra": ("Post-independence era", "آزادی کے بعد", "1947-"),
    }.items():
        eras[key] = Era(key)
        lab(eras[key], f"{en} ({rng})", ur)
    Era.equivalent_to.append(OneOf(list(eras.values())))
    AllDifferent(list(eras.values()))

    countries = {}
    for key, (en, ur) in {
        "India": ("India", "بھارت"), "Pakistan": ("Pakistan", "پاکستان"), "Myanmar": ("Myanmar", "میانمار"),
        "UnitedKingdom": ("United Kingdom", "برطانیہ"), "UnitedStates": ("United States", "امریکہ"),
        "Bangladesh": ("Bangladesh", "بنگلہ دیش"),
    }.items():
        countries[key] = Country(key)
        lab(countries[key], en, ur)
    AllDifferent(list(countries.values()))
    India, Pakistan = countries["India"], countries["Pakistan"]

    # ------------------------------------------------ defined classes (genre)
    class Ghazal(LiteraryWork):
        equivalent_to = [LiteraryWork & hasGenre.value(GhazalForm)]
    lab(Ghazal, "Ghazal", "غزل")
    class Nazm(LiteraryWork):
        equivalent_to = [LiteraryWork & hasGenre.value(NazmForm)]
    lab(Nazm, "Nazm", "نظم")
    class Sher(LiteraryWork):
        equivalent_to = [LiteraryWork & hasGenre.value(SherForm)]
    lab(Sher, "Sher (standalone couplet)", "شعر")
    AllDisjoint([Ghazal, Nazm, Sher])

    # ------------------------------------------------ defined classes (lineage)
    class Ustad(Poet):
        equivalent_to = [Poet & hasShagird.min(1, Poet)]          # cardinality restriction
    lab(Ustad, "Ustad (master)", "استاد", "A poet with at least one shagird.")
    class Shagird(Poet):
        equivalent_to = [Poet & hasUstad.min(1, Poet)]
    lab(Shagird, "Shagird (disciple)", "شاگرد", "A poet with at least one ustad.")
    class LineageLink(Poet):
        equivalent_to = [Ustad & Shagird]                           # intersection
    lab(LineageLink, "Lineage link", "کڑی", "Both a shagird and an ustad: a middle link of a silsila.")
    class GrandUstad(Poet):
        equivalent_to = [Poet & hasShagird.some(Ustad)]
    lab(GrandUstad, "Grand ustad", "استاد الاساتذہ", "An ustad whose shagird became an ustad (CQ13).")
    class GreatUstad(Poet):
        equivalent_to = [Poet & hasShagird.min(3, Poet)]           # qualified cardinality (needs UNA)
    lab(GreatUstad, "Great ustad", None, "Has at least three distinct shagirds.")

    # ------------------------------------------------ defined classes (time)
    class ClassicalPoet(Poet):
        equivalent_to = [Poet & birthYear.some(ConstrainedDatatype(int, max_exclusive=1857))]
    lab(ClassicalPoet, "Classical poet", "کلاسیکی شاعر", "Born before 1857 (datatype facet restriction). A birth-year cut-off, not a judgement of style or career.")
    class ModernPoet(Poet):
        equivalent_to = [Poet & Not(ClassicalPoet) & birthYear.some(int)]   # complement
    lab(ModernPoet, "Modern poet", "جدید شاعر",
        "A poet with a known birth year who is not classical. Inferable because birthYear is functional.")
    class DeceasedPoet(Poet):
        equivalent_to = [Poet & deathYear.some(int)]
    lab(DeceasedPoet, "Deceased poet", "مرحوم شاعر")

    # ------------------------------------------------ defined classes (forms)
    class GhazalGo(Poet):
        equivalent_to = [Poet & wrote.some(Ghazal)]                # existential restriction on range
    lab(GhazalGo, "Ghazal-go (ghazal poet)", "غزل گو")
    class NazmNigar(Poet):
        equivalent_to = [Poet & wrote.some(Nazm)]
    lab(NazmNigar, "Nazm-nigar (nazm poet)", "نظم نگار")
    class MultiFormPoet(Poet):
        equivalent_to = [GhazalGo & NazmNigar]
    lab(MultiFormPoet, "Multi-form poet", None, "Wrote both ghazals and nazms. Narrower than CQ5, which also counts standalone shers as a form.")
    class NonGhazalPoet(Poet):
        equivalent_to = [Poet & Not(GhazalGo)]                     # complement (open-world)
    lab(NonGhazalPoet, "Non-ghazal poet", None,
        "Complement of GhazalGo. Under the open-world assumption only inferable with a closure axiom.")
    class PureGhazalGo(Poet):
        equivalent_to = [Poet & wrote.some(Ghazal) & wrote.only(Ghazal)]   # universal (range) restriction
    lab(PureGhazalGo, "Pure ghazal-go", None, "Wrote ghazals and only ghazals (allValuesFrom).")

    # ------------------------------------------------ defined classes (collectives)
    LiteraryCollective.equivalent_to.append(LiterarySchool | LiteraryMovement)   # union
    class DelhiSchoolPoet(Poet):
        equivalent_to = [Poet & belongsToSchool.value(DelhiSchool)]
    lab(DelhiSchoolPoet, "Delhi-school poet", "دبستانِ دہلی کا شاعر")
    class LucknowSchoolPoet(Poet):
        equivalent_to = [Poet & belongsToSchool.value(LucknowSchool)]
    lab(LucknowSchoolPoet, "Lucknow-school poet", "دبستانِ لکھنؤ کا شاعر")
    class ProgressivePoet(Poet):
        equivalent_to = [Poet & memberOfMovement.value(PWM)]
    lab(ProgressivePoet, "Progressive poet", "ترقی پسند شاعر")
    class MovementPoet(Poet):
        equivalent_to = [Poet & memberOfMovement.some(LiteraryMovement)]
    lab(MovementPoet, "Movement poet")

    # ------------------------------------------------ defined classes (geography)
    class PakistanBornPoet(Poet):
        equivalent_to = [Poet & bornIn.some(City & locatedIn.value(Pakistan))]
    lab(PakistanBornPoet, "Poet born in present-day Pakistan")
    class IndiaBornPoet(Poet):
        equivalent_to = [Poet & bornIn.some(City & locatedIn.value(India))]
    lab(IndiaBornPoet, "Poet born in present-day India")
    class CrossBorderPoet(Poet):
        equivalent_to = [
            (Poet & bornIn.some(locatedIn.value(India)) & diedIn.some(locatedIn.value(Pakistan)))
            | (Poet & bornIn.some(locatedIn.value(Pakistan)) & diedIn.some(locatedIn.value(India)))
        ]
    lab(CrossBorderPoet, "Cross-border poet", "سرحد پار شاعر",
        "Born in one of India/Pakistan, died in the other (union of two intersections).")
    class DiedAbroadPoet(Poet):
        equivalent_to = [Poet & diedIn.some(locatedIn.some(Country & Not(OneOf([India, Pakistan]))))]
    lab(DiedAbroadPoet, "Poet who died outside the subcontinent", "دیارِ غیر میں وفات",
        "Complement of an enumeration: died in a country other than India and Pakistan.")

    # ------------------------------------------------ disjointness
    AllDisjoint([Poet, LiteraryWork, Genre, LiteraryCollective, Era, Place, RekhtaProfilePage])
    AllDisjoint([City, Country])
    AllDisjoint([LiterarySchool, LiteraryMovement])
    AllDisjoint([ClassicalPoet, ModernPoet])

onto.metadata.comment.append(locstr(
    "Urdu Poets Knowledge Graph (UPKG) ontology. AI311 KRR semester project, Fall 2026. "
    "Models Urdu poets, their works and forms, schools, movements, eras, places and ustad-shagird lineages.",
    lang="en"))
onto.metadata.label.append(locstr("Urdu Poets KG Ontology", lang="en"))
onto.metadata.label.append(locstr("اردو شعرا کا علمی گراف", lang="ur"))

tbox_path = C.ONTO_DIR / "upkg-ontology.owl"
onto.save(file=str(tbox_path), format="rdfxml")

# ---------------------------------------------------------------- SWRL rules (separate ontology)
with onto:
    class CrossSchoolShagird(Poet): pass
    lab(CrossSchoolShagird, "Cross-school shagird", None, "Populated by SWRL rule R3.")
rules_onto = get_ontology(C.BASE + "rules")
rules_onto.imported_ontologies.append(onto)
with rules_onto:
    r1 = Imp()
    r1.set_as_rule("hasUstad(?x, ?y), belongsToSchool(?y, ?s) -> inTraditionOf(?x, ?s)", namespaces=[onto])
    r1.label = ["R1 school inheritance: a shagird stands in the tradition of the ustad's school"]
    r2 = Imp()
    r2.set_as_rule(
        "Poet(?a), Poet(?b), birthYear(?a, ?ba), deathYear(?a, ?da), birthYear(?b, ?bb), deathYear(?b, ?db), "
        "lessThan(?ba, ?db), lessThan(?bb, ?da), differentFrom(?a, ?b) -> contemporaryOf(?a, ?b)", namespaces=[onto])
    r2.label = ["R2 contemporaries: lifespans overlap"]
    r3 = Imp()
    r3.set_as_rule("hasUstad(?x, ?y), belongsToSchool(?x, ?s1), belongsToSchool(?y, ?s2), "
                   "differentFrom(?s1, ?s2) -> CrossSchoolShagird(?x)", namespaces=[onto])
    r3.label = ["R3 cross-school shagird: trained by an ustad of the other dabistan"]
onto.save(file=str(tbox_path), format="rdfxml")
rules_onto.save(file=str(C.ONTO_DIR / "upkg-rules.owl"), format="rdfxml")

# ---------------------------------------------------------------- Turtle copy + rdflib post-processing
g = Graph()
g.parse(tbox_path, format="xml")
C.bind_all(g)
O = URIRef(C.ONTOLOGY_IRI)
DC = "http://purl.org/dc/elements/1.1/"   # DC elements are annotation properties (dct:title is a data property here)
for prop in ("title", "creator", "date", "rights"):
    g.add((URIRef(DC + prop), RDF.type, OWL.AnnotationProperty))
g.add((O, URIRef(DC + "title"), Literal("Urdu Poets Knowledge Graph Ontology", lang="en")))
for who in ("Haris Farooq", "Saad Hasan Ellahie", "Abdul Rafay"):
    g.add((O, URIRef(DC + "creator"), Literal(who)))
g.add((O, URIRef(DC + "date"), Literal("2026-12")))
g.add((URIRef(str(DCTERMS.license)), RDF.type, OWL.AnnotationProperty))
g.add((O, DCTERMS.license, URIRef("https://creativecommons.org/licenses/by/4.0/")))
g.add((O, OWL.versionInfo, Literal("1.0")))
g.add((O, URIRef("http://purl.org/vocab/vann/preferredNamespacePrefix"), Literal("upkg")))
g.serialize(C.ONTO_DIR / "upkg-ontology.ttl", format="turtle")
g.serialize(tbox_path, format="xml")

n_cls = len(set(g.subjects(predicate=None, object=OWL.Class)) & set(s for s in g.subjects() if str(s).startswith(str(C.UPKG))))
n_op = len([s for s in g.subjects(None, OWL.ObjectProperty) if str(s).startswith(str(C.UPKG))])
n_dp = len([s for s in g.subjects(None, OWL.DatatypeProperty) if str(s).startswith(str(C.UPKG))])
print(f"T-Box written: {tbox_path.name}  triples={len(g)}  upkg classes={n_cls}  "
      f"object props={n_op}  datatype props={n_dp}")
