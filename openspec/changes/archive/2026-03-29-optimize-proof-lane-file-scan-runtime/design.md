# Design: Optimize proof-lane file-scan runtime

______________________________________________________________________

## Context

The hottest remaining proof-lane regressions are not primarily in orchestration. They sit inside
read-heavy checks that repeatedly traverse the same repo trees for separate rule families.

That pattern hurts twice:

- locally, the host spends time on redundant `read_text`, `Path.resolve`, and `realpath` calls
- in Docker or other bind-mounted filesystems, the same redundant small-file access multiplies into
  far larger wall-clock regressions

The design goal is therefore to remove duplicated file-system work at the checker layer while
keeping hooks and orchestrators thin.

______________________________________________________________________

## Goals / Non-Goals

**Goals:**

- preserve the current proof scope and finding set while reducing redundant file reads and path
  normalization
- make the optimization structural, not mode-specific, so both host and Docker benefit
- keep reusable scanning logic in canonical helper surfaces instead of spreading script-local
  copies
- move long-lived check entrypoints toward thin tracked CLI fronts rather than bespoke parsers

**Non-Goals:**

- introducing lossy caches keyed to unstable host state
- weakening proof lanes into advisory-only scans
- adding re-export or shim layers to paper over poor ownership boundaries

______________________________________________________________________

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - `openspec new change <slug>`
  - `openspec validate --changes`
  - `openspec archive <slug>`

- Repo-local extensions retained:

  - proof-lane check implementations under `scripts/checks/`
  - canonical reusable helpers under `di_effect_tooling.repo`
  - repository-specific policy surfaces under `openspec/specs/proof-lane-execution/spec.md`

- Rejected parallel workflow:

  - adding separate host-only fast paths or Docker-only bypass logic, because that would split the
    proof contract instead of fixing the repeated I/O pattern

______________________________________________________________________

## Decisions

- Decision: treat repo-relative file inventories as the canonical scan currency.

  - Rationale: repo-relative paths avoid repeated absolute-path normalization and remain stable
    across host and shadow worktrees.

- Decision: refactor config-layout literal checks into one multi-policy Python-source pass.

  - Rationale: the current implementation rescans the same source trees once per literal policy,
    which is redundant and measurable.

- Decision: keep section-governance orchestration thin and push target resolution into a reusable
  inventory model.

  - Rationale: the current checker burns time on repeated `resolve()` calls before it even starts
    rule evaluation.

- Decision: keep section-governance check-only execution audit-first and reserve normalization for
  explicit fix flows.

  - Rationale: `--check` must measure the current file state, so normalizing first is pure wasted
    work on the hot path.

- Decision: derive repo-owned candidate relative paths from one normalized root prefix instead of
  calling `Path.relative_to()` per file.

  - Rationale: thousands of repo-owned paths already share the same checkout prefix, so repeated
    `Path.relative_to()` adds avoidable overhead without improving correctness.

- Decision: build one OpenSpec archive snapshot per invocation and derive all archive subplans from
  that snapshot.

  - Rationale: migration, reference sync, redirect cleanup, rename planning, and task sync all read
    the same archive files today.

- Decision: prefer Typer-based tracked command surfaces for long-lived proof commands.

  - Rationale: proof entrypoints should stay declarative and thin; bespoke token parsers make the
    CLI surface harder to govern and test.

______________________________________________________________________

## Risks / Trade-offs

- Risk: collapsing separate scans into one pass could accidentally merge policy semantics.

  - Mitigation: keep per-policy rule data explicit and validate with existing issue-focused tests.

- Risk: repo-relative inventories could mishandle untracked or external paths.

  - Mitigation: keep inventory construction rooted at the current checkout and preserve existing
    filtering contracts.

- Risk: archive snapshots could become too specialized to one command.

  - Mitigation: keep the snapshot model read-only and composable so multiple archive planners can
    consume it directly.

______________________________________________________________________

## Migration Plan

- add the OpenSpec delta for safe proof-lane single-pass inventories
- refactor `check_config_layout.py` first because it has the largest measured local cost
- follow with section-governance candidate normalization and CLI cleanup
- then collapse OpenSpec archive planning onto a shared snapshot and rerun targeted timings

______________________________________________________________________

## Open Questions

- Should the repo expose a shared file-inventory helper for other heavy proof checks after this
  change, or should the abstraction remain limited to the current hotspots until another measured
  need appears?
