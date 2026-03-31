# Proof Baseline Specification Delta

---

## MODIFIED Requirements

### Requirement: Proof Gates Reject Public/Private Alias Shims

Repository Python sources MUST define canonical shared names directly instead of disguising private
implementations behind public alias shells.

#### Scenario: policy lanes fail private symbols disguised as public names

- GIVEN a repository Python source introduces `public = _public`, `public: T = _public`, or a
  top-level alias that imports `_private` or `pkg._private` as a public local name
- WHEN pre-commit or policy proof gates evaluate governed Python files
- THEN proof-baseline governance MUST fail the source before merge
- AND dunder modules such as `__main__` MUST not be treated as private-name violations by this rule
- AND bounded compatibility routing, when required, MUST use explicit compatibility surfaces rather
  than same-name public/private alias shims
