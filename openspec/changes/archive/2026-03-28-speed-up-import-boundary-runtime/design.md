# Design: Speed up import boundary runtime

______________________________________________________________________

## Context

The previous proof-lane runtime round made changed-only scope materialization canonical, but the
import-boundary check still behaved like a standalone full-repo scanner. That left two avoidable
costs:

- changed-only policy runs still walked untouched boundary roots because the nested check did not
  consume the shared manifest contract
- full runs still paid duplicate parse cost because internal-boundary and source-scope findings were
  collected in separate passes

The invariant is unchanged: changed-only lanes must stay precise, and full lanes must stay repo-wide.
Only the execution plan should become smaller.

______________________________________________________________________

## Goals / Non-Goals

**Goals:**

- make the import-boundary check reuse the shared changed-files manifest contract in changed-only
  proof lanes
- preserve full-scan semantics while reducing duplicate file discovery and duplicate AST parsing
- keep the implementation inside existing repo-local runtime contracts instead of inventing a new
  step-level interface

**Non-Goals:**

- change which files are considered import-boundary scan roots
- add a second policy-step definition or a new environment contract just for this checker

______________________________________________________________________

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - `openspec new change <slug>`
  - `openspec status --change <slug> --json`
  - `openspec validate --changes`

- Repo-local extensions retained:

  - `scripts/checks/check_import_boundary_contracts.py`
  - `di_effect_tooling.git.commands.git_changed_files`
  - `di_effect_tooling.git.commands.git_ls_files`
  - `scripts.run.run_policy` changed-scope manifest contract

- Rejected parallel workflow:

  - a dedicated import-boundary `--changed-only` policy wiring path, because it would duplicate the
    existing manifest contract and create another per-step truth surface

______________________________________________________________________

## Decisions

- Decision: changed-only scope remains a shared runtime contract.
  The checker should read the existing manifest-backed contract instead of recomputing its own diff
  model when the policy runtime already resolved the file set.
- Decision: full-mode acceleration is valid only when scope is unchanged.
  Repo-backed file listing and single-pass parsing are acceptable because they reduce repeated work
  without removing any file that belongs to the configured scan roots.
- Decision: the main runtime path should parse each candidate file once.
  Internal-boundary and source-scope findings should be derived from the same tree so the checker no
  longer pays duplicate parse cost for the same file.
- Decision: git-backed file listing is a safe fast path only at the actual repo root.
  Nested test roots or synthetic directories must fall back to the filesystem walk so path semantics
  stay correct outside the real repository root.

______________________________________________________________________

## Risks / Trade-offs

- Risk: manifest-aware behavior could accidentally narrow scans outside changed-only policy runs.
  Mitigation: activate the scoped path only when the existing manifest file is explicitly present.
- Risk: git-backed file listing could mis-handle non-root paths.
  Mitigation: use it only when the selected root owns `.git`; otherwise fall back to the previous
  filesystem traversal.
- Risk: a single combined collector could hide one violation class.
  Mitigation: add regression coverage for both violation families and for the single-pass main path.

______________________________________________________________________

## Migration Plan

- land the combined collector and manifest-aware boundary-file resolution
- keep wrapper helpers stable so existing callers and tests still work
- validate targeted unit tests, Ruff, direct check timing, and policy lanes after the OpenSpec
  change is in place

______________________________________________________________________

## Open Questions

- None.
