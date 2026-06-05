# Proposal: section-governance-check-noop-removal

---

## Why

The section-governance CLI defaults to check-only behavior when `--fix` is absent, but the parser
still accepted `--check` as a compatibility no-op. That kept a historical invocation surface active
after the command had a canonical default mode.

Keeping the no-op makes policy lanes and operator commands preserve legacy syntax. The default check
mode should be represented by omitting `--fix`, and the retired `--check` spelling should fail at
parsing.

---

## What Changes

In scope:

- Remove `--check` from `di_effect_tooling.repo.section_governance.cli.sections`.
- Remove `--check` from the root-section delegating entrypoint and policy-lane command projection.
- Update local command wrappers to invoke section governance without the retired no-op.
- Extend residue-boundary to reject retired section-governance default-check no-op markers.

Out of scope:

- Changing `--fix`, `--changed-only`, policy config, or atlas output behavior.
- Removing `--check` from other commands where it still selects a real check mode.
- Rewriting archived historical evidence that records prior invocations.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-lane-execution`: subject=section-governance-cli-default-check; reuse=extend;
  change=section-governance rejects the retired `--check` no-op while preserving default check
  execution; facet:surface=cli; facet:lifecycle=validation
- `proof-baseline`: subject=active-residue-boundary; reuse=extend; change=residue-boundary rejects
  active section-governance default-check no-op markers; facet:surface=quality; facet:consumer=agent

---

## Impact

- Affected code:

  - `di_effect_tooling.repo.section_governance.cli.sections`
  - `di_effect_tooling.repo.section_governance.cli.root_sections`
  - policy command composition and local wrappers
  - residue-boundary governance proof

- Validation:

  - focused section-governance CLI tests
  - policy-tail and residue-boundary tests
  - OpenSpec validation and archive layout checks
