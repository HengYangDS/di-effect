# DocOS Semantic Audit Dossier

- **Last Updated**: 2026-06-08
- **Status**: Candidate
- **Research class**: architecture exploration
- **Source corpus**: DocOS registry, fact ledger, archive queue report, freshness scan, uniqueness
  scan
- **Normative status**: none unless promoted elsewhere
- **Confidence**: high

## Question

What does the current DocOS corpus actually show after the constitutional model is applied: which
documents need archive, which surfaces duplicate authority, and which gaps should become governed
rules instead of manual opinion?

## Non-Goals

- This dossier does not archive or move documents.
- This dossier does not replace the registry, fact ledger, or relation-integrity gate.
- This dossier does not make portal or physical-layout decisions; it supplies evidence for
  subsequent governed transitions.

## Evidence Inventory

| Evidence                        | Date       | Class | Notes                                                                               |
| ------------------------------- | ---------- | ----- | ----------------------------------------------------------------------------------- |
| DocOS fact ledger               | 2026-06-08 | Fact  | 260 existing registered documents; 0 missing; 0 relation issues.                    |
| Archive-candidate queue dry run | 2026-06-08 | Fact  | 6 checks passed; 0 failures; report written under `var/reports/docs/`.              |
| Full freshness scan             | 2026-06-08 | Fact  | 261 markdown files scanned; 0 archive candidates; 0 stale age; 0 missing metadata.  |
| Corpus uniqueness scan          | 2026-06-08 | Fact  | `di-effect docs check quality doc-uniqueness --warn-only --max-pairs 80` passed.    |
| Registry validation             | 2026-06-08 | Fact  | Registry validation passed after GUIDE and OPS ID collision repairs.                |
| Relation integrity              | 2026-06-08 | Fact  | Relation integrity passed; no duplicate canonical subject issue in the fact ledger. |

## Baseline Counts

| Measure                     | Count |
| --------------------------- | ----- |
| Registered documents        | 260   |
| Missing registered paths    | 0     |
| Relation edges              | 13    |
| Canonical subjects          | 8     |
| Duplicate canonical subject | 0     |
| Historical authority rows   | 70    |
| Derived authority rows      | 19    |
| Canonical authority rows    | 171   |

## Candidate Ledger

| Candidate class                  | Current count | Judgment    | Required next action                                                       |
| -------------------------------- | ------------- | ----------- | -------------------------------------------------------------------------- |
| Immediate archive candidates     | 0             | No action   | Keep freshness and archive-candidate queue as gates.                       |
| Missing metadata candidates      | 0             | No action   | Keep SSOT metadata and freshness checks enabled.                           |
| Duplicate corpus candidates      | 0             | No action   | Keep uniqueness as warn-only until policy defines blocking thresholds.     |
| Duplicate canonical subjects     | 0             | No action   | Keep relation integrity in docs fast and policy lanes.                     |
| Registry identity collisions     | 0             | Closed risk | GUIDE and OPS collisions were repaired in prior local closeouts.           |
| Manual semantic drift candidates | not counted   | Rule gap    | Promote an audit-report generator or policy summary before declaring debt. |

## Findings

| Label          | Finding                                                                                              | Notes                                                                                 |
| -------------- | ---------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------- |
| Fact           | Current automated evidence does not justify bulk archive or destructive file moves.                  | Freshness, archive queue, uniqueness, registry validation, and relation checks pass.  |
| Fact           | The live corpus already separates historical, derived, and canonical authority in the registry.      | The fact ledger projects 70 historical, 19 derived, and 171 canonical authority rows. |
| Inference      | The remaining problem is not hidden stale content at the current thresholds; it is audit visibility. | Future maintainers need one readable report that explains what was checked.           |
| Inference      | Phase 3 should focus on navigation and experience over current authority, not on archive churn.      | The evidence does not show immediate archive candidates.                              |
| Recommendation | Promote this dossier into a generated semantic-audit report only if the same checks remain useful.   | Phase 4 can add automation without turning this dossier into a new authority surface. |

## Risks

| Risk                                      | Impact | Required closure                                                                                |
| ----------------------------------------- | ------ | ----------------------------------------------------------------------------------------------- |
| Clean gates hide unmodeled semantic drift | medium | Add a generated summary that includes registry classes, freshness, archive queue, and relation. |
| Manual dossier becomes stale              | medium | Treat this file as evidence; promote repeatable checks into generated reports or gates.         |
| Archive pressure becomes aesthetic        | high   | Require freshness, relation, supersession, or owner evidence before archiving current docs.     |

## Promotion Map

| Finding to promote                  | Target surface                    | Required proof                                                     |
| ----------------------------------- | --------------------------------- | ------------------------------------------------------------------ |
| Repeatable semantic audit summary   | DocOS generated report or command | Report generator, deterministic output, docs fast or policy wiring |
| Blocking duplicate-authority policy | document-lifecycle OpenSpec       | Failing fixture, policy threshold, and relation-integrity evidence |
| Navigation cleanup from clean audit | portal/zones docs                 | Reader path proof and docs fast validation                         |

## Open Questions

1. Should `doc-uniqueness` remain warn-only or become blocking for selected canonical classes?
1. Should the semantic audit be a generated artifact under `docs/_generated` or a runtime report
   under `var/reports/docs`?
1. Which active docs deserve explicit `canonical_for` subject metadata beyond the current 8
   canonical subjects?

## Review Triggers

- A future freshness scan reports archive candidates.
- Relation integrity reports duplicate canonical subject ownership.
- A docs restructure proposes archive or destructive moves without generated audit evidence.
- A policy change promotes semantic audit reporting into a generated artifact or gate.
