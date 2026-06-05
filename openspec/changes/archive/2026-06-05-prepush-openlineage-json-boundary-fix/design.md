# Design: Pre-push OpenLineage JSON Boundary Fix

---

## Context

The live proof-lane contract already requires strict-push text-boundary repairs to use canonical
helpers instead of direct `json`, `Path.read_text`, `Path.open`, or best-effort bytes decoding.

## Decision

Use `tests._json.parse_json_mapping_text` because the captured OpenLineage payload is expected to be
a JSON object and the test asserts mapping keys.

## Alternatives Rejected

- Keep `json.loads`: rejected because the policy explicitly flags test JSON boundary parsing.
- Use production JSON loaders directly in the test: rejected because the repo already exposes
  test-facing helpers that wrap the canonical loaders.
