# Tasks

## 1. Write the two records

- [x] 1.1 Write DR-0052 with the publication ruling, its rejected alternatives, its consequences and the
      facts it rests on with their date and lane head; done when
      `docs/decisions/dr-0052-publication-to-a-public-forge.md` holds them and states that nothing is
      published before the owner admits the Change.
- [x] 1.2 Amend DR-0027 to version 1.7: a reader is a consumer that receives the event and records or
      acts on its own payload, a `di.*` wildcard is a reader only where it does that, and the three
      plan events keep their place; done when the record holds the clause and the version row, and the
      index of records lists DR-0052.

## 2. Check the tree

- [x] 2.1 Run the thirteen gates that run alone (`config-quality`, `source-integrity`, `openspec`,
      `docs-registry`, `schemas`, `markdown-links`, `prose`, `dependency-declarations`,
      `import-contracts`, `lint`, `types`, `source-format`, `markdown-lint`) and
      `openspec validate publication-and-reader-rulings --strict` on the lane's working tree; done
      when all pass on the tree that is committed.

## Workflow follow-up

- The whole proof, the landing and the publication by ETHOS's flow; then the archive of this Change,
  a second proof on the archive commit, the publication of `main` then `dev`, and the retirement of
  the lane `work/serena-activation-ownership-20261008`.
