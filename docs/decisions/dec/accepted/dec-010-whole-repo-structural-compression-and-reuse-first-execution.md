---
id: DEC-010-whole-repo-structural-compression-and-reuse-first-execution
kind: DEC
status: accepted
owner: architecture-committee
date: 2026-04-18
decision_version: 1.0
decision_changed: 2026-04-18
record_reviewed: 2026-05-13
summary: Adopt whole-repo structural compression and reuse-first code reduction as an explicit optimization target under semantic-fidelity constraints.
supersedes:
superseded_by:
links:
  - docs/decisions/adr/accepted/adr-039-unified-subject-transition-kernel-and-docker-first-local-persistence.md
  - docs/operations/blueprint/bp-025-kernel-convergence-and-residue-erasure.md
---

# DEC-010: Whole-Repo Structural Compression and Reuse-First Execution

- **Decision Makers**: Architecture Committee | Repository Steward
- **Status**: Accepted
- **Decision Date**: 2026-04-18
- **Decision Version**: 1.0
- **Decision Change Date**: 2026-04-18
- **Record Review Date**: 2026-05-13
- **Scope**: Kernel convergence | Tooling policy | Whole-repo execution posture
- **Reference map**: [DEC Index](../dec-index.md)

Reference maps:

- [ADR Index](../../adr/README.md)
- [OpenSpec Change Workflow](../../../../openspec/changes/README.md)

---

## Context

Kernel convergence has already established a strong residue-erasure direction, but the optimization
pressure has often been interpreted too locally: collapse one script family, one helper cluster, or
one package root, then stop.

That posture is insufficient. The repository still carries repeated decode logic, repeated path and
env precedence dialects, repeated report and JSON projection helpers, repeated wrapper-only
surfaces, and repeated mirrored test shells. Those duplicates span packages, tooling surfaces, and
tests. Local cleanup alone will not force the ontology reduction required by the Tao System landing.

The repository therefore needs one explicit execution decision: total code volume reduction is a
real optimization target for the whole repository, provided that function, semantic fidelity, and
proof quality are preserved.

---

## Decision

- Treat whole-repo structural compression as an explicit optimization target, not as an incidental
  by-product.
- Apply that target across active code surfaces, including `packages/`, `tests/`, `tools/`, and
  `examples/`.
- Prefer extracting one shared semantic kernel and deleting duplicate local implementations over
  improving multiple parallel implementations in place.
- Prefer `Source -> Decode -> Resolve -> Select -> Plan -> Execute -> Present -> Chronicle` as the
  canonical repository discipline for reusable execution flows.
- Prefer deletion of wrapper-only modules, compatibility theater, duplicated serializers, and
  duplicated helper dialects over preserving familiar but redundant local surfaces.
- Treat import-time policy application, mixed-phase command bodies, and repeated raw-`dict` contract
  surfaces as first-class compaction targets.
- Evaluate convergence slices partly by net ontology and code-surface reduction, not only by local
  correctness.
- Use code-volume targets as planning heuristics only; they must never justify loss of behavior,
  weaker semantics, reduced observability, or weaker proof.

Indicative planning baseline for the active convergence program:

- measured code baseline on 2026-04-18 in the active worktree, excluding `docs/`, `var/`, caches,
  and build artifacts: approximately `579k` LOC total and `550k` Python LOC;
- planning target: reduce whole-repo code volume by roughly `70k - 110k` LOC through semantic
  extraction, reuse, and residue deletion;
- these numbers are guidance for prioritization, not release gates.

---

## Consequences

### Positive

- Refactor selection now favors higher-leverage whole-repo reuse instead of local cosmetic cleanup.
- Shared kernels become easier to justify because code-surface reduction is now an explicit goal.
- Tests are pressured to mirror semantic kernels instead of preserving duplicated script-business
  proof after runtime ownership moves into packages.
- Review quality improves because duplication and ontology inflation become explicit failure modes.

### Negative

- Some familiar local helper styles will be deleted rather than preserved.
- Teams may need larger cross-family refactors before a local surface is considered converged.
- Short-term migration cost rises because reuse-first refactors often cross package or script
  boundaries.

### Neutral

- This decision does not change architecture truth: ADRs remain authoritative for kernel and package
  boundaries.
- This decision does not authorize code golf, weaker names, or behavior-preserving-by-accident
  rewrites.

---

## Alternatives Considered

| Alternative                                                  | Pros                                 | Cons                                                            | Why Rejected                                              |
| ------------------------------------------------------------ | ------------------------------------ | --------------------------------------------------------------- | --------------------------------------------------------- |
| Keep code reduction as a local optional benefit only         | Lower coordination cost per slice    | Leaves whole-repo duplication economically rational             | Fails to create enough pressure for Tao-system compaction |
| Set only style-uniformity goals without code-volume pressure | Easier to explain and review locally | Parallel implementations can still survive behind shared naming | Uniform style without deletion is insufficient            |
| Set hard numeric deletion quotas as a release gate           | Strong pressure to reduce code       | Encourages unsafe compression and theater metrics               | Metrics must guide prioritization, not replace judgment   |

---

## Implementation Notes

- Start with cross-family kernel extraction where repeated semantics are already visible: layered
  source resolution, typed decode, structured findings, structured outcomes and presenters.
- Remove import-time policy application as a repo-wide anti-pattern.
- Decompose mixed-phase command bodies before further topology churn.
- When business/runtime logic moves into package ownership, delete the mirrored script-business
  shells and keep script surfaces boundary-only.
- After shared kernels land, compress mirrored tests accordingly instead of preserving obsolete
  proof topology.
- Use whole-repo LOC measurements as one planning input, but require semantic and proof review on
  every slice.

---

## Related

- ADRs: [ADR Index](../../adr/README.md); related file:

  ```text
  ../../adr/accepted/adr-039-unified-subject-transition-kernel-and-docker-first-local-persistence.md
  ```

- DECs: [DEC Index](../dec-index.md); related file:
  `dec-009-worktree-first-local-collaboration-and-gitlab-projection.md`
- OpenSpec changes: [OpenSpec change workflow](../../../../openspec/changes/README.md)

---

## Decision Change Ledger

| Version | Date       | Change Class | Authority Delta | Impact                                                                | Evidence                                    |
| ------- | ---------- | ------------ | --------------- | --------------------------------------------------------------------- | ------------------------------------------- |
| 1.0     | 2026-04-18 | Accepted     | Initial version | Establishes initial tooling/process authority for the declared scope. | [Context](#context) + [Decision](#decision) |
