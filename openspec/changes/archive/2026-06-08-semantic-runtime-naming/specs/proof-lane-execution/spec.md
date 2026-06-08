## MODIFIED Requirements

### Requirement: Pre-commit Uses a Safe File-Scoped Fast Path

The repository pre-commit hook MUST prefer explicit file-scoped execution only when staged files do
not overlap unstaged working-tree edits, MUST narrow autofix-only retries to the auto-fixed file
set, and MUST default ordinary local commit traffic to a tracked fast-lane config with
host-preferred execution while preserving the canonical full config and Docker fallback for heavy
enforcement. When that fast-lane config is selected, the hook MUST keep hook-applied modification
detection scoped to the resolved file set instead of probing the entire repository diff surface, and
active proof-lane specifications MUST avoid ambiguous retired short codes when naming Ruff rule
families.

#### Scenario: Ruff quality policy enables modern and specialized families

- GIVEN the governed Python Ruff scope has no remaining findings for the selected modern and
  specialized families
- WHEN the canonical Ruff lint rule set is maintained
- THEN `ANN`, `ASYNC`, `EXE`, `flake8-future-annotations`, `LOG`, `PTH`, `SLOT`, `AIR`, `CPY`, `DJ`,
  `FAST`, `ICN`, `INT`, `NPY`, `PD`, `FIX`, `TD`, and `YTT` MUST be enabled for the governed Python
  Ruff scope
- AND existing findings from those families MUST be fixed rather than hidden by per-file ignores
