"""Run the whole Urdu Poets KG pipeline end to end.

    python run_all.py              # all steps (needs internet for steps 1, 3 and the federated queries)
    python run_all.py --offline    # skip download + linking, reuse data/processed/*

Steps
  1 s01_fetch_dataset          download the Rekhta JSON files from Hugging Face
  2 s02_build_ontology         T-Box (OWL 2 DL) + SWRL rules
  2b s02b_annotated_individuals hand-annotated test individuals for Protege
  3 s03_link_wikidata          reconcile poets/places with Wikidata, DBpedia lookups
  4 s04_build_kg               RDF conversion, linksets, enrichment, VoID, full OWL file
  5 s05_reason                 HermiT + OWL 2 RL + Pellet/SWRL + inconsistency scenarios
  5b s05b_check_annotated     HermiT check of the 18 annotated individuals (Protege file)
  6 s06_validate_shacl         SHACL data-quality validation
  7 s07_run_queries            competency questions (local + federated SPARQL)
  8 s08_visualize              figures for the report
"""
import subprocess
import sys
import time
from pathlib import Path

S = Path(__file__).resolve().parent / "scripts"
steps = ["s01_fetch_dataset", "s02_build_ontology", "s02b_annotated_individuals", "s03_link_wikidata",
         "s04_build_kg", "s05_reason", "s05b_check_annotated", "s06_validate_shacl", "s07_run_queries", "s08_visualize"]
if "--offline" in sys.argv:
    steps = [s for s in steps if s not in ("s01_fetch_dataset", "s03_link_wikidata")]
for s in steps:
    t = time.time()
    print(f"\n========== {s} ==========", flush=True)
    r = subprocess.run([sys.executable, "-u", str(S / f"{s}.py")], cwd=S)
    if r.returncode:
        sys.exit(f"step {s} failed (exit {r.returncode})")
    print(f"---------- {s} done in {time.time() - t:.0f}s", flush=True)
print("\nPipeline complete. Start the app with:  python app/app.py")
