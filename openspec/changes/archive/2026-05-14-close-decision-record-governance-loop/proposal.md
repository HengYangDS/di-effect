# Proposal: Close Decision Record Governance Loop

---

## Why

ADR and DEC records now share frontmatter, ledger, evidence, and artifact checks, but the loop is
not closed. Semantic version and ledger edits can still be hand-shaped, update writes are not
planned
as one transaction, creation still depends on manual copying, and generated artifacts do not expose
a
single graph view across records, supersession, code, specs, and evidence.

Decision records are authority objects. Their lifecycle needs one authoring path, one diff guard,
one typed evidence model, and one generated graph so reviewers can see whether a record is faithful
to its role without rediscovering the mechanism each time.

---

## What Changes

In scope:

- Add a diff-aware `decision-version-guard` quality gate for changed ADR/DEC primary records.
- Make `di-effect docs decision update` plan, validate, dry-run, and write record/artifact updates
  as one local text transaction.
- Classify ledger evidence into body anchors, repo paths, OpenSpec changes/spec scenarios, tests,
  and registry/generated artifacts; enforce evidence classes by `Change Class`.
- Enforce class-aware `Authority Delta` semantics.
- Generate `docs/_generated/decision-graph.md` from primary records and implementation-link
  registries.
- Keep README/index/dependency-map/link/registry/graph roles separate.
- Add `di-effect docs decision create` for canonical initial ADR/DEC scaffolding.
- Refresh ADR/DEC templates and operating guidance.

Out of scope:

- Renaming existing ADR/DEC primary files.
- Migrating ADR frontmatter to a different schema; ADR and DEC already share the canonical decision
  schema.
- Publishing remote branches.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `document-lifecycle`: subject=decision-record-governance-loop; reuse=extend; change=ADR and DEC
  authoring MUST use guarded semantic transaction shape, typed ledger evidence, class-aware
  authority deltas, canonical creation, generated graph projection, and strict artifact-boundary
  separation; facet:lifecycle=authoring,validation,artifact; facet:surface=cli,docs,openspec;
  facet:consumer=agent,human; facet:authority=repo-local

If one work item spans multiple independent live capability invariants, split it into separate
changes or separately classified change units before implementation.

---

## Evidence Plan

- Focused unit tests for update transaction behavior, create runtime, version guard, typed evidence,
  artifact graph generation, and command bindings.
- ADR/DEC metadata, integrity, version guard, artifacts, and implementation-link checks.
- Registry/artifact control checks after generated graph materialization.
- OpenSpec change validation before archive and spec validation after archive.
