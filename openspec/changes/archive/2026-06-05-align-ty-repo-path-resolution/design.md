# Design: Align Ty Repo Path Resolution

---

## Boundary Decision

The repository `ty` wrapper remains the owner of static type-check command construction. Runtime
entrypoints already use `apply_pythonpath()` and `bootstrap_repo_paths()` to include the repo root
and package `src` paths. The wrapper now mirrors that contract by adding the repo root to
`--extra-search-path` before package `src` paths.

This avoids adding import-forwarding modules under `examples/` or package-local aliases. The fix
keeps canonical modules in place and updates only the proof command environment.

---

## Type Narrowing

The stable `ty` upgrade infers broader `Mapping` and dynamic scalar shapes in several proof-adjacent
helpers. The implementation narrows those boundaries without changing data shape:

- use in-place `sort()` on `list[dict[str, object]]` values where `sorted()` generalizes through a
  `Mapping` key function;
- use `int_value()` for dynamic priority values;
- normalize policy context mappings with `mapping_or_empty()` before passing them to subject
  contract helpers.

---

## Validation

Validation focuses on the command wrapper, package-level `ty`, and the touched payload surfaces. The
closeout path still requires pre-commit, OpenSpec completeness, local policy gates, maintainer push
hooks, and remote GitLab CI.
