# Quick Navigation

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [DI+Effect Framework - Quick Reference](../01_QUICK_REFERENCE.md)

| Need                | Document                                                                            |
| ------------------- | ----------------------------------------------------------------------------------- |
| Quick start         | [00 Quick Start Guide](../../../core/00/01_QUICK_START.md)                          |
| Architecture        | [01 Architecture Layers and DSL](../../../core/01/01_LAYERS_DSL.md)                 |
| Type system         | [02 Core Type System Specification](../../../core/02/01_CORE_TYPES_SPEC.md)         |
| Implementation      | [03 Core Type Implementation](../../../core/03/01_CORE_TYPES_IMPLEMENTATION.md)     |
| Advanced features   | [04 Compilation Optimization and Caching](../../../core/04/01_COMPILATION_CACHE.md) |
| Implementation plan | [05 Implementation Guide](../../../core/05/01_IMPLEMENTATION_GUIDE.md)              |
| Package metadata    | [Package Metadata Policy (pyproject.toml)](../07_PACKAGE_METADATA_POLICY.md)        |
| ADR decisions       | [Architecture Decision Records (ADR)](../../../adr/README.md)                       |
| Project status      | [DI + Effect Framework - Project Status Report](../../../core/00/00_STATUS.md)      |

- **App-layer minimization**: see guides/usage/03_ENTERPRISE_POSITIONING.md Section 9 and
  guides/usage/01_CODE_EXAMPLES.md Section 11.
- **Spec pipeline**: SystemSpec -> validate -> compile (see CODE_EXAMPLES.md Section 11).
  **SPEC_ERR\_\* codes**: stable strings for CI parsing (see CODE_EXAMPLES.md Section 11).
- **SpecIssue**: recommended diagnostics shape, not required by core runtime.
- **SpecIssue code**: must be stable for CI parsing; additional fields are allowed.
- **Spec cache**: fingerprint includes provider identity + spec version token (CODE_EXAMPLES.md
  Section 11).
- **Next step**: Read [00 Quick Start Guide](../../../core/00/01_QUICK_START.md) to go deeper.
