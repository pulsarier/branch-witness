"""Offline exhaustive audit of finite, single-choice surveys."""
import argparse
import json
from pathlib import Path

LIMIT = 50000


def names(items):
    return (isinstance(items, list) and bool(items)
            and all(isinstance(x, str) and x.strip() for x in items)
            and len(set(items)) == len(items))


def validate(data):
    if not isinstance(data, dict) or set(data) != {"start", "questions"}:
        raise ValueError("Expected start and questions")
    questions = data["questions"]
    if not isinstance(questions, dict) or not names(list(questions)) or "END" in questions:
        raise ValueError("Invalid question IDs")
    if data["start"] not in questions:
        raise ValueError("Unknown start")
    for key, item in questions.items():
        if set(item) != {"choices", "rules"} or not names(item["choices"]) or not isinstance(item["rules"], list):
            raise ValueError(f"Invalid question {key}")
        for rule in item["rules"]:
            if set(rule) != {"when", "to"} or not isinstance(rule["when"], dict):
                raise ValueError(f"Invalid rule at {key}")
            if rule["to"] != "END" and rule["to"] not in questions:
                raise ValueError(f"Unknown destination at {key}")
            for source, value in rule["when"].items():
                if source not in questions or value not in questions[source]["choices"]:
                    raise ValueError(f"Unknown condition at {key}")
    return questions


def minimum(paths, field):
    best = {frozenset(): []}
    unique = set()
    for index, row in enumerate(paths):
        if row["outcome"] != "END":
            continue
        covered = frozenset(row[field])
        if covered in unique:
            continue
        unique.add(covered)
        for old, selected in list(best.items()):
            union = old | covered
            if union not in best or len(best[union]) > len(selected) + 1:
                best[union] = selected + [index]
            if len(best) > LIMIT:
                raise ValueError("Coverage search limit exceeded")
    return best[max(best, key=len)]


def audit(data, coverage="questions"):
    questions = validate(data)
    if coverage not in ("rules", "questions"):
        raise ValueError("Invalid coverage")
    paths = []
    matched = {}
    taken = set()
    visited = set()
    pending = [(data["start"], {}, [])]
    count = 0
    while pending:
        current, answers, route = pending.pop()
        count += 1
        if count > LIMIT:
            raise ValueError("Traversal limit exceeded")
        if current == "END" or current in answers:
            paths.append(dict(questions=list(answers), answers=answers, rules=route,
                              outcome="END" if current == "END" else "loop", stop=current))
            continue
        visited.add(current)
        item = questions[current]
        for choice in reversed(item["choices"]):
            updated = dict(answers)
            updated[current] = choice
            matches = []
            for i, rule in enumerate(item["rules"], 1):
                if all(updated.get(k) == v for k, v in rule["when"].items()):
                    matches.append((f"{current}#{i}", rule["to"]))
            if not matches:
                paths.append(dict(questions=list(updated), answers=updated, rules=route,
                                  outcome="no_match", stop=current))
                continue
            winner, target = matches[0]
            for rid, _ in matches:
                matched.setdefault(rid, dict(winner=winner, answers=updated))
            taken.add(winner)
            pending.append((target, updated, route + [winner]))
    all_rules = {f"{q}#{i}" for q in questions for i in range(1, len(questions[q]["rules"])+1)}
    selected = minimum(paths, coverage)
    covered = {entry for index in selected for entry in paths[index][coverage]}
    return dict(unreachable=sorted(set(questions) - visited),
                never_matched=sorted(all_rules - matched.keys()),
                shadowed={k: matched[k] for k in sorted(matched.keys() - taken)},
                coverage=coverage, covered=sorted(covered),
                incomplete_only=sorted((visited if coverage == "questions" else taken) - covered),
                respondents=[paths[i] for i in selected],
                failures=[p for p in paths if p["outcome"] != "END"],
                completed=sum(p["outcome"] == "END" for p in paths))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("survey", type=Path)
    parser.add_argument("--coverage", choices=["questions", "rules"], default="questions")
    args = parser.parse_args()
    try:
        report = audit(json.loads(args.survey.read_text(encoding="utf-8-sig")), args.coverage)
    except (ValueError, TypeError, KeyError, OSError) as exc:
        parser.error(str(exc))
    print(json.dumps(report, indent=2))
    raise SystemExit(int(any(report[k] for k in ("unreachable", "never_matched", "shadowed", "failures"))))

