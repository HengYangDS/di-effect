# Proposal: Speed up compat import runtime

______________________________________________________________________

## Why

`check_compat_imports.py` is still one of the slowest full-mode proof steps after the import-boundary
and py36 rounds. Its semantics are stable, but the execution plan still pays for unnecessary work:
it parses files that cannot possibly match the compat policy, walks the same syntax tree multiple
times for related checks, and resolves inline `python -c` payloads even when the outer file does
not contain a `-c` command marker.

Those costs do not increase proof coverage. The invariant is still the same repo-wide compat-import
surface with the same violation set. This round targets structural waste inside the checker, not
scope reduction.

______________________________________________________________________

## What Changes

In scope:

- short-circuit files whose source text lacks compat-policy tokens before AST parsing
- collect import aliases and attribute candidates in one main AST walk, then evaluate alias-based
  attribute violations without rewalking the full tree
- skip inline `python -c` payload discovery unless the source text can contain `-c`
- add regression coverage for the parse short-circuit and single-walk contract

Out of scope:

- changing the compat-import scan roots
- relaxing or redefining compat-import policy violations
- introducing a parallel worker model for this checker

______________________________________________________________________

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-lane-execution`: change=the full proof lane may accelerate `check_compat_imports.py`
  through hint-gated parsing, consolidated AST analysis, and gated inline-payload resolution as
  long as repo-wide compat-import scope and findings remain unchanged; facet:lifecycle=validation,
  runtime; facet:surface=cli; facet:execution=host; facet:consumer=human,agent;
  facet:authority=repo-local

______________________________________________________________________

## Impact

- Affected code/tests:

  - [scripts/checks/check_compat_imports.py](../../../../scripts/checks/check_compat_imports.py)
  - [tests/unit/scripts/test_check_compat_imports.py](../../../../tests/unit/scripts/test_check_compat_imports.py)
  - `openspec/changes/speed-up-compat-import-runtime/`

- Interfaces, migrations, or operational risks:

  - compat-policy text hints must remain derived from policy constants so short-circuiting cannot
    miss valid violations
