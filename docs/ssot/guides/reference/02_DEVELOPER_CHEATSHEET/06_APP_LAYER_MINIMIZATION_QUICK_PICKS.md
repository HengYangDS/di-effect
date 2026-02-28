# App-Layer Minimization - Quick Picks

- **Status**: Active
- **Last Updated**: 2026-02-28
- **Reference map**: [../02_DEVELOPER_CHEATSHEET.md](../02_DEVELOPER_CHEATSHEET.md)

**SSOT**: guides/usage/03_ENTERPRISE_POSITIONING.md Section 9

- **Module packs**: use `register_<domain>(registry)` functions for reusable registration bundles.
- **Typed config adapter**: inject a single `Config` object; avoid raw env dicts in app code.
- **DepKey alias map**: explicit TypeKey \<-> NameKey bridge to cut glue code.
- **Provider templates**: reuse lifecycle-aware providers (`__post_init__` / `__pre_destroy__`).
- **Result pipelines**: compose business flow with Result combinators, not try/except ladders.
- **Hooks diagnostics**: core emits data-only hooks; extensions format/export.
- **Registry overlays**: base + environment override packs with `override=True`.

**Continued**:

- **Optional adapters**: integrations live in extensions, lazy-loaded per ADR-025.
- **Test harness packs**: shared `build_test_injector()` helpers with overrides.
- **Package reuse**: prefer cachetools/tenacity/structlog/toolz over bespoke utilities.
- **Provider manifests**: declare ProviderSpec lists and loop-register (data-driven, diff-friendly).
- **Hook packs**: aggregate hookimpls into one plugin and register once.
- **Bootstrap blueprint**: explicit build_injector(spec) for one-line app startup.
- **SystemSpec**: merge spec data, then compile to Injector (diffable composition root).

**Continued**:

- **Spec validation**: deterministic checks before compile to avoid runtime surprises.
- **Spec packs**: reusable SystemSpec builders for pure data composition.
- **Spec order**: merge base -> env -> test explicitly; use override=True for conflicts.
- **Spec fingerprint cache**: compute deterministic hash and reuse compiled injectors.

---
