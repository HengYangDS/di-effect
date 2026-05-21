# Design: Add Skill Eval Runner

---

## Context

`skill-scan` catches structural eval-contract drift. That is useful for gates, but it does not give
a case-level proof artifact that can be inspected independently during closeout. The missing layer
is a deterministic static runner that reports eval contract health without pretending to execute LLM
behavior.

---

## Decisions

- Keep `skill-eval` under `repo opportunity` so skill opportunity discovery, eval contracts, and
  task projection stay in one local artifact family.
- Move eval-contract structural validation into `skill_eval_contract.py` and case-level static
  reporting into `skill_eval_report.py`; `skill_scan.py` reuses the contract module instead of
  owning a second copy.
- Treat command validation as command-plane resolution, not execution. A `validation_commands` entry
  passes only when it starts with `di-effect` or `./di-effect` and resolves to a registered command
  prefix.
- Keep artifact freshness and gate failure separate: `--check` validates artifact drift, while
  `--fail-on-findings` turns failing eval findings into a non-zero exit.
- Keep the report shape simple: summary, case results, and findings.

---

## Alternatives Considered

- Execute closure validation commands from the runner. Rejected because eval contracts can name
  broad checks; execution belongs to explicit validation lanes.
- Add a separate `skills eval` top-level command. Rejected because the existing skill portfolio
  automation lives under `repo opportunity`.
- Leave eval reporting as Markdown guidance only. Rejected because the user-facing closeout needs a
  machine-checkable artifact.

---

## Validation

- Unit tests cover clean eval reports, static failures, artifact path defaults, and command-plane
  registration.
- `di-effect repo opportunity skill-eval --check --fail-on-findings` verifies current eval report
  freshness and fails closeout when failing cases remain.
- Existing `skill-scan`, activation, backend, docs, OpenSpec, and layout gates cover the integrated
  portfolio.
