"""Minimal result collector for the QA scripts (stdlib only)."""
import json


class Report:
    def __init__(self, name):
        self.name = name
        self.results = []

    def _add(self, status, check, msg):
        self.results.append({"check": check, "status": status, "msg": msg})

    def ok(self, check, msg):
        self._add("OK", check, msg)

    def warn(self, check, msg):
        self._add("WARN", check, msg)

    def fail(self, check, msg):
        self._add("FAIL", check, msg)

    def emit(self, as_json=False):
        if as_json:
            print(json.dumps(self.results, indent=2))
        else:
            for r in self.results:
                print(f"[{r['status']}] {self.name}.{r['check']}: {r['msg']}")
        return 1 if any(r["status"] == "FAIL" for r in self.results) else 0
