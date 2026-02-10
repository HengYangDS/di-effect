# Platform Governance and Operations Templates (Research)

- Status: Draft
- Updated: 2026-02-10
- Scope: platform governance templates, runbooks, and metrics
- Note: Independent research; not part of the SSOT corpus
- Normative language: Advisory only; SSOT is binding
- SSOT references:
  - [06_GOVERNANCE_OBSERVABILITY.md](../../../ssot/guides/data-platform/06_GOVERNANCE_OBSERVABILITY.md)
  - [03_GOVERNANCE_COMPLIANCE.md](../../../ssot/guides/data-platform/07_OPERATIONS/03_GOVERNANCE_COMPLIANCE.md)
  - [04_RELIABILITY_INTEGRATION.md](../../../ssot/guides/data-platform/07_OPERATIONS/04_RELIABILITY_INTEGRATION.md)
  - [07_HOT_PATH_SLA_RUNBOOK.md](../../../ssot/guides/data-platform/07_OPERATIONS/07_HOT_PATH_SLA_RUNBOOK.md)
  - [14_DOMAIN_MODELING.md](../../../ssot/guides/data-platform/14_DOMAIN_MODELING.md)

---

## Structure

- This research set is split into smaller parts with a new numbering scheme for clarity.

| Part | Focus |
| --- | --- |
| 01-03 | Data products, access standards, metadata/runbooks |
| 04-06 | Performance/cost, isolation/ops, SLA/suppliers |
| 07-09 | Quality, ML/research governance, observability/contracts |
| 10-13 | Cross-region lifecycle, change/finops, policy/audit, closeout |
| 90 | References |

## Key Anchors

- Evidence pack template and release gates: `sections/04_performance_and_cost.md` (4.7).
- SLA baselines and defaults: `sections/06_sla_and_supplier_management.md` (6.7).

```{toctree}
:caption: Sections
:maxdepth: 1

sections/01_data_products_and_examples
sections/02_access_and_standards
sections/03_metadata_and_runbooks
sections/04_performance_and_cost
sections/05_isolation_and_ops
sections/06_sla_and_supplier_management
sections/07_quality_and_reliability
sections/08_ml_and_research_governance
sections/09_observability_and_contracts
sections/10_cross_region_and_lifecycle
sections/11_change_and_finops
sections/12_policy_and_audit
sections/13_closeout_and_pilot
sections/90_references
```
