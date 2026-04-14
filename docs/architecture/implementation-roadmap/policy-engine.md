---
Status: stable
Date: 2026-04-14
---

# Policy Engine

- **Status**: Active
- **Last Updated**: 2026-03-24
- **Reference map**: [Implementation Roadmap and Optimization](../implementation-roadmap.md)
- **Back**: [Implementation Roadmap and Optimization](../implementation-roadmap.md)

## Policy Engine

- **Document Series**: 06 Optimization Strategy (Part 2/2)
- **Previous**: [Unified Optimization Strategy](unified-optimization-strategy.md)
- **Next**: [Core Documents Index](../README.md)
- **Reading Time**: 15 minutes

### Document Notes

This document defines the **policy engine** used to unify semantic validation under SSOT rules:

- **One rule engine** for all policy checks.
- **Injectable context** to avoid hidden state.
- **Shared issue model** (`di_effect_core.diagnostics.validation`) across core and extensions.

### Table of Contents

1. [Overview](#overview)
1. [Core primitives](#core-primitives)
1. [Evaluation flow](#evaluation-flow)
1. [Data metadata integration](#data-metadata-integration)
1. [Extension guidance](#extension-guidance)

### Overview

> **Section Goal**: Establish the policy engine as the SSOT for semantic validation rules.

| Goal              | Outcome                                                |
| ----------------- | ------------------------------------------------------ |
| **SSOT**          | All semantic validation routes through a single engine |
| **MECE**          | Rules are registered once and scoped explicitly        |
| **Injectability** | Policies are passed in, not hidden globals             |

### Core primitives

> **Section Goal**: Define the minimal API surface for policy evaluation.

| Primitive       | Role                  | Notes                                      |
| --------------- | --------------------- | ------------------------------------------ |
| `PolicyContext` | Inputs for evaluation | `data`, `scope`, `strict`, optional `meta` |
| `PolicyRule`    | Single rule unit      | Optional `scopes` filtering                |
| `PolicyEngine`  | Registry + executor   | Priority-ordered, stable iteration         |

### Evaluation flow

> **Section Goal**: Show the execution path from context to issues.

```mermaid
%%{init: {"flowchart": {"curve": "basis", "defaultRenderer": "dagre", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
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

### Data metadata integration

> **Section Goal**: Explain how metadata semantics use the policy engine.

- `validate_metadata(...)` accepts an optional `policy_engine`.
- `DEFAULT_POLICY_ENGINE` is composed of scoped rules (pipeline + step).
- `validate_policy_semantics(...)` delegates to the engine and returns issues only.

### Extension guidance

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
    if ctx.data.get("feature.enabled") is True and not ctx.data.get("feature.owner"):
        return [issue("feature.owner is required", key="feature.owner")]
    return []


engine = PolicyEngine()
engine.register(PolicyRule(name="feature_owner", scopes=("pipeline",), handler=rule))
```
