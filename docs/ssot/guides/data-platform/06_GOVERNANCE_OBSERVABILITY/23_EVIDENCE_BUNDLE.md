# Evidence Bundle

- **Status**: Active

- **Last Updated**: 2026-03-01

- **Reference map**: [Data Platform - Governance and
  Observability](../06_GOVERNANCE_OBSERVABILITY.md)

- Example file: `examples/advanced_production/monitoring.py`

- Example file: `examples/advanced_production/governance.py`

- Example file: `examples/governance_and_quality/data_map_hot_path_health_poc.py`

- Example file: `examples/advanced_production/compliance.py`

  - Stage 4 emits audit events for access checks, redaction, and budget decisions.

- Smoke test (stage2):
  `tests/integration/data_platform/test_data_platform_examples.py::test_stage2_governance_example`

- Smoke test (hot path health):
  `tests/integration/data_platform/test_data_platform_examples.py::test_data_map_hot_path_health_example`

- Smoke test (stage4):
  `tests/integration/data_platform/test_data_platform_examples.py::test_stage4_compliance_example`
