# Design: Govern output surfaces

______________________________________________________________________

## Context

This change spans shared CLI presentation helpers, the governed output transport, and multiple
callers in check scripts, MCP commands, doctor surfaces, agent commands, and resource commands.
Before this work, the repository had the pieces needed for structured output, but the cross-surface
contract was still implicit. That left two concrete problems:

- human readers could see logically similar reports rendered through different local conventions
- agent or JSON consumers could not rely on one stable section tree across those report surfaces

The implementation already favors one narrow rule: preserve human terminal text while attaching
structured metadata at the transport boundary. The OpenSpec change should capture that rule as the
stable owner contract.

______________________________________________________________________

## Goals / Non-Goals

**Goals:**

- establish one stable capability owner for governed multi-line report surfaces
- define a canonical report payload that supports both human rendering and agent metadata
- preserve existing human-facing report text instead of introducing aesthetic-only churn
- keep the transport contract additive so JSON consumers gain structure without losing message text

**Non-Goals:**

- convert every one-line status emission into a structured report
- redesign command workflows or change validation semantics
- add a second report DSL, decorator system, or vendor-specific output wrapper

______________________________________________________________________

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - `openspec new change govern-output-surfaces`
  - `openspec instructions <artifact> --change govern-output-surfaces --json`
  - `openspec validate --changes`

- Repo-local extensions retained:

  - `di_effect_tooling.cli.presentation` for canonical section rendering
  - `di_effect_tooling.cli.output.emit_report` for governed report transport behavior
  - repository policy lanes that verify changed-only compliance and output-surface regressions

- Rejected parallel workflow:

  - a separate bespoke reporting workflow or schema outside tracked OpenSpec and the shared CLI
    helpers was rejected because it would duplicate lifecycle authority and fragment output
    ownership again

______________________________________________________________________

## Decisions

- Decision: Create one new `output-governance` capability.
  Rationale: neighboring capabilities cover proof execution, agent entrypoints, or MCP/runtime
  boundaries, but none owns the shared section-based report contract itself.
- Decision: Treat the canonical payload as title + optional summary + ordered sections.
  Rationale: this is the smallest stable model that captures report hierarchy, rows, body text, and
  bullets without overfitting to any single caller.
- Decision: Render human text from the same section payload passed to the transport layer.
  Rationale: one tree prevents human and agent views from drifting.
- Decision: Preserve plain terminal report text exactly and add structure only through additive
  `report_*` metadata at `emit_report(...)`.
  Rationale: operators keep readable output, while JSON consumers gain reliable metadata without
  another projection path.
- Decision: Limit this change to governed multi-line reports.
  Rationale: one-line status logs and generic log transport need separate scope if they later need a
  similar contract.

______________________________________________________________________

## Risks / Trade-offs

- Risk: a new capability increases taxonomy surface area.
  Mitigation: keep the owner narrow and scoped to governed multi-line report structure and
  transport, not to all logging behavior.
- Risk: callers may add report metadata inconsistently.
  Mitigation: centralize section construction in shared helpers and validate representative
  callsites with unit tests and policy lanes.
- Risk: presentation cleanup could accidentally change human-visible text.
  Mitigation: preserve existing report wording and treat human text drift as a regression.

______________________________________________________________________

## Migration Plan

- keep the active change scoped to the shared output helpers and representative governed callsites
- validate the change through targeted tests plus `python -m scripts.run.run_policy --mode fast --changed-only`
- promote the delta into a live `openspec/specs/output-governance/` capability during archive or
  the follow-up spec sync step

______________________________________________________________________

## Open Questions

- Should future one-line status surfaces adopt a similar canonical payload, or stay intentionally
  outside governed report output?
