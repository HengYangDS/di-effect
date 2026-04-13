# Proposal: Speed up py36 runtime

______________________________________________________________________

## Why

`check_py36_compat.py` is currently the slowest step in the full proof lane. The previous runtime
rounds already fixed changed-scope propagation and several repo-structure hotspots, but the py36
check still paid avoidable per-file work: it parsed each file twice in Python 3.8+ environments and
walked the same syntax tree repeatedly to answer closely related compatibility questions.

That cost does not buy extra proof coverage. The proof invariant is still repo-wide validation of
Python 3.6 syntax and annotation compatibility. The optimization target is the execution plan: keep
the same scope and findings while collapsing redundant parsing and redundant AST traversal.

______________________________________________________________________

## What Changes

In scope:

- parse each Python file at most once with Python 3.6 syntax rules when the host runtime supports
  `feature_version`
- derive future-annotations, PEP 604, PEP 585, and runtime generic compatibility findings from one
  import-context pass plus one annotation pass
- keep full-scan file discovery semantics unchanged while adding regression coverage for the new
  parse contract

Out of scope:

- changing which roots belong to the py36 compatibility surface
- redefining the py36 policy itself or relaxing any compatibility findings

______________________________________________________________________

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-lane-execution`: change=the full proof lane may accelerate `check_py36_compat.py` through a
  single Python 3.6 parse and consolidated AST analysis as long as repo-wide compatibility scope and
  findings remain unchanged; facet:lifecycle=validation,runtime; facet:surface=cli;
  facet:execution=host; facet:consumer=human,agent; facet:authority=repo-local

______________________________________________________________________

## Impact

- Affected code/tests:

  - [scripts/checks/check_py36_compat.py](../../../../scripts/checks/check_py36_compat.py)
  - [tests/unit/scripts/test_check_py36_compat.py](../../../../tests/unit/scripts/test_check_py36_compat.py)
  - `openspec/changes/speed-up-py36-runtime/`

- Interfaces, migrations, or operational risks:

  - hosts older than Python 3.8 must retain the current fallback parse semantics when
    `feature_version` is unavailable
