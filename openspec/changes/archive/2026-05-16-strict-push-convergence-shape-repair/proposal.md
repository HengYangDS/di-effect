# Proposal: strict-push-convergence-shape-repair

---

## Why

Strict branch publication advanced to convergence-shape validation and found a private helper that
only passed through to the canonical transition-pack selector. The repair should remove the local
forwarding function and keep callers on the canonical callable directly.

---

## What Changes

In scope:

- Replace the private transition-pack selector passthrough with a direct `select_transition_pack`
  call.
- Preserve profile explanation payload behavior.

Out of scope:

- Changing transition-pack selection semantics.
- Changing convergence-shape policy thresholds.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-lane-execution`: subject=strict-push-convergence-shape; reuse=extend; change=Strict push
  proof repairs remove private passthrough helpers in changed convergence surfaces;
  facet:surface=cli; facet:lifecycle=validation

---

## Impact

- Affected code/tests:

  - `di_effect_tooling.repo.transition_packs.explain`

- Interfaces, migrations, or operational risks:

  - No external interface change is intended; the public explanation function keeps the same payload
    behavior.
