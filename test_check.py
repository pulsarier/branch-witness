import json
import subprocess
import sys
import unittest
from pathlib import Path
from scripts.check import audit

root = Path(__file__).resolve().parent


def sample(name):
    return json.loads((root / "examples" / (name + ".json")).read_text())


class SurveyTests(unittest.TestCase):
    def test_cli(self):
        for name, code in dict(feedback=0, employment=1, priority=1, broken=1, parallel=0).items():
            result = subprocess.run([sys.executable, root / "scripts/check.py",
                                     root / "examples" / (name + ".json")], capture_output=True)
            self.assertEqual(result.returncode, code, result.stderr)
            self.assertEqual(json.loads(result.stdout), audit(sample(name)))

    def test_feedback(self):
        result = audit(sample("feedback"))
        self.assertEqual(result["completed"], 5)
        self.assertEqual(len(result["respondents"]), 2)
        self.assertEqual(len(result["covered"]), 4)
        self.assertEqual(len(audit(sample("feedback"), "rules")["respondents"]), 3)

    def test_contradiction(self):
        result = audit(sample("employment"))
        self.assertEqual(result["unreachable"], ["job_search"])
        self.assertIn("work#1", result["never_matched"])
        self.assertFalse(result["shadowed"])

    def test_priority(self):
        result = audit(sample("priority"))
        self.assertEqual(result["shadowed"]["member#2"],
                         dict(winner="member#1", answers={"member":"yes"}))

    def test_repair(self):
        data = sample("priority")
        data["questions"]["member"]["rules"].reverse()
        result = audit(data)
        self.assertFalse(result["shadowed"])
        self.assertFalse(result["unreachable"])

    def test_loop(self):
        result = audit(sample("broken"))
        self.assertEqual(result["incomplete_only"], ["follow"])
        self.assertEqual(result["unreachable"], ["orphan"])
        self.assertCountEqual([p["outcome"] for p in result["failures"]], ["loop","no_match"])

    def test_parallel(self):
        self.assertEqual(len(audit(sample("parallel"))["respondents"]), 1)
        self.assertEqual(len(audit(sample("parallel"), "rules")["respondents"]), 2)

    def test_skipped_answer(self):
        data = sample("feedback")
        data["questions"]["reason"]["rules"].insert(0, dict(when={"rating":"good"}, to="END"))
        self.assertIn("reason#1", audit(data)["never_matched"])

    def test_bad_destination(self):
        data = sample("priority")
        data["questions"]["member"]["rules"][0]["to"] = "absent"
        with self.assertRaises(ValueError):
            audit(data)

    def test_replay(self):
        for name in ("feedback", "employment", "priority", "broken", "parallel"):
            data = sample(name)
            for mode in ("questions", "rules"):
                result = audit(data, mode)
                for row in result["respondents"]:
                    current = data["start"]
                    answers = {}
                    for rid in row["rules"]:
                        question = data["questions"][current]
                        answers[current] = row["answers"][current]
                        for i, rule in enumerate(question["rules"], 1):
                            if rule["when"].items() <= answers.items():
                                self.assertEqual(rid, f"{current}#{i}")
                                current = rule["to"]
                                break
                    self.assertEqual(current, "END")

