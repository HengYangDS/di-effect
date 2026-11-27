---
subject: di-effect:research:platform-governance-patterns
role: research
state: experimental
relations:
  part_of: README.md
---

# Platform Governance Patterns

- **Last Updated**: 2026-10-09
- **Status**: Candidate
- **Research class**: platform operating pattern synthesis
- **Source corpus**: retired March 2026 `docs/studies/platform/governance/**`
- **Normative status**: none; this dossier does not define platform standards.
- **Confidence**: medium

## Question

Which reusable data-platform governance patterns can be extracted from the retired research corpus
without turning exploratory text into binding standards?

## Non-Goals

- Do not define repository-wide platform governance policy.
- Do not create binding SLA, access, compliance, or release standards.
- Do not treat the previous template library as implementation-ready.
- Do not promote a pattern without owner, scope, and proof.

## Evidence Inventory

| Evidence                                   | Date       | Class       | Notes                                                                             |
| ------------------------------------------ | ---------- | ----------- | --------------------------------------------------------------------------------- |
| Retired platform governance studies corpus | 2026-03    | Fact        | Prior local research under `docs/studies/platform/governance/**`.                 |
| Research-kernel compression pass           | 2026-05-14 | Inference   | Historical synthesis of pattern families, risks, and extraction mechanism.        |
| Future governed extraction                 | pending    | Requirement | Required before any pattern becomes repository policy, guide text, or acceptance. |

## Extracted Judgment

The retired corpus is useful as a pattern mine. Its old form was too broad and sounded normative,
but the content contains reusable operating ideas for data products, quality, operations, release,
access, SLA, compliance, observability, cost, and lifecycle management.

## Pattern Families

| Pattern family           | Useful research content                                                                        | Promotion target                                             |
| ------------------------ | ---------------------------------------------------------------------------------------------- | ------------------------------------------------------------ |
| Data product contract    | hot path vs batch shape, consumer mapping, entity/data-map vocabulary, point-in-time semantics | OpenSpec for behavior; guides for method                     |
| Quality gates            | ingest checks, naming/versioning, lineage events, drift response, research-prod consistency    | OpenSpec acceptance semantics and proof gates                |
| Operations health        | health score, alerts, flow control, runbook structure, incident escalation                     | Guides and runbook registry                                  |
| Release and replay       | release acceptance, maturity, performance replay, delivery package, cost attribution           | OpenSpec and release guides                                  |
| Access and audit         | masking, isolation, query/job governance, accountability reports                               | ADR/DEC if boundary changes; guides if procedure only        |
| SLA and sessions         | baselines, contracts, trading sessions, vendor failover, change impact                         | OpenSpec for service contract; guides for calculation method |
| Compliance and retention | reconciliation, backup/restore, export compliance, legal hold, governance KPIs                 | Specs or guides with compliance owner                        |
| Observability            | schema registry, security baseline, anomaly monitoring, chaos drills, tenant onboarding        | Guides and proofed monitoring checks                         |
| Cost and capacity        | workload classification, tier rules, anomaly alerts, capacity and billing patterns             | DEC for tooling policy; guides for operations method         |
| Lifecycle and retirement | change freeze, retirement notices, dependency drills, cross-region strategy                    | DEC, guides, or archive policy depending on scope            |

## Extraction Mechanism

Promote one pattern at a time:

1. Name the governed subject.
1. Decide whether the target is OpenSpec, ADR, DEC, guide, runbook, or chronicle evidence.
1. Write the target contract in the owner surface.
1. Attach proof or a bounded exception.
1. Update this dossier with the promoted link.
1. Retire the extracted research wording.

Bulk promotion is disallowed. A platform governance pattern is not accepted because it appears in
this dossier.

## Risks

| Risk                          | Why it matters                                             | Required closure                                                     |
| ----------------------------- | ---------------------------------------------------------- | -------------------------------------------------------------------- |
| Normative leakage             | research phrasing can sound like policy                    | use explicit non-normative status and promote through owner surfaces |
| Over-generalization           | generic platform patterns may not fit `di-effect` subjects | require subject owner and acceptance proof                           |
| Stale operational assumptions | data, infra, compliance, and team constraints change       | require dated review triggers                                        |
| Duplicated governance         | guides, specs, and studies could each claim ownership      | promote by extraction and retire old wording                         |

## Promotion Map

| Candidate output             | Target surface                            | Proof requirement                         |
| ---------------------------- | ----------------------------------------- | ----------------------------------------- |
| Data product behavior        | OpenSpec                                  | acceptance criteria and subject owner     |
| Quality or SLA gate          | OpenSpec plus policy/check implementation | executable check or proof artifact        |
| Runbook or incident method   | Guide or runbook registry                 | rehearsal, owner, and maintenance cadence |
| Access boundary              | ADR or DEC                                | trade-off and enforcement surface         |
| Audit or compliance evidence | Chronicle, report, or evidence artifact   | dated output and retention rule           |

## Open Questions

1. Which pattern family has the first real subject owner?
1. Which data platform surfaces already own overlapping obligations?
1. Which patterns are only examples and should remain research forever?
1. Which proof gates should block late operational failures earlier?

## Review Triggers

- A data-platform OpenSpec change needs candidate governance patterns.
- A guide or runbook repeats the same governance method twice.
- A compliance, audit, or access requirement changes.
- Chronicle evidence shows repeated late failures in data product operation.
