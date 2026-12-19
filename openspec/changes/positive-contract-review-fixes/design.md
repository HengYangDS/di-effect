# Design

## Context

The archived Change `positive-test-constraints` rewrote reverse-patch assertions as positive
contracts. Its independent review found six defects, each in one place. See `proposal.md` for the
list; this design states how each is answered. The Change touches tests and one archived design
sentence only, and has no spec deltas.

## Goals / Non-Goals

**Goals:**

- Every closed namespace equality names the module's complete namespace.
- The probe scanner accepts the project call shapes and ignores unrelated attribute calls.
- The shared test helpers have one implementation and handle path roots and duplicate imports.
- The archived design text matches the test it describes.

**Non-Goals:**

- No change to package source, the workspace allowlist or the OpenSpec specifications.
- No change to the eight registry tests' expected sets.

## Decisions

### D1. The catalog namespace is asserted whole

`test_optional_package_file_set_and_catalog_surface_are_closed` asserts
`sorted(vars(catalog))` by equality. The set includes the two imported names
(`OptionalDependencyDescriptor`, `normalize_non_empty_str`), the private `_PACKAGES`, the five
public functions and the standard dunder entries. A re-export or an `__all__` binding changes the
set and fails the test. The other closed-namespace tests of the archived Change already use this
form. Rejected: filtering the namespace to names whose `__module__` is the catalog, which lets a
re-export or `__all__` pass.

### D2. Probe attribute calls resolve their receiver

`_called_name` returns a name for a bare call through the module's import aliases, as before. For
an attribute call it resolves the receiver chain through the module's imports and returns the
attribute name only when the receiver is a project module, meaning its resolved dotted name starts
with `di_effect_`. `attrs.optional("x")` is therefore not a probe, while
`dependencies.presentation_optional_dependency(X)` and `registry.optional(X)` on an imported
project module are. Rejected: treating every attribute call named `optional` as a probe, which
fails on third-party APIs; accepting only receivers whose name ends in `registry`, which would
miss a probe called through a package's `dependencies` module.

### D3. Star import sources are a set

`registry_probe_sources` keeps the star import sources in a set. Importing the same registry with
two star imports leaves one candidate, so the probe call resolves instead of raising. Two distinct
registry star imports still raise, because the constant is ambiguous.

### D4. The module-name root is the last marker

`_module_name` splits the resolved path after the last path component named `src` or `tests`.
A repository checked out under a directory named `src` above its own `tests` tree therefore still
yields the module name under `tests`, and a package source file under `packages/<pkg>/src/` yields
its name under `src`. The earlier loop took the last occurrence of the first marker found in the
fixed order `src`, then `tests`, which chose an ancestor `src` over the repository's `tests` tree.

### D5. One absolute import scanner

`imported_modules(path, prefix)` in `tests/_factories.py` returns each module a file imports by
its absolute name with its line number. It shares `_module_name` and `_relative_module` with
`registry_probe_sources`. The projection test in
`tests/unit/di_effect_core/normalize/projection/test_mapping.py` calls it and drops its own
`_module_name` and `_imported_modules`. The two copies had already diverged on the path root.

### D6. The archived design states the namespace accurately

The `positive-test-constraints` design D2 said the equality names the complete namespace and then
listed the functions defined in each module as if they were the whole set. The sentence now says
that the equality includes the module's imports and dunder entries, and that the listed names are
the functions defined in each module.

## Risks / Trade-offs

- A closed namespace equality fails when a module gains an import or a helper. That is intended:
  the test names the complete set.
- The probe scanner checks the receiver of an attribute call by its imported module name. A module
  that aliases a project module through a local variable is not seen as a probe call; the project
  modules call the probe functions by bare name.

## Migration Plan

No data or configuration migration. The helper regressions run against synthetic modules written
to a temporary directory.
