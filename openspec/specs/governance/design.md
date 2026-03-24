# Governance Capability Boundary

---

## Role

`governance` owns the OpenSpec workflow contract for this repository: change lifecycle,
archive authority, capability taxonomy rules, and the policy for extending official
OpenSpec tooling.

---

## Owns

- active vs archived change lifecycle semantics;
- authority of `openspec/specs/` as live current truth;
- capability taxonomy ownership and split/merge criteria;
- policy for reusing official OpenSpec CLI and generated Codex workflow assets.

---

## Excludes

- execution quality of the validators themselves (`quality` owns that);
- package and import boundary rules (`architecture` owns that);
- runtime coordination and MCP bridge behavior (`agentic` owns that).

---

## Candidate Sub-capabilities

- `spec-process`
- `archive-authority`
- `tracked-defaults-governance`

---

## Split Triggers

Promote a candidate into a new top-level capability when it acquires all three:

- independent normative requirements that no longer change with the rest of governance;
- a distinct proof surface or gate lane;
- an owner or change cadence that is materially separate from OpenSpec process governance.

---

## Merge Triggers

Merge a candidate back into `governance` when its requirements, proofs, and ownership
collapse back into the broader workflow contract.
