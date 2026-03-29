---
id: CHG-20260305-non-code-format-selection-standard
status: accepted
owner: unassigned
date: 2026-03-05
summary: Tightened non-code format selection policy for `.txt`, `.log`, and `.jsonl`.
links:
  spec:
  decision:
ssot_refs: []
---

# Non-Code Format Selection Standard Tightening

---

## Summary

- Tightened non-code format selection policy for `.txt`, `.log`, and `.jsonl`.
- Added explicit path/usage constraints so plain text is no longer a generic default.
- Updated doctor format guidance to explain violations and migration steps for text-like files.
- Updated SSOT format selection docs and quick reference with strict text/runtime rules.

---

## Why

- Rationale is captured in Summary and Spec Delta.

---

## Impacted Modules

- [packages/di-effect-tooling/src/di_effect_tooling/format/policy.py](../../../../packages/di-effect-tooling/src/di_effect_tooling/format/policy.py)
- [packages/di-effect-cli/src/di_effect_cli/doctor/commands/format.py](../../../../packages/di-effect-cli/src/di_effect_cli/doctor/commands/format.py)
- `docs/ssot/guides/reference/format-selection-guide.md`
- `docs/ssot/guides/reference/01_QUICK_REFERENCE/10_FORMAT_SELECTION.md`
- [tests/unit/di_effect_tooling/test_format_selection.py](../../../../tests/unit/di_effect_tooling/test_format_selection.py)
- [tests/unit/di_effect_cli/test_doctor_format_command.py](../../../../tests/unit/di_effect_cli/test_doctor_format_command.py)

---

## Spec Delta

- `.txt` is now constrained to explicit contracts (requirements manifests, snapshot fixtures,
  approved exceptions, and runtime evidence under `var/`).

- `.log` and `.jsonl` are now runtime-only formats under `var/`.
- Ad-hoc prose/config `.txt` is disallowed; use `.md` for prose and `.toml` for config.

---

## Risks

- Local workflows that create text artifacts outside `var/` may now fail policy checks.
- Teams may need to rename prior ad-hoc text files to `.md` or structured formats.

---

## Validation

- Validation commands:

```bash
pytest -q --no-cov tests/unit/di_effect_tooling/test_format_selection.py \
  tests/unit/di_effect_cli/test_doctor_format_command.py
python -m scripts.checks.check_format_selection
```

---

## Rollback

- Revert corresponding implementation commit(s), then rerun validation.

---

## Migration Notes

- For ad-hoc notes in repository paths, migrate to Markdown.
- For plain-text config drafts, migrate to TOML.
- For machine event streams, prefer `.jsonl` under `var/`.

---

## Evidence

- Validation evidence is tracked via the commands listed in `Validation` and CI artifacts.
