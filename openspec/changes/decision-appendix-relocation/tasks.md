# Tasks

## 1. Move the appendix pages

- [x] 1.1 Move the 30 `docs/decisions/dr-NNNN-<topic>/appendix.md` pages to
      `docs/architecture/decision-appendices/dr-NNNN-<topic>-appendix.md` and point each page's
      `part_of` and record links at `../../decisions/...`. Done when no directory remains under
      `docs/decisions/` and each page's links to its record and to the code resolve.
- [x] 1.2 Add `docs/architecture/decision-appendices/README.md` (role `index`) listing the 30 pages
      with their records, and route to it from `docs/architecture/README.md`. Done when the index
      links each page and the architecture index links the directory.

## 2. Repair incoming links

- [x] 2.1 Update the appendix links in the 30 records and the three reference-link definitions in
      `docs/research/ruling-and-code-differences/departed-objects.md`. Done when every relative link
      under `docs/` resolves and `docs/decisions/` holds only the records and its `README.md`.

## 3. The checks

- [x] 3.1 Run `openspec validate decision-appendix-relocation --strict` and
      `ethos lane format --check` on every changed file. Done when both pass with no gap.
- [ ] 3.2 Run the documentation gates `docs-registry`, `markdown-links`, `markdown-lint` and
      `source-format` on the Change head. Done when each passes with no gap.
