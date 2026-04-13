# Tasks: Universal gate report execution breakdown

## Status

- State: archived
- Progress: 5/5 completed
- Last Updated: 2026-03-28

______________________________________________________________________

## Completed Work

______________________________________________________________________

## 1. Change Preparation

- [x] 1.1 Record the reporting gap between retained universal-gate telemetry and operator-readable
  execution summaries.
- [x] 1.2 Add proposal, design, task, and delta spec scaffolding for the reporting surface.

______________________________________________________________________

## 2. Implementation

- [x] 2.1 Add a report generator that summarizes universal-gate plan/run telemetry into JSON and
  Markdown outputs.
- [x] 2.2 Derive source, stage, failure, proof-frequency, and tightening-cue views from the
  retained telemetry without changing universal-gate runtime behavior.

______________________________________________________________________

## 3. Verification

- [x] 3.1 Re-run targeted OpenSpec and universal-gate reporting tests, then archive the change once
  the reporting surface is fully validated.
