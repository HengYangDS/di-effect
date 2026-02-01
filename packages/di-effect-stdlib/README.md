# di-effect-stdlib

Optional utilities that do not belong in the core runtime.

Highlights:
- casting: `cast`, `cast_result`, `try_cast`, and strategy-based extensions.
- config: `BaseConfig`, env helpers, and TOML/JSON/.env loaders with merge helpers.
- config adapters: dynaconf loaders + pydantic v1 validation helpers.
- context: contextvars helpers for scoped state.
- headers: header normalization + extraction helpers for integrations.
- logging: structlog pipeline with core-safe encoding.

Optional dependencies (extras):
- `datetime`: python-dateutil
- `logging`: structlog
- `config`: python-dotenv + dynaconf + pydantic<2

Notes:
- `cast(datetime)` requires a datetime value; date-only strings parsed by dateutil raise TypeError. Use `cast(date)` or include a time component.
