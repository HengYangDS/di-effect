# Overview

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [DI+Effect Framework Migration Guide](../02_MIGRATION_GUIDE.md)

This guide helps you migrate from other Python DI frameworks to di-effect-core. We compare three
popular frameworks:

1. **dependency-injector** - the most popular Python DI framework
1. **injector** - Google-style DI
1. **pinject** - Pinterest's lightweight DI framework

## Why di-effect-core?

- **Type safety**: Full RUN-90 support
- **Effect system**: Functional programming support
- **Progressive concurrency**: Injector -> ThreadSafeInjector -> AsyncInjector
- **Observability**: OpenTelemetry integration (extension-only)
- **Performance**: Progressive compilation targets (see BENCHMARK_SPEC)

**Large codebases**: Prefer SystemSpec + spec packs to minimize boilerplate while keeping
registration explicit. See guides/usage/03_ENTERPRISE_POSITIONING.md Section 9 and
guides/usage/01_CODE_EXAMPLES.md Section 11.
