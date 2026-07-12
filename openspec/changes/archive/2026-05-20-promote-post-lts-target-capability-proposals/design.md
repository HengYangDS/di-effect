# Design: Promote post-LTS target capability proposals

---

## Context

The extraction corpus queued pack ledger ranks `post-lts/target-capability-proposals` first. Its
extraction corpus files contain two useful seeds:

- final quant platform target architecture;
- changed-scope proof graph pilot.

Those seeds should not be copied wholesale. The durable absorption is a smaller contract: structured
target architecture values, executable comparison semantics, live spec requirements, and tracked
extraction corpus resolution evidence.

## Decisions

1. Keep Python 3.12+ as the target epoch. New target work optimizes for Python 3.12+ and treats
   legacy compatibility as migration residue, not as a co-equal design center.
1. Make target architecture structured. The selected quant path is represented by a small Python
   contract with DolphinDB, SeaTunnel, engine policy, compute roles, execution artifacts, and role
   membrane records.
1. Keep execution IR downstream from semantic IR. The target distinguishes transition, ingest,
   warehouse execution, Python compute, quality, metadata emission, and service projection
   artifacts. Substrait remains logical-only.
1. Make changed-scope backend adoption evidence-driven. A candidate proof graph backend cannot
   advance if it misses repo-local policy gates, tests, targets, or skipped-target explanations.
1. Close extraction corpus as evidence, not as deletion. Resolution entries close the queued pack
   paths as absorbed target-pack evidence. The archived extraction worktree worktree remains
   retained until a separate preservation/deletion decision.

## Consequences

- Agents can start from package code and live specs instead of reading extraction corpus history.
- Target backend choices become checkable contracts without executing target backends.
- Strict push failures around stale extraction corpus context should drop because deferred
  extraction corpus paths become tracked resolution evidence.
