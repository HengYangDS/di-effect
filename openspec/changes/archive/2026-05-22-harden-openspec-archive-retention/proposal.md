# Proposal: Harden OpenSpec Archive Retention

---

## Why

The official OpenSpec archive flow can rewrite live specs while applying a delta. In this task it
compressed a live requirement to only the new scenarios from the delta, dropping unrelated retained
scenarios from the same requirement body.

The repo already has `di-effect repo openspec check live-spec-diff`, and that guard caught the
scenario loss when run directly. The gap is placement: the archive trigger and fast policy did not
run the guard, so accidental live-spec compression could escape the normal closeout path.

## What Changes

In scope:

- Run the live-spec retention guard immediately after a successful
  `di-effect repo openspec official archive ...` invocation.
- Include the same live-spec retention guard in the governance policy catalog so fast policy covers
  archive-induced scenario loss.
- Treat explicit removal or rename authorization only as exact second-level headings in changed
  OpenSpec delta spec files, not as marker text quoted in proposals, designs, or tasks.
- Add focused tests for archive post-check dispatch and policy catalog coverage.
- Keep official OpenSpec as the lifecycle semantic authority; the repo-local guard only validates
  retained live-spec scenarios after mutation.

Out of scope:

- Replacing the official OpenSpec archive implementation.
- Allowing implicit live scenario deletion without explicit `## REMOVED Requirements` or
  `## RENAMED Requirements` deltas.
- Creating a second live-spec diff implementation.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `change-lifecycle`: subject=openspec-archive-retention; reuse=extend; change=successful official
  archive invocations must immediately run the repo-local live-spec retention guard before closeout
  can be trusted; facet:surface=cli,schema; facet:lifecycle=validation,archive
- `openspec-validation`: subject=openspec-live-spec-retention-policy; reuse=extend; change=fast
  policy must include the live-spec diff guard so scenario retention is governed by the normal
  policy path; facet:surface=cli,schema; facet:lifecycle=validation

## Impact

- Affected code/tests:

  - `packages/di-effect-tooling/src/di_effect_tooling/openspec/cli/official.py`
  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/openspec_spec/cli/checks/live_spec_diff.py
    ```

  - `packages/di-effect-tooling/src/di_effect_tooling/repo/policy/catalog/slices/governance.py`
  - `tests/unit/di_effect_tooling/openspec/cli/test_official.py`
  - `tests/unit/di_effect_tooling/repo/openspec_spec/cli/test_live_spec_diff.py`
  - `tests/unit/di_effect_cli/test_run_policy_static_checks.py`

- Interfaces, migrations, or operational risks:

  - `di-effect repo openspec official archive ...` now fails when the post-archive retention guard
    fails, even if the upstream archive command exited successfully.
  - The guard is intentionally repo-local validation and does not take ownership of official
    OpenSpec archive semantics.
