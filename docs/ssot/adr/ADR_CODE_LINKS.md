# ADR Code Link Registry

- **Status**: Active
- **Last Updated**: 2026-02-28
- **Scope**: ADR-to-code and code-to-ADR bidirectional mapping
- **Reference map**:
  [../guides/data-platform/00_INTRO/02_OVERVIEW.md](../guides/data-platform/00_INTRO/02_OVERVIEW.md)
  (Dao -> Fa -> Shu -> Yong)

Canonical registry used by `scripts/checks/check_adr_code_links.py` to validate ADR and code linkage
consistency in both directions.

---

## ADR to Code Mapping

| ADR     | Code Paths                                                                                                                                                         |
| ------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| ADR-001 | `packages/di-effect-core/src/di_effect_core/collections`, `packages/di-effect-core/src/di_effect_core/registry`                                                    |
| ADR-002 | `packages/di-effect-core/src/di_effect_core`                                                                                                                       |
| ADR-003 | `packages/di-effect-core/src/di_effect_core/runtime`, `packages/di-effect-core/src/di_effect_core/computation`                                                     |
| ADR-004 | `packages/di-effect-core/src/di_effect_core/injector`                                                                                                              |
| ADR-005 | `packages/di-effect-core/src/di_effect_core/scope`                                                                                                                 |
| ADR-006 | `packages/di-effect-core/src/di_effect_core/injector`                                                                                                              |
| ADR-007 | `packages/di-effect-core/src/di_effect_core/exceptions`                                                                                                            |
| ADR-008 | `packages/di-effect-compat/src/di_effect_compat`                                                                                                                   |
| ADR-009 | `packages/di-effect-core/src/di_effect_core/typing`                                                                                                                |
| ADR-010 | `packages/di-effect-core/src/di_effect_core/injector`                                                                                                              |
| ADR-011 | `packages/di-effect-core/src/di_effect_core/hooks`, `packages/di-effect-observability/src/di_effect_observability`                                                 |
| ADR-012 | `packages/di-effect-core/src/di_effect_core/concurrency`, `packages/di-effect-core/src/di_effect_core/injector`                                                    |
| ADR-013 | `packages/di-effect-core/src/di_effect_core/compiler`, `packages/di-effect-core/src/di_effect_core/injector/plan_ops`                                              |
| ADR-014 | `packages/di-effect-core/src/di_effect_core/injector`                                                                                                              |
| ADR-015 | `packages/di-effect-observability/src/di_effect_observability`                                                                                                     |
| ADR-016 | `packages/di-effect-core/src/di_effect_core/injector`                                                                                                              |
| ADR-017 | `packages/di-effect-core/src/di_effect_core/typing`                                                                                                                |
| ADR-018 | `packages/di-effect-core/src/di_effect_core/graph`                                                                                                                 |
| ADR-020 | `packages/`                                                                                                                                                        |
| ADR-021 | `packages/di-effect-core/src/di_effect_core/config`                                                                                                                |
| ADR-022 | `packages/di-effect-core/src/di_effect_core/computation`                                                                                                           |
| ADR-023 | `packages/di-effect-core/src/di_effect_core/result`                                                                                                                |
| ADR-024 | `packages/di-effect-core/src/di_effect_core/result`                                                                                                                |
| ADR-025 | `packages/di-effect-core/src/di_effect_core/optional`                                                                                                              |
| ADR-026 | `packages/di-effect-core/src/di_effect_core/serde`, `packages/di-effect-serialization/src/di_effect_serialization`                                                 |
| ADR-027 | `packages/di-effect-core/src/di_effect_core/hooks`                                                                                                                 |
| ADR-028 | `packages/di-effect-core/src/di_effect_core/exceptions`, `packages/di-effect-core/src/di_effect_core/result`                                                       |
| ADR-029 | `packages/di-effect-compat/src/di_effect_compat`                                                                                                                   |
| ADR-030 | `packages/di-effect-core/src/di_effect_core/keys`                                                                                                                  |
| ADR-031 | `packages/di-effect-core/src/di_effect_core/registry`                                                                                                              |
| ADR-032 | `packages/di-effect-compat/src/di_effect_compat`                                                                                                                   |
| ADR-033 | `packages/di-effect-core/src/di_effect_core/injector`, `packages/di-effect-core/src/di_effect_core/exceptions`                                                     |
| ADR-034 | `packages/di-effect-data/src/di_effect_data/pipeline`                                                                                                              |
| ADR-035 | `packages/di-effect-orchestration/src/di_effect_orchestration`                                                                                                     |
| ADR-036 | `packages/di-effect-perf/src/di_effect_perf`, `packages/di-effect-observability/src/di_effect_observability`, `packages/di-effect-security/src/di_effect_security` |
| ADR-037 | `packages/di-effect-data/src/di_effect_data/ir`                                                                                                                    |

