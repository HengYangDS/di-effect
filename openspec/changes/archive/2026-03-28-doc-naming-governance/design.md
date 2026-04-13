# Design: Doc Naming Governance

## Context

The repository already used a tracked semantic naming policy, but four inconsistencies remained:

1. the repo-wide casing lane and the governed docs naming lane could drift because policy
   inventories were not validated against live surfaces;
1. exception entries only failed after expiry, so upcoming review deadlines stayed invisible until
   they were already broken;
1. the default ordered-directory inventory had accumulated stale names, which widened the apparent
   rule beyond what the live docs surface actually used; and
1. the highest-authority ADR and DEC collections still lived under `current/`, a temporal label that
   did not describe the stable semantic state of those decision sets.

This change touches repo-local policy config, the policy loader, naming gates, registry
synchronization, generated DocOS artifacts, active decision paths, and their tests, but all behavior
still belongs to one stable capability owner: `document-lifecycle`.

______________________________________________________________________

## Goals / Non-Goals

**Goals:**

- Make naming exception governance proactive instead of post-expiry.
- Ensure both naming lanes read one tracked allowlist source.
- Detect stale policy inventories as first-class failures.
- Retire the live `current/` directory debt from ADR and DEC active decision collections.
- Preserve document identity (`doc_id`) across governed rename waves instead of reallocating IDs.

**Non-Goals:**

- Rename unrelated governed documents or widen the semantic naming rules beyond the reviewed ADR/DEC
  collection retirement.
- Create a second exception registry or per-script local override files.
- Change OpenSpec capability topology.

______________________________________________________________________

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - `openspec/changes/<slug>/` lifecycle semantics and direct `document-lifecycle` routing.

- Repo-local extensions retained:

  - `.config/tooling/repo/semantic_naming.toml` remains the machine-readable semantic naming policy.
  - `di_effect_tooling.repo.semantic_naming_policy`, `check_non_semantic_naming.py`, and
    `generate_ssot_views.py` remain the additive repo-local enforcement and registry-sync layer.

- Rejected parallel workflow:

  - Separate script-local allowlists or a second exception registry, because either option would
    recreate the same drift this change is removing.

______________________________________________________________________

## Decisions

- Keep all semantic naming exceptions in `.config/tooling/repo/semantic_naming.toml`; do not create
  a second registry.
- Add `governance.review_window_days` and enforce it during policy load so stale exceptions fail
  before the deadline, not after it.
- Normalize repo convention filenames separately from Markdown filenames so conventional repo-root
  basenames such as `LICENSE` stay valid without widening docs-only rules.
- Validate live inventory in both naming checks: docs convention files, ordered dirs, exempt dirs,
  repo convention files, and root allow paths must all resolve.
- Keep `ordered_dirs = []` as the default schema placeholder so numbered series stay explicit and
  override merges remain stable.
- Rename `docs/adr/current/` and `docs/dec/accepted/` to `accepted/` because those collections carry
  accepted, binding decisions rather than a temporal “current” snapshot.
- Publish prefix redirects from `adr/current/` to `adr/accepted/` and from `dec/current/` to
  `dec/accepted/` for the tracked compatibility window instead of preserving legacy real paths.
- Teach `scripts.docs.generate_ssot_views` to reuse an existing registry entry through the tracked
  redirect map so `doc_id`, ownership, and review metadata survive canonical path migrations.
- Refresh active docs, repo control-plane metadata, and tests to the new canonical paths in the same
  change that retires the naming exceptions.

______________________________________________________________________

## Risks / Trade-offs

- Risk: stricter load-time validation can fail local workflows as an exception approaches expiry or
  after a directory or file is retired. Mitigation: failure messages identify the exact entry and
  remaining days so maintainers can renew or remove the row immediately.
- Risk: repo-wide casing inventory now depends on the shared policy even for non-Markdown repo-root
  basenames. Mitigation: dedicated repo-filename normalization keeps this scope narrow and still
  rejects path-shaped values.
- Risk: renaming high-fan-out decision roots could silently churn registry identity or leave active
  consumers behind. Mitigation: add redirect-aware registry sync, update active consumers in the
  same change, and validate link, registry, and naming gates after regeneration.
- Risk: historical OpenSpec proposals and archive docs still reference `current/` paths. Mitigation:
  keep those historical references untouched where they are part of the audit trail and rely on
  compatibility redirects rather than rewriting archive history.

______________________________________________________________________

## Migration Plan

- Remove stale exception rows such as dead ordered dirs or repo convention basenames that no longer
  resolve.
- Add or renew exception metadata in `.config/tooling/repo/semantic_naming.toml` before changing
  naming lanes or repo-root convention files.
- Add redirect-aware registry sync so canonical renames preserve `doc_id` and other registry
  metadata.
- Rename ADR/DEC active collection directories to `accepted/`, refresh active references, and
  regenerate DocOS machine artifacts from the filesystem source.
- Remove the now-obsolete ADR/DEC naming exceptions once redirects, registry state, and active
  consumers all point at the semantic canonical paths.
- Validate with targeted tests, direct naming/link checks, registry regeneration, and OpenSpec spec
  validation.

______________________________________________________________________

## Open Questions

- None.
