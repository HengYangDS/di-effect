# Proposal: work-tracking-env-fallback-metadata-removal

---

## Why

Work-tracking env helpers no longer apply MCP-derived provider fallback behavior, but their public
return contract still carried fallback metadata fields that were always false. That preserved the
retired behavior as a live API shape and made callers keep unpacking metadata they did not use.

---

## What Changes

In scope:

- Return only the resolved env or overlay mapping from work-tracking env helpers.
- Remove call-site tuple unpacking for the retired metadata payload.
- Remove migration-guide and runtime-readiness references to the metadata fields.
- Extend residue-boundary to reject the retired metadata fields and helper name in active source.

Out of scope:

- Changing `--env-file` or `--no-env-file` overlay behavior.
- Rewriting archived OpenSpec history from earlier fallback-removal changes.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `runtime-readiness`: subject=work-tracking-env-overlay; reuse=extend; change=env helpers return
  only resolved env mappings and no retired fallback metadata payload; facet:surface=runtime;
  facet:lifecycle=validation
- `proof-baseline`: subject=active-residue-boundary; reuse=extend; change=residue-boundary rejects
  retired work-tracking fallback metadata fields and helper names; facet:surface=quality;
  facet:consumer=agent

---

## Impact

- Affected code:

  - `di_effect_tooling.work_tracking.runtime.env`
  - work-tracking provider status, projection, reconciliation, and control-plane-lock call sites
  - residue-boundary governance proof
  - focused work-tracking env, provider status, and residue-boundary tests

- Validation:

  - focused work-tracking runtime tests
  - residue-boundary governance proof
  - OpenSpec validation and live-spec-diff checks
