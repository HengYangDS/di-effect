# Proof Baseline Specification Delta

______________________________________________________________________

## ADDED Requirements

### Requirement: Proof Gates Reject Public/Private Alias Shims

Repository Python sources MUST define canonical shared names directly instead of disguising private
implementations behind public alias shells or disguising public owner namespaces behind fake-private
local rebinding shells.

#### Scenario: policy lanes fail private symbols disguised as public names

- GIVEN a repository Python source introduces `public = _public`, `public: T = _public`, a
  top-level alias such as `public = _impl` or `_private = PUBLIC`,
  top-level alias that imports `_private` or `pkg._private` as a public local name, or a
  top-level alias that imports `public` or `pkg.public` as a fake-private local name, or a
  top-level alias that binds `public_module.attr` or `pkg.public_module.attr` into a fake-private
  local name
- WHEN pre-commit or policy proof gates evaluate governed Python files
- THEN proof-baseline governance MUST fail the source before merge
- AND dunder modules such as `__main__` MUST not be treated as private-name violations by this rule
- AND bounded compatibility routing, when required, MUST use explicit compatibility surfaces rather
  than same-name public/private alias shims
