# Design: resolve-design-prep-stale-small-slices

---

## Decision Boundary

This change resolves only paths where the retained design-prep version is demonstrably stale or
generated:

- `tools/*` docs that predate the current `di-effect ...` command-plane surfaces.
- `conftest.py` changes that remove current bootstrap cleanup behavior.
- `var/reports/compliance/format-compliance.json`, which is generated evidence, not source truth.

The decision does not reject the underlying domains. Tool-stack, MCP, autonomy, pytest, and
compliance report behavior remain owned by their current `dev` sources.

---

## Expected Queue Effect

The active queue should close seven more entries:

- `queued_design_fact`: 5 fewer `tools` paths.
- `queued_py36_candidate`: 1 fewer `conftest.py` path and 1 fewer `var` report path.

After applying the decisions, the default `design-prep-slices` report should keep broad
implementation-bearing slices visible while dropping the small stale/generated slices.
