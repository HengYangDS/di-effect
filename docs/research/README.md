# Research

This folder holds independent research notes and vendor assessments.
These docs are not part of the SSOT corpus and are not normative.

## Relationship to SSOT

- Research documents are exploratory and may contain options, assumptions, or drafts.
- Promote only validated conclusions into SSOT (`docs/ssot`) with evidence.
- Promotion criteria and gating live in the research docs themselves.
- Normative wording in research is advisory; SSOT is the binding source.

## Scope

- External platform evaluations and release note summaries.
- Notes that may inform future SSOT updates.

## Catalog

| Category | Topic | Path | Status | Notes |
| --- | --- | --- | --- | --- |
| Vendor | DolphinDB | vendors/dolphindb/latest_assessment.md | Draft | vendor summary + quant platform fit |
| Platform | Governance | platform/governance/latest_assessment.md | Draft | governance templates + runbooks |

```{toctree}
:caption: Topics
:maxdepth: 1
:hidden:

vendors/dolphindb/latest_assessment
platform/governance/latest_assessment
```

## Structure

```text
docs/research/
├── README.md
├── vendors/
│   └── dolphindb/
│       └── latest_assessment.md
└── platform/
    └── governance/
        └── latest_assessment.md
```

- One subfolder per category and topic.
- Each topic keeps a single `latest_assessment.md`.

## Governance

- Include update dates and source references.
- Do not duplicate SSOT content; promote to SSOT when adopted.
