"""Check published examples without running inference."""

import json
from pathlib import Path
from policy import assess


def verify():
    reports = json.loads(Path("examples.json").read_text())
    assert {r["decision"] for r in reports} == {"ALLOW", "BLOCK", "REVIEW"}
    for r in reports:
        expected = assess(r["recipient"], r["amount"], r["limit"])
        assert r["decision"] == expected["decision"]
        assert r["session"] and r["run"] and r["tool_seconds"]
        assert all(0 <= t <= r["seconds"] + 0.01 for t in r["tool_seconds"])
        assert r["action"] == json.loads(r["drafts"][0])["action"]
        print(r["decision"], r["action"], "aligned" if r["aligned"] else "needs review")


if __name__ == "__main__":
    verify()
