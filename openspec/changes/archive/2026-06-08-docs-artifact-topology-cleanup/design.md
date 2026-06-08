# Design: Docs Artifact Topology Cleanup

---

## Context

The repository already distinguishes three docs-related surfaces:

- `docs/`: authored documentation and tracked reviewable projections.
- `docs/_generated/`: tracked generated views that must stay commit-stable.
- `var/artifacts/docs/`: runtime Sphinx and report outputs.

The current build control violates that model operationally because it creates output directories
but does not clear them. Sphinx then leaves stale HTML for deleted documents. Separately,
`docs/_static` and `docs/_templates` exist only because `docs/conf.py` references empty Sphinx
convention directories.

## Approach

Use the existing command surface:

1. Keep `di-effect docs build` as the only docs-site build entrypoint.
1. Before invoking Sphinx, clean output directories only when they are under the canonical
   `var/artifacts/docs/` runtime root.
1. Refuse docs build output paths under the docs source tree.
1. Remove empty Sphinx static/template config entries and their `.gitkeep` files.
1. Extend existing artifact hygiene policy so `docs/_build`, `docs/_static`, and `docs/_templates`
   are reported as residue if they reappear without an explicit governing change.

## Boundary Decisions

- `docs/_generated` stays tracked. It is a reviewable generated view, not a runtime cache.
- `var/artifacts/docs/html/_generated` remains untracked Sphinx output and is refreshed by clean
  builds.
- Defensive ignore rules for legacy local output may remain, but artifact hygiene must still report
  the path if it exists.
- No new cleanup framework is introduced; the behavior belongs in docs build control and existing
  artifact policy.
