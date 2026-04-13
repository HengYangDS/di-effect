# Delta for proof-baseline

______________________________________________________________________

## ADDED Requirements

### Requirement: Module Layout Proof Gate Hardens Touched Namespace Families

The module-layout proof gate MUST expand touched governed library namespace families and fail
sibling prefix-family layouts instead of letting partial edits continue one file at a time.

#### Scenario: targeted scan touches one file in a governed namespace family

- GIVEN a changed-only or explicit-target module-layout scan includes one file from a governed
  library namespace family that the module-layout policy recognizes
- WHEN the proof gate resolves the effective target set
- THEN the gate MUST expand the scope to the full touched family before evaluation
- AND the gate MUST emit one failure explaining that the concept must move to `<concept>/` with a
  boundary-only `__init__.py`

#### Scenario: untouched historical family stays outside the targeted ratchet

- GIVEN the repository still contains a historical governed namespace family that is not part of the
  current changed or explicit target set
- WHEN the proof lane runs in targeted scope
- THEN the gate MUST not fail unrelated untouched families
- AND the ratchet MUST activate as soon as any file from that family enters the targeted scope
