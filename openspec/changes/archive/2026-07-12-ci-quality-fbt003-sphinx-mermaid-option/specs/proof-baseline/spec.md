# Delta for proof-baseline

---

## ADDED Requirements

### Requirement: Documentation quality CLI boolean defaults preserve strict advisory budget

Documentation quality CLI surfaces with true-default boolean flags MUST use the canonical boolean
option builder so the strict Ruff advisory budget remains free of `FBT003` findings.

#### Scenario: Sphinx Mermaid artifact flags use the canonical true-default builder

- GIVEN the Sphinx Mermaid artifact check exposes `--require-svg/--allow-no-svg`
- WHEN its true-default option is declared for the public `di-effect` command plane
- THEN the declaration MUST use the canonical `true_option` builder
- AND its option names, default, callback behavior, and help text MUST remain equivalent
- AND strict Ruff advisory proof MUST report zero `FBT003` findings
