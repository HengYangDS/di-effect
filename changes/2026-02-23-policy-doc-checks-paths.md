# Scope SSOT Doc Checks to Changed Paths

## Date

2026-02-23

---

## Summary

- Added path-aware SSOT doc checks using shared markdown path expansion.
- Policy now passes changed SSOT markdown paths to doc checks to reduce runtime.
- Doc anchor scan avoids Path.is_relative_to for older Python compatibility.

---

## Impacted Modules

- `scripts/_shared/_markdown_paths.py`
- `scripts/run/run_policy.py`
- `scripts/checks/check_doc_anchors.py`
- `scripts/checks/check_doc_registry.py`
- `scripts/checks/check_doc_naming.py`
- `scripts/checks/check_superseded_adr_refs.py`
- `scripts/checks/check_mermaid_label_len.py`
- `scripts/checks/check_no_cjk.py`
- `scripts/checks/check_ssot_metadata.py`
- `scripts/checks/check_version_history.py`
- `scripts/checks/check_doc_modules.py`

---

## Spec Delta

- None.

---

## Risks

- Changed-only policy runs now scope SSOT doc checks to changed markdown files; full policy still
  scans all docs.

---

## Validation

- Not run (not requested).

---

## Migration Notes

None.
