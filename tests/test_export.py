import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from eindex.scoring import check_export, read_bundle
from eindex.workshop_example import DEMO


class ExportTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        for name in ("messages.jsonl", "invocations.jsonl", "feed.json"):
            path = self.folder / name
            path.write_text((DEMO / name).read_text().replace('"run_id": "vote_demo",', ''))
        self.manifest = self.folder / "manifest.json"
        self.manifest.write_text(json.dumps({"run_id": "vote_demo", "bundle_version": "1"}))

    def test_manifest_restores_identical_results_in_memory(self):
        before = {p: p.read_bytes() for p in self.folder.iterdir()}
        self.assertEqual(read_bundle(self.folder), read_bundle(DEMO))
        self.assertEqual(before, {p: p.read_bytes() for p in self.folder.iterdir()})

    def test_export_without_feed(self):
        (self.folder / "feed.json").unlink()
        result = check_export(self.folder)
        self.assertEqual(result["linked_messages"], 1)
        self.assertEqual(result["messages_without_invocation"], 2)
        self.assertEqual(result["run_id"], "vote_demo")

    def test_conflicts(self):
        for name in ("messages.jsonl", "invocations.jsonl", "feed.json"):
            with self.subTest(name=name):
                path = self.folder / name
                original = path.read_text()
                path.write_text((DEMO / name).read_text().replace("vote_demo", "another_run"))
                with self.assertRaisesRegex(ValueError, "conflicts with manifest"):
                    read_bundle(self.folder)
                path.write_text(original)

    def test_missing_or_invalid_manifest(self):
        self.manifest.unlink()
        with self.assertRaisesRegex(ValueError, "missing run_id"):
            check_export(self.folder)
        self.manifest.write_text('{"run_id": " "}')
        with self.assertRaisesRegex(ValueError, "nonempty run_id"):
            check_export(self.folder)

    def test_mismatched_author(self):
        path = self.folder / "invocations.jsonl"
        path.write_text(path.read_text().replace('"B"', '"C"'))
        with self.assertRaisesRegex(ValueError, "Invocation mismatch"):
            check_export(self.folder)
