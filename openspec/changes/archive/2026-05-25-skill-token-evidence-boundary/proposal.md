# Proposal: Skill Token Evidence Boundary

---

## Why

Skill-opportunity evidence mining treats every lowercase `$token` as a possible skill invocation.
That is too broad for retained logs and notes: shell variables, template placeholders, and command
arguments such as `$path` or `$provider` can be ordinary execution text rather than skill identity.

The first-principles boundary is evidence precision. A new skill candidate should come from explicit
skill intent, not from generic variable syntax.

---

## What Changes

In scope:

- Count unknown `$...` invocations as ordinary new-skill evidence only when the token uses the
  tracked skill namespaces `$di-effect-*` or `$openspec-*`.
- Preserve explicit `missing skill: <name>` / Chinese marker behavior for non-namespaced candidate
  names.
- Add focused regression tests for shell/template `$token` false positives and namespaced skill
  tokens.
- Update the OpenSpec scenario and skill evolution reference to name the namespace boundary.

Out of scope:

- No new skill, registry, proof ledger, or evidence category.
- No change to meta-skill signal extraction.
- No change to activation-contract path matching.

---

## Capabilities

### New Capabilities

No new capabilities.

### Modified Capabilities

- `agent-surface-contracts`: subject=skill-token-evidence-boundary; reuse=extend; change=skill
  opportunity evidence mining distinguishes namespaced skill tokens from generic shell or template
  variables; facet:surface=skills

---

## Impact

- Affected code/tests:

  - `packages/di-effect-tooling/src/di_effect_tooling/repo/opportunity/skill_evidence.py`
  - `tests/unit/di_effect_tooling/repo/opportunity/test_skill_evidence.py`
  - `skills/di-effect-skill-portfolio-governance/references/skill_evolution_reference.md`
  - `openspec/specs/agent-surface-contracts/spec.md`

- Interfaces, migrations, or operational risks:

  - Existing explicit skill-gap markers continue to work.
  - Bare unknown `$foo` evidence without an explicit skill-gap marker will no longer create a
    candidate row.
