# Quant Private Fund Agent Operating Model

- **Status**: Active
- **Last Updated**: 2026-04-08
- **Reference map**: [Reference Guides Index](README.md)
- **Back**: [Guides - Reference](README.md)

## Purpose

Define the repository-local operating model for quantitative investment work across `Tech`,
`Data`, `Research`, `ML`, and `Trade` scenarios without hard-coding a fixed seat matrix into the
architecture.

This document sits below the generic governance model and above concrete workflow templates. It
keeps domain nuance while preserving the canonical collaboration kernel:

- `1 human`
- `1 coordinator`
- `N dynamic workers`

with tracked parallel mutation isolated by `task/*` worktrees.

______________________________________________________________________

## Canonical Collaboration Model

The canonical model is not `6+2 seats`. It is:

1. `human`: sets incentive, priority, judgment, and exceptions
1. `coordinator`: decomposes the objective into governed transition slices
1. `workers`: execute independent worktree-bounded slices in parallel

Role words remain useful, but they are routing labels, not fixed seats or license counts.

### Role Vocabulary

- `spec`
- `design`
- `build`
- `verify`
- `ship`
- `knowledge`
- `guard`
- `run`

These labels describe closure responsibilities that may be activated by one or more workers during
one transition. They do not imply one permanent agent per label.

______________________________________________________________________

## First-Principles Domain Rule

Quant private fund work is cross-domain by nature. The same governed transition may touch:

- strategy semantics,
- market and reference data contracts,
- model evaluation,
- execution logic,
- runtime evidence,
- risk and compliance.

Therefore the operating model must keep the kernel stable and vary only:

1. active role labels,
1. dependency order,
1. evidence burden,
1. worker count.

If domain names or seat counts become the primary model, the result stops being MECE because
multiple parallel actors start closing the same artifacts without one governing subject boundary.

______________________________________________________________________

## Domain Activation Matrix

| Domain     | Typical active role labels                          | Common emphasis                              |
| ---------- | --------------------------------------------------- | -------------------------------------------- |
| `Research` | `spec`, `design`, `build`, `verify`, `knowledge`    | research traceability and offline validation |
| `Data`     | `spec`, `design`, `build`, `verify`, `knowledge`    | schema stability, data quality, lineage      |
| `Tech`     | `design`, `build`, `verify`, `ship`, `guard`        | integration reliability and delivery flow    |
| `ML`       | `spec`, `design`, `build`, `verify`, `guard`, `run` | evaluation rigor and deployment safety       |
| `Trade`    | `spec`, `build`, `verify`, `guard`, `run`, `ship`   | runtime evidence, latency, risk acceptance   |

The matrix guides activation, not staffing. One worker may cover multiple labels, and one label may
be split across multiple independent worktree slices when the transition is large enough.

______________________________________________________________________

## Quant Interpretation Of Role Labels

- `spec`: strategy, data, execution, and risk intent; acceptance semantics
- `design`: architecture, dataflow, studies, and system boundaries
- `build`: code, pipelines, adapters, model plumbing, execution implementation
- `verify`: backtests, data quality checks, regressions, reproducibility
- `ship`: MR, pipeline, release, and promotion linkage
- `knowledge`: runbooks, research notes, data dictionaries, model cards, strategy docs
- `guard`: model risk, data governance, strategy compliance, trade-risk acceptance
- `run`: live or paper runtime evidence, latency or slippage proof, operational health

______________________________________________________________________

## Ordering Constraint

For executable work the ordering is:

1. Human intent and prioritization
1. `OpenSpec` change and normative artifacts
1. Coordinator decomposition into subject-bounded worktree slices
1. Local control-plane or task projection updates as needed
1. `GitLab` delivery chain
1. Runtime evidence
1. Durable knowledge and Chronicle-linked references

This means `OpenSpec` remains upstream of local execution, and worktree isolation remains upstream
of parallel worker claims.

______________________________________________________________________

## Done Criteria

This operating model is considered active only when:

1. onboarding and templates describe `human + coordinator + dynamic workers`, not fixed seat counts,
1. domain-specific workflows activate role labels without turning them into permanent topology,
1. coordination guidance reflects `OpenSpec -> worktree slice -> GitLab projection` ordering, and
1. reference docs no longer describe the superseded fixed-seat model as architecture truth.
