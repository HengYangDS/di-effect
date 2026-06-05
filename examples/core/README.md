# Core Examples

`core/` owns examples for the core di-effect programming contracts: dependency injection, `Result`,
`Effect`, computation wrappers, provider patterns, and marker variants.

## Public Areas

| Area                    | Files                                                                                                                |
| ----------------------- | -------------------------------------------------------------------------------------------------------------------- |
| `dependency_injection/` | `injector_basics.py`, `injector_dependencies.py`, `injector_providers.py`, `injector_scopes.py`, `injector_async.py` |
| `results/`              | `result_basics.py`, `result_patterns.py`                                                                             |
| `effects/`              | `effect_basics.py`, `effect_patterns.py`, `computation_basics.py`                                                    |
| `advanced/`             | `factory.py`, `markers.py`, `lazy_dependencies.py`                                                                   |
| `notebooks/`            | `quickstart/hello_di.ipynb`, `quickstart/result_patterns.ipynb`                                                      |

Private `_...` directories hold implementation support for the public example modules in this
subject. They are not separate example families.

## Run

```bash
di-effect repo workflow examples --example examples.core.dependency_injection.injector_basics
di-effect repo workflow examples --example examples.core.results.result_basics
di-effect repo workflow examples --example examples.core.effects.effect_basics
```

## Related Subjects

- [`../pipeline_dsl/`](../pipeline_dsl/): pipeline construction examples.
- [`../data_platform/`](../data_platform/): data-platform examples that compose the core contracts.
