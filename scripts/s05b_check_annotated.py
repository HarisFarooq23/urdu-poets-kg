"""Step 5b - Reason over the 18 annotated individuals (the file opened in Protege) with HermiT
and record which defined classes each one is inferred to belong to, next to the expectation in
its rdfs:comment. This is the Python twin of the Protege check (docs/PROTEGE_GUIDE.md).

Output: results/annotated_individuals_check.md, results/annotated_individuals_check.json
"""
import json
import time

import owlready2
from owlready2 import sync_reasoner_hermit, World

import config as C

U = str(C.UPKG)


def main():
    w = World()
    # load the T-Box under its own IRI first, so the owl:imports in the individuals file resolves
    with open(C.ONTO_DIR / "upkg-ontology.owl", "rb") as f:
        w.get_ontology(C.ONTOLOGY_IRI).load(fileobj=f)
    with open(C.ONTO_DIR / "upkg-annotated-individuals.owl", "rb") as f:
        onto = w.get_ontology("https://w3id.org/upkg/annotated-individuals").load(fileobj=f)
    before = {i.iri: {c.name for c in i.is_a if hasattr(c, "iri")} for i in w.individuals()}
    t = time.time()
    with onto:
        sync_reasoner_hermit(w, infer_property_values=True, debug=0)
    dt = time.time() - t
    rows, out = [], {}
    for i in sorted(w.individuals(), key=lambda x: x.iri):
        if not i.iri.startswith(C.BASE) or i.iri.startswith(U):
            continue
        inferred = sorted({c.name for c in i.INDIRECT_is_a if hasattr(c, "iri") and c.iri.startswith(U)}
                          - before.get(i.iri, set()) - {"Thing"})
        comment = str(i.comment[0]) if i.comment else ""
        out[i.name] = {"inferred": inferred, "expected_comment": comment}
        rows.append(f"| {i.name} | {', '.join(inferred)} | {comment} |")
    md = [f"# Annotated individuals - HermiT check\n",
          f"Owlready2 {owlready2.VERSION}; HermiT consistent; reasoning took {dt:.1f}s.\n",
          "| Individual | Inferred classes | Expectation (rdfs:comment) |", "|---|---|---|"] + rows
    (C.RESULTS / "annotated_individuals_check.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    (C.RESULTS / "annotated_individuals_check.json").write_text(
        json.dumps({"seconds": round(dt, 2), "individuals": out}, indent=1, ensure_ascii=False), encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main()
