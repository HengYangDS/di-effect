# Design: CI Docstring Parser Runtime Isolation

---

## Decision

Keep both existing dependencies, but make the repo-owned pydoclint runtime adapter own the import
compatibility surface expected by pydoclint when the official `docstring-parser` package wins the
shared `docstring_parser` import path.

## Rationale

- The conflict is not a Python-language incompatibility. It is a package-boundary conflict caused by
  two distributions exposing the same import package with different symbol sets.
- Removing the official `docstring-parser` package would fight Cyclopts' declared dependency.
- Removing `docstring-parser-fork` or pydoclint would shrink an active quality gate without a
  replacement proof.
- A repo-owned compatibility adapter already exists for pydoclint yield behavior, so extending the
  same adapter is the narrowest owner-aligned repair.
- The missing early guard is an import-readiness proof. Root help rendering can import command
  modules unrelated to the specific user command, so a pydoclint import conflict must be detectable
  before the broad hosted test run.

## Boundaries

- The public command plane remains `di-effect ...`.
- The root framework remains Typer; Cyclopts remains a declared bounded pilot.
- The adapter patches only runtime symbols expected by pydoclint and only inside the pydoclint
  compatibility boundary.
- The fix must not add alias shells, export-forwarding wrappers, or a second pydoclint command
  surface.
- Python 3.12 stays the runtime floor; 3.13 and 3.14 remain portability lanes.

## Reuse Decision

reuse=extend: extend the existing `di_effect_tooling.python.pydoclint.runner` compatibility adapter
and focused pydoclint tests instead of adding a new dependency-isolation framework, replacing the
lint tool, or creating a wrapper command.
