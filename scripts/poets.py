"""Load and merge the poet records from the raw Rekhta JSON and the hand-curated CSVs."""
import csv
import json
import re

import config as C


def load_json(name):
    with open(C.RAW / name, encoding="utf8") as f:
        return json.load(f)


def parse_years(s):
    """Rekhta 'active_years' look like '1797 -1869' or '1933' (still living)."""
    if not s:
        return None, None
    nums = re.findall(r"\d{3,4}", s)
    b = int(nums[0]) if nums else None
    d = int(nums[1]) if len(nums) > 1 else None
    return b, d


def read_csv(name):
    with open(C.CURATED / name, encoding="utf8", newline="") as f:
        return list(csv.DictReader(f))


def load_poets():
    """Return {slug: record}. Rekhta JSON supplies name/location/years/description for the 43 top
    poets; the curated CSV supplies schools, movements, eras, cities and the extra classical poets."""
    top = {p["href"].rstrip("/").split("/")[-1]: p for p in load_json("rekhta_top_poets_list.json")}
    allp = {p["href"].rstrip("/").split("/")[-1]: p for p in load_json("rekhta_all_poets_list.json")}
    poets = {}
    for row in read_csv("poets_curated.csv"):
        slug = row["slug"]
        src = top.get(slug) or allp.get(slug)
        rb, rd = parse_years(src.get("active_years")) if src else (None, None)
        rec = {
            "slug": slug,
            "name": row["name"] or (src or {}).get("name"),
            "takhallus": row["takhallus"] or None,
            "birth_year": int(row["birth_year"]) if row["birth_year"] else rb,
            "death_year": int(row["death_year"]) if row["death_year"] else rd,
            "rekhta_birth_year": rb, "rekhta_death_year": rd,
            "birth_city": row["birth_city"] or None,
            "death_city": row["death_city"] or None,
            "school": row["school"] or None,
            "movements": [m for m in row["movements"].split(";") if m],
            "era": row["era"] or None,
            "in_rekhta_top": row["in_rekhta_top"] == "1",
            "in_rekhta_dataset": src is not None,
            "rekhta_location": (src or {}).get("location"),
            "rekhta_description": (src or {}).get("description"),
            "rekhta_href": (src or {}).get("href"),
            "notes": row["notes"] or None,
        }
        poets[slug] = rec
    return poets


def load_lineage():
    return [(r["shagird"], r["ustad"], r["note"]) for r in read_csv("lineage.csv")]


def load_cities():
    return {r["slug"]: r for r in read_csv("cities.csv")}
