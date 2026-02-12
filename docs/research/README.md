# Research

This folder holds independent research notes and vendor assessments.
These docs are not part of the SSOT corpus and are not normative.

## Relationship to SSOT

- Research documents are exploratory and may contain options, assumptions, or drafts.
- Promote only validated conclusions into SSOT (`docs/ssot`) with evidence.
- Promotion criteria and gating live in the research docs themselves.
- Normative wording in research is advisory; SSOT is the binding source.
- Research does not indicate implementation status; verify in SSOT and code.

---

## Scope

- External platform evaluations and release note summaries.
- Notes that may inform future SSOT updates.

---

## Catalog

| Category | Topic | Path | Status | Notes |
| --- | --- | --- | --- | --- |
| Vendor | DolphinDB | vendors/dolphindb/README.md | Draft | index + split sections for vendor fit |
| Platform | Governance | platform/governance/README.md | Draft | index + split sections for governance |

---

## Reading Guide

| Goal | Entry point | Notes |
| --- | --- | --- |
| Vendor evaluation | `docs/research/vendors/dolphindb/README.md` | Start with the reading guide and phase plan. |
| Governance templates | `docs/research/platform/governance/README.md` | Start with release acceptance and SLA baselines. |

```{toctree}
:caption: Topics
:maxdepth: 1
:hidden:

vendors/dolphindb/README
platform/governance/README
```

---

## Structure

```text
docs/research/
|-- README.md
|-- vendors/
|   `-- dolphindb/
|       |-- README.md
|       `-- sections/
|           |-- 01_overview_summary.md
|           |-- 01_capability_landscape.md
|           |-- 01_release_highlights.md
|           |-- 01_fit_assessment.md
|           |-- 02_poc_validation.md
|           |-- 02_learning_path.md
|           |-- 03_architecture_overview.md
|           `-- ...
`-- platform/
    `-- governance/
        |-- README.md
        `-- sections/
            |-- 01_hot_path_products.md
            |-- 02_access_masking.md
            |-- 03_health_score.md
            `-- ...
```

- One subfolder per category and topic.
- Each topic keeps a `README.md` index; split sections live under `sections/`.
- Section files use numeric prefixes; references live in `sections/90_references.md`.
- Section headings use GOV/DDB reference IDs with zero-padded numeric segments aligned to the part prefix.
- Cross references use topic-prefixed IDs with zero-padded segments plus the file path.

---

## Reference IDs

- Platform governance references use `GOV-XX.YY` (example: `GOV-06.07`).
- DolphinDB references use `DDB-XX.YY` or `DDB-XX.YY.ZZ` (example: `DDB-17.09.01`).
- Always pair the ID with a file path (example: `GOV-06.07` in `docs/research/platform/governance/sections/06_sla_baselines.md`).

---

## Cross-Reference Glossary

| Term | Canonical source | Notes |
| --- | --- | --- |
| SLA baselines | GOV-06.07 in `docs/research/platform/governance/sections/06_sla_baselines.md` | L1/L2/L3 baseline definitions. |
| Retention baselines | `docs/ssot/guides/data-platform/16_QUANT_PLATFORM_BLUEPRINT.md` | Hot/warm/cold retention defaults. |
| Policy placeholders | GOV-11.07 in `docs/research/platform/governance/sections/11_tier_rules.md` | Placeholder registry for templates. |
| Quality gates | `docs/ssot/guides/data-platform/90_APPENDIX.md` | Default quality thresholds (Appendix Q.2). |
| Reconciliation thresholds | `docs/ssot/guides/data-platform/07_OPERATIONS/03_GOVERNANCE_COMPLIANCE.md` | Row/checksum/quantile diffs. |
| Evidence pack | GOV-04.07 in `docs/research/platform/governance/sections/04_release_acceptance.md` | Governance deliverables; vendor packs map here. |
| Health score bands | `docs/ssot/guides/data-platform/07_OPERATIONS/07_HOT_PATH_SLA_RUNBOOK.md` | Bands used by health alerts. |
| Incident windows | `docs/ssot/guides/data-platform/07_OPERATIONS/06_INCIDENT_TEMPLATE.md` | P0/P1/P2 response windows. |
| Retirement notice windows | `docs/ssot/guides/data-platform/07_OPERATIONS/05_OPERATIONAL_CHECKLIST.md` | Default notice windows by tier. |
| Data map fields | GOV-06.06 in `docs/research/platform/governance/sections/06_data_map_fields.md` | Required metadata fields. |
| Lineage events | GOV-02.06 in `docs/research/platform/governance/sections/02_lineage_events.md` | Lineage event schema. |
| DolphinDB evidence pack | DDB-09.01 in `docs/research/vendors/dolphindb/sections/09_evidence_pack.md` | Vendor template mapped to GOV-04.07. |
| DolphinDB version facts | DDB-01.09 in `docs/research/vendors/dolphindb/sections/01_version_facts.md` | Baseline versions and limits. |

---

## Governance

- Include update dates and source references.
- Do not duplicate SSOT content; promote to SSOT when adopted.

---

## Next Phase Plan

- Review owners and confirm scope per topic README.
- Execute POC evidence packs and capture baselines.
- Follow topic phase plans for rollout (DDB-17.09 in `docs/research/vendors/dolphindb/sections/17_phase_plan_detailed_intro.md`; GOV-06.07 and GOV-04.07 in `docs/research/platform/governance/sections/06_sla_baselines.md`, `docs/research/platform/governance/sections/04_release_acceptance.md`).
- Promote validated conclusions into SSOT with evidence links.
- Close out drafts or mark superseded topics.
