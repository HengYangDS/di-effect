# How to Read SSOT Documentation

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Docs Index](../README.md)

Navigate and read SSOT documentation efficiently based on your role, time, and goals.

## Onboarding Navigation

- [Getting Started](getting-started.md) - first-session setup and baseline commands
- [Doc Structure](doc-structure.md) - understand the current SSOT layout
- [Rules Overview](rules-overview.md) - rule entry points and canonical sources
- [Guidelines Overview](guidelines-overview.md) - development guidelines mirror and canonical links
- [Contributing](contributing.md) - contribution expectations for docs and code

______________________________________________________________________

## 🎯 By Time Available

### 5 Minutes

1. [Quick Reference](../guides/reference/quick-reference.md) (5 min)

### 30 Minutes

1. [Quick Reference](../guides/reference/quick-reference.md) (5 min)
1. [Quick Start Guide](../architecture/framework-overview-quick-start-and-examples.md#quick-start-guide) (20 min)
1. [Code Examples](../guides/usage/code-examples.md) - browse (5 min)

### 2 Hours (Foundation)

1. [Project Status](../architecture/framework-overview.md) (15 min)
1. [Quick Start Guide](../architecture/framework-overview-quick-start-and-examples.md#quick-start-guide) (30 min)
1. [Layers & DSL](../architecture/architecture-layers.md) (40 min)
1. [Core Types](../architecture/type-system.md) (35 min)

______________________________________________________________________

## 👤 By Role

### New Developer

**Week 1 Learning Path**:

- **Day 1**: [Quick Reference](../guides/reference/quick-reference.md) ->
  [Quick Start Guide](../architecture/framework-overview-quick-start-and-examples.md#quick-start-guide) ->
  [Developer Cheatsheet](../guides/reference/developer-cheatsheet.md)
- **Day 2-3**: [Layers & DSL](../architecture/architecture-layers.md) ->
  [Core Types](../architecture/type-system.md) -> [Code Examples](../guides/usage/code-examples.md)
- **Day 4-5**: [Implementation Guide](../architecture/implementation-roadmap.md) (selective) ->
  [Testing Strategy](../architecture/implementation-reference/testing-and-acceptance-standards.md)

**Essential Docs**:

1. [Quick Reference](../guides/reference/quick-reference.md) (5 min)
1. [Quick Start Guide](../architecture/framework-overview-quick-start-and-examples.md#quick-start-guide) (30 min)
1. [Code Examples](../guides/usage/code-examples.md) (browse)
1. [Developer Cheatsheet](../guides/reference/developer-cheatsheet.md) (reference)

### Technical Architect

**Foundation (2h)**:

1. [Project Status](../architecture/framework-overview.md) (15 min)
1. [Layers & DSL](../architecture/architecture-layers.md) (40 min)
1. [Concurrency & Graph](../architecture/architecture-layers/module-dependencies-and-extensions.md) (20 min)
1. [Core Types](../architecture/type-system.md) (40 min)

**Key ADRs (3h)**:

- [ADR-001: Immutability](../adr/accepted/adr-001-immutability.md),
  [ADR-002: Five-Layer Architecture](../adr/accepted/adr-002-effect-five-layer.md),
  [ADR-023: Result Type Definition](../adr/accepted/adr-023-result-type-definition.md)
- [ADR-005: Scope Abstraction](../adr/accepted/adr-005-scope-abstraction.md),
  [ADR-013: Progressive Compilation](../adr/accepted/adr-013-progressive-compilation.md),
  [ADR-029: MapBackend Strategy](../adr/accepted/adr-029-mapbackend-strategy.md)

### Data Engineer

**Pipeline Focus (3h)**:

1. [Data Platform Overview](../guides/data-platform/README.md#data-platform---overview) (30 min)
1. [Connectors Overview](../guides/data-platform/connectors.md) (40 min)
1. [PIT Foundations](../guides/data-platform/pit-cdc/foundations.md) (50 min)
1. [Spec Plan Runner](../guides/data-platform/spec-plan-runner.md) (60 min)

### SRE / DevOps

**Operations Focus (2h)**:

1. [Runbook Registry](../guides/reference/runbook-registry.md) (10 min)
1. [Operations Guide](../guides/data-platform/operations.md) (60 min)
1. [Performance Tuning](../guides/perf/README.md) (30 min)
1. [Troubleshooting](../guides/perf/troubleshooting.md) (20 min)

______________________________________________________________________

## 🎓 By Goal

### "Understand Architecture"

1. [Project Status](../architecture/framework-overview.md) (15 min)
1. [Layers & DSL](../architecture/architecture-layers.md) (40 min)
1. [ADR-002: Five-Layer Architecture](../adr/accepted/adr-002-effect-five-layer.md) (20 min)
1. [Concurrency & Graph](../architecture/architecture-layers/module-dependencies-and-extensions.md) (20 min)

### "Implement Feature"

1. [Implementation Guide](../architecture/implementation-roadmap.md) (90 min, selective)
1. [Core Types](../architecture/type-system.md) (40 min, reference)
1. [DI System](../architecture/implementation-reference/dependency-injection-system-implementation.md) (50 min, reference)
1. [Testing Strategy](../architecture/implementation-reference/testing-and-acceptance-standards.md) (35 min)

### "Optimize Performance"

1. [Performance Benchmarks](../guides/perf/benchmarks.md) (20 min)
1. [Optimization Strategy](../architecture/implementation-roadmap/unified-optimization-strategy.md) (30 min)
1. [Performance Tuning Guide](../guides/perf/resource-limits-tuning.md) (40 min)
1. [Troubleshooting](../guides/perf/troubleshooting.md) (20 min)

### "Build Data Pipeline"

1. [Data Platform Overview](../guides/data-platform/README.md#data-platform---overview) (30 min)
1. [Connectors Overview](../guides/data-platform/connectors.md) (40 min)
1. [PIT Foundations](../guides/data-platform/pit-cdc/foundations.md) (50 min)
1. [ADR-034: Pipeline DSL Specification](../adr/accepted/adr-034-pipeline-dsl-specification.md) (30 min)

______________________________________________________________________

## 📖 Reading Tips

### Efficient Reading

1. **Start with summaries** at the top of documents
1. **Use jump links** in tables of contents for navigation
1. **Read selectively** - focus on sections relevant to your current task
1. **Keep reference docs open**: Glossary, Cheatsheet, Quick Reference
1. **Follow cross-references** only when needed (avoid rabbit holes)

### When Stuck

1. Check [FAQ](../architecture/framework-overview-quick-start-and-examples.md#examples-and-faq)
1. Search [Glossary](../guides/reference/glossary.md)
1. Review [Code Examples](../guides/usage/code-examples.md)
1. Check [Troubleshooting Guide](../guides/perf/troubleshooting.md)

### Finding Information

- **Concepts**: Use Glossary → Core docs → ADRs
- **Implementation**: Use Implementation Guide → Code Examples
- **Debugging**: Use Troubleshooting → Runbooks → Operations guides
