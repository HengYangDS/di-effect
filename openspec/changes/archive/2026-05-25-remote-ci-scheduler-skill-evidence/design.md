# Design: Remote CI Scheduler Skill Evidence

---

## Decision

Extend skill opportunity evidence mining with one structured existing-skill residual path for remote
CI scheduler observations.

`skill-scan` will parse retained JSONL rows under `var/evidence/ci/remote-pipelines.events.jsonl`.
When the last parseable remote CI observation in file order reports a scheduler residual, manual
retry requirement, retry requirement, or a stuck remote `created` state, it will emit an opportunity
row for `di-effect-ci-runtime-parity-diagnosis` with category `evidence_existing_skill`.

The scanner remains read-only and local. Operators or existing closeout flows can retain evidence
there, but the scanner will not call GitLab, GitHub, or any hosted API.

---

## Rationale

This follows the Tao chain:

- Subject first: the observed residual is `ci-runtime-parity`, not a new skill subject.
- Contract second: the existing activation contract keeps one primary skill owner.
- Evidence third: retained JSONL carries the remote provider facts without making chat history
  authoritative.
- Evolution last: `skill-scan` turns the residual into an actionable row, and `skill-sync` can
  project it to the owning skill without inventing another backlog.

The change adds a category only because the previous evidence taxonomy could report unknown skill
names, uncovered paths, or meta-skill issues, but could not report a concrete residual that already
has a primary owner.

---

## Evidence Shape

Each JSONL row should be a compact observation, for example:

```json
{"event":"remote_ci_pipeline_observation","provider":"gitlab","pipeline_id":1997,"ref":"master","sha":"a764c4ec","status":"success","manual_retry_required":true,"recovery_action":"retry"}
```

The scanner treats the last parseable remote CI observation in file order as the unresolved residual
posture. The next clean observation in file order closes the live opportunity.

---

## Validation

- Focused tests for remote CI evidence mining and existing-skill task projection.
- `skill-scan --check` and `skill-proof --check --fail-on-findings`.
- OpenSpec validation and archive checks.
- Changed-scope policy.
