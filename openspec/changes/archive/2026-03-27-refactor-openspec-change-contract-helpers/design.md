# Design: Refactor OpenSpec Change Contract Helpers

______________________________________________________________________

## Context

The current repo-local OpenSpec workflow already depends on three artifact contracts:
`proposal.md` capability metadata, `tasks.md` status/checklist state, and the filesystem
state left behind by `openspec archive`. Before this change, those contracts were parsed in
multiple places with duplicated regexes and partially duplicated failure handling.

The staged refactor moves those artifact rules into shared helpers so routing,
completeness validation, and archive closeout all read the same repo-local contract.
The only intended behavioral tightening is around lifecycle verification: archive success
must reflect real state transitions, not only process exit status.

______________________________________________________________________

## Goals / Non-Goals

**Goals:**

- Keep proposal-capability diagnostics and parsed capability sets consistent across
  repo-local validation and routing consumers.
- Keep active-change `tasks.md` state synchronized with checklist progress through one
  shared parser.
- Require repo-local archive closeout to verify canonical archive state after official
  `openspec archive` runs.

**Non-Goals:**

- Replace official OpenSpec lifecycle commands with a repo-specific workflow dialect.
- Redesign the live capability taxonomy or dynamic facet registry.
- Broaden the commit to unrelated staged files in the dirty worktree.

______________________________________________________________________

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - `openspec new change <slug>` for change creation.
  - `openspec archive <slug>` for the authoritative active-to-archive transition.
  - Live capability truth under `openspec/specs/<capability>/spec.md`.

- Repo-local extensions retained:

  - `check_openspec_change_completeness` for additive proposal, delta, and status-block
    policy.
  - `archive_openspec_change` for closeout cleanup and postcondition verification after
    official archive.
  - Shared helper modules under `di_effect_tooling.repo` for proposal, tasks, and archive
    contract parsing.

- Rejected parallel workflow:

  - A repo-local archive state machine that bypasses `openspec archive`, because that
    would fork lifecycle authority and let archive truth drift from the official CLI.

______________________________________________________________________

## Decisions

- Proposal capability metadata validation stays repo-local but is centralized in shared
  contract helpers so completeness checks and routing consumers read the same active-change
  contract.
- `tasks.md` status parsing becomes a shared lifecycle helper so progress drift, archived
  state misuse, and completion detection are derived from one parser.
- Archive wrapper behavior remains a thin repo-local layer over official `openspec archive`:
  it may classify failure output and normalize archive layout, but success now also requires
  verified postconditions on the filesystem and archived `tasks.md` metadata.
- The change is routed to two live capabilities because it spans two stable invariants:
  repo-local validation of OpenSpec artifacts (`openspec-validation`) and active-to-archive
  state transition semantics (`change-lifecycle`).

______________________________________________________________________

## Risks / Trade-offs

- Risk: archive closeout becomes stricter and may fail cases that previously looked
  successful. Mitigation: preserve explicit failure classifications and emit retry guidance
  for known spec-patch drift cases.
- Risk: centralizing helpers could accidentally change existing diagnostics. Mitigation:
  retain behavior-focused unit coverage for proposal parsing, tasks status parsing,
  completeness validation, routing consumers, and archive closeout.

______________________________________________________________________

## Migration Plan

- Land the shared helper modules and switch current proposal, validation, and archive
  consumers to them in one commit.
- Keep the change active after this commit with one explicit archive step still open.
- Archive the change only after the committed delta specs are intentionally merged into
  live specs through the normal OpenSpec closeout flow.

______________________________________________________________________

## Open Questions

- Should future historical reporting surfaces consume the shared `tasks.md` lifecycle helper,
  or stay scoped to archive/completeness tooling until another concrete use case appears?
