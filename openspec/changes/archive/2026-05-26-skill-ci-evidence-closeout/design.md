# Design

---

## Decision

Add a GitLab pipeline evidence capture command under the existing CI command plane:

```bash
di-effect ci evidence gitlab-pipelines --project <project-id> --ref dev --ref master
```

The command reads pipeline facts through `glab api`, normalizes them into
`remote_ci_pipeline_observation` rows, and appends them to
`var/evidence/ci/remote-pipelines.events.jsonl`.

---

## Boundary

The command is an evidence capture surface, not a CI control surface:

- It may read provider status.
- It may append local ignored evidence.
- It must not cancel, retry, create, or mutate remote pipelines.
- It must not make `skill-scan` provider-aware.

This preserves the Tao split: GitLab is the remote projection surface, while retained evidence and
Chronicle remain local factual records.

---

## Why Not Scanner Provider Lookup

`skill-scan` should remain deterministic over repository and retained local evidence. If it queried
GitLab directly, the same checkout could produce different opportunity rows based on network
availability, auth state, provider rate limits, or a subsequent pipeline transition. Capturing
provider facts as JSONL keeps the scanner pure and makes closure evidence inspectable.

---

## Rejected Alternatives

- Manual JSONL editing only: rejected because it repeats brittle row shape knowledge in chat.
- New evidence database: rejected because the existing stream is append-only and query-bounded.
- Provider mutation command: rejected because cancel/retry belongs to explicit operator action, not
  evidence capture.
- New skill: rejected because the subject remains CI runtime parity with skill portfolio scanner
  support.
