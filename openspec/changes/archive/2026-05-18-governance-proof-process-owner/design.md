# Design: governance-proof-process-owner

---

## Decision

Keep process execution owned inside `di-effect-governance`, but isolate it in one explicit
filesystem process owner:

```text
CommandProofRunner -> filesystem.process.run_filesystem_process_command -> subprocess.run
```

This preserves the package dependency boundary. `di-effect-tooling` depends on governance, so
governance must not import tooling's canonical process runner. The lifecycle audit can still enforce
single-owner process primitives by allowing the governance process-owner file and continuing to flag
direct primitives elsewhere.

---

## Boundary

- `proof.py` owns proof command selection, governance error conversion, and evidence JSON refs.
- `process.py` owns subprocess invocation, timeout handling, stdout/stderr capture, and serializable
  result normalization.
- `lifecycle_audit.py` owns static process primitive policy and only allowlists explicit owners.

The change deliberately does not add an export-forwarding shell or a compatibility alias. Callers of
`CommandProofRunner` keep the same behavior, and internal code calls the concrete process owner.

---

## Validation

- `di-effect repo autonomy lifecycle-audit --strict`
- `PYTEST_ADDOPTS=--no-cov python -m pytest
  tests/unit/di_effect_governance/test_runtime_filesystem_adapters.py`
- `di-effect repo check portability runtime-floor ...`
- `di-effect repo check dependencies assembly-contracts`
- `di-effect repo check dependencies module-contracts`
- `ruff check ...`
