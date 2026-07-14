# Delta for proof-baseline

---

## MODIFIED Requirements

### Requirement: Strict Ruff Modernization Respects Python 3.12 Epoch

Strict Ruff modernization MUST enforce Python 3.12-safe improvements without carrying retired
runtime floor parser or annotation compatibility paths in active policy helpers.

#### Scenario: boolean positional advisory debt is tightened after cleanup

- GIVEN `FBT003` remains a Ruff advisory selector for governed Python sources
- WHEN a cleanup phase converts safe boolean positional call sites to explicit keyword arguments
- THEN the strict Ruff advisory budget MUST be recomputed from the resulting diagnostics
- AND the advisory budget MUST fail future `FBT003` regressions above the recomputed baseline
- AND aggregate rule and path-root budgets MUST be recomputed against the current branch head after
  rebasing instead of preserving stale pre-rebase totals
- AND injected callable boundaries that do not guarantee stable keyword parameter names MAY remain
  in the `FBT003` advisory baseline instead of being rewritten unsafely
- AND the cleanup MUST NOT introduce compatibility wrappers or boolean signature migrations that
  belong to the separate `FBT001` and `FBT002` debt classes
