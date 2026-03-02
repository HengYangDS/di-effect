# Feature Comparison

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [DI+Effect Framework Migration Guide](../02_MIGRATION_GUIDE.md)

| Feature                  | dependency-injector | injector    | pinject | **di-effect-core**                            |
| ------------------------ | ------------------- | ----------- | ------- | --------------------------------------------- |
| Type safety              | Partial             | Full        | None    | Full (RUN-90)                                 |
| Declarative config       | Yes                 | No          | Yes     | Partial (imperative)                          |
| Async support            | No                  | No          | No      | AsyncInjector                                 |
| Performance optimization | Manual              | Cache-based | No      | Progressive compilation (performance targets) |
| Effect system            | No                  | No          | No      | Monad support                                 |
| Observability            | No                  | No          | No      | OpenTelemetry (extension-only)                |
| Learning curve           | Medium              | Low         | Low     | Medium-high (FP concepts)                     |
| Community support        | Large               | Medium      | Small   | New framework                                 |
