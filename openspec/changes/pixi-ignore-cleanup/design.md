# Design: Drop the Pixi Ignores

## Context

- Both entries arrived with the refactor that derived the repository from its product, which carried
  over the ignore lists of the earlier pixi-based host environment.
- The toolchain is declared in `.config/mise/` and the Python environment in `uv.lock`. A search of
  the tracked files finds `pixi` only in `CHANGELOG.md` and archived Changes, which record history.

## Goals / Non-Goals

Goal: each ignore list names only directories that this repository's tools can create.

Non-goals: the history in `CHANGELOG.md` and the archived Changes, which stays as written, and the
other entries of both lists.

## Decisions

**D1. Remove the entries; add nothing in their place.** A `.pixi` directory left by an old checkout
would now be linted and formatted. That is the right outcome: it would be foreign content, and the
checks should name it rather than hide it.

## Risks / Trade-offs

- A checkout that still holds a `.pixi` directory sees new lint findings under it. Removing the
  directory is the remedy.

## Verification

- A tracked-file search finds no `.pixi` path, and the canonical checkout has no `.pixi` directory.
- Prettier and markdownlint accept the repository with the edited settings, and the full proof
  passes.
