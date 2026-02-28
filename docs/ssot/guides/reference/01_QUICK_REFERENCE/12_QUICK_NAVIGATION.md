# Quick Navigation

- **Status**: Active
- **Last Updated**: 2026-02-28
- **Reference map**: [01_QUICK_REFERENCE.md](../01_QUICK_REFERENCE.md)

| Need                | Document                                                                            |
| ------------------- | ----------------------------------------------------------------------------------- |
| Quick start         | [01_QUICK_START.md](../../../core/00/01_QUICK_START.md)                             |
| Architecture        | [01_LAYERS_DSL.md](../../../core/01/01_LAYERS_DSL.md)                               |
| Type system         | [01_CORE_TYPES_SPEC.md](../../../core/02/01_CORE_TYPES_SPEC.md)                     |
| Implementation      | [01_CORE_TYPES_IMPLEMENTATION.md](../../../core/03/01_CORE_TYPES_IMPLEMENTATION.md) |
| Advanced features   | [01_COMPILATION_CACHE.md](../../../core/04/01_COMPILATION_CACHE.md)                 |
| Implementation plan | [01_IMPLEMENTATION_GUIDE.md](../../../core/05/01_IMPLEMENTATION_GUIDE.md)           |
| Package metadata    | [07_PACKAGE_METADATA_POLICY.md](../07_PACKAGE_METADATA_POLICY.md)                   |
| ADR decisions       | [adr/README.md](../../../adr/README.md)                                             |
| Project status      | [00_STATUS.md](../../../core/00/00_STATUS.md)                                       |

- **App-layer minimization**: see guides/usage/03_ENTERPRISE_POSITIONING.md Section 9 and
  guides/usage/01_CODE_EXAMPLES.md Section 11.
- **Spec pipeline**: SystemSpec -> validate -> compile (see CODE_EXAMPLES.md Section 11).
  **SPEC_ERR\_\* codes**: stable strings for CI parsing (see CODE_EXAMPLES.md Section 11).
- **SpecIssue**: recommended diagnostics shape, not required by core runtime.
- **SpecIssue code**: must be stable for CI parsing; additional fields are allowed.
- **Spec cache**: fingerprint includes provider identity + spec version token (CODE_EXAMPLES.md
  Section 11).
- **Next step**: Read [01_QUICK_START.md](../../../core/00/01_QUICK_START.md) to go deeper.
