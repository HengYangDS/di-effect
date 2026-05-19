# Design: agentic-efficiency-preflight-mechanisms

---

## Decisions

### Strict-push failure classification

Promotion-readiness already owns the strict-push precursor graph. The smallest owner-preserving
change is to extend each gate row with a stable `failure_class` and then project a compact
`failure_summary`. This keeps command execution in the existing readiness surface and avoids a new
proof lane.

### Local artifact sink posture

The existing artifact graph already knows which generated artifacts are local sinks under
`var/artifacts`. The readiness payload can derive missing local sink refs without creating them.
Missing sinks are advisory until the corresponding read-only check fails, at which point the gate
failure retains its existing blocking semantics.

### OpenSpec live-spec diff guard

The guard compares changed live spec diffs against the branch base and working tree. It blocks
removed scenario headings in `openspec/specs/*/spec.md` unless the changed OpenSpec delta surface
contains `## REMOVED Requirements` or `## RENAMED Requirements`. This targets the concrete failure
class observed after archive: accidental replacement of a full requirement body by a narrow modified
delta.

The guard is repo-local validation. It does not replace official OpenSpec archive/apply semantics.

### Taxonomy cleanup

Taxonomy changes stay inside capability metadata and live spec purpose text. They do not introduce
new families or capability owners in this batch. Routing examples and split signals can land in
post-LTS governed slices after the current placeholders and unclear purposes are removed.

## Rollback

The change is additive. Rollback is one commit revert. The only blocking behavior added to strict
publication is the live-spec diff guard; if it over-blocks a legitimate scenario removal, the
correct fix is to add an explicit `REMOVED` or `RENAMED` OpenSpec delta rather than bypass the
guard.
