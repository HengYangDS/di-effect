# Proposal: Bind Pipeline IR To The Compilation Boundary Its Tests Already Guard

## Why

`openspec/specs/pipeline-ir/spec.md` states eight requirements over fifteen scenarios, and none is
bound: no scenario carries an `- Acceptance:` line, and `pipeline-ir` is not in `BOUND`. The
orchestration test tree already exercises most of them — the compiled source models, the projection
bundle, the export boundaries, the provider registry and policies, the four adapter suites, and the
Dagster code-location integration test — but the spec cannot be refused by any of it, so a clause can
lose its test and the proof stays green.

Two clauses cannot be bound as written. "Backend Role Membranes Guard Capability And Proof Backends"
has no carrier beyond the data platform's frameworks: the membranes the tree records — SeaTunnel,
DolphinDB, OpenMetadata and Polars — are the data platform's, already bound under `ir-governance`,
and nothing records one for a proof graph, a workflow engine, or an agent platform, nor measures a
backend pilot before promotion. The capability-rail requirement's second scenario is a planning rule — "future IR
families MAY be planned only when their current-vs-target gap and proof obligations are explicitly
recorded" — which no test can refuse.

One sentence of the audit envelope has no test at all: `release.version` and `run_id` when the
pipeline carries them. The envelope module writes both, and no test reads them.

## What Changes

The capability goes from eight requirements and fifteen scenarios to seven and fourteen, and every
remaining scenario is bound.

- **REMOVE** "Backend Role Membranes Guard Capability And Proof Backends", with a migration note
  naming the membrane that is enforced and the place the removed judgment lives.
- **MODIFY** "Capability Rail Uses Compiler-Led IR And Evidence As The Reference Path": its second
  scenario is rewritten to the path the repository exercises, and the planning sentence moves to the
  design as a non-asserted note.
- **ADD** one scenario under "Mandatory Audit Envelope" for the pipeline's release and run identity,
  with the test that reads it.
- The other five requirements keep their text unchanged; the envelope requirement keeps its text and gains the added scenario; every scenario gains an `- Acceptance:` line.
- **ADD** one test that all four provider exports carry the compiled plan's order and edges.
- Add `pipeline-ir` to `BOUND` in `tests/unit/repository/test_spec_acceptance.py`.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `pipeline-ir`: one requirement is removed with its migration, one scenario is rewritten, one is
  added with its test, and the remaining scenarios gain acceptance lines naming the tests that
  already guard them.

## Impact

- `openspec/specs/pipeline-ir/spec.md`: one requirement removed, one scenario rewritten, one added,
  fourteen acceptance lines.
- `tests/unit/di_effect_data/ir/test_pipeline_ir.py`: one test added.
- `tests/unit/di_effect_orchestration/test_adapter_contracts.py`: two tests added.
- `tests/unit/di_effect_orchestration/test_airflow_adapter.py`: one test added.
- `tests/unit/di_effect_orchestration/test_export_boundaries.py`: one scan strengthened to any import
  form.
- `tests/unit/repository/test_spec_acceptance.py`: one entry added to `BOUND`.

Out of scope: adding a backend admission mechanism, judging backend pilots, and changing any
adapters or the compiled plan.
