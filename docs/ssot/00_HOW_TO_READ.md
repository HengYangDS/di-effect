# How to Read SSOT Documentation

- **Status**: Active
- **Last Updated**: 2026-02-20
- **Reference map**:
  [guides/data-platform/00_INTRO/02_OVERVIEW.md](guides/data-platform/00_INTRO/02_OVERVIEW.md) (Dao
  -> Fa -> Shu -> Yong)

Navigate and read SSOT documentation efficiently based on your role, time, and goals.

---

## 🎯 By Time Available

### 5 Minutes

1. [Quick Reference](guides/reference/01_QUICK_REFERENCE.md) (5 min)

### 30 Minutes

1. [Quick Reference](guides/reference/01_QUICK_REFERENCE.md) (5 min)
2. [Quick Start](core/00/01_QUICK_START.md) (20 min)
3. [Code Examples](guides/usage/01_CODE_EXAMPLES.md) - browse (5 min)

### 2 Hours (Foundation)

1. [Project Status](core/00/00_STATUS.md) (15 min)
2. [Quick Start](core/00/01_QUICK_START.md) (30 min)
3. [Layers & DSL](core/01/01_LAYERS_DSL.md) (40 min)
4. [Core Types](core/02/01_CORE_TYPES_SPEC.md) (35 min)

---

## 👤 By Role

### New Developer

**Week 1 Learning Path**:

- **Day 1**: Quick Reference → Quick Start → Developer Cheatsheet
- **Day 2-3**: Layers & DSL → Core Types → Code Examples
- **Day 4-5**: Implementation Guide (selective) → Testing Strategy

**Essential Docs**:

1. [Quick Reference](guides/reference/01_QUICK_REFERENCE.md) (5 min)
2. [Quick Start](core/00/01_QUICK_START.md) (30 min)
3. [Code Examples](guides/usage/01_CODE_EXAMPLES.md) (browse)
4. [Developer Cheatsheet](guides/reference/02_DEVELOPER_CHEATSHEET.md) (reference)

### Technical Architect

**Foundation (2h)**:

1. [Project Status](core/00/00_STATUS.md) (15 min)
2. [Layers & DSL](core/01/01_LAYERS_DSL.md) (40 min)
3. [Concurrency & Graph](core/01/02_CONCURRENCY_GRAPH.md) (20 min)
4. [Core Types](core/02/01_CORE_TYPES_SPEC.md) (40 min)

**Key ADRs (3h)**:

- ADR-001 (Immutability), ADR-002 (Five-Layer), ADR-023 (Result)
- ADR-005 (Scope), ADR-013 (Compilation), ADR-029 (MapBackend)

### Data Engineer

**Pipeline Focus (3h)**:

1. [Data Platform Overview](guides/data-platform/00_INTRO/02_OVERVIEW.md) (30 min)
2. [Connectors Overview](guides/data-platform/04_CONNECTORS/README.md) (40 min)
3. [PIT Foundations](guides/data-platform/05_PIT_CDC/01_FOUNDATIONS.md) (50 min)
4. [Spec Plan Runner](guides/data-platform/13_SPEC_PLAN_RUNNER.md) (60 min)

### SRE / DevOps

**Operations Focus (2h)**:

1. [Runbook Registry](guides/reference/05_RUNBOOK_REGISTRY.md) (10 min)
2. [Operations Guide](guides/data-platform/07_OPERATIONS/README.md) (60 min)
3. [Performance Tuning](guides/perf/README.md) (30 min)
4. [Troubleshooting](guides/perf/06_TROUBLESHOOTING.md) (20 min)

---

## 🎓 By Goal

### "Understand Architecture"

1. [Project Status](core/00/00_STATUS.md) (15 min)
2. [Layers & DSL](core/01/01_LAYERS_DSL.md) (40 min)
3. [ADR-002: Five-Layer Architecture](adr/ADR-002-EFFECT_FIVE_LAYER.md) (20 min)
4. [Concurrency & Graph](core/01/02_CONCURRENCY_GRAPH.md) (20 min)

### "Implement Feature"

1. [Implementation Guide](core/05/01_IMPLEMENTATION_GUIDE.md) (90 min, selective)
2. [Core Types](core/02/01_CORE_TYPES_SPEC.md) (40 min, reference)
3. [DI System](core/03/02_DI_SYSTEM.md) (50 min, reference)
4. [Testing Strategy](core/03/05_TESTING.md) (35 min)

### "Optimize Performance"

1. [Performance Benchmarks](guides/perf/01_BENCHMARKS.md) (20 min)
2. [Optimization Strategy](core/06/01_OPTIMIZATION_STRATEGY.md) (30 min)
3. [Performance Tuning Guide](guides/perf/02_RESOURCE_LIMITS_TUNING.md) (40 min)
4. [Troubleshooting](guides/perf/06_TROUBLESHOOTING.md) (20 min)

### "Build Data Pipeline"

1. [Data Platform Overview](guides/data-platform/00_INTRO/02_OVERVIEW.md) (30 min)
2. [Connectors Overview](guides/data-platform/04_CONNECTORS/README.md) (40 min)
3. [PIT Foundations](guides/data-platform/05_PIT_CDC/01_FOUNDATIONS.md) (50 min)
4. [ADR-034: Pipeline DSL Specification](adr/ADR-034-PIPELINE_DSL_SPECIFICATION.md) (30 min)

---

## 📖 Reading Tips

### Efficient Reading

1. **Start with summaries** at the top of documents
2. **Use jump links** in tables of contents for navigation
3. **Read selectively** - focus on sections relevant to your current task
4. **Keep reference docs open**: Glossary, Cheatsheet, Quick Reference
5. **Follow cross-references** only when needed (avoid rabbit holes)

### When Stuck

1. Check [FAQ](core/00/02_EXAMPLES_FAQ.md)
2. Search [Glossary](guides/reference/03_GLOSSARY.md)
3. Review [Code Examples](guides/usage/01_CODE_EXAMPLES.md)
4. Check [Troubleshooting Guide](guides/perf/06_TROUBLESHOOTING.md)

### Finding Information

- **Concepts**: Use Glossary → Core docs → ADRs
- **Implementation**: Use Implementation Guide → Code Examples
- **Debugging**: Use Troubleshooting → Runbooks → Operations guides
