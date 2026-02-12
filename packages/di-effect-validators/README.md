# di-effect-validators

Validation helpers and adapters for the di-effect ecosystem.

Scope:
- Minimal, explicit validation primitives.
- Optional adapters for pydantic v1 and marshmallow.
- No re-exports; import from the owning module.

## Installation

Install from PyPI with the `di-effect-validators` package name. Optional
adapters are exposed via the `pydantic` and `marshmallow` extras.

---

## Usage

```python
from di_effect_validators.core import issue
from di_effect_validators.core import validate_all

report = validate_all([
    (1 > 0, issue('value must be positive', code='VAL_POS')),
    ('x' in {'x', 'y'}, issue('value must be x or y')),
])
assert report.ok
```

Adapters:

```python
from di_effect_validators.adapters import validate_pydantic

result = validate_pydantic(MyModel, data)
if result.is_failure():
    print(result.error.to_dict())
```
