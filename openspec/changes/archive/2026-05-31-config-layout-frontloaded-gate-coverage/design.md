# Design: Config Layout Frontloaded Gate Coverage

---

## Context

The root cause was not that config-layout policy lacked an owner. The owner existed:
`di-effect repo check config layout`. The gap was routing. A new CI script could be staged and
committed without the default fast pre-commit lane or changed-scope policy forcing the config-layout
checker to evaluate `.config/ci/scripts`.

## Approach

- Treat config layout as a frontloaded baseline gate for `.config/**`, not as a hosted-only
  regression.
- Add one pre-commit hook to both `.pre-commit-fast.yaml` and `.pre-commit-config.yaml`.
- Add one policy catalog step with the existing command-plane surface `repo.check.config.layout` and
  `requires=['config']`.
- Keep the checker implementation and policy TOML unchanged; this change wires the existing owner
  earlier rather than adding a second owner.

## Validation Shape

The focused proof has two parts:

- Policy step selection: a `.config/ci/scripts/*.sh` change must cause fast policy to run
  `Check config layout`.
- Commit-lane selection: both pre-commit configs must contain the `repo.check.config.layout` hook
  scoped to `.config/**`.
