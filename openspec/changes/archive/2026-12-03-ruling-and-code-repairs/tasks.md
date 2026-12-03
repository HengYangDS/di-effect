# Tasks

## 1. Check that the groups left, and closed

- [x] 1.1 Check the six groups of `proposal.md` against the archive at the lane's head; done when
      `openspec/changes/archive/` holds `import-contract-repairs`, `resolution-and-run-boundary-repairs`,
      `error-hook-and-runtime-helper-repairs`, `pipeline-metadata-ir-and-export-repairs`,
      `version-floor-repairs` and `connector-client-placement`, each with no unticked task, and
      `git merge-base --is-ancestor` answers yes for `7d5aa392f`, `a7c8c87d8`, `7186bb580`,
      `61edb12f7`, `c8f38f7de` and `c4a444484` on `dev`.
- [x] 1.2 Check that no row of the proposal is left without a carrier; done when a read over the
      `*.md` files of `openspec/changes/archive/` finds the units `U1` to `U24`, the items 1 to 28
      and the findings `O1` to `O12` each named by number, except `U23`, `O4` and `O8`, which the
      design's Context accounts for, `O4` in `dolphindb-adapter-repairs` without its number.
- [x] 1.3 Run the thirteen gates that run alone (`config-quality`, `source-integrity`, `openspec`,
      `docs-registry`, `schemas`, `markdown-links`, `prose`, `dependency-declarations`,
      `import-contracts`, `lint`, `types`, `source-format`, `markdown-lint`) and `openspec validate
    ruling-and-code-repairs --strict` on the lane's working tree; done when all pass on the tree
      that is committed.

## Workflow follow-up

- The whole proof, the landing and the publication by ETHOS's flow; then the archive of this Change,
  a second proof on the archive commit, and the publication of `main` then `dev`.
