# Design: Framework Selection Retirement

---

## Context

The repo already encodes several facts:

1. Python runtime floor is `>=3.12,<3.15`.
1. Pixi is the tracked host environment substrate.
1. root `uv` is explicitly non-managed.
1. version-suffixed optional Pydantic terminal support is retired.
1. optional groups are resolver and proof lanes, not architecture admission authority.
1. framework membranes already exist as provider-boundary contracts.
1. config format policy already separates TOML, JSON, `.env`, and tool-bound YAML.

The missing artifact is a compact matrix that turns those facts into day-to-day selection and
retirement rules.

---

## Decision

Add BP-037 and a provider-boundaries spec delta.

The matrix states:

1. dependency files are projections;
1. frameworks enter by role membrane;
1. Pydantic is optional boundary validation, not core truth;
1. Pydantic Settings is only a possible edge settings provider after membrane admission;
1. `attrs` remains the default value-object framework;
1. dataclasses are limited to stdlib-only bootstrap or external-interface needs;
1. Great Expectations, Soda, and Pandera are optional probes below `QualityCheckIR`; and
1. requirements files must name their source authority and regeneration command.

---

## Boundaries

This change does not add, remove, or promote a dependency. It only defines how a dependency may be
promoted or retired.

The blueprint does not claim that quality probes, settings frameworks, or target platform engines
are current support. They remain resolver lanes, probes, or target roles until a named OpenSpec
change lands code, proof, evidence, and local closeout.

---

## Alternatives Considered

### Promote Pydantic Settings As The Configuration Framework

Rejected. The repo already has command-plane config precedence, TOML/JSON/.env loaders, and typed
contracts. Pydantic Settings may be useful at runtime edges, but it should not own core config,
policy, DI, or semantic contracts.

### Retire Great Expectations And Soda From All Dependency Surfaces Immediately

Rejected for this phase. They may still be useful resolver-lane probes while adapter compatibility
is investigated. The important ruling is that they do not own quality meaning.

### Collapse All Requirements Files Immediately

Rejected for this phase. The terminal issue is split authority, not the mere existence of multiple
projection files.
