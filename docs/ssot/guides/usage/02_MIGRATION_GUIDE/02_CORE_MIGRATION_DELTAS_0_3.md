# Core migration deltas (0.3+)

- **Status**: Active

- **Last Updated**: 2026-03-01

- **Reference map**: [DI+Effect Framework Migration Guide](../02_MIGRATION_GUIDE.md)

- **Explicit markers**: Use `Inject`, `Param`, `Value`, `ConfigKey` to mark dependencies and runtime

  params.

- **Result-only computations**: `Computation.from_function` requires `Result`; use
  `Computation.from_pure` or `di.pure` for pure functions.

- **Bound DI facade**: `di.use(Injector())` now returns a bound facade; assign it (e.g.,
  `di = di.use(Injector())`) before `@di.register`, `di.resolve`, or `di.run`.

- **Explicit MapBackend selection**: use `select_map_backend(...)` + `map_backend(selection=...)` or
  pass `map_backend_selection` to `Computation`.

- **Config sources are explicit**: stdlib config source registries were removed; pass sources
  directly or use `build_config_sources()`.

- **Config loaders are explicit**: build loader registries with `build_config_loaders()` and pass
  them to `load_config_file()`/`load_config()`.
