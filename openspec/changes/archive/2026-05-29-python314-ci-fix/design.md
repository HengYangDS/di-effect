# Design: Python 3.14 CI Fix

## Decision

Fix the hosted CI failures at the current authority layer:

- pydantic remains an optional stdlib extra, but its descriptor and package metadata must carry the
  same floor;
- Typer remains the active CLI framework, but doctor command selection must use the shared
  command-map contract instead of a concrete Click class check.

## Mechanism

Add a small doctor runtime helper that returns `command.commands` when it is a mapping. Use that
helper in both command-source selection and command-surface traversal. This covers Click groups and
Typer 0.26 structural groups without importing a new CLI framework or changing public command
semantics.

## Reuse

Reuse the existing doctor runtime modules, existing stdlib registry tests, and existing command
support tests. Do not add Cyclopts, new wrappers, or compatibility aliases in this hotfix.
