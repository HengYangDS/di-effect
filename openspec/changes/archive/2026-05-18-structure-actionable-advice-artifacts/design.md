# Design: Structure Actionable Advice Artifacts

---

## Context

`FilesystemAdviceProducer` is already the concrete local advice boundary for governance and shared
transition filesystem runtimes. It writes a bounded JSON artifact from the transition plan and
evidence bundle, and the runtime projects only the artifact ref.

The current artifact has the right safety posture but weak action ergonomics: one row says to review
before provider action, without tying that advice to the evidence ref, replay command, risk, or
explicit confirmation requirement that a continuation agent should carry forward.

## Decisions

1. Keep `recommendations` as the canonical row list and enrich each row instead of adding a second
   parallel `actions` list.
1. Preserve the `di-effect.governance.filesystem.advice.v1` schema version because the change is
   additive and keeps existing fields stable.
1. Use only plan/evidence-derived values: subject counts, proof counts, bounded evidence refs,
   bounded replay commands, and static provider-boundary facts.
1. Emit one primary mode-specific row and, when proof or replay context exists, one local proof
   replay row.
1. Keep `next_command` empty when no replay command is available rather than inventing a command.
1. Repeat confirmation and unsupported-action posture per row so each row is self-contained for
   agentic handoff, while preserving the existing top-level posture fields.

## Boundaries

- Rows are advice records, not executable plans.
- `next_command` is a replay hint copied from explicit evidence, not an instruction to execute.
- Provider execution, provider persistence, mutation, rollback, block mode, and auto mode remain
  unsupported.
- The implementation stays current-runtime-safe and does not add a new dependency or compatibility
  surface.

## Proof Plan

- Add focused unit assertions for row shape, evidence anchor, next command, risk, confirmation, and
  unsupported-action fields.
- Run the filesystem adapter and external CLI governance tests.
- Run focused formatting/lint/runtime-floor/OpenSpec checks before closeout.
