# repository-checks Specification

## Purpose

Define what the repository's own check sessions enforce relative to the proof's gates, so that a
change that passes the local checks is not refused by a gate for a rule the repository had silenced.

## Requirements

### Requirement: Local checks do not silence a rule a proof gate enforces

The repository's configuration of a check tool SHALL NOT ignore a rule that a proof gate enforces
with the same tool. A file that the gate refuses for such a rule MUST also be reported by the
repository's own session of that tool.

#### Scenario: An overlong line is reported locally

- **WHEN** a Python line is longer than 100 characters, also inside a string, and the repository's
  lint session runs
- **THEN** it reports the line as too long, as the proof's static gate does
