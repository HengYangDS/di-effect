# Design: Pre-Push Full Policy Timing Budget

---

## Context

The hook timing chain records `stage_seconds`, builds fixed budget checks, persists JSONL telemetry,
and lets `skill-scan` treat the latest parseable top-level budget overrun as a bounded `evaluate`
meta-skill signal. That is the right feedback loop, but the full policy publication gate is not the
same subject as ordinary serial routing.

The governed behavior belongs to `proof-lane-execution`: pre-push proof lanes must keep protected
publication gates intact while making timing regressions attributable to the right stage.

---

## Goals / Non-Goals

**Goals:**

- Separate full policy timing from ordinary serial step timing.
- Preserve full-policy proof semantics and protected publication ordering.
- Keep hook timing telemetry deterministic and machine-readable.

**Non-Goals:**

- Add a second skill opportunity scanner path.
- Reclassify all policy timing evidence.
- Add operator-facing budget environment switches.

---

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - The `proof-lane-execution` capability owns proof-lane and hook timing behavior.

- Repo-local extensions retained:

  - `.githooks/_pre_push/*` remains the local pre-push runtime owner.
  - `di-effect repo opportunity skill-scan` remains the portfolio feedback-loop consumer.

- Rejected parallel workflow:

  - A separate skill discovery registry for hook latency is unnecessary. The existing timing JSONL
    and scanner evidence path already provide the Chronicle-to-evolve loop.

---

## Decisions

- Use `policy_full` as the stage key because it names the protected publication proof surface rather
  than the implementation detail `policy_full_triggered`.
- Keep `serial_steps` for routing, collaboration hardening, changed-only policy, and changed-test
  serial work.
- Set the `policy_full` budget below the total pre-push budget so the hook can distinguish full
  policy pressure from overall hook pressure without allowing the total lane to grow unbounded.
- Initialize `policy_full` in runtime state so telemetry payloads keep stable stage names even when
  the full policy step is skipped.

---

## Risks / Trade-offs

- A separate stage can make timing output longer. Mitigation: it adds one stable key and removes
  ambiguity from the most expensive publication step.
- The budget may still be exceeded if full policy gets slower. Mitigation: that remains a real
  feedback-loop residual for future optimization rather than a generic serial-step warning.

---

## Migration Plan

- Update the pre-push stage key and budget defaults.
- Add focused unit coverage for budget defaults and the full-policy planning step.
- Run focused hook tests, OpenSpec validation, skill gates, and changed-scope policy.

---

## Open Questions

- None.
