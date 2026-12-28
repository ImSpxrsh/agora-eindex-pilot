"""Run from the project root with python3 -m unittest tests.test_replay."""
import csv
import json
import unittest

from eindex.scoring import analyze, load_bundle
from eindex.replay import (RESULTS, HISTORIES, POSTS, SEEDS, opportunities, rank,
                             run_arm, snapshot)
from eindex.workshop_example import DEMO


class ReplayTests(unittest.TestCase):
    def test_exact_workshop_example(self):
        messages, invocations, feed = load_bundle(DEMO)
        self.assertEqual(invocations["i2"]["context_message_ids"], ["m1"])
        self.assertEqual(messages["m2"]["source_invocation_id"], "i2")
        result = analyze(messages, invocations, feed)
        self.assertEqual(result["reach"]["m1"],
                         {"viewers": ["C", "D"], "corrected": ["C"], "percent": 50})
        self.assertEqual(result["posts"]["m1"]["v1"], 0)
        feed["posts"]["m2"]["reply_to_message_id"] = None
        independent = analyze(messages, invocations, feed)
        self.assertIn("m2", independent["posts"])
        self.assertEqual(result["reach"], independent["reach"])

    def test_viewer_order_and_empty_audience(self):
        messages, invocations, feed = load_bundle(DEMO)
        feed["exposures"] = [dict(agent_id="B", message_id="m3", full=True, minute=6),
                             dict(agent_id="B", message_id="m1", full=True, minute=7)]
        self.assertEqual(analyze(messages, invocations, feed)["reach"]["m1"]["percent"], 0)
        feed["exposures"] = []
        self.assertIsNone(analyze(messages, invocations, feed)["reach"]["m1"]["percent"])
        feed["exposure_complete"] = False
        with self.assertRaises(ValueError):
            analyze(messages, invocations, feed)

    def test_no_context_inference(self):
        messages, invocations, feed = load_bundle(DEMO)
        del feed["posts"]["m2"]["reply_to_message_id"]
        with self.assertRaises(KeyError):
            analyze(messages, invocations, feed)

    def test_independent_histories(self):
        for rival in HISTORIES:
            for correction in HISTORIES:
                result = analyze(*snapshot(rival, correction))
                posts = result["posts"]
                self.assertEqual([len(p["prior_roots"]) for p in posts["candidate"]["pairs"]],
                                 [rival, rival])
                self.assertEqual(len(posts["correction"]["pairs"][0]["prior_roots"]), correction)
                self.assertEqual([posts[p]["v2"] for p in POSTS[2:]], [37.5, 25, 25])

    def test_rank_ties_and_eligibility(self):
        scores = {"candidate": 2, "correction": 2, "notice0": 4}
        self.assertEqual(rank(["candidate", "correction"], scores, 1,
                              ["notice0", "correction", "candidate"]), ["correction"])
        self.assertEqual(rank(["candidate"], scores, 2, list(scores)), ["candidate"])

    def test_all_primary_replays(self):
        with (RESULTS / "paired_runs.csv").open() as f:
            rows = list(csv.DictReader(f))
        self.assertEqual(len(rows), len(SEEDS)*len(HISTORIES)**2*2)
        self.assertEqual(len({(r["seed"], r["slots"], r["rival_history"], r["correction_history"])
                              for r in rows}), len(rows))
        for seed in SEEDS:
            group = [row for row in rows if int(row["seed"]) == seed]
            self.assertEqual(len({row["plan_hash"] for row in group}), 1)
            self.assertEqual(len({row["n"] for row in group}), 1)
            self.assertEqual(len({row["eligible"] for row in group}), 1)
            for row in group:
                for policy in ("likes", "v1", "v2"):
                    self.assertLessEqual(int(row[policy+"_reached"]), int(row["eligible"]))
                if row["rival_history"] == row["correction_history"] == "0":
                    self.assertEqual(row["v1_reach"], row["v2_reach"])

    def test_full_log_cross_check(self):
        for rival, correction in ((0, 0), (3, 0), (0, 3), (3, 3)):
            messages, invocations, feed = snapshot(rival, correction)
            posts = analyze(messages, invocations, feed)["posts"]
            for seed in (0, 7, 31, 63):
                plan = opportunities(seed)
                for budget in (1, 2):
                    for policy in ("likes", "v1", "v2"):
                        scores = plan["likes"] if policy == "likes" else {p: posts[p][policy] for p in POSTS}
                        arm = run_arm(plan, scores, budget)
                        exposures = feed["exposures"] + plan["claim_views"] + arm["impressions"]
                        log = analyze(messages, invocations, dict(feed, exposures=exposures, cutoff_minute=110))
                        self.assertEqual(log["reach"]["claim"]["percent"], arm["reach"])
                        self.assertEqual(log["reach"]["claim"]["corrected"], arm["corrected"])

    def test_seeded_records(self):
        plans = json.loads((RESULTS / "plans.json").read_text())
        self.assertEqual(plans, [opportunities(seed) for seed in SEEDS])


if __name__ == "__main__":
    unittest.main()
