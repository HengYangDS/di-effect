# Design: hook-entrypoint-surface-runtime-guard

## Reuse Decision

Reuse the existing changed-test selector and pre-push planning pipeline. The selector already knows
that direct `.githooks/<hook-name>` entrypoint changes require
`tests/unit/di_effect_tooling/repo/test_githook_entrypoint_surfaces.py`; the missing behavior is
activating that selector in the standard branch publication path when full-policy is already
required.

## Implementation

- Update `test_githook_entrypoint_surfaces.py` to assert the new canonical shape: top-level
  `_hook.repo.interpreter` import, `main()`, and the normal `__main__` guard; inside `main()`, call
  `ensure_hook_runtime(__file__)` before importing `_hook.repo.loading`, then import and call the
  canonical hook-family callable directly.
- Change pre-push step assembly so `changed_tests_fast` is enabled when either strict mode is active
  or a governance-critical diff triggers `policy_full_triggered`.
- Keep changed-only policy disabled in the standard full-policy path; full policy remains the policy
  proof, and changed tests supply the test-contract proof.
- Preserve the existing command construction for `di-effect test changed --fast --fallback none`
  bound to front-loaded governance facts.

## Risk

Standard branch pushes that touch governance-critical surfaces will take longer because they now run
changed tests after full policy. That is intentional for this class of surface: the added cost is
bounded by the changed-test selector and moves remote portability failures to the local publication
boundary.
