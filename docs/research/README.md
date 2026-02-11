# Research

This folder holds independent research notes and vendor assessments.
These docs are not part of the SSOT corpus and are not normative.

## Relationship to SSOT

- Research documents are exploratory and may contain options, assumptions, or drafts.
- Promote only validated conclusions into SSOT (`docs/ssot`) with evidence.
- Promotion criteria and gating live in the research docs themselves.
- Normative wording in research is advisory; SSOT is the binding source.
- Research does not indicate implementation status; verify in SSOT and code.

## Scope

- External platform evaluations and release note summaries.
- Notes that may inform future SSOT updates.

## Catalog

| Category | Topic | Path | Status | Notes |
| --- | --- | --- | --- | --- |
| Vendor | DolphinDB | vendors/dolphindb/README.md | Draft | index + split sections for vendor fit |
| Platform | Governance | platform/governance/README.md | Draft | index + split sections for governance |

```{toctree}
:caption: Topics
:maxdepth: 1
:hidden:

vendors/dolphindb/README
platform/governance/README
```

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
- Section headings use `X.Y` and `X.Y.Z` numbering aligned with the part prefix.

## Governance

- Include update dates and source references.
- Do not duplicate SSOT content; promote to SSOT when adopted.

## Next Phase Plan

- Review owners and confirm scope per topic README.
- Execute POC evidence packs and capture baselines.
- Follow topic phase plans for rollout (DolphinDB 17.9; governance baselines 6.7 and evidence pack 4.7).
- Promote validated conclusions into SSOT with evidence links.
- Close out drafts or mark superseded topics.
