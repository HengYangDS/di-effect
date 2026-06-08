# Proposal: ci-quality-json-boundary-test-helper-20260608

## Summary

Repair a strict policy text-boundary finding in the examples notebook catalog test by routing JSON
document parsing through the shared test JSON helper.

---

## Why

The policy text-boundary proof rejects direct `json.loads(path.read_text(...))` parsing in tests.
`tests/integration/examples/test_examples_index.py` still parsed notebook JSON directly, so the
changed-scope policy lane failed even though the boolean call-site cleanup itself was complete.

---

## What Changes

- Replace the direct notebook JSON parse with `tests._json.load_json_document_file`.
- Keep notebook catalog behavior unchanged.
- Add the proof-lane scenario that binds examples notebook catalog tests to the canonical test JSON
  boundary helper.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-lane-execution`: subject=json-boundary-test-helper; reuse=extend; change=examples notebook
  catalog tests parse JSON through canonical test helpers so text-boundary proof can block direct
  `json.loads(path.read_text(...))` residue; facet:lifecycle=validation; facet:surface=cli;
  facet:authority=repo-local

---

## Non-Goals

- Changing notebook catalog semantics.
- Expanding JSON boundary helper APIs.
- Relaxing the text-boundary policy.
