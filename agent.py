import json
import os
import sqlite3
import time
import uuid
from pathlib import Path
from contextlib import contextmanager, closing

from bridge import local_adapter
from policy import assess

os.environ["CORTEXPAY_LOCAL"] = "local"
from openminion import Agent, __version__, tool


@contextmanager
def database():
    with closing(sqlite3.connect("history.db")) as db, db:
        db.execute(
            "CREATE TABLE IF NOT EXISTS checks (id TEXT PRIMARY KEY, recipient TEXT, report TEXT, approved INTEGER DEFAULT 0)"
        )
        yield db


def analyze(recipient="Nova", amount=150, limit=100, live=False):
    start = time.monotonic()
    sid = "cp-" + uuid.uuid4().hex[:12]
    report = assess(recipient, amount, limit, live)
    with database() as db:
        prior = db.execute(
            "SELECT count(*) FROM checks WHERE recipient=?", (recipient,)
        ).fetchone()[0]
    report["previous_checks"] = prior
    calls = []

    @tool(min_scope="READ_ONLY", idempotent=True)
    def check_payment() -> str:
        """Return the checked XLM amount, cap and policy decision for this request."""
        calls.append(round(time.monotonic() - start, 3))
        return (
            f"{report['decision']}. Amount {amount} XLM. Limit {limit} XLM. "
            + " ".join(report["reasons"])
        )

    with (
        local_adapter() as drafts,
        Agent(
            config_path=str(Path(__file__).with_name("agents.json")),
            session_id=sid,
            tools=[check_payment],
            forced_tools=["check_payment"],
            instructions="Use check_payment once. Choose a follow-up action for this test case. Never send funds.",
        ) as agent,
    ):
        result = agent.run(
            "Classify this synthetic test case using check_payment. Use only the supplied fixture."
        )
    if not calls or not result.text.strip():
        raise RuntimeError("Missing tool evidence or model reply")
    unverified = (
        "unverified" in result.text.lower() or "waiting_user" == result.run_state
    )
    action = None
    if drafts:
        try:
            action = json.loads(drafts[0])["action"]
        except (ValueError, KeyError, TypeError):
            pass
    expected = {
        "BLOCK": "Reduce the amount",
        "REVIEW": "Verify recipient",
        "ALLOW": "Record the check",
    }
    report.update(
        action=action,
        aligned=action == expected[report["decision"]],
        closure="Unverified" if unverified else "Returned",
        drafts=drafts,
        session=sid,
        run=result.run_id,
        model="Qwen2.5 0.5B Instruct",
        sdk=__version__,
        tool_seconds=calls,
        seconds=round(time.monotonic() - start, 2),
        comment=result.text.strip(),
    )
    with database() as db:
        db.execute(
            "INSERT INTO checks(id,recipient,report) VALUES(?,?,?)",
            (sid, recipient, json.dumps(report)),
        )
    return report


def approve(sid):
    with database() as db:
        row = db.execute(
            "SELECT report FROM checks WHERE id=? AND approved=0", (sid,)
        ).fetchone()
        if (
            not row
            or json.loads(row[0])["decision"] != "REVIEW"
            or not json.loads(row[0])["ledger"]
            or json.loads(row[0]).get("source") != "Horizon"
        ):
            raise ValueError("Only verified REVIEW cases can be acknowledged once")
        if db.execute("UPDATE checks SET approved=1 WHERE id=? AND approved=0", (sid,)).rowcount != 1:
            raise ValueError("Review already acknowledged")


if __name__ == "__main__":
    import argparse

    p = argparse.ArgumentParser()
    p.add_argument("--recipient", default="Nova")
    p.add_argument("--amount", type=int, default=150)
    p.add_argument("--limit", type=int, default=100)
    p.add_argument("--live", action="store_true")
    print(json.dumps(analyze(**vars(p.parse_args())), indent=2))
