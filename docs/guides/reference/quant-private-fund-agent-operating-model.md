# Quant Private Fund Agent Operating Model

- **Status**: Active
- **Last Updated**: 2026-03-23
- **Reference map**: [Reference Guides Index](README.md)
- **Back**: [Guides - Reference](README.md)

## Purpose

Define the repository-local, quant-private-fund-specific operating model for multi-agent delivery
across `Tech`, `Data`, `Research`, `ML`, and `Trade` scenarios.

This document sits below the generic documentation and governance models and above concrete
workflow templates. It explains how the stable `6+2` seat model is activated in quantitative
investment engineering work.

---

## Stable Control Surface

The canonical collaboration model is:

- `1 human`
- `1 coordinator`
- `6 core worker seats`
- `2 optional expansion seats`

### Core 6

- `spec`
- `design`
- `build`
- `verify`
- `ship`
- `knowledge`

### Expansion 2

- `guard`
- `run`

`Tech`, `Data`, `Research`, `ML`, and `Trade` are **scenario domains**, not replacement role sets.

---

## First-Principles Domain Rule

Quant private fund work is cross-domain by nature. The same change may touch:

- strategy semantics,
- market/data contracts,
- model evaluation,
- execution logic,
- runtime evidence,
- risk and compliance.

Therefore the model must keep **closure seats stable** and vary only:

1. activation set,
1. dependency order,
1. evidence requirements.

If domain names are used as the primary seat model, the result stops being MECE because multiple
domain seats start closing the same artifacts.

---

## Domain Activation Matrix

| Domain     | Always active                                    | Common expansion                                     | Typical active seats |
| ---------- | ------------------------------------------------ | ---------------------------------------------------- | -------------------- |
| `Research` | `spec`, `design`, `build`, `verify`, `knowledge` | conditional `ship`, optional `guard`, optional `run` | `5-6`                |
| `Data`     | core 6                                           | common `guard`, conditional `run`                    | `6-8`                |
| `Tech`     | core 6                                           | common `guard`, common `run`                         | `7-8`                |
| `ML`       | core 6                                           | common `guard`, common `run`                         | `7-8`                |
| `Trade`    | core 6                                           | required `guard`, required `run`                     | `8`                  |

---

## Quant Interpretation of Seats

- `spec`: strategy, data, execution, and risk intent; acceptance semantics
- `design`: architecture, dataflow, studies/system boundaries, execution design
- `build`: code, pipelines, adapters, model plumbing, execution implementation
- `verify`: backtests, data quality checks, regression, reproducibility, offline validation
- `ship`: MR/pipeline/release and promotion linkage
- `knowledge`: runbooks, research notes, data dictionaries, model cards, strategy docs
- `guard`: model risk, data governance, strategy/compliance, trade-risk acceptance
- `run`: live or paper runtime evidence, latency/slippage/runtime proof, operational health

---

## Ordering Constraint

For executable work the ordering is mandatory:

1. Human intent in IDE
1. `OpenSpec` change and normative artifacts
1. `YouTrack` role-scoped execution tasks
1. `GitLab` delivery chain
1. runtime evidence
1. durable knowledge synchronization

This means `OpenSpec` remains upstream of `YouTrack`, while `YouTrack` remains upstream of seat
claims.

---

## Done Criteria

This operating model is considered active only when:

1. role templates reflect the `6+2` model,
1. coordination guidance reflects `OpenSpec -> YouTrack` ordering,
1. bootstrap automation stops depending on superseded `pm/dev/qa/...` assumptions,
1. reference docs and onboarding surfaces no longer describe the superseded seat model.
