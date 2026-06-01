# Design

## Decision

Treat this as a push-gate proof repair, not a second CLI migration. The existing bounded Cyclopts
pilot remains intact; the repair narrows to the pydoclint compatibility boundary and the stale unit
test expectations exposed by pre-push.

## Reuse

- Reuse `di_effect_tooling.python.pydoclint.runner` as the only compatibility boundary.
- Reuse the existing pydoclint wrapper tests instead of adding a second wrapper surface.
- Reuse the existing runtime-readiness capability because the defect sits under the Cyclopts pilot's
  Python quality tooling impact.

## Boundaries

- The adapter may patch `docstring_parser.common.Docstring` inside the pydoclint subprocess only.
- The adapter must verify behavior, not just attribute presence, before deciding no patch is needed.
- The root command plane and Cyclopts pilot list do not change.
- Local environment synchronization remains an operator step before push when dependency locks add
  new packages; it is not modeled as a new CLI framework behavior.
