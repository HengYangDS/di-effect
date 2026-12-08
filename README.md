# di-effect

di-effect is a dependency-injection container with an effect algebra, and a data-platform kit built
on it. It ships as nine Python packages for Python 3.14, the range `>=3.14,<3.15`.

- The container builds a service and every dependency its constructor marks with `Inject[...]`.
- `Result[E, T]` holds a value or an expected error, so a failure is returned, not raised.
- `Effect[R, E, T]` is a computation that runs when it receives its context `R` and returns a
  `Result[E, T]`.
- The data-platform kit adds database and broker adapters, a pipeline DSL and orchestration exports.

## Packages

| Package                                                               | What it provides                                                                                        |
| --------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------- |
| [di-effect-core](packages/di-effect-core/README.md)                   | The injector, scopes, `Result`, `Effect` and `Computation`.                                             |
| [di-effect-stdlib](packages/di-effect-stdlib/README.md)               | Optional utilities: configuration, logging, casting, validation and parallel execution.                 |
| [di-effect-adapters](packages/di-effect-adapters/README.md)           | Adapters for databases, caches, object stores and message brokers.                                      |
| [di-effect-data](packages/di-effect-data/README.md)                   | The pipeline DSL, data contracts, runtime IO, and dataframe and lakehouse helpers.                      |
| [di-effect-orchestration](packages/di-effect-orchestration/README.md) | Pipeline export to Airflow, Dagster, Prefect and DolphinScheduler; messaging, reactive flows and sagas. |
| [di-effect-governance](packages/di-effect-governance/README.md)       | Data catalog, lineage, and access, audit and redaction policies.                                        |
| [di-effect-observability](packages/di-effect-observability/README.md) | Logging, metrics, OpenTelemetry and resource-snapshot plugins for the core hooks.                       |
| [di-effect-cli](packages/di-effect-cli/README.md)                     | The `di-effect` command: `doctor`, `init`, `resources`, and commands that other packages plug in.       |
| [di-effect-test](packages/di-effect-test/README.md)                   | Pytest fixtures and law checks for code built on the core.                                              |

All nine live under `packages/` and share one version, kept in [`VERSION`](VERSION). Each package
declares its dependencies and optional extras in its own `pyproject.toml`.

## Install

Install from a checkout of this repository, with uv. Run the command from the checkout root, with
the Python environment you want to install into active:

```bash
uv pip install ./packages/di-effect-core
```

Name the package you want. uv takes the other di-effect packages it depends on from the checkout.
Add an extra in brackets, for example `"./packages/di-effect-stdlib[pydantic]"`.

To work on the packages themselves, follow [CONTRIBUTING.md](CONTRIBUTING.md).

## Example

Register two classes, then ask the injector for the one you need. The injector builds `Database`
first, because the constructor of `UserService` marks it with `Inject[...]`.

```python
from di_effect_core.injector.variants.core import Injector
from di_effect_core.markers.injection import Inject


class Database:
    def find(self, table: str, key: int) -> str:
        return f"{table}[{key}]"


class UserService:
    def __init__(self, db: Inject[Database]) -> None:
        self.db = db

    def get_user(self, user_id: int) -> str:
        return f"User {user_id}: {self.db.find('users', user_id)}"


injector = Injector()
injector.register(Database)
injector.register(UserService)

print(injector.resolve(UserService).get_user(1))
```

It prints `User 1: users[1]` and needs only `di-effect-core`. The test suite runs a longer version
of the same wiring, [`injector_basics.py`](examples/core/dependency_injection/injector_basics.py).

## Where to go next

- [Examples](examples/README.md): runnable modules for the container, `Result`, `Effect`, the
  pipeline DSL and the data platform, and how to run them.
- [Usage guides](docs/guides/usage/README.md): code examples, application patterns and a migration
  guide.
- [Data-platform guide](docs/guides/data-platform/README.md): the DSL, connectors, orchestration
  adapters and operations.
- [Architecture](docs/architecture/README.md) and [decision records](docs/decisions/README.md): how
  the packages fit together, and why.
- [Documentation index](docs/README.md): every other page.
- [CONTRIBUTING.md](CONTRIBUTING.md): setup, checks and conventions for changing the code.
  [AGENTS.md](AGENTS.md) is the entry page for coding agents.
- [CHANGELOG.md](CHANGELOG.md) for releases, and [LICENSE](LICENSE) for the Apache-2.0 grant.
