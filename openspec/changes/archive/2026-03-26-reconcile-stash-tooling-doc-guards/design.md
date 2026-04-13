# Design: Reconcile Residual Stash Tooling and Docs Guards

______________________________________________________________________

## Context

The recovery branch still contains a residual stash slice, but the repository has
already advanced beyond most of the original snapshot. The surviving staged scope is
narrower than the original stash notes: it hardens documentation guards, normalizes
generated navigation output, tightens tool-stack launcher metadata, and aligns a
changed-only validation entrypoint with shared diff-base resolution.

What must not happen is a literal stash replay. That would reintroduce older package
state and make the recovery itself the source of regression. The correct model is
selective recovery: keep newer owners, recover only the missing guard logic, and
document the narrowed scope explicitly so the change can be archived cleanly.

______________________________________________________________________

## Goals / Non-Goals

**Goals:**

- Recover only the still-valid stash residue that improves current repository
  validation and generated documentation behavior.
- Make tracked documentation entrypoints repo-neutral and host-independent.
- Reuse shared validation helpers instead of script-local resolution where the recovered
  logic overlaps existing infrastructure.
- Treat tool-stack posture as a typed launcher contract that can be validated and
  reported.

**Non-Goals:**

- Replay the stash file list verbatim.
- Restore unrelated example, handoff, or package files just because they appeared in
  the old stash snapshot.
- Use this change to redefine package boundaries or the long-term tooling architecture.
- Replace official OpenSpec CLI lifecycle semantics.

______________________________________________________________________

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - `openspec status --change <slug> --json`
  - `openspec validate --changes`
  - `openspec validate --all`
  - `openspec archive`

- Repo-local extensions retained:

  - `scripts/checks/check_doc_imports.py`, `scripts/checks/check_doc_path_guidance.py`,
    and `scripts/run/doc_checks_plan.py` as the repo-local doc-guard lane
  - `docs/guides/reference/runbook-registry.md` plus
    `scripts/sync/sync_cli_inventory.py` as the repo-neutral navigation surface
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/tool_stack/registry.py`
    and `scripts/generate/generate_quality_tool_inventory.py` for launcher-aware tool
    posture
  - `scripts/checks/check_py36_compat.py` using shared diff-base resolution for
    changed-only scans

- Rejected parallel workflow:

  - Replaying the residual stash as a second source of truth was rejected because it
    would overwrite newer owners and produce a recovery set that is less correct than
    current `dev`.

______________________________________________________________________

## Decisions

- Decision: Reconciliation is defined by surviving behavior, not by the original stash
  file list.
  Rationale: the staged set already proves which changes still compose with current
  `dev`; unreconciled leftovers are explicitly out of scope rather than silently
  implied.
- Decision: Repo-neutral Markdown links are the only valid representation for tracked
  documentation navigation.
  Rationale: generated or edited docs must survive host changes and Windows/POSIX
  differences without leaking machine-local absolute paths.
- Decision: Documentation guard recovery should prefer shared helper reuse over
  script-local detection.
  Rationale: `doc_checks_plan` and changed-only validation are more stable when
  optional runtime discovery and diff-base resolution come from shared utilities rather
  than duplicated heuristics.
- Decision: Tool stacks are validated as launcher contracts, not only as compose/readme
  ownership rows.
  Rationale: launcher kind, profile count, profile targets, and delegated-action
  behavior are the missing abstractions required to make tool-stack reporting MECE and
  operationally useful.
- Decision: Newer package owners remain authoritative when the stash snapshot
  conflicts.
  Rationale: the purpose of this change is to recover missing guards without regressing
  already-landed implementations.

______________________________________________________________________

## Risks / Trade-offs

- Risk: narrowing the change may leave some historical stash artifacts unlanded.
  Mitigation: treat them as intentionally dropped unless they appear in the active
  staged recovery set or justify a separate follow-up change.
- Risk: stricter path guidance can flag legitimate historical or command-style
  references.
  Mitigation: preserve explicit allowances for historical context and command-like
  inline code, with tests.
- Risk: launcher-contract validation increases policy strictness for tool stacks.
  Mitigation: keep the schema small, pair it with focused unit tests, and surface the
  result in generated inventory so failures are diagnosable.

______________________________________________________________________

## Migration Plan

- Trim proposal/tasks/spec scope to the actual staged recovery set.
- Add a lightweight design document that records the selective-recovery model and its
  boundaries.
- Re-run targeted unit tests and guard scripts for docs, launcher posture, inventory
  generation, and changed-only Python validation.
- Validate the change with OpenSpec, then archive it through the repo-local wrapper
  around the official CLI.

______________________________________________________________________

## Open Questions

- Whether remaining non-reconciled stash residue should be discarded permanently or
  reopened as separate narrowly scoped changes.
- Whether launcher contracts should later graduate from this recovery change into a
  broader tooling-governance capability.
