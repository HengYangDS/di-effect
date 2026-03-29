# Design: Enforce OpenSpec Routing Metadata

---

## Context

The previous pass established a two-level OpenSpec taxonomy in principle: every live
requirement is routed by primary invariant to exactly one sub-capability and one parent
capability. The remaining gap is enforceability. Active change proposals still accept free
text after the capability name, which means the routing intent can be omitted, vague, or
inconsistent even though the repository now depends on that metadata to stay MECE.

The direct completeness gate is the correct place to enforce this because it already
validates proposal-to-delta consistency for active changes and it is explicitly a repo-local
policy layer rather than a replacement for official OpenSpec semantics.

---

## Goals / Non-Goals

**Goals:**

- make routing intent machine-checkable in active `proposal.md` files;
- keep the contract small enough to be written by humans without a custom parser stack;
- preserve official OpenSpec CLI semantics while tightening repo-local policy.

**Non-Goals:**

- changing archived historical proposals retroactively;
- introducing a custom OpenSpec schema;
- inferring routing automatically from changed files or package paths.

---

## Decisions

### 1. Use structured inline metadata in capability bullets

Capability bullets will use:

- every capability bullet: `primary invariant=<...>`
- modified capabilities: `via=<sub-capability>`

Optional free-text clauses such as `change=<...>` or `reason=<...>` remain allowed after
those required fields.

Why:

- the format is simple and readable in markdown;
- it gives the gate something deterministic to validate;
- it avoids inventing a separate proposal sub-document or machine sidecar.

### 2. Enforce only on active changes

The gate will enforce routing metadata only for active changes checked by
`check_openspec_change_completeness`.

Why:

- active changes are where routing decisions must be explicit;
- archive history should remain historical evidence unless specifically migrated;
- this keeps the rollout bounded and avoids unnecessary retroactive churn.

### 3. Split semantic ownership across governance and quality

The rule that routing metadata must exist belongs to `governance`, because it is a taxonomy
and workflow contract. The rule that the completeness gate must fail missing metadata
belongs to `quality`, because it is executable proof.

Why:

- this preserves the repository's MECE boundary model even while tightening the process.

---

## Risks / Trade-offs

- Proposal authoring becomes slightly more structured.

  - Mitigation: keep the required fields to the minimum useful pair.

- Contributors may initially write invalid metadata syntax.

  - Mitigation: encode the exact pattern in templates and fail with direct gate messages.

---

## Migration Plan

1. Update templates and guidance to show the structured capability bullet format.
1. Extend the direct completeness gate and tests.
1. Validate the active change.
1. Archive the change so governance and quality specs absorb the new contract.

---

## Open Questions

None.
