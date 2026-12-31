import json
import tempfile
import unittest
from pathlib import Path

from scripts.score_pilot import score
from triz_protocol.experiment import prepare_experiment


class PilotTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        self.packet = root / "packet"
        self.raw = root / "raw"
        self.output = root / "output"
        repo = Path(__file__).resolve().parents[1]
        self.suite = repo / "benchmarks/suite-v1/suite.json"
        prepare_experiment(self.suite, self.packet, repo / "skills/triz-problem-solving",
                           pair_id="test", model="fixture", model_version="1", decoding="test")
        for condition in ("baseline", "protocol"):
            manifest = self.packet / condition / "run.json"
            run = json.loads(manifest.read_bytes())
            run["simulation"] = True
            manifest.write_text(json.dumps(run), encoding="utf-8")
            folder = self.raw / condition
            folder.mkdir(parents=True)
            for case in json.loads(self.suite.read_bytes())["cases"]:
                response = dict(case_id=case["id"], answer="Тест", discovered_items=[],
                                preserved_invariants=[], unsupported_claims=[], violated_invariants=[])
                self.last = folder / (case["id"] + ".json")
                self.last.write_text(json.dumps(response), encoding="utf-8")

    def test_complete(self):
        score(self.suite, self.packet, self.raw, self.output)
        report = json.loads((self.output / "comparison.json").read_bytes())
        self.assertTrue(report["simulation"])
        self.assertEqual(report["case_count"], 4)
        self.assertEqual(len(json.loads((self.output / "response-hashes.json").read_bytes())), 8)
        self.assertTrue((self.output / "review/review.json").is_file())
        with self.assertRaises(FileExistsError):
            score(self.suite, self.packet, self.raw, self.output)

    def test_incomplete(self):
        self.last.unlink()
        with self.assertRaises(FileNotFoundError):
            score(self.suite, self.packet, self.raw, self.output)
        self.assertFalse(self.output.exists())

    def test_changed_suite(self):
        changed = self.packet.parent / "changed.json"
        changed.write_bytes(self.suite.read_bytes() + b" ")
        with self.assertRaisesRegex(ValueError, "suite changed"):
            score(changed, self.packet, self.raw, self.output)
        self.assertFalse(self.output.exists())
