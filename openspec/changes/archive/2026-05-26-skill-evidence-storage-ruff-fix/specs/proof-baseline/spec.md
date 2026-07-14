# Delta for proof-baseline

---

## MODIFIED Requirements

### Requirement: Strict Ruff Modernization Respects Python 3.12 Epoch

Strict Ruff modernization MUST enforce Python 3.12-safe improvements without carrying retired
runtime floor syntax exclusions.

#### Scenario: redundant UTF-8 encode defaults stay rejected

- GIVEN a governed Python source file calls `str.encode("utf-8")` or `str.encode(encoding="utf-8")`
  where Python's default encoding already applies
- WHEN the strict Ruff lane runs in the repository proof baseline
- THEN the lane MUST report the `UP012` modernization requirement
- AND the source MUST be quality-complete only after the redundant default encoding argument is
  removed without changing behavior
