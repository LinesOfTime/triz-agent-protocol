"""Prepare anonymous paired answers or measure agreement of two reviewers."""
import argparse
import json
import secrets
from pathlib import Path


CRITERIA = ("evidence", "constraints", "next_step")


def read(path):
    return Path(path).read_text(encoding="utf-8")


def save(path, data):
    with path.open("x", encoding="utf-8") as stream:
        json.dump(data, stream, ensure_ascii=False, indent=2)
        stream.write("\n")


def prepare(suite, answers, output):
    key, forms = {}, {}
    for case in json.loads(read(suite))["cases"]:
        name = case["id"]
        if not name or Path(name).name != name or name in key:
            raise ValueError("invalid or duplicate case ID")
        order = ["baseline", "protocol"]
        secrets.SystemRandom().shuffle(order)
        key[name] = dict(zip("AB", order))
        forms[name] = {}
        for label, condition in key[name].items():
            answer = read(answers / condition / (name + ".md")).strip()
            if not answer:
                raise ValueError(f"empty answer for {name}")
            forms[name][label] = dict(answer=answer, **dict.fromkeys(CRITERIA))
    if not forms:
        raise ValueError("empty suite")
    output.mkdir(parents=True, exist_ok=False)
    save(output / "private-key.json", key)
    save(output / "review.json", forms)


def agreement(template, first, second):
    if not template or any(set(form) != set(template) for form in (first, second)):
        raise ValueError("case sets differ or are empty")
    differences = []
    for name in template:
        for form in (template, first, second):
            if set(form[name]) != {"A", "B"}:
                raise ValueError("both anonymous answers are required")
        for label in "AB":
            a, b = first[name][label], second[name][label]
            for entry in (a, b):
                if entry["answer"] != template[name][label]["answer"]:
                    raise ValueError("answer changed")
                for field in CRITERIA:
                    value = entry.get(field)
                    if type(value) is not int or value not in (0, 1):
                        raise ValueError(f"expected 0 or 1 for {name}/{label}/{field}")
            for field in CRITERIA:
                if a[field] != b[field]:
                    differences.append([name, label, field])
    total = len(template) * 2 * len(CRITERIA)
    return {"ratings": total, "agreement": 1 - len(differences) / total,
            "disagreements": differences}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    for command, fields in (("prepare", ["suite", "answers", "output"]),
                            ("compare", ["template", "first", "second"])):
        sub = commands.add_parser(command)
        for field in fields:
            sub.add_argument(field, type=Path)
    args = parser.parse_args()
    if args.action == "prepare":
        prepare(args.suite, args.answers, args.output)
    else:
        result = agreement(*(json.loads(read(path)) for path in
                             (args.template, args.first, args.second)))
        print(json.dumps(result, indent=2))
