# Pre-commit Speedups + Config Organization

## Date

2026-02-22

## Summary

- Add `make precommit-fast`, `make test-changed`, and `make test-changed-fast` for faster loops.
- Increase parallelism for SSOT doc format/size checks in pre-commit.
- Expand `.config` documentation to clarify classification and env/tooling rules.

## Impacted Modules

- `.pre-commit-config.yaml`
- `Makefile`
- `docs/ssot/guides/reference/05_RUNBOOK_REGISTRY.md`
- `.config/README.md`
- `.config/env/README.md`
- `.config/tooling/README.md`

## Spec Delta

- Add RUN-71A/RUN-71B and RUN-74B to the runbook.

## Risks

- Low: new Makefile shortcuts only; no runtime behavior changes.

## Validation

- `python -m pre_commit run --all-files`

## Migration Notes

- Prefer `make precommit-fast` and `make test-changed*` during iteration, then run RUN-96 before
  release.
