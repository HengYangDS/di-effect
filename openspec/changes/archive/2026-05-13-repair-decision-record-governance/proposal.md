# Proposal: Repair Decision Record Governance

---

## Why

ADR and DEC records had drifted into two partially overlapping systems: ADR carried richer
historical content, DEC carried newer tooling/process authority, and shared mechanisms for version
semantics, supersession, registry role, and implementation links were incomplete. That left too much
truth in prose and generated artifacts, which made stale records and stale registry rows hard to
detect.

This change repairs the shared decision-record mechanism so ADR and DEC remain distinct authority
surfaces but use one lifecycle and proof model.

---

## What Changes

In scope:

- Define the shared ADR/DEC operating model for authority, lifecycle, versioning, supersession, and
  implementation links.
- Add machine checks for ADR/DEC metadata, change ledgers, DEC frontmatter, implementation-link
  symmetry, registry role, and supersession graph integrity.
- Repair stale ADR/DEC content, DEC archive placement, generated registry/catalog/toctree outputs,
  and decision-record audit evidence.
- Extend DocOS registry synchronization so decision records derive status from decision metadata and
  registry rows include required extended schema fields.

Out of scope:

- Changing live runtime behavior or package API contracts.
- Replacing OpenSpec as the live behavior specification surface.
- Introducing a second decision-record workflow outside ADR/DEC and DocOS.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `document-lifecycle`: subject=decision-record-governance; reuse=extend; change=ADR and DEC primary
  records MUST share one checked lifecycle for metadata, semantic versions, supersession, registry
  classification, and implementation-link traceability; facet:surface=docs,schema;
  facet:lifecycle=authoring,validation,archive; facet:consumer=human,hybrid;
  facet:authority=repo-local

If one work item spans multiple independent live capability invariants, split it into separate
changes or separately classified change units before implementation.

---

## Impact

- Affected code/tests:

  - `packages/di-effect-tooling/src/di_effect_tooling/docs/quality/decisions/`
  - `packages/di-effect-tooling/src/di_effect_tooling/docs/checks/commands/quality.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/docs/docos/registry/`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/policy/catalog/`
  - `tests/unit/di_effect_tooling/docs/quality/`
  - `tests/unit/di_effect_tooling/docs/test_registry_sync.py`
  - `tests/unit/di_effect_tooling/repo/policy/catalog/slices/test_docs.py`

- Interfaces, migrations, or operational risks:

  - Decision-record checks become blocking for ADR/DEC changed scope.
  - Registry rows now include required extended DocOS schema fields.
  - Superseded DEC files move to `docs/dec/archive/`; generated surfaces must be regenerated.
