---
id: CHG-20260301-policy-lint-coverage
status: accepted
owner: unassigned
date: 2026-03-01
summary: Expand RUN-01 defaults so `full`/`scheduled` modes run repo-wide doc/code lint and mypy.
links:
  spec:
  decision:
ssot_refs: []
---

# Policy Lint Coverage Expansion

---

## Summary

- Expand RUN-01 defaults so `full`/`scheduled` modes run repo-wide doc/code lint and mypy.
- Include `docs/ssot` in markdownlint scope and default mdformat runs.
- Add `--exclude-ssot` to opt out of SSOT formatting.

---

## Why

- Rationale is captured in Summary and Spec Delta.

---

## Impacted Modules

- [.config/lint/markdown/.markdownlint-cli2.yaml](../../../../.config/lint/markdown/.markdownlint-cli2.yaml)
- [scripts/run/run_policy.py](../../../../scripts/run/run_policy.py)
- [scripts/run/run_markdown_format.py](../../../../scripts/run/run_markdown_format.py)
- `docs/ssot/guides/reference/runbooks/02_POLICY_GATES.md`

---

## Spec Delta

- RUN-01 full mode is repo-wide by default; changed-only is reserved for fast/local modes.
- Markdown formatting defaults include SSOT unless `--exclude-ssot` is set.

---

## Risks

- Full policy runs are slower; use fast/local modes when iterating.

---

## Validation

- `python -m scripts.run.run_policy --mode full --list`
- `python -m scripts.checks.check_markdown_lint`

---

## Rollback

- Revert corresponding implementation commit(s), then rerun validation.

---

## Migration Notes

- Update any automation expecting changed-only docs/mypy in full mode.
- Use `--exclude-ssot` or `--docs-changed-only` if needed for local iteration.

---

## Evidence

- Validation evidence is tracked via the commands listed in `Validation` and CI artifacts.
