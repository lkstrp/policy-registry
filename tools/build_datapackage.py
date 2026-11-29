#!/usr/bin/env python3
"""Generate the root datapackage.json (Frictionless Data Package) from the CSV headers and vocabularies."""
import csv
import json
import re
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))

from countries import NONCOUNTRY, WORLD  # noqa: E402
from unit_map import BASIS, UNITS  # noqa: E402

# pyproject.toml holds the one version; tomllib needs Python 3.11, the package allows 3.10.
VERSION = re.search(r'^version = "([^"]+)"', (BASE / "pyproject.toml").read_text(encoding="utf-8"),
                    re.MULTILINE).group(1)

# The four fact tables carry record_id as primary key.
FACT = ("assets", "subsidies", "regulation", "targets")
TABLES = FACT + ("sources", "blocs", "coverage", "technology_taxonomy")


def read(name):
    with open(BASE / f"{name}.csv", newline="", encoding="utf-8") as fh:
        return list(csv.reader(fh))


def column(name, col):
    rows = read(name)
    i = rows[0].index(col)
    return [r[i] for r in rows[1:]]


def vocab():
    blocs = set(column("blocs", "bloc"))
    extra = sorted((blocs | NONCOUNTRY) - {"", "*"})
    country = sorted(set(WORLD)) + extra + ["*"]
    tech = list(dict.fromkeys(column("technology_taxonomy", "technology")))
    return {
        "country": country,
        "technology": tech,
        "confidence": ["high", "med", "low"],
        "unit": sorted(UNITS),
        "basis": sorted(b for b in BASIS if b),
        "binding": ["binding", "indicative"],
        "completeness": ["complete", "partial", "seed", "missing"],
        "record_type": list(FACT),
    }


# Stored casing, WAM and WEM are upper case.
SCENARIO = ["legislated", "adopted", "ndc", "announced", "planned", "lts",
            "WAM", "WEM", "projection"]

STATUS = {
    "assets": ["operational", "under_construction", "planned", "announced",
               "permitted", "retired", "cancelled"],
    "subsidies": ["active", "closed", "announced", "proposed"],
    "regulation": ["in_force", "adopted", "proposed", "repealed"],
}

# Columns missing here stay string because they hold "None" or ranges today.
STRICT = {
    "subsidies": {"year": "integer"},
    "regulation": {"year": "integer"},
    "targets": {"value": "number", "year": "integer"},
    "coverage": {"year_min": "integer", "year_max": "integer",
                 "source_count": "integer", "row_count": "integer",
                 "best_tier": "integer", "last_reviewed": "date"},
    "sources": {"tier": "integer", "published": "date", "retrieved": "date"},
}
DATES = ("retrieved", "last_updated")


def enums(table, col, v):
    if col == "country" and table != "blocs":
        return v["country"]
    if col in ("technology", "confidence", "unit", "basis", "binding", "completeness",
               "record_type") and table != "technology_taxonomy":
        return v[col]
    if col == "status":
        return STATUS.get(table)
    if col == "scenario":
        return SCENARIO
    if col in ("tier", "best_tier"):
        return [1, 2, 3]
    return None


def field(table, col, v):
    ftype = STRICT.get(table, {}).get(col)
    if ftype is None:
        ftype = "date" if col in DATES else "string"
    f = {"name": col, "type": ftype}
    constraints = {}
    enum = enums(table, col, v)
    if enum is not None:
        constraints["enum"] = enum
    if constraints:
        f["constraints"] = constraints
    return f


def resource(table, v):
    header = read(table)[0]
    schema = {"fields": [field(table, c, v) for c in header],
              "missingValues": [""]}
    if table in FACT:
        schema["primaryKey"] = "record_id"
    return {
        "name": table.replace("_", "-"),
        "path": f"{table}.csv",
        "profile": "tabular-data-resource",
        "format": "csv",
        "mediatype": "text/csv",
        "encoding": "utf-8",
        "schema": schema,
    }


def build():
    v = vocab()
    return {
        "name": "policy-registry",
        "title": "Policy registry",
        "profile": "tabular-data-package",
        "version": VERSION,
        "licenses": [{"name": "CC-BY-4.0",
                      "path": "https://creativecommons.org/licenses/by/4.0/"}],
        "resources": [resource(t, v) for t in TABLES],
    }


def main():
    text = json.dumps(build(), indent=2, ensure_ascii=False) + "\n"
    (BASE / "datapackage.json").write_text(text, encoding="utf-8")
    print(f"wrote datapackage.json ({len(TABLES)} resources)")


if __name__ == "__main__":
    main()
