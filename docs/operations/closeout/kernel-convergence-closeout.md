# Kernel Convergence Closeout

- **Status**: active
- **Owner**: ops-maintainers
- **Doc Type**: reference
- **Last Updated**: 2026-05-08

## Purpose

This record closes the `task/kernel-convergence` worktree when the repository reaches the
kernel-convergence terminal state. It records the closure invariants, proof commands, and known
non-blocking lifecycle advisory so the work can be reviewed without reconstructing chat context.

## Scope

- Worktree: linked task worktree for `task/kernel-convergence`
- Branch: `task/kernel-convergence`
- Primary checkout role: coordination and integration root only
- Retired surface: `governance_kernel` remains intentionally removed

## Closure Invariants

- Repository governance is policy-profile driven, not restored through `governance_kernel`.
- Skill activation defaults to bounded human output; full routing data is opt-in.
- Docstring rules apply at full-repository quality scope through `pydoclint` and `docstr-coverage`.
- `pydoclint` emits concise success output and replays upstream detail only on failure.
- `docstr-coverage` and `pydoclint` expose explicit policy explanations.
- Docstring length is purpose-driven rather than uniform: API contracts, edge cases, and operational
  failure modes justify longer text; self-evident private helpers stay short or undocumented.
- Module-layout divider spacing has one rule source shared by validation and normalization: two
  blank lines only when a divider is directly adjacent to a top-level definition or decorator, and a
  single blank line otherwise.
- OpenSpec post-archive warnings keep default output bounded; full pending lifecycle detail remains
  recoverable through `git status --short openspec/changes`.
- Task-closeout audit output includes a `closeability` state so operators can distinguish clear,
  actionable, and blocked endings without parsing every counter.
- The uncached closure profile proves policy success without relying on cached Mermaid or
  quality-gate outputs.
- Machine-readable activation detail remains available through `--write-manifest` and active
  governance-facts manifests.

## Skill Activation Output Contract

Default operator output is a fixed-size summary:

- Activation source.
- Requested, matched, and unmatched path counts.
- Bounded active skill list.
- Obligation counts by phase.
- Pointer to verbose output or the active manifest.

Detailed output remains available through `--verbose` or `--details` on
`di-effect control-plane check skill-activation`. Frontloaded command-plane summaries stay brief by
default and switch to detailed output only when verbose output is requested.

## Proof Commands

| Area                    | Command                                                                                                                                                                                                                                           | Required Result             |
| ----------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | --------------------------- |
| Skill activation output | `./di-effect control-plane check skill-activation --working-tree-scope`                                                                                                                                                                           | Passes with bounded summary |
| Targeted tests          | `pytest --no-cov tests/unit/di_effect_tooling/repo/runtime/skill_activation/test_reporting.py tests/unit/di_effect_tooling/repo/control_plane/checks/guidance/test_skill_activation.py tests/unit/di_effect_cli/test_command_plane_governance.py` | Passes                      |
| Docstring policy        | `./di-effect repo check quality pydoclint --explain-policy`                                                                                                                                                                                       | Passes                      |
| Coverage policy         | `./di-effect repo check quality docstr-coverage --explain-policy`                                                                                                                                                                                 | Passes                      |
| Closure proof           | `./di-effect policy run --profile kernel-convergence-closure`                                                                                                                                                                                     | Passes                      |
| Uncached closure proof  | `./di-effect policy run --profile kernel-convergence-closure-uncached`                                                                                                                                                                            | Passes                      |
| Command imports         | command registry import smoke                                                                                                                                                                                                                     | Passes                      |
| Retired kernel          | `governance_kernel` file and registry reference scan                                                                                                                                                                                              | No live references          |

## OpenSpec Advisory

The OpenSpec completeness check can report that no active change folders remain while pending
lifecycle mutations indicate a post-archive workspace before commit. This advisory is non-blocking
for this closeout state because the archive lifecycle has already converged and the remaining
condition is commit-bound local state. The check must not be weakened or faked.

Default advisory output is intentionally bounded. When the pending path list is larger than the
operator summary cap, use `git status --short openspec/changes` to inspect the complete path set.

## Close Condition

This AI session is closeable when the proof commands above pass after the final code and docs
changes, and the `governance_kernel` retirement scan still reports no live references.
