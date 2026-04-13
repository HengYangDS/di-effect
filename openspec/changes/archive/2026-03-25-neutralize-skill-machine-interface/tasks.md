# Tasks: Neutralize Skill Machine Interface

______________________________________________________________________

## Status

- State: archived
- Progress: 8/8 completed
- Last Updated: 2026-03-25

______________________________________________________________________

## Completed Work

______________________________________________________________________

## Change Preparation

- [x] 0.1 Confirm scope stays limited to the canonical tracked skill interface contract and does not grow into vendor-wrapper generation.
- [x] 0.2 Confirm the delta specs cover agentic consumption, governance truth, and proof obligations end to end.
- [x] 0.3 Confirm existing validators and DocOS generators are extended rather than replaced.

______________________________________________________________________

## Implementation

- [x] 1.1 Rename tracked skill machine docs and sidecars from `agents/openai.yaml` to `agents/interface.yaml`, and update skill guidance that names the canonical file.
- [x] 1.2 Update schema, validation, manifest, and maintenance code to consume `interface.yaml` and reject backend-specific canonical skill filenames.
- [x] 1.3 Refresh registry and generated inventory artifacts so tracked machine-doc paths point to the neutral interface contract.

______________________________________________________________________

## Validation

- [x] 2.1 Run targeted tests and checks for backend-neutrality, machine-doc schema, sidecars, and manifest generation.
- [x] 2.2 Update task state and evidence after verification.

______________________________________________________________________

## Validation Evidence

- `openspec validate --all`
- `python -m scripts.checks.check_agent_backend_contract`
- `python -m scripts.checks.check_machine_doc_schema`
- `python -m scripts.checks.check_doc_sidecars`
- `python -m pytest --no-cov tests/unit/di_effect_tooling/test_docs_manifest.py tests/unit/di_effect_tooling/test_format_selection.py tests/unit/scripts/test_check_agent_backend_contract.py tests/unit/scripts/test_check_doc_sidecars.py tests/unit/scripts/test_check_machine_doc_schema.py`
