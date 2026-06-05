# Proposal: Docs Lifecycle Cleanup

---

## Why

Planning and operational documentation had accumulated stale active metadata even when the content
was historical. The active docs gates did not clearly distinguish live freshness obligations from
archived planning records, so obsolete planning surfaces could remain active or create noisy manual
cleanup work.

This change makes document lifecycle cleanup executable: active docs keep freshness metadata, known
historical docs are classified as archived, and freshness findings can feed the archive-candidate
queue.

---

## What Changes

In scope:

- Add a real documentation freshness runtime backed by docs governance classes.
- Exclude archived, superseded, deprecated, and archive-path documents from active freshness
  findings.
- Emit an archive-candidate report for stale or metadata-missing active docs.
- Reclassify stale planning and deployment docs as archived historical records in docs metadata and
  generated registries.
- Update archive-candidate queue governance to reference the current planning index and gate flow.

Out of scope:

- Changing OpenSpec lifecycle semantics.
- Rewriting historical document content beyond status, metadata, and link hygiene needed for gates.
- Publishing task or integration branches remotely.

---

## Capabilities

### New Capabilities

No new capabilities.

### Modified Capabilities

- `document-lifecycle`: subject=docs-freshness-archive-governance; reuse=extend; change=active docs
  freshness checks distinguish live docs from historical archive records and project stale active
  findings into archive-candidate reporting; facet:lifecycle=validation,archive; facet:surface=docs;
  facet:authority=repo-local

---

## Impact

- Affected code/tests:

  - `packages/di-effect-tooling/src/di_effect_tooling/docs/quality/signals/freshness.py`
  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/docs/governance/archive_candidate_queue.py
    ```

  - `tests/unit/di_effect_tooling/docs/quality/signals/test_freshness.py`
  - `tests/unit/di_effect_tooling/repo/docs/governance/test_archive_candidate_queue.py`

- Interfaces, migrations, or operational risks:

  - `di-effect docs check quality doc-freshness` now enforces configured freshness classes instead
    of delegating to a generic placeholder scan.
  - `di-effect docs sync archive-candidate-queue` now gates the current planning archive map.
