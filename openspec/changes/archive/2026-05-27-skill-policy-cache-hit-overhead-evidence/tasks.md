# Tasks: Skill Policy Cache-Hit Overhead Evidence

---

## Status

- State: archived
- Progress: 8/8 completed
- Last Updated: 2026-05-27

---

## Change Preparation

- [x] 0.1 Confirm the gap is evidence-detail loss, not missing skill ownership or routing coverage.
- [x] 0.2 Confirm the change reuses existing policy timing telemetry and bounded JSONL readers.

---

## Implementation

- [x] 1.1 Preserve bounded `slowest_cached` detail in hook timing policy context.
- [x] 1.2 Update skill evolution guidance so slow cache-hit probe cost is interpreted as overhead
  evidence.
- [x] 1.3 Add the OpenSpec scenario for cache-hit overhead detail.

---

## Validation

- [x] 2.1 Add focused unit coverage for `slowest_cached` source detail.
- [x] 2.2 Run focused opportunity tests, skill-scan, skill-proof, skill activation, OpenSpec
  validation, docs checks, and changed-scope policy.
- [x] 2.3 Archive the OpenSpec change and rerun post-archive gates before closeout.
