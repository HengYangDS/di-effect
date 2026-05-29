# Design: CI Portability Policy Path Closure

---

## Approach

Keep the fix at the fixture boundary:

- the live policy source remains `.config/ci/policies/cross-platform-portability.toml`;
- the test that proves policy-source absolute path tokens are allowed creates that same
  repo-relative path;
- no alias, wrapper, compatibility path, or extra allowlist is introduced.

This preserves the CI surface layout convergence while closing the hosted portability matrix
failure.

---

## Validation

- Run the focused failing test.
- Run the portability test module.
- Run OpenSpec strict validation and changed-scope policy.
- Observe GitLab `dev/master` pipelines after closeout.
