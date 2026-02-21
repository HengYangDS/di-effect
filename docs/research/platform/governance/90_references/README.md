# Governance References

- **Category**: 90 - References & Supporting Materials

- **Purpose**: Glossary, tier rules, mappings, and reference documentation

- **Audience**: All platform users

- **Parent**: [../README.md](../README.md)

- **Last Updated**: 2026-02-20

______________________________________________________________________

## Overview

This category provides reference materials, glossary definitions, tier classification rules, and supporting documentation for the platform governance framework. Use these materials for quick lookups and clarification of governance concepts.

______________________________________________________________________

## Documents

| Document                   | Description                            | Type      |
| -------------------------- | -------------------------------------- | --------- |
| [glossary.md](glossary.md) | Governance terminology and definitions | Reference |

______________________________________________________________________

## Quick Reference

### Common Governance Terms

- **SLA (Service Level Agreement)**: Formal commitment for service performance
- **SLO (Service Level Objective)**: Specific measurable target within SLA
- **SLI (Service Level Indicator)**: Metric used to measure SLO compliance
- **Data Product**: Curated dataset with defined ownership and SLA
- **Hot Path**: Real-time or near-real-time data pipeline
- **Batch**: Scheduled bulk data processing
- **PIT (Point-in-Time)**: Historical data accuracy at specific timestamp
- **CDC (Change Data Capture)**: Incremental data change tracking
- **Lineage**: Data flow tracking from source to consumption
- **Quality Gate**: Validation checkpoint in data pipeline
- **Drift Detection**: Monitoring for unexpected data changes
- **Isolation**: Security boundary between tenants/workloads
- **Audit Trail**: Comprehensive access and change logging

### Data Tier Classifications

- **Tier 0 (Critical)**: Mission-critical, sub-second SLA
- **Tier 1 (Production)**: Production data, minute-level SLA
- **Tier 2 (Analytics)**: Analytical workloads, hourly SLA
- **Tier 3 (Archive)**: Historical data, daily SLA

### Priority Levels

- **P0 (Critical)**: Immediate response required
- **P1 (High)**: Response within 15 minutes
- **P2 (Medium)**: Response within 4 hours
- **P3 (Low)**: Response within 24 hours

______________________________________________________________________

## Framework Cross-References

### By Governance Area

| Area                | Key Documents                                      |
| ------------------- | -------------------------------------------------- |
| **Data Products**   | [01. Products](../01_products/README.md)           |
| **Quality**         | [02. Quality](../02_quality/README.md)             |
| **Operations**      | [03. Operations](../03_operations/README.md)       |
| **Release**         | [04. Release](../04_release/README.md)             |
| **Security**        | [05. Access](../05_access/README.md)               |
| **SLA**             | [06. SLA](../06_sla/README.md)                     |
| **Compliance**      | [07. Compliance](../07_compliance/README.md)       |
| **Advanced Topics** | [08. Advanced](../08_advanced/README.md)           |
| **Monitoring**      | [09. Observability](../09_observability/README.md) |
| **Incidents**       | [10. Advanced](../10_advanced/README.md)           |
| **Cost**            | [11. Cost](../11_cost/README.md)                   |
| **Audit**           | [12. Audit](../12_audit/README.md)                 |
| **Delivery**        | [13. Delivery](../13_delivery/README.md)           |

### Integration with Other Documentation

- **DolphinDB Evaluation**: [../../../vendors/dolphindb/README.md](../../../vendors/dolphindb/README.md)
- **SSOT Documentation**: [../../../../ssot/README.md](../../../../ssot/README.md)
- **Research Index**: [../../../README.md](../../../README.md)

______________________________________________________________________

## Usage Guidelines

### For New Users

1. Start with the glossary to understand key terms
1. Navigate to specific governance areas using cross-references
1. Refer back to this page for quick term lookups

### For Document Authors

1. Use consistent terminology from the glossary
1. Add new terms to glossary.md when introducing concepts
1. Link to this page for term definitions

### For Governance Implementation

1. Reference tier classifications for data categorization
1. Use priority levels for incident classification
1. Follow framework structure for new governance policies

______________________________________________________________________

## Navigation

- [← Back to Governance](../README.md)
- [↑ Research Index](../../../README.md)
- [→ DolphinDB Evaluation](../../../vendors/dolphindb/README.md)

______________________________________________________________________

## Statistics

- **Documents**: 1 reference file
- **Coverage**: Terminology, tier rules, cross-references
- **Status**: Active reference materials

:::{toctree}
:hidden:
:maxdepth: 1

glossary
:::
