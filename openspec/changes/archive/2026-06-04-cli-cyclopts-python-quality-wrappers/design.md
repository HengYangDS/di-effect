# Design: CLI Cyclopts Python Quality Wrappers

---

## Decision

The six Python quality wrappers are migrated as bounded Cyclopts leaves while keeping their
execution owners unchanged:

- command parsing belongs to the Cyclopts adapter;
- config and env defaulting stays in the shared Cyclopts runtime helper;
- target-file expansion stays in `repo.python.target_files`;
- Ruff, ty, mypy, pydoclint, docstr-coverage, and docformatter execution stay in their existing
  package-owned runners.

The new `run_cyclopts_prepared_command` helper projects Cyclopts callback locals into the same
runtime namespace model used by existing repo commands, applies optional post-prepare normalization,
and dispatches the caller-provided local runner. It exists to avoid duplicating glue across migrated
leaf commands; it does not own any quality-tool behavior.

## Pilot Authority

The pilot set grows by one coherent Python quality wrapper family. Registry entries are marked
`cyclopts_app`, and `.config/tooling/repo/cli_framework.toml` remains the bounded authority for
which commands are accepted as Cyclopts pilots.

## Verification Boundary

Focused proof covers:

- the Cyclopts public app contract for all six Python quality wrappers;
- registry `cyclopts_app` kind alignment with each wrapper module;
- scoped target-file expansion through the shared Cyclopts prepared-command helper;
- docformatter option-like tail preservation through `allow_leading_hyphen`;
- command-plane CLI framework, config, help-contract, and smoke checks;
- existing runtime tests for Ruff, ty, mypy, pydoclint, docstr-coverage, and docformatter behavior.
