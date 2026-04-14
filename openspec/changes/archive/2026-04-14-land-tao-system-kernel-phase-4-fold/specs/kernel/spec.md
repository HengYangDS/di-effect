# Delta Spec: kernel

---

## Modified Requirements

### Requirement: Kernel Policy Concepts Keep One Canonical Naming Surface

The repository kernel MUST not keep transitional policy alias modules or alias check entrypoints once the canonical policy surface exists and no tracked in-tree behavior depends on the alias.

#### Scenario: canonical policy modules replace alias naming shells (Fold: di-effect-surface)
- GIVEN `di-effect-surface` was a transitional naming shell for shared invocation context.
- WHEN `InvocationContext` and scope binding are moved to `di_effect_core.runtime.invocation`.
- THEN `di-effect-surface` MUST be removed from the active package set.
- AND all internal consumers MUST import from `di_effect_core.runtime.invocation`.
- AND the legacy `di_effect_surface` namespace MUST NOT remain as a compatibility alias.
