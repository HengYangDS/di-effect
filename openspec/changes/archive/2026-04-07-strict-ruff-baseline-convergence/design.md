# Design: Strict Ruff Baseline Convergence

______________________________________________________________________

## Context

The shortest safe path is not a repository-wide style cleanup. The strict audit
lane already exposes a canonical `--refresh-baselines` path for the tracked Ruff
strict baseline, and the full-policy failure that followed was a routing issue:
the policy assembler let `pydoclint` fall back to whole-repo scope even though
the current diff was available and contained no eligible Python targets.

The change therefore needs one baseline refresh, one narrow policy-step routing
fix, one regression test, and the standard generated-artifact refreshes that
follow any tracked change addition.

______________________________________________________________________

## Goals / Non-Goals

**Goals:**

- Refresh the strict Ruff baseline through the canonical strict-audit surface.
- Keep full-policy execution scoped to relevant Python docstring targets when
  diff data is already available.
- Clear the policy-blocking local YouTrack README path reference without
  pretending an untracked local override file is repository truth.
- Preserve standalone `run_pydoclint` CLI behavior.
- Close the task through local policy proof rather than broad unrelated cleanup.

**Non-Goals:**

- Fix the repository's historical pydoclint backlog.
- Redesign strict-audit orchestration.
- Change non-Ruff strict baseline artifacts.
- Introduce new policy toggles or new proof lanes.

______________________________________________________________________

## Decisions

- Use `python -m scripts.run.run_quality_strict_audits --refresh-baselines`
  instead of manual baseline editing.
- Patch `scripts/run/policy/python_steps.py` rather than
  `scripts/run/run_pydoclint.py` so the standalone CLI keeps its existing
  fallback contract.
- Add one full-mode regression test that proves docs-only diffs do not emit a
  `Check pydoclint` step when `changed_files` is already known.
- Convert the broken local README markdown link to inline local-path guidance
  plus the tracked example env link.
- Refresh generated policy artifacts with the existing repository generators
  instead of hand-editing derived files.

______________________________________________________________________

## Risks / Trade-offs

- [Risk] The policy route change could accidentally suppress `pydoclint` when
  diff scope is unavailable.
  Mitigation: keep the fallback path unchanged when `changed_files` is `None`.
- [Risk] Adding the OpenSpec change introduces generated metadata drift.
  Mitigation: refresh DocOS and RepoOS artifacts and rerun full policy.
- [Risk] Full policy may reveal the next governance blocker after each fix.
  Mitigation: converge one blocking gate at a time and stop on the first new
  failure.

______________________________________________________________________

## Migration Plan

1. Refresh the strict Ruff baseline through the canonical strict-audit command.
1. Patch pydoclint step routing to reuse available diff scope in full mode.
1. Add the regression test that locks the new step-selection behavior.
1. Normalize the blocking local YouTrack README path reference.
1. Create the minimal OpenSpec change and refresh derived artifacts.
1. Rerun full policy until the task reaches a clean local proof state.
