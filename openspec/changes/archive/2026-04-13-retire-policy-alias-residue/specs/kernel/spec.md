# Delta for kernel

______________________________________________________________________

## ADDED Requirements

### Requirement: Kernel Policy Concepts Keep One Canonical Naming Surface

The repository kernel MUST not keep transitional policy alias modules or alias check entrypoints
once the canonical policy surface exists and no tracked in-tree behavior depends on the alias.

#### Scenario: canonical policy modules replace alias naming shells

- GIVEN a repo policy concept already has a canonical module and canonical constants
- WHEN maintainers audit transitional compatibility aliases in the kernel
- THEN alias-only naming-view modules MUST be removed
- AND tracked tests and lint baselines MUST stop referencing the removed aliases

#### Scenario: canonical check entrypoint replaces alias wrapper

- GIVEN a repo policy check already has a canonical script entrypoint
- WHEN maintainers audit transitional check wrappers
- THEN alias wrapper entrypoints MUST be removed
- AND operators MUST use the canonical check command path only
