# Proposal

## Why

ETHOS DR-0042 fixes seven role homes as the first level of a governed repository's documentation
home: `governance`, `architecture`, `reference`, `guides`, `decisions`, `research` and `plans`.
di-effect's docs home still has an eighth first-level directory, `operations`, holding the release
hub and four release-note pages. Nothing there is an operational procedure: the hub states what
every release consists of and how it is built, and the notes record what each version changed. They
are reference material, and the current name is the only first-level name outside the declared
homes.

## What Changes

- Move `docs/operations/release/` to `docs/reference/release/`, all five pages, with `git mv` so the
  history follows. `docs/operations/` then holds nothing and leaves.
- Update the front-matter subject of each moved page from `di-effect:operations:release…` to
  `di-effect:reference:release…`; the page roles, states and relations stay as they are.
- Repair every link to the moved pages: `CHANGELOG.md`, `docs/README.md`, `packages/README.md` and
  the ten package READMEs that link the release hub.
- Add `docs/reference/` as a role home whose first subject is the release pages.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None. No accepted requirement names the moved path and no check reads the role homes yet, so the
Change is documents-only; its `.openspec.yaml` sets `skip_specs: true`.

## Impact

- Documentation only: five moved pages, the front-matter subjects of those pages, and links in
  thirteen other Markdown files.
- Archived Changes that mention `docs/operations/release/` are immutable history and stay as
  written.
- Out of scope: the absent `governance` and `plans` homes, which have no page yet, and any rewriting
  of the moved pages' content.
