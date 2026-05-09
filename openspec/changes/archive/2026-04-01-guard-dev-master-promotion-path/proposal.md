# Proposal: Guard dev -> master promotion path

## Why

The repository already documents a single integration path: task branches merge into `dev`, and
`master` is promoted from `dev`. That rule failed in practice because hosted merge-request and
pull-request lanes did not enforce it. One direct task-to-`master` merge was enough to create two
conflicting states:

- `dev` stopped being the complete integration branch.
- `master` no longer represented a pure promotion from `dev`.

That is a policy failure, not a branch-user training issue. The repository needs one executable
guard that turns the documented rule into a CI-enforced invariant.

---

## What Changes

- Add one tracked branch-promotion policy file that declares release and integration branches.
- Add one shared policy helper plus one CI-facing check script that rejects non-`dev` sources for
  merge/pull requests targeting `master`.
- Route the check through `run_policy` so GitLab CI, GitHub Actions, and local CI emulation share
  one execution path instead of duplicating logic in hosted YAML.
- Add targeted regression coverage and update contributor/governance docs to state that the rule is
  CI-enforced.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-lane-execution`: change=hosted merge and pull request proof lanes targeting protected
  release branches MUST reject source branches outside the tracked integration set and MUST reuse
  one shared run-policy check surface across GitLab and GitHub; facet:lifecycle=validation,runtime;
  facet:surface=cli,docs; facet:consumer=human,agent; facet:authority=repo-local

---

## Impact

- [`.config/tooling/repo/branch_promotion.toml`][ref-1]
- `packages/di-effect-tooling/src/di_effect_tooling/repo/branch_promotion/policy.py`
  ([source][ref-2])
- `packages/di-effect-tooling/src/di_effect_tooling/repo/branch_promotion/cli` `promotion_policy.py`
  ([source][ref-3])
- [`packages/di-effect-tooling/src/di_effect_tooling/repo/policy/catalog`][ref-4]
- [`tests/unit/di_effect_tooling/repo/branch_promotion/`][ref-5]
- [`docs/onboarding/contributing.md`](../../../../docs/onboarding/contributing.md)
- [`rules/guidelines/quick_reference.md`][ref-6]
- [`rules/guidelines/context_rationale.md`][ref-7]
- [`docs/guides/reference/code-quality-report.md`][ref-8]

[ref-1]: ../../../../.config/tooling/repo/branch_promotion.toml
[ref-2]: ../../../../packages/di-effect-tooling/src/di_effect_tooling/repo/branch_promotion/policy.py
[ref-3]: ../../../../packages/di-effect-tooling/src/di_effect_tooling/repo/branch_promotion/cli/promotion_policy.py
[ref-4]: ../../../../packages/di-effect-tooling/src/di_effect_tooling/repo/policy/catalog
[ref-5]: ../../../../tests/unit/di_effect_tooling/repo/branch_promotion/
[ref-6]: ../../../../rules/guidelines/quick_reference.md
[ref-7]: ../../../../rules/guidelines/context_rationale.md
[ref-8]: ../../../../docs/guides/reference/code-quality-report.md
