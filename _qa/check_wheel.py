"""Check that a built wheel carries datapackage.json and every CSV it lists.

Usage: python3 _qa/check_wheel.py dist/policy_registry-*.whl
Stdlib only. Exits 1 if a file is missing from the wheel or differs from the repo copy.
"""
import json
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PREFIX = "policy_registry/"


def main(argv):
    if len(argv) != 2:
        print(__doc__)
        return 2
    names = ["datapackage.json"]
    names += [r["path"] for r in json.loads((ROOT / "datapackage.json").read_text("utf-8"))["resources"]]
    problems = []
    with zipfile.ZipFile(argv[1]) as wheel:
        members = set(wheel.namelist())
        for name in names:
            member = PREFIX + name
            if member not in members:
                problems.append(f"missing from wheel: {member}")
            elif wheel.read(member) != (ROOT / name).read_bytes():
                problems.append(f"bytes differ from repo copy: {member}")
    for p in problems:
        print("FAIL", p)
    if not problems:
        print(f"OK: {len(names)} files present and identical in {Path(argv[1]).name}")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
