# Design: control-plane-jsonl-fixture-boundary

---

## Boundary

This change is a test-boundary repair. The control-plane completion-claim runtime continues to read
Chronicle evidence through existing production paths, and the task convergence contract does not
gain new fields or readiness states.

The fixture writer uses `tests._json.write_jsonl_documents_file` so synthetic Chronicle rows are
rendered through the same canonical JSONL/text helper family as other test fixtures.

---

## Non-Goals

- Do not change Chronicle runtime serialization.
- Do not change completion-claim readiness rules.
- Do not add a second JSONL helper layer around `tests._json`.
