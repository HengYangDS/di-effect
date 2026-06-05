# Evidence Thresholds Specification

---

## Purpose

Evidence visibility, retained drill artifacts, and completeness thresholds.

---

## Requirements

### Requirement: Script Test Coverage Visibility

The repository MUST detect and report CI-used scripts under
[`packages/di-effect-tooling/src/di_effect_tooling/repo/commands/checks/`][implementation-command-checks]
and
[`packages/di-effect-tooling/src/di_effect_tooling/repo/commands/run/`][implementation-command-run]
that do not have a corresponding test under
[`tests/unit/di_effect_tooling/repo/commands/`][proof-command-tests].

#### Scenario: Untested gate script

- GIVEN a new script added to
  [`packages/di-effect-tooling/src/di_effect_tooling/repo/commands/checks/`][implementation-command-checks-new]
- WHEN the script inventory check runs
- THEN a warning MUST be emitted if no matching test file exists

### Requirement: Documentation Size Defaults Use the 800 or 1200 Contract

Repository documentation size governance MUST default to an 800-line soft threshold and a 1200-line
hard threshold unless an explicit policy override applies.

#### Scenario: Policy loads default doc thresholds

- GIVEN the documentation size policy loads its tracked defaults
- WHEN no narrower override is configured
- THEN the soft threshold MUST resolve to 800 lines
- AND the hard threshold MUST resolve to 1200 lines

#### Scenario: Oversized docs still hit the hard cap

- GIVEN a documentation file that exceeds the hard threshold
- WHEN the doc size check runs
- THEN the check MUST still report a hard-limit violation
- AND the raised defaults do not remove the hard governance cap

### Requirement: OpenSpec Full-Chain Drill Evidence Is Retained

The repository MUST provide one reusable OpenSpec full-chain drill that composes official
validation, repo-local validation, routing evidence, official schema/template proof, native MCP
smoke, actual MCP invocation evidence, bridge-status diagnostics, and runtime contract checks into
retained machine-readable and human-readable artifacts beneath the canonical OpenSpec artifact root.

#### Scenario: Full-chain drill reuses existing proof primitives

- GIVEN a maintainer runs the OpenSpec full-chain drill
- WHEN the drill executes
- THEN it MUST reuse existing official validate, repo-local check, routing-signal, schema, template,
  MCP smoke, bridge-status, probe, and runtime contract commands instead of reimplementing those
  checks inline
- AND the drill MUST surface a consolidated verdict from those reused commands

#### Scenario: Full-chain drill retains canonical evidence artifacts

- GIVEN the full-chain drill completes or partially fails
- WHEN it writes its outputs
- THEN it MUST persist a machine-readable report and a Markdown report beneath the canonical
  OpenSpec artifact root
- AND the retained report MUST reference the reused schema, template, routing, MCP invocation,
  bridge-status, probe, and runtime evidence artifacts that support its verdict

### Requirement: Evidence Threshold Adoption Requires Retained Verdict Context

Repository evidence-threshold governance MUST retain enough verdict context for maintainers to
understand why a proof artifact satisfies, warns, or fails a threshold without relying on transient
terminal output.

#### Scenario: retained evidence explains threshold verdicts

- GIVEN a proof or drill produces retained evidence under a canonical artifact root
- WHEN the evidence is used to satisfy an evidence threshold
- THEN the retained artifact MUST identify the threshold being evaluated
- AND it MUST include enough verdict context for a maintainer to distinguish pass, warning, and
  failure states without rerunning the proof

#### Scenario: threshold evidence stays inspectable after closeout

- GIVEN a task branch is closed out
- WHEN retained proof evidence is referenced as threshold support
- THEN the referenced evidence path MUST remain available through the committed workspace or
  preservation record
- AND threshold interpretation MUST NOT depend only on unretained terminal output

[implementation-command-checks]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/commands/checks/
[implementation-command-checks-new]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/commands/checks/
[implementation-command-run]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/commands/maintenance/
[proof-command-tests]: ../../../tests/unit/di_effect_tooling/repo/commands/
