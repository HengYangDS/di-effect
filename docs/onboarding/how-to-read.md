# How to Read SSOT Documentation

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [SSOT Index](README.md)

Navigate and read SSOT documentation efficiently based on your role, time, and goals.

---

## 🎯 By Time Available

### 5 Minutes

1. [Quick Reference](guides/reference/01_QUICK_REFERENCE.md) (5 min)

### 30 Minutes

1. [Quick Reference](guides/reference/01_QUICK_REFERENCE.md) (5 min)
1. [Quick Start](core/00_FRAMEWORK_OVERVIEW.md#00-quick-start) (20 min)
1. [Code Examples](guides/usage/01_CODE_EXAMPLES.md) - browse (5 min)

### 2 Hours (Foundation)

1. [Project Status](core/00_FRAMEWORK_OVERVIEW.md) (15 min)
1. [Quick Start](core/00_FRAMEWORK_OVERVIEW.md#00-quick-start) (30 min)
1. [Layers & DSL](core/01_ARCHITECTURE_LAYERS.md) (40 min)
1. [Core Types](core/02_TYPE_SYSTEM.md) (35 min)

---

## 👤 By Role

### New Developer

**Week 1 Learning Path**:

- **Day 1**: Quick Reference → Quick Start → Developer Cheatsheet
- **Day 2-3**: Layers & DSL → Core Types → Code Examples
- **Day 4-5**: Implementation Guide (selective) → Testing Strategy

**Essential Docs**:

1. [Quick Reference](guides/reference/01_QUICK_REFERENCE.md) (5 min)
1. [Quick Start](core/00_FRAMEWORK_OVERVIEW.md#00-quick-start) (30 min)
1. [Code Examples](guides/usage/01_CODE_EXAMPLES.md) (browse)
1. [Developer Cheatsheet](guides/reference/02_DEVELOPER_CHEATSHEET.md) (reference)

### Technical Architect

**Foundation (2h)**:

1. [Project Status](core/00_FRAMEWORK_OVERVIEW.md) (15 min)
1. [Layers & DSL](core/01_ARCHITECTURE_LAYERS.md) (40 min)
1. [Concurrency & Graph](core/01_ARCHITECTURE_LAYERS.md#01-module-dependencies-and-extensions) (20 min)
1. [Core Types](core/02_TYPE_SYSTEM.md) (40 min)

**Key ADRs (3h)**:

- ADR-001 (Immutability), ADR-002 (Five-Layer), ADR-023 (Result)
- ADR-005 (Scope), ADR-013 (Compilation), ADR-029 (MapBackend)

### Data Engineer

**Pipeline Focus (3h)**:

1. [Data Platform Overview](guides/data-platform/README.md#data-platform---overview) (30 min)
1. [Connectors Overview](guides/data-platform/04_CONNECTORS.md) (40 min)
1. [PIT Foundations](guides/data-platform/05_PIT_CDC.md#data-platform---pit-and-cdc---foundations) (50 min)
1. [Spec Plan Runner](guides/data-platform/13_SPEC_PLAN_RUNNER.md) (60 min)

### SRE / DevOps

**Operations Focus (2h)**:

1. [Runbook Registry](guides/reference/05_RUNBOOK_REGISTRY.md) (10 min)
1. [Operations Guide](guides/data-platform/07_OPERATIONS.md) (60 min)
1. [Performance Tuning](guides/perf/README.md) (30 min)
1. [Troubleshooting](guides/perf/06_TROUBLESHOOTING.md) (20 min)

---

## 🎓 By Goal

### "Understand Architecture"

1. [Project Status](core/00_FRAMEWORK_OVERVIEW.md) (15 min)
1. [Layers & DSL](core/01_ARCHITECTURE_LAYERS.md) (40 min)
1. [ADR-002: Five-Layer Architecture](adr/current/ADR-002-EFFECT_FIVE_LAYER.md) (20 min)
1. [Concurrency & Graph](core/01_ARCHITECTURE_LAYERS.md#01-module-dependencies-and-extensions) (20 min)

### "Implement Feature"

1. [Implementation Guide](core/05_IMPLEMENTATION_ROADMAP.md) (90 min, selective)
1. [Core Types](core/02_TYPE_SYSTEM.md) (40 min, reference)
1. [DI System](core/03_IMPLEMENTATION_REFERENCE.md#03-dependency-injection-system-implementation) (50 min, reference)
1. [Testing Strategy](core/03_IMPLEMENTATION_REFERENCE.md#03-testing-and-acceptance-standards) (35 min)

### "Optimize Performance"

1. [Performance Benchmarks](guides/perf/01_BENCHMARKS.md) (20 min)
1. [Optimization Strategy](core/05_IMPLEMENTATION_ROADMAP.md#06-unified-optimization-strategy) (30 min)
1. [Performance Tuning Guide](guides/perf/02_RESOURCE_LIMITS_TUNING.md) (40 min)
1. [Troubleshooting](guides/perf/06_TROUBLESHOOTING.md) (20 min)

### "Build Data Pipeline"

1. [Data Platform Overview](guides/data-platform/README.md#data-platform---overview) (30 min)
1. [Connectors Overview](guides/data-platform/04_CONNECTORS.md) (40 min)
1. [PIT Foundations](guides/data-platform/05_PIT_CDC.md#data-platform---pit-and-cdc---foundations) (50 min)
1. [ADR-034: Pipeline DSL Specification](adr/current/ADR-034-PIPELINE_DSL_SPECIFICATION.md) (30 min)

---

## 📖 Reading Tips

### Efficient Reading

1. **Start with summaries** at the top of documents
1. **Use jump links** in tables of contents for navigation
1. **Read selectively** - focus on sections relevant to your current task
1. **Keep reference docs open**: Glossary, Cheatsheet, Quick Reference
1. **Follow cross-references** only when needed (avoid rabbit holes)

### When Stuck

1. Check [FAQ](core/00_FRAMEWORK_OVERVIEW.md#00-examples-and-faq)
1. Search [Glossary](guides/reference/03_GLOSSARY.md)
1. Review [Code Examples](guides/usage/01_CODE_EXAMPLES.md)
1. Check [Troubleshooting Guide](guides/perf/06_TROUBLESHOOTING.md)

### Finding Information

- **Concepts**: Use Glossary → Core docs → ADRs
- **Implementation**: Use Implementation Guide → Code Examples
- **Debugging**: Use Troubleshooting → Runbooks → Operations guides
