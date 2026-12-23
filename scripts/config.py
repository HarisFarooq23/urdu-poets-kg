"""Shared configuration: paths, namespaces and URI minting rules for the Urdu Poets KG."""
from pathlib import Path
from rdflib import Namespace
from rdflib.namespace import FOAF, DCTERMS, SKOS, RDF, RDFS, OWL, XSD

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
CURATED = ROOT / "data" / "curated"
PROCESSED = ROOT / "data" / "processed"
ONTO_DIR = ROOT / "ontology"
KG_DIR = ROOT / "kg"
RESULTS = ROOT / "results"
FIGURES = ROOT / "figures"
SPARQL_DIR = ROOT / "sparql"
for _d in (PROCESSED, ONTO_DIR, KG_DIR, RESULTS, FIGURES, SPARQL_DIR):
    try:
        _d.mkdir(parents=True, exist_ok=True)
    except OSError:  # read-only deployments (e.g. Vercel) only read these folders
        pass

HF_DATASET = "Pranjalya/ghazals-nazms-shers-rekhta"
HF_FILES = [
    "README.md",
    "rekhta_top_poets_list.json",
    "rekhta_all_poets_list.json",
    "rekhta_top_poets_poems_list.json",
    "rekhta_top_poets_ghazals.json",
    "rekhta_top_poets_nazms.json",
    "rekhta_top_poets_shers.json",
]

# ---------------------------------------------------------------- namespaces
BASE = "https://w3id.org/upkg/"
ONTOLOGY_IRI = BASE + "ontology"
UPKG = Namespace(ONTOLOGY_IRI + "#")          # T-Box terms + terminological individuals
POET = Namespace(BASE + "poet/")              # A-Box: poets
WORK = Namespace(BASE + "work/")              # A-Box: ghazals and nazms
SHER = Namespace(BASE + "sher/")              # A-Box: standalone couplets
CITY = Namespace(BASE + "city/")
PROFILE = Namespace("https://www.rekhta.org/poets/")
SCHEMA = Namespace("https://schema.org/")
WD = Namespace("http://www.wikidata.org/entity/")
WDT = Namespace("http://www.wikidata.org/prop/direct/")
DBR = Namespace("http://dbpedia.org/resource/")
DBO = Namespace("http://dbpedia.org/ontology/")
PROV = Namespace("http://www.w3.org/ns/prov#")
VOID = Namespace("http://rdfs.org/ns/void#")
SH = Namespace("http://www.w3.org/ns/shacl#")

PREFIXES = {
    "upkg": UPKG, "poet": POET, "work": WORK, "sher": SHER, "city": CITY,
    "foaf": FOAF, "dct": DCTERMS, "skos": SKOS, "schema": SCHEMA, "owl": OWL,
    "rdf": RDF, "rdfs": RDFS, "xsd": XSD, "wd": WD, "wdt": WDT, "dbr": DBR,
    "dbo": DBO, "prov": PROV, "void": VOID,
}

SPARQL_PREFIXES = "\n".join(f"PREFIX {p}: <{ns}>" for p, ns in PREFIXES.items()) + "\n"


def bind_all(g):
    for p, ns in PREFIXES.items():
        g.bind(p, ns, override=True)
    return g


# Terminological individuals that live in the ontology namespace (used inside class definitions)
GENRES = {"ghazal": "GhazalForm", "nazm": "NazmForm", "sher": "SherForm"}
SCHOOLS = {"delhi": "DelhiSchool", "lucknow": "LucknowSchool"}
MOVEMENTS = {
    "progressive-writers-movement": "ProgressiveWritersMovement",
    "halqa-e-arbab-e-zauq": "HalqaEArbabEZauq",
    "aligarh-movement": "AligarhMovement",
    "jadeediyat": "Jadeediyat",
}
ERAS = {
    "deccani": "DeccaniEra",
    "mughal": "MughalEra",
    "colonial": "ColonialEra",
    "post-independence": "PostIndependenceEra",
}
COUNTRIES = {
    "india": "India", "pakistan": "Pakistan", "myanmar": "Myanmar",
    "united-kingdom": "UnitedKingdom", "united-states": "UnitedStates", "bangladesh": "Bangladesh",
}

APP_URL = "https://urdu-poets-kg.vercel.app"   # public deployment of Silsila Explorer
USER_AGENT = "UrduPoetsKG/1.0 (university knowledge-graph course project; python-requests)"
WIKIDATA_SPARQL = "https://query.wikidata.org/sparql"
DBPEDIA_SPARQL = "https://dbpedia.org/sparql"

import sys as _sys
for _s in (_sys.stdout, _sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except Exception:
        pass

# Java for the Owlready2 reasoners: Pellet in Owlready2 >= 0.48 needs a recent JVM (class files of Java 25).
# Set UPKG_JAVA to a java executable, otherwise a portable JRE in ~/tools/jre25 is used when present.
import os as _os
import glob as _glob
JAVA_EXE = _os.environ.get("UPKG_JAVA") or next(iter(sorted(_glob.glob(
    _os.path.expanduser("~/tools/jre25/*/bin/java.exe")) + _glob.glob(_os.path.expanduser("~/tools/jre25/*/bin/java")))), "java")
try:
    import owlready2 as _o2
    _o2.JAVA_EXE = JAVA_EXE
except ImportError:
    pass
