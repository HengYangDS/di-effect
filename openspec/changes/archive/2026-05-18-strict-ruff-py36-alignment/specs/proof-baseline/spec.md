# Delta for proof-baseline

---

## ADDED Requirements

### Requirement: Strict Ruff Modernization Respects Python Compatibility

Strict Ruff modernization MUST enforce py36-safe improvements while excluding rules whose required
replacement syntax or runtime keywords are unavailable on Python 3.6.

#### Scenario: py36-safe modernization remains enforced

- GIVEN a Python source file uses `.format(...)` where Ruff can produce a py36-safe f-string
- WHEN `di-effect repo check quality strict-audits --mode ruff` runs
- THEN the strict Ruff lane MUST report the `UP032` violation
- AND the source MUST be quality-complete only after the f-string rewrite is applied

#### Scenario: py37 subprocess rewrites remain subordinate to py36 policy

- GIVEN a py36-governed Python source file uses `subprocess.run` with `universal_newlines=True`,
  `stdout=subprocess.PIPE`, or `stderr=subprocess.PIPE`
- WHEN `di-effect repo check quality strict-audits --mode ruff` runs
- THEN the strict Ruff lane MUST NOT require `text=` or `capture_output=`
- AND `di-effect repo check portability py36` MUST remain the authority for Python 3.6 runtime
  keyword compatibility
