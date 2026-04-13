# Design: Guard dev -> master promotion path

## Context

The branch topology is simple by design:

1. task branches are disposable implementation branches;
1. `dev` is the only integration branch; and
1. `master` is a release promotion branch.

The failure mode came from mixing policy declaration and policy enforcement. The workflow was
documented, but the hosted proof lane still allowed a task branch to target `master` directly.

______________________________________________________________________

## Decisions

1. Branch-role truth lives in one policy file.
   Release targets and integration sources are declared once in
   [`.config/tooling/repo/branch_promotion.toml`](../../../../.config/tooling/repo/branch_promotion.toml).
1. Hosted-provider detection stays in code, not in TOML.
   GitLab and GitHub env contracts are runtime concerns, so the check resolves provider context in
   Python while reusing the shared branch-role policy.
1. Enforcement runs through `run_policy`.
   The branch-promotion guard becomes one normal policy step so hosted CI, local CI emulation, and
   direct operator validation all execute the same code path.
1. Targets outside the managed release-promotion scope stay out of scope.
   Merge/pull requests that do not target the tracked integration or release branches should skip
   cleanly for this release-promotion guard, while later review-branch rules may still govern
   `submit/* -> dev`.

______________________________________________________________________

## Verification

- `openspec validate --changes`
- `python -m pytest tests/unit/scripts/test_check_branch_promotion_policy.py -q --no-cov`
- `python -m scripts.run.run_policy --mode fast --changed-only`
