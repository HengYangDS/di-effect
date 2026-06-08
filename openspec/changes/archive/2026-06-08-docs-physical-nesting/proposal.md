# Proposal: Docs Physical Nesting

---

## Why

The baseline planning archive kept dozens of historical files directly under
`docs/planning/archive/`. That shape made the filename prefix carry both identity and grouping,
which was brittle for humans and agents scanning the tree.

The archive should keep the existing DocOS identities, titles, and redirect compatibility while
moving physical grouping into the directory structure. This preserves the previous normalization
work without keeping a flat file pile as the canonical surface.

---

## What Changes

In scope:

- Move planning archive files into existing series families represented as concrete directories:
  `cutover`, `documentation`, `ecosystem`, `information-architecture`, and `ir-execution`.
- Update DocOS registry, generated artifacts, semantic-link normalization, archive queue checks,
  policy markers, and authored links to the nested canonical paths.
- Preserve old flat planning archive paths through `docs/_meta/redirects.toml`.

Out of scope:

- Adding directory index files, `.gitkeep` placeholders, or redirect document shells.
- Changing document ids, titles, archival status, or source-of-truth semantics.
- Rewriting archived OpenSpec change records as though the new layout existed historically.

---

## Capabilities

### New Capabilities

No new capabilities.

### Modified Capabilities

- `document-lifecycle`: subject=planning-archive-physical-layout; reuse=extend; change=planning
  archive paths move from flat registered-series files to registered series directories with
  preserved filenames and redirect-backed compatibility; facet:lifecycle=archive;
  facet:surface=docs; facet:authority=repo-local

---

## Impact

- Affected code/tests:

  - `docs/planning/archive/**`
  - `docs/_meta/registry.toml`
  - `docs/_meta/redirects.toml`
  - `packages/di-effect-tooling/src/di_effect_tooling/docs/normalize/semantic_links.py`
  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/docs/governance/archive_candidate_queue.py
    ```

  - `tests/unit/di_effect_tooling/docs/normalize/test_semantic_links.py`

- Interfaces, migrations, or operational risks:

  - Existing flat archive links depend on redirect resolution during the compatibility window.
  - Generated DocOS artifacts must be refreshed after registry path changes.
