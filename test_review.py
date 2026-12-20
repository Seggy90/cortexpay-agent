import json
import sqlite3
import unittest
from unittest.mock import patch

from agent import approve


class ReviewTests(unittest.TestCase):
    def setUp(self):
        self.conn = sqlite3.connect(":memory:")
        self.conn.execute(
            "CREATE TABLE checks (id TEXT PRIMARY KEY,report TEXT,approved INTEGER DEFAULT 0)"
        )
        mock = patch("agent.database", return_value=self.conn)
        mock.start()
        self.addCleanup(mock.stop)
        self.addCleanup(self.conn.close)

    def add(self, decision, ledger, source="Horizon"):
        data = json.dumps(dict(decision=decision, ledger=ledger, source=source))
        with self.conn:
            self.conn.execute(
                "INSERT INTO checks(id,report) VALUES(?,?)", (decision, data)
            )

    def test_never_override_block(self):
        self.add("BLOCK", 123)
        with self.assertRaises(ValueError):
            approve("BLOCK")

    def test_missing_evidence(self):
        self.add("REVIEW", None)
        with self.assertRaises(ValueError):
            approve("REVIEW")

    def test_once(self):
        self.add("REVIEW", 123)
        approve("REVIEW")
        with self.assertRaises(ValueError):
            approve("REVIEW")

    def test_snapshot_not_verified(self):
        self.add("REVIEW", 123, "Snapshot")
        with self.assertRaises(ValueError):
            approve("REVIEW")
