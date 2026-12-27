import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
os.environ["GARAPAN66_DB"] = tempfile.mktemp(suffix=".db")

import digest as digest_mod
import memory
from ev_gate import Opportunity, evaluate


class TestGate(unittest.TestCase):
    def test_fee_rejected(self):
        r = evaluate(Opportunity("trap", 5000, 10, 500, 5, entry_fee_usd=20))
        self.assertEqual(r["verdict"], "REJECT")

    def test_card_mainnet_rejected(self):
        r = evaluate(Opportunity("trap", 5000, 10, 500, 5, requires_card=True,
                                 requires_mainnet=True, requires_deposit=True))
        self.assertEqual(r["verdict"], "REJECT")
        self.assertEqual(len(r["reasons"]), 3)

    def test_deadline_passed_rejected(self):
        r = evaluate(Opportunity("old", 5000, 10, 500, 5, deadline="2020-01-01"))
        self.assertEqual(r["verdict"], "REJECT")

    def test_healthy_scored(self):
        r = evaluate(Opportunity("hackmas", 5000, 3, 300, 20, deadline="2099-01-01"))
        self.assertIn(r["verdict"], ("GO", "WATCH", "SKIP"))
        self.assertGreater(r["score"], 0)


class TestMemoryDigest(unittest.TestCase):
    def test_seed_and_digest(self):
        memory.init_seed()
        verdicts = memory.all_verdicts()
        names = {v["name"]: v["verdict"] for v in verdicts}
        self.assertEqual(names["Shiny $5k contest, $20 entry fee"], "REJECT")
        self.assertIn("Garapan66 digest", digest_mod.render(verdicts))


if __name__ == "__main__":
    unittest.main()
