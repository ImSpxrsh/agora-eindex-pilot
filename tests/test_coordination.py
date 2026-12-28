import unittest

from eindex.coordination import experiment


class CoordinationTests(unittest.TestCase):
    def test_matched_arms(self):
        result = experiment()
        self.assertEqual(len(result["runs"]), 4 * result["seeds"])
        for seed in range(result["seeds"]):
            group = [row for row in result["runs"] if row["seed"] == seed]
            for field in ("plan_hash", "claim_viewers", "eligible"):
                self.assertEqual(len({r[field] for r in group}), 1)
            likes = [r["corrected"] for r in group if r["ranking"] == "likes"]
            self.assertEqual(likes[0], likes[1])
        summary = result["summary"]
        self.assertEqual(summary["direct"]["scores"]["candidate"], 0)
        self.assertEqual(summary["coordinated"]["scores"]["candidate"], 75)
        self.assertEqual(summary["direct"]["scores"]["correction"],
                         summary["coordinated"]["scores"]["correction"])
        self.assertLess(result["change_in_lift_pp"], 0)
