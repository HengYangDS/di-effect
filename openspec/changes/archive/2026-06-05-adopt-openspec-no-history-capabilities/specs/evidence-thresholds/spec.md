## ADDED Requirements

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
