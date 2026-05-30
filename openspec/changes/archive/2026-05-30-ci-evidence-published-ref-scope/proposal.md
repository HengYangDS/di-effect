# Proposal: CI Evidence Published Ref Scope

---

## Why

CI evidence freshness must be scoped to refs that hosted CI can observe. The previous freshness rule
compared retained GitLab evidence with local `dev` and `master` heads. That is too early in the
publication lifecycle: after a local closeout commit but before `git push`, hosted CI cannot have a
successful pipeline for the new local SHA.

The check should compare retained evidence with published remote-tracking refs, while reporting the
public branch names as `dev` and `master`.

---

## What Changes

In scope:

- Resolve freshness expectations from `origin/dev` and `origin/master`.
- Preserve report labels as `dev` and `master`.
- Add focused coverage that the resolver does not use unpublished local branch heads.

Out of scope:

- Changing the remote CI evidence JSONL format.
- Fetching remote refs from `skill-scan`.
- Creating a new skill, relation, or datastore.

---

## Capabilities

### New Capabilities

No new capabilities.

### Modified Capabilities

- `agent-surface-contracts`: subject=remote-ci-evidence-freshness; reuse=extend; change=skill
  opportunity evidence freshness must compare retained CI success observations with published
  remote-tracking public refs rather than unpublished local branch heads; facet:lifecycle=runtime;
  facet:surface=skills; facet:consumer=agent; facet:authority=repo-local

---

## Impact

- Affected code/tests:

  - `packages/di-effect-tooling/src/di_effect_tooling/repo/opportunity/skill_evidence.py`
  - `tests/unit/di_effect_tooling/repo/opportunity/test_remote_ci_evidence.py`
  - `openspec/changes/ci-evidence-published-ref-scope/specs/agent-surface-contracts/spec.md`

- Interfaces, migrations, or operational risks:

  - Pre-push local commits no longer create impossible freshness residuals before hosted CI exists.
  - After remote refs advance, the same scanner rule still requires retained success evidence for
    the published public branch SHAs.
