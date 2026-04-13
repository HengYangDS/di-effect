# Proposal: Optimize proof-lane file-scan runtime

______________________________________________________________________

## Why

Fast and full proof lanes still pay a disproportionate cost in checks that repeatedly scan the
same repository files, resolve the same paths, and reread the same text for independent rule
families.

The current evidence is concrete:

- `check_config_layout.py` takes about 10 seconds locally and performs about 19,683 text reads for
  repeated runtime-env and artifact-literal scans.
- `check_section_governance.py` takes about 6.5 seconds locally and spends significant time in
  repeated `Path.resolve()` and `realpath()` normalization across thousands of candidates.
- `normalize_openspec_archive_layout --check` performs about 1,500 text reads across archive
  markdown; that cost is modest on the host but grows sharply in Docker and other bind-mounted
  filesystems.

This is a proof-lane runtime problem, not a correctness problem. The repository should preserve the
same proof surface while eliminating redundant file-system work that Docker amplifies.

______________________________________________________________________

## What Changes

In scope:

- introduce read-only prepared file inventories or single-pass scanners where proof checks currently
  rescan the same candidate files for separate rule families
- refactor `check_config_layout.py` so runtime-env and governed artifact literal checks share one
  Python-source scan instead of repeating full tree walks per policy
- reduce section-governance candidate normalization to one repo-relative inventory and move its CLI
  surface toward a thin tracked entrypoint
- collapse OpenSpec archive cleanup planning onto one archive snapshot that can feed migration,
  task-sync, reference-rewrite, redirect, and rename planning without rescanning archive markdown

Out of scope:

- changing violation semantics or narrowing proof scope
- adding changed-only shortcuts beyond the existing manifest-driven contracts
- weakening Docker-backed proof semantics or replacing them with host-only assumptions

______________________________________________________________________

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-lane-execution`: change=proof checks MAY reuse single-pass repo file inventories,
  normalized path models, and archive snapshots across fast and full proof lanes when those
  accelerators preserve the existing candidate scope and finding set; facet:lifecycle=validation;
  facet:surface=policy,script; facet:execution=host,container; facet:authority=repo-local

______________________________________________________________________

## Impact

- Affected code/tests:

  - `packages/di-effect-stdlib/src/di_effect_stdlib/io/_windows_long_path.py`
  - `packages/di-effect-stdlib/src/di_effect_stdlib/io/text.py`
  - `packages/di-effect-stdlib/src/di_effect_stdlib/io/path_scan.py`
  - `scripts/checks/check_config_layout.py`
  - `tests/unit/scripts/test_check_config_layout.py`
  - `scripts/checks/section_governance_policy.py`
  - `tests/unit/scripts/test_check_section_governance.py`
  - `tests/unit/di_effect_stdlib/test_io_text.py`
  - `openspec/changes/optimize-proof-lane-file-scan-runtime/`

- Interfaces, migrations, or operational risks:

  - proof outputs and violation semantics must remain unchanged even when internal scans become
    single-pass
  - Docker speedups depend on reducing file-open counts rather than introducing stale host-side
    caches
