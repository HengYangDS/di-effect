# Proposal: CI Evidence Freshness Scan

---

## Why

Remote CI evidence is now retained through `var/evidence/ci/remote-pipelines.events.jsonl`, and
`skill-scan` can route scheduler/runtime residuals to `di-effect-ci-runtime-parity-diagnosis`. The
remaining gap is freshness: a public branch can be fixed and GitLab can show successful `dev` and
`master` pipelines, while the local retained evidence stream still lacks successful observations for
the current public branch SHAs.

That creates a false closeout posture. The scanner sees no unresolved residual rows, but it has not
proved that the current public branch CI success evidence was retained. This change keeps the
storage primitive and adds a bounded local comparison between current public refs and retained CI
evidence.

---

## What Changes

In scope:

- Detect missing successful retained CI observations for current local `dev` and `master` SHAs when
  the remote CI evidence stream exists.
- Route that residual to `di-effect-ci-runtime-parity-diagnosis` using the existing
  `ci_runtime_residual_evidence` issue shape.
- Treat a subsequent successful pipeline observation for the same ref/SHA as closure evidence.
- Keep scanner execution local and read-only; provider API calls remain in
  `di-effect ci evidence gitlab-pipelines`.
- Align the convergence next gate with job-inclusive CI evidence capture.

Out of scope:

- Replacing JSONL with a database, projection, index, or parser dependency.
- Calling GitLab/GitHub APIs from `skill-scan`.
- Creating or renaming skills.
- Making missing CI evidence fatal in fresh checkouts where no retained remote CI stream exists.

---

## Capabilities

### New Capabilities

No new capabilities.

### Modified Capabilities

- `agent-surface-contracts`: subject=remote-ci-evidence-freshness; reuse=extend; change=skill
  opportunity evidence mining must surface missing successful retained CI observations for current
  public `dev`/`master` SHAs and close the residual only with same-ref/SHA success evidence;
  facet:lifecycle=runtime; facet:surface=skills; facet:consumer=agent; facet:authority=repo-local

---

## Impact

- Affected code/tests:

  - `packages/di-effect-tooling/src/di_effect_tooling/git/commands/refs.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/opportunity/evidence/remote_ci.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/opportunity/skill_evidence.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/opportunity/_skill_convergence.py`
  - `tests/unit/di_effect_tooling/repo/opportunity/test_remote_ci_evidence.py`
  - `.config/tooling/repo/skill_proofs.toml`
  - `openspec/changes/ci-evidence-freshness-scan/specs/agent-surface-contracts/spec.md`

- Interfaces, migrations, or operational risks:

  - Existing remote CI evidence files with stale public-branch observations can now surface a CI
    runtime skill opportunity until
    `di-effect ci evidence gitlab-pipelines --ref dev --ref master --include-jobs` records
    successful current-sha observations.
  - Fresh checkouts without the retained evidence file remain silent; evidence capture remains an
    explicit closeout action rather than a provider-calling scanner side effect.
