# branch-witness

Find the answers that take a respondent to each survey question. Identify unreachable follow-ups, rules hidden by earlier matches and routes that never finish. Generate the smallest set of completed fictional responses covering the questions or routing rules available on successful paths.

Install with **npx skills add pulsarier/branch-witness --skill branch-witness** or extract the release folder into your agent's skills directory.

Ask your agent to use branch-witness on a redacted questionnaire, check the rule order and show a fictional answer sequence for every branch. Review how prose was translated into conditions before acting on the findings.

## Try the samples

From this folder use Python 3.11+ and the standard library.

    python scripts/check.py examples/feedback.json
    python scripts/check.py examples/feedback.json --coverage rules
    python scripts/check.py examples/employment.json
    python -m unittest -v

| Survey | Expected result |
| --- | --- |
| [Feedback](examples/feedback.json) | Five completed paths. Two respondents cover four questions. Three cover all six routing rules. |
| [Employment](examples/employment.json) | Only employed respondents see work. Its first rule requires unemployed status, making job_search unreachable. |
| [Priority](examples/priority.json) | The unconditional rule wins even when member is yes. Move it last to reach benefits. |
| [Broken](examples/broken.json) | Choosing repeat then back revisits start. Choosing skip has no route. Orphan has no incoming link. |
| [Parallel rules](examples/parallel.json) | Both color choices lead to size. One person covers both questions. Two exercise all four rules. |

For feedback try used=yes, rating=bad, details=yes and a second respondent with used=no, reason=no. Add used=yes, rating=good to exercise the remaining routing rule.

## Encode a survey

Use a JSON object with start and questions. Each question ID maps to a choices array of distinct nonempty strings and an ordered rules array. Use unique JSON keys and quote yes and no as strings.

    {
      "start": "used",
      "questions": {
        "used": {
          "choices": ["yes", "no"],
          "rules": [
            {"when": {"used": "yes"}, "to": "review"},
            {"when": {}, "to": "END"}
          ]
        },
        "review": {
          "choices": ["good", "bad"],
          "rules": [{"when": {}, "to": "END"}]
        }
      }
    }

All conditions in when must match. Unanswered questions fail equality checks. The first match wins. Empty conditions always match. END is reserved for completion. Use separate ordered rules for alternative conditions. Each question receives one answer. A revisit ends exploration of that path as a loop.

## Read the report

Rule IDs use the question ID and a one-based rule number. The checker walks all answer sequences until completion, a repeated question or a missing route. It then uses dynamic programming over coverage sets to minimize respondent count. Each distinct coverage set needs only one representative.

- unreachable lists questions no path visits. never_matched includes rules inside unreachable questions.
- shadowed gives one matching example and the earlier winner for each rule that matches but never wins.
- incomplete_only lists questions or winning rules reached exclusively on failing paths.
- completed counts successful answer sequences. respondents gives one minimum set covering the selected targets on those paths. Different answer choices taking the same rule can share a representative.
- failures shows the actual answers, selected rules and stopping question for each broken route.

Exit 0 means no modeled issues, 1 means findings and 2 means invalid input or a search limit. Both traversal and coverage search can grow exponentially. The checker stops above 50,000 traversal states or 50,000 distinct coverage sets. Use small surveys. Split larger forms only when you can preserve incoming answer conditions. Randomization, multiple selections, external state and answer revisions require separate review.

MIT license
