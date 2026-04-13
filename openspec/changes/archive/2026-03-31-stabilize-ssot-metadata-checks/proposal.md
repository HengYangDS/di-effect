# Proposal: Stabilize SSOT metadata checks

## Why

The SSOT metadata proof surface had drift in two places.

- `scripts.checks.check_ssot_metadata` assumed explicit markdown paths or broad directory roots,
  which left changed-scope versus repo-wide behavior implicit.
- governed docs had partially normalized `Reference map` metadata, but the proof contract did not
  state that requirement explicitly and did not model ADR-friendly freshness aliases across current
  and legacy ADR roots.

That combination made the lane harder to trust: changed-only runs could overscan, broad doc-check
plans could pass root directories instead of real markdown targets, and metadata normalization work
could not be expressed as one stable contract.

______________________________________________________________________

## What Changes

- require governed SSOT docs to publish `Status`, `Reference map`, and freshness metadata through
  the SSOT metadata proof surface
- accept `Last Updated` for ordinary docs and `Last Updated`, `Date`, or `Updated` for ADR records
  under current and legacy ADR roots
- make `check_ssot_metadata` default to changed-scope resolution when no explicit paths are passed,
  add explicit `--all`, and add `--warn-only` advisory mode
- update doc-check planning and docs policy catalog helpers to pass explicit markdown targets when
  known and degrade broad root fallback to `--all --warn-only`
- codify the parser-stable SSOT metadata block in repository guidelines, operator docs, and
  contributor guidance
- refresh governed docs and generated reporting surfaces so the stored metadata matches the proof
  contract

Out of scope:

- changing non-SSOT markdown governance policy
- redesigning CLI output beyond reuse of the existing governed report helpers
- editing governed docs beyond metadata normalization and canonical link cleanup

______________________________________________________________________

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `document-lifecycle`: change=governed SSOT documents MUST expose `Status`, `Reference map`, and a
  freshness field through the tracked metadata proof, with ADR-friendly `Date` and `Updated`
  aliases accepted for ADR records; facet:lifecycle=validation; facet:surface=docs,cli;
  facet:consumer=human,agent; facet:authority=repo-local
- `proof-lane-execution`: change=SSOT metadata proof lanes MUST keep changed-scope behavior explicit
  and MUST use `--all --warn-only` when repo-wide doc planning only has broad SSOT roots rather
  than explicit markdown targets; facet:lifecycle=runtime,validation; facet:surface=cli,policy;
  facet:consumer=human,agent; facet:authority=repo-local

______________________________________________________________________

## Impact

- `docs/_generated/quality_tooling_inventory.md`
- `docs/_generated/governance_mapping.md`
- `docs/_meta/registry.toml`
- `docs/architecture/README.md`
- `docs/architecture/architecture-layers.md`
- `docs/architecture/framework-overview.md`
- `docs/architecture/implementation-reference.md`
- `docs/architecture/implementation-roadmap.md`
- `docs/architecture/lifecycle-and-diagnostics-health-checks.md`
- `docs/architecture/lifecycle-and-diagnostics.md`
- `docs/architecture/type-system.md`
- `docs/dec/templates/dec-template.md`
- `docs/guides/data-platform/data-platform-fast-read.md`
- `docs/guides/data-platform/platform-architecture-and-contracts.md`
- `docs/onboarding/contributing.md`
- `docs/operations/notice.md`
- `docs/operations/registry-guide.md`
- `docs/planning/ecosystem/archive/authority-lock-gitlab-single-master-plan.md`
- `docs/planning/ecosystem/archive/enterprise-agentic-full-picture-blueprint.md`
- `docs/planning/ecosystem/archive/information-architecture-canonicalization-plan.md`
- `docs/planning/ir/ir-execution-plan/cross-agent-coordination.md`
- `docs/planning/ir/ir-execution-plan/data-platform-scenario-mapping.md`
- `docs/planning/ir/ir-execution-plan/effort-risk-decisions-and-references.md`
- `docs/planning/ir/ir-execution-plan/executive-summary-and-goals.md`
- `docs/planning/ir/ir-execution-plan/stage-0-1-implementation-tasks-and-footprint.md`
- `docs/planning/ir/ir-execution-plan/stage-2-6-detailed-plan.md`
- `docs/planning/ir/ir-execution-plan/stage-2-6-execution-breakdown.md`
- `docs/planning/ir/ir-execution-plan/stage-plan-month-1.md`
- `openspec/changes/stabilize-ssot-metadata-checks/`
- [`rules/guidelines/context_rationale.md`](../../../../rules/guidelines/context_rationale.md)
- [`rules/guidelines/metadata.md`](../../../../rules/guidelines/metadata.md)
- `scripts/checks/check_ssot_metadata.py`
- `scripts/generate/generate_governance_mapping.py`
- `scripts/run/doc_checks_plan.py`
- `scripts/run/policy/step_catalog_docs.py`
- `tests/unit/scripts/test_check_ssot_metadata.py`
- `tests/unit/scripts/test_doc_checks_plan_integrity.py`
- `tests/unit/scripts/test_generate_governance_mapping.py`
- `tests/unit/scripts/test_policy_step_catalog_docs.py`
- `tests/unit/scripts/test_run_doc_checks_fast.py`
