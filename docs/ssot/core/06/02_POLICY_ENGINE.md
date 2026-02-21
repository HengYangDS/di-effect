# 06.02 - Policy Engine

- **Document Series**: 06 Optimization Strategy (Part 2/2)
- **Previous**: [../06/01_OPTIMIZATION_STRATEGY.md](../06/01_OPTIMIZATION_STRATEGY.md)
- **Next**: [../README.md](../README.md)
- **Reading Time**: 15 minutes
- **Status**: Complete
- **Last Updated**: 2026-02-08
- **Reference map**: [../../guides/data-platform/00_INTRO/02_OVERVIEW.md](../../guides/data-platform/00_INTRO/02_OVERVIEW.md) (Dao -> Fa -> Shu -> Yong)

______________________________________________________________________

## Document Notes

This document defines the **policy engine** used to unify semantic validation under SSOT rules:

- **One rule engine** for all policy checks.
- **Injectable context** to avoid hidden state.
- **Shared issue model** (`di_effect_core.diagnostics.validation`) across core and extensions.

______________________________________________________________________

## Table of Contents

1. [Overview](#1-overview)
1. [Core primitives](#2-core-primitives)
1. [Evaluation flow](#3-evaluation-flow)
1. [Data metadata integration](#4-data-metadata-integration)
1. [Extension guidance](#5-extension-guidance)

______________________________________________________________________

## 1. Overview

> **Section Goal**: Establish the policy engine as the SSOT for semantic validation rules.

| Goal              | Outcome                                                |
| ----------------- | ------------------------------------------------------ |
| **SSOT**          | All semantic validation routes through a single engine |
| **MECE**          | Rules are registered once and scoped explicitly        |
| **Injectability** | Policies are passed in, not hidden globals             |

______________________________________________________________________

## 2. Core primitives

> **Section Goal**: Define the minimal API surface for policy evaluation.

| Primitive       | Role                  | Notes                                      |
| --------------- | --------------------- | ------------------------------------------ |
| `PolicyContext` | Inputs for evaluation | `data`, `scope`, `strict`, optional `meta` |
| `PolicyRule`    | Single rule unit      | Optional `scopes` filtering                |
| `PolicyEngine`  | Registry + executor   | Priority-ordered, stable iteration         |

______________________________________________________________________

## 3. Evaluation flow

> **Section Goal**: Show the execution path from context to issues.

```mermaid
%%{init: {"theme": "neutral", "flowchart": {"nodeSpacing": 24, "rankSpacing": 28, "padding": 4, "curve": "basis", "htmlLabels": true}, "themeVariables": {"fontSize": "12px"}}}%%
flowchart LR
 Ctx([Context]) --> Engine["Policy Engine"]
 Engine --> RuleA["Rule A"]
 Engine --> RuleB["Rule B"]
 RuleA --> Issues["Issues"]
 RuleB --> Issues
 classDef step fill:#f8fafc,stroke:#334155,stroke-width:2px,color:#0f172a
 classDef terminal fill:#eef2ff,stroke:#6366f1,stroke-width:2px,color:#1e1b4b
 class Ctx,Issues terminal
 class Engine,RuleA,RuleB step
```

______________________________________________________________________

## 4. Data metadata integration

> **Section Goal**: Explain how metadata semantics use the policy engine.

- `validate_metadata(...)` accepts an optional `policy_engine`.
- `DEFAULT_POLICY_ENGINE` is composed of scoped rules (pipeline + step).
- `validate_policy_semantics(...)` delegates to the engine and returns issues only.

______________________________________________________________________

## 5. Extension guidance

> **Section Goal**: Provide a strict path for adding new policy rules.

1. Implement a rule as a pure function returning `ValidationIssue` items.
1. Register the rule on a `PolicyEngine` instance (avoid module globals).
1. Pass the engine explicitly to validation entry points.

```python
from di_effect_core.policy.context import PolicyContext
from di_effect_core.policy.engine import PolicyEngine
from di_effect_core.policy.rule import PolicyRule
from di_effect_core.diagnostics.validation import issue

def rule(ctx: PolicyContext):
    if ctx.data.get('feature.enabled') is True and not ctx.data.get('feature.owner'):
        return [issue('feature.owner is required', key='feature.owner')]
    return []

engine = PolicyEngine()
engine.register(PolicyRule(name='feature_owner', scopes=('pipeline',), handler=rule))
```
