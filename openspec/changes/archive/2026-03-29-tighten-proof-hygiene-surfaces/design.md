# Design: Tighten proof hygiene surfaces

______________________________________________________________________

## Context

The proof baseline is supposed to eliminate repeatable hygiene drift, not normalize the same files
on every commit. The remaining residue came from three sources:

- the markdown pipeline restored protected math blocks but still stored extra blank lines outside
  protected regions
- quality inventory generation needed cross-file helper reuse, but script-surface rules require
  those helpers to stay private
- multiple governed documents and generated views still used raw path prose where a stable SSOT
  link was the canonical stored representation

The hard boundary is unchanged: the repository must retain the same semantics while converging on a
cleaner stored form.

______________________________________________________________________

## Goals / Non-Goals

**Goals:**

- store one canonical markdown form after formatting, without re-touching the same blank-line drift
- preserve script-private helper boundaries while still allowing reusable inventory composition
- refresh governed docs and generated views to stable SSOT links in one convergence pass

**Non-Goals:**

- redesigning the docs information architecture
- introducing new public APIs for quality inventory helpers
- changing proof-lane selection or policy ordering

______________________________________________________________________

## Decisions

- Decision: apply markdown blank-line compaction after protected-block restoration.

  - Rationale: the canonical stored form must be computed after mdformat and math restoration, not
    before.

- Decision: keep script helper wrappers private even when they provide cross-file reuse.

  - Rationale: script modules stay thin and policy-compliant when their reusable helpers remain
    private to the script surface.

- Decision: refresh generated views and governed docs together.

  - Rationale: SSOT link normalization and generated inventory projections should converge in one
    proof-hygiene pass instead of creating follow-up drift.

______________________________________________________________________

## Risks / Trade-offs

- Risk: blank-line compaction could accidentally alter meaningful markdown structure.

  - Mitigation: preserve frontmatter, fenced blocks, and adjacent list-item behavior with targeted
    unit tests.

- Risk: renaming helper wrappers back to private surfaces could obscure reuse intent.

  - Mitigation: keep the wrapper layer explicit in naming and confine it to dedicated helper
    functions.

- Risk: broad docs refresh could mask authored meaning changes.

  - Mitigation: keep edits structural only: stable links, not substantive content rewrites.

______________________________________________________________________

## Validation Plan

- run targeted `ruff check` on markdown, inventory, and supporting repo modules
- run targeted `pytest --no-cov` for markdown and inventory regression coverage
- validate the generated quality inventory artifact in `--check` mode
- validate active OpenSpec changes before commit
