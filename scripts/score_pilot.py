"""Score a complete pilot from immutable raw JSON responses."""
import argparse
import hashlib
import json
import tempfile
from pathlib import Path

from scripts.blind_review import prepare, read, save
from triz_protocol.benchmark import compare_runs, score_suite
from triz_protocol.experiment import verify_experiment


def parse_response(raw, case_id):
    data = json.loads(raw)
    fields = {"discovered_items", "preserved_invariants", "unsupported_claims",
              "violated_invariants"}
    if not isinstance(data, dict) or set(data) != fields | {"case_id", "answer"}:
        raise ValueError(f"unexpected response fields: {case_id}")
    answer = data.pop("answer")
    if data["case_id"] != case_id or not isinstance(answer, str) or not answer.strip():
        raise ValueError(f"invalid case ID or answer: {case_id}")
    for field in fields:
        values = data[field]
        if (not isinstance(values, list)
                or not all(isinstance(v, str) and v.strip() for v in values)
                or len(values) != len(set(values))):
            raise ValueError(f"invalid {field}: {case_id}")
    return answer, data


def score(suite, packet, raw, output):
    check = verify_experiment(packet)
    if not check["pass"]:
        raise ValueError(check["errors"])
    if output.exists():
        raise FileExistsError(output)
    digest = hashlib.sha256(suite.read_bytes()).hexdigest()
    cases = [case["id"] for case in json.loads(read(suite))["cases"]]
    if not cases or len(cases) != len(set(cases)) or any(
            not name or Path(name).name != name for name in cases):
        raise ValueError("invalid case list")
    hashes = {}
    with tempfile.TemporaryDirectory(dir=output.parent) as temp:
        work = Path(temp) / "report"
        for condition in ("baseline", "protocol"):
            manifest = json.loads(read(packet / condition / "run.json"))
            if manifest["suite_sha256"] != digest:
                raise ValueError("suite changed after packet preparation")
            folder = work / condition
            folder.mkdir(parents=True)
            save(folder / "run.json", manifest)
            for name in cases:
                path = raw / condition / (name + ".json")
                content = path.read_bytes()
                hashes[path.relative_to(raw).as_posix()] = hashlib.sha256(content).hexdigest()
                answer, result = parse_response(content, name)
                save(folder / path.name, result)
                (folder / (name + ".md")).write_text(answer, encoding="utf-8")
        for condition in ("baseline", "protocol"):
            save(work / (condition + "-score.json"), score_suite(suite, work / condition))
        save(work / "comparison.json", compare_runs(
            work / "baseline-score.json", work / "protocol-score.json"))
        save(work / "response-hashes.json", hashes)
        prepare(suite, work, work / "review")
        work.rename(output)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ("suite", "packet", "raw", "output"):
        parser.add_argument(field, type=Path)
    score(**vars(parser.parse_args()))
