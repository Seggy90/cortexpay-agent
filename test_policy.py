import unittest
from unittest.mock import patch

from policy import assess


class Checks(unittest.TestCase):
    def test_boundary(self):
        self.assertEqual(assess("Atlas", 100, 100)["decision"], "ALLOW")

    def test_review(self):
        self.assertEqual(assess("Nova", 50, 100)["decision"], "REVIEW")

    def test_block_priority(self):
        r = assess("Nova", 101, 100)
        self.assertEqual((r["decision"], len(r["reasons"])), ("BLOCK", 2))

    @patch("policy.urlopen", side_effect=TimeoutError)
    def test_offline(self, _):
        self.assertEqual(assess("Atlas", 1, 100, True)["decision"], "REVIEW")

    def test_invalid(self):
        for x in (True, 0, -2, 2.5, "5", 1000001):
            with self.assertRaises(ValueError):
                assess("Atlas", x, 100)
