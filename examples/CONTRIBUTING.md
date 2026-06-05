# Contributing Examples

This guide defines how to add or move examples without weakening the `examples/` owner contract.

## Placement Rules

Choose the nearest stable subject owner:

| Subject                            | Use when the example teaches                                                                                                                                        |
| ---------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| [`core/`](core/)                   | Core DI, `Result`, `Effect`, computation, marker, or provider behavior.                                                                                             |
| [`pipeline_dsl/`](pipeline_dsl/)   | Pipeline Spec/Plan/Runner behavior or step composition.                                                                                                             |
| [`data_platform/`](data_platform/) | Data-platform capabilities, including ingestion, CDC/PIT, fusion, quant, governance, observability, orchestration, streaming, feature-store, or hot-path workflows. |

Do not create posture or packaging directories such as `learning/`, `solutions/`, `fixtures/`,
`_support/`, `production/`, or `var/` under `examples/`.

Shared helper code may live in a private `_runtime/` directory only when multiple examples need the
same implementation detail. Do not make `_runtime/` a public example family.

## Checklist

- The new file belongs to exactly one semantic owner.
- The module is runnable through `di-effect repo workflow examples --example ...` or through the
  data-platform workflow command.
- Generated output routes to root `var/`, not to `examples/`.
- Package boundaries keep `__init__.py` declaration-only.
- No compatibility module, forwarding shell, or old-path alias is added.
- The nearest README and [`index.md`](index.md) are updated.
- A focused test or smoke import covers the new example when the behavior is nontrivial.

## Module Template

```python
"""<Subject>: <short behavior summary>.

Responsibility: State the behavior demonstrated by this example.
Usage: Run with ``di-effect repo workflow examples --example examples.<subject>.<module>``.
Boundary: State what this example owns and what it deliberately delegates.
"""

from di_effect_stdlib.logging.output import ConsoleOutput

output = ConsoleOutput()


def main() -> dict[str, object]:
    """Run the example."""
    output.section("<Example title>")
    return {"example_subject": "<subject>"}


if __name__ == "__main__":
    main()
```

Use `main() -> int` only for service-style local smoke examples whose proof is an exit code. Use
builder functions such as `build_*_spec(...)` without `main()` for spec-source examples.

## Naming Rules

- Name the durable subject, not a stage or posture.
- Use `snake_case` Python modules and directories.
- Prefer concrete public modules such as `cdc_to_pit.py`; use private `_name/` directories for
  implementation details owned by that public module.
- Do not keep old import paths alive after a move. Update callers to the canonical module.
