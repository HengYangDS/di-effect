# Proposal: Speed up import boundary runtime

______________________________________________________________________

## Why

`check_import_boundary_contracts.py` remained one of the slowest static policy steps after the
previous proof-lane runtime hardening. In `run_policy --mode fast --changed-only`, the parent lane
already resolved a precise changed-file scope, but the import-boundary check still rescanned every
configured Python root. In `run_policy --mode full`, the check also parsed the same file set twice
before it could report both internal-boundary and source-scope findings.

That made the step slower than the invariant required. The proof lane needs the same behavior with a
smaller runtime: changed-only runs should honor the shared manifest contract, and full runs should
reuse safe repo-backed discovery plus single-pass parsing without narrowing scope.

______________________________________________________________________

## What Changes

In scope:

- make `check_import_boundary_contracts.py` honor `DI_EFFECT_CHANGED_FILES_MANIFEST` when the
  policy runtime materializes changed scope
- keep full import-boundary scans repo-wide while allowing safe repo-backed file discovery and one
  AST read pass per file
- add regression tests for manifest-scoped behavior and the single-pass main execution path

Out of scope:

- redefining import-boundary policy rules, source-scope ownership, or allowed package contracts
- introducing a separate policy-step wiring dialect just for import-boundary changed-only execution

______________________________________________________________________

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-lane-execution`: change=import-boundary proof steps consume the shared changed-files
  manifest in changed-only lanes and may reuse safe repo-backed discovery plus single-pass parsing
  in full lanes without narrowing repo-wide proof scope; facet:lifecycle=validation,runtime;
  facet:surface=cli; facet:execution=host; facet:consumer=human,agent; facet:authority=repo-local

______________________________________________________________________

## Impact

- Affected code/tests:

  - [scripts/checks/check_import_boundary_contracts.py](../../../../scripts/checks/check_import_boundary_contracts.py)
  - [tests/unit/scripts/test_check_import_boundary_contracts.py](../../../../tests/unit/scripts/test_check_import_boundary_contracts.py)
  - `openspec/changes/speed-up-import-boundary-runtime/`

- Interfaces, migrations, or operational risks:

  - manifest-scoped execution must remain opt-in through the existing policy runtime contract and
    must not narrow standalone or full-mode scans by default
