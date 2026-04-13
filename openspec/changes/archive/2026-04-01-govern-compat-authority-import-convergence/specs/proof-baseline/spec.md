# Spec

______________________________________________________________________

## MODIFIED Requirements

### Requirement: Compat Authority And Import Policy Stay Converged

Repo-local proof gates MUST fail when the compatibility authority catalog and compat import policy
no longer describe the same canonical raw-import bans for governed compatibility capabilities.

#### Scenario: compat authority is missing raw-import coverage in compat import policy

- GIVEN a `compat` authority declares canonical ownership for one compatibility capability plus the
  raw runtime, stdlib, stdlib-symbol, backport, or script-TOML imports that must stay banned
- WHEN the compat import proof gate evaluates policy convergence
- THEN the proof baseline MUST fail if any declared raw-import ban is missing from
  `compat_imports` policy
- AND maintainers MUST update the compat import policy before the authority change can merge

#### Scenario: stdlib same-name authority is missing the shim ban

- GIVEN a `stdlib_same_name` authority records one canonical stdlib module that MUST NOT grow a
  same-name `di_effect_compat` shim
- WHEN the compat import proof gate evaluates policy convergence
- THEN the proof baseline MUST fail if `compat_imports` no longer bans that same-name compat module
- AND maintainers MUST restore the converged ban before merge
