import copy
import json
import tempfile
import unittest
from pathlib import Path

from scripts.blind_review import CRITERIA, agreement, prepare


class BlindReviewTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        suite = root / "suite.json"
        suite.write_text('{"cases":[{"id":"test"}]}', encoding="utf-8")
        for condition, text in (("baseline", "Один"), ("protocol", "Два")):
            (root / condition).mkdir()
            (root / condition / "test.md").write_text(text, encoding="utf-8")
        output = root / "review"
        prepare(suite, root, output)
        self.key = json.loads((output / "private-key.json").read_text(encoding="utf-8"))
        self.form = json.loads((output / "review.json").read_text(encoding="utf-8"))
        self.rated = copy.deepcopy(self.form)
        for item in self.rated["test"].values():
            item.update(dict.fromkeys(CRITERIA, 1))

    def test_key_separate_and_reversible(self):
        for condition in ("baseline", "protocol"):
            self.assertNotIn(condition, json.dumps(self.form))
        recovered = {condition: self.form["test"][label]["answer"]
                     for label, condition in self.key["test"].items()}
        self.assertEqual(recovered, {"baseline": "Один", "protocol": "Два"})

    def test_disagreement(self):
        other = copy.deepcopy(self.rated)
        other["test"]["B"]["constraints"] = 0
        result = agreement(self.form, self.rated, other)
        self.assertAlmostEqual(result["agreement"], 5 / 6)
        self.assertEqual(result["disagreements"], [["test", "B", "constraints"]])

    def test_reject_incomplete_or_changed_forms(self):
        for field, value in (("answer", "edited"), ("next_step", None),
                             ("constraints", True), ("evidence", 2)):
            other = copy.deepcopy(self.rated)
            other["test"]["A"][field] = value
            with self.assertRaises(ValueError):
                agreement(self.form, self.rated, other)
