import unittest

from eindex.delivery import CASES, deliver, reconcile, trace
from eindex.scoring import analyze, load_bundle
from eindex.workshop_example import DEMO


class DeliveryTests(unittest.TestCase):
    def setUp(self):
        self.messages, self.invocations, self.feed = load_bundle(DEMO)
        self.decisions, self.deliveries = deliver(CASES["preview"])

    def reach(self, exposures):
        feed = dict(self.feed, exposures=exposures)
        return analyze(self.messages, self.invocations, feed)["reach"]["m1"]

    def test_silent_readers(self):
        result = trace("preview")
        self.assertEqual(result["reach"], {"viewers": ["C", "D"], "corrected": ["C"], "percent": 50})
        self.assertEqual([d["selected"] for d in result["decisions"]], ["m1", "m1", "m3", "m3"])
        self.assertEqual([e["full"] for e in result["exposures"]], [True, True, True, False])

    def test_failure_changes_reach_without_changing_rank(self):
        failed = trace("failed")
        self.assertEqual(failed["decisions"], self.decisions)
        self.assertEqual(failed["reach"], {"viewers": ["C", "D"], "corrected": [], "percent": 0})
        self.assertEqual(len(failed["deliveries"]), 4)
        self.assertEqual(len(failed["exposures"]), 3)

    def test_same_minute_order_is_independent_of_file_order(self):
        events = trace("same-minute")["exposures"]
        self.assertEqual(self.reach(events[::-1])["corrected"], ["C"])
        for view in events:
            view["sequence"] = 5 - view["sequence"]
        self.assertEqual(self.reach(events)["corrected"], ["D"])
        for view in events:
            del view["sequence"]
        self.assertEqual(self.reach(events)["corrected"], [])

    def test_repeated_views_and_summary(self):
        result = trace("repeat")
        self.assertEqual(result["reach"], trace("preview")["reach"])
        self.assertFalse(result["exposures"][-1]["full"])

    def test_eligible_correction_can_lose(self):
        result = trace("outranked")
        self.assertIn("m3", result["decisions"][2]["likes"])
        self.assertEqual(result["decisions"][2]["selected"], "m1")
        self.assertEqual(result["reach"]["corrected"], ["D"])

    def test_incomplete_and_duplicate_logs_are_rejected(self):
        for events in [self.deliveries[:-1], self.deliveries + self.deliveries[:1]]:
            with self.assertRaises(ValueError):
                reconcile(self.decisions, events, self.feed)

    def test_mismatched_delivery_is_rejected(self):
        for field, value in [("agent_id", "D"), ("message_id", "m1"), ("minute", 8),
                             ("sequence", 4), ("outcome", "unknown")]:
            with self.subTest(field=field):
                events = [dict(event) for event in self.deliveries]
                events[2][field] = value
                with self.assertRaises(ValueError):
                    reconcile(self.decisions, events, self.feed)

    def test_ambiguous_exposure_order_is_rejected(self):
        events = trace("same-minute")["exposures"]
        events[-1]["sequence"] = events[0]["sequence"]
        with self.assertRaisesRegex(ValueError, "Duplicate exposure order"):
            self.reach(events)
        del events[-1]["sequence"]
        with self.assertRaisesRegex(ValueError, "Every exposure"):
            self.reach(events)

    def test_late_correction_is_excluded(self):
        events = trace("preview")["exposures"]
        events[2]["minute"] = self.feed["cutoff_minute"] + 1
        self.assertEqual(self.reach(events)["percent"], 0)
