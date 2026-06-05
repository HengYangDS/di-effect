# Design: Ty Full Policy Profile Gate

---

## Decision

Make `ty_changed_only` a first-class policy profile field with the same lifecycle as
`mypy_changed_only`: profile TOML declares the default, the CLI exposes an explicit override, the
changed-scope resolver resolves git scope when the flag is true, and the step builder receives the
resolved value instead of hard-coding changed-only `ty`.

## Rationale

`ty` and `mypy` are both Python type proof lanes, but only mypy had an end-to-end scope selector.
Leaving `ty` hard-coded in the step builder made full profile names less authoritative than the
implementation detail that assembled the command. The fix belongs in the profile-to-step pipeline,
not in hosted CI YAML or a second checker.

This keeps fast lanes cheap while preserving the meaning of full lanes:

- `fast-cached` and other changed-scope profiles pass changed package targets to `ty`;
- `full-cached` and closure profiles pass no changed targets, so `ty` runs full-scope;
- direct env/CLI overrides remain available for diagnostic runs.

## Boundaries

- Do not change the `repo.check.quality.ty` command implementation.
- Do not add a duplicate CI-local shell proof after `di-effect policy run`; policy profiles remain
  the authority.
- Do not migrate the policy runner framework here; Cyclopts migration remains a separate CLI
  framework concern.
