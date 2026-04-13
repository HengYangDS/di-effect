# Design: Codify GitLab branch governance contract

______________________________________________________________________

## Context

The repository already enforces the collaboration branch model in two strong places:

- local push guards
- hosted branch-promotion checks

But the GitLab admin setup that is supposed to surround those rules still lives as plain prose.
That is weaker than the rest of the hardening because prose can drift without an executable check.

______________________________________________________________________

## Decision

Introduce one tracked policy file for GitLab branch governance and make it the source for a
rendered contributor-facing baseline block.

The implementation stays local-first:

- the policy file carries the expected protected-branch, approval, and merge-check semantics
- the package helper renders the canonical Markdown baseline block
- the local contract check validates both policy invariants and the rendered doc block

This avoids a live GitLab dependency while still making remote governance expectations explicit and
machine-checkable.

______________________________________________________________________

## Consequences

- the branch-governance baseline stops being hand-maintained prose
- future policy changes land in one tracked contract first, then flow into docs
- ordinary local work remains offline-capable because the check does not call GitLab

______________________________________________________________________

## Validation Plan

- unit-test policy loading, invariant validation, and Markdown rendering
- unit-test the contract check against both aligned and drifted docs
- run focused pytest, Ruff, OpenSpec validation, and `git diff --check`
