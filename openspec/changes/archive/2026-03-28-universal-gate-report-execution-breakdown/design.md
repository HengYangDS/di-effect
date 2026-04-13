# Design: Universal gate report execution breakdown

## Context

The universal gate now produces two useful telemetry streams:

1. `universal_gate.plan` rows describe which claims, proof sets, projections, and construction sets
   were selected; and
1. `universal_gate.run` rows describe whether a compiled plan succeeded or failed for one caller,
   stage, and path set.

That telemetry is already sufficient for reporting. The missing piece is a stable summarizer that
turns raw event rows into a retained operational artifact.

The summarizer should stay derived and offline. It should explain what the universal gate is doing,
not change what the universal gate does.

______________________________________________________________________

## Decisions

1. Reuse existing telemetry; do not invent a second reporting event model.
   The report reads only `universal_gate.plan` and `universal_gate.run` rows.
1. Emit both JSON and Markdown.
   JSON supports downstream tooling; Markdown provides a readable retained artifact.
1. Keep tightening cues descriptive.
   The report can show which proof sets first appear at which stage and from which sources, but it
   must not mutate routing or execution semantics.
1. Keep report generation off the universal-gate critical path.
   The report is a follow-on summarization step, not a new blocking requirement for hook or CI
   callers.

______________________________________________________________________

## Verification

- `openspec validate --changes`
- `python -m pytest --no-cov tests/unit/scripts/test_generate_universal_gate_report.py tests/unit/scripts/test_run_universal_gate.py`