---

## Code to ADR Mapping

| Code Path                                                      | ADRs                                                          |
| -------------------------------------------------------------- | ------------------------------------------------------------- |
| `packages/`                                                    | ADR-020                                                       |
| `packages/di-effect-compat/src/di_effect_compat`               | ADR-008, ADR-029, ADR-032                                     |
| `packages/di-effect-core/src/di_effect_core`                   | ADR-002                                                       |
| `packages/di-effect-core/src/di_effect_core/collections`       | ADR-001                                                       |
| `packages/di-effect-core/src/di_effect_core/compiler`          | ADR-013                                                       |
| `packages/di-effect-core/src/di_effect_core/computation`       | ADR-003, ADR-022                                              |
| `packages/di-effect-core/src/di_effect_core/concurrency`       | ADR-012                                                       |
| `packages/di-effect-core/src/di_effect_core/config`            | ADR-021                                                       |
| `packages/di-effect-core/src/di_effect_core/exceptions`        | ADR-007, ADR-028, ADR-033                                     |
| `packages/di-effect-core/src/di_effect_core/graph`             | ADR-018                                                       |
| `packages/di-effect-core/src/di_effect_core/hooks`             | ADR-011, ADR-027                                              |
| `packages/di-effect-core/src/di_effect_core/injector`          | ADR-004, ADR-006, ADR-010, ADR-012, ADR-014, ADR-016, ADR-033 |
| `packages/di-effect-core/src/di_effect_core/injector/plan_ops` | ADR-013                                                       |
| `packages/di-effect-core/src/di_effect_core/keys`              | ADR-030                                                       |
| `packages/di-effect-core/src/di_effect_core/optional`          | ADR-025                                                       |
| `packages/di-effect-core/src/di_effect_core/registry`          | ADR-001, ADR-031                                              |
| `packages/di-effect-core/src/di_effect_core/result`            | ADR-023, ADR-024, ADR-028                                     |
| `packages/di-effect-core/src/di_effect_core/runtime`           | ADR-003                                                       |
| `packages/di-effect-core/src/di_effect_core/scope`             | ADR-005                                                       |
| `packages/di-effect-core/src/di_effect_core/serde`             | ADR-026                                                       |
| `packages/di-effect-core/src/di_effect_core/typing`            | ADR-009, ADR-017                                              |
| `packages/di-effect-data/src/di_effect_data/ir`                | ADR-037                                                       |
| `packages/di-effect-data/src/di_effect_data/pipeline`          | ADR-034                                                       |
| `packages/di-effect-observability/src/di_effect_observability` | ADR-011, ADR-015, ADR-036                                     |
| `packages/di-effect-orchestration/src/di_effect_orchestration` | ADR-035                                                       |
| `packages/di-effect-perf/src/di_effect_perf`                   | ADR-036                                                       |
| `packages/di-effect-security/src/di_effect_security`           | ADR-036                                                       |
| `packages/di-effect-serialization/src/di_effect_serialization` | ADR-026                                                       |

---

## Maintenance Notes

- Update both tables in the same commit.
- Prefer module/package paths; avoid single-file links unless required.
- Keep ADR IDs canonical (`ADR-###`).
