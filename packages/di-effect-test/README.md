# di-effect-test

Testing utilities for di-effect.

## Usage
Enable fixtures in your project with:

```python
# conftest.py
pytest_plugins = ['di_effect_test.fixtures']
```

Or load the plugin directly:

```
pytest -p di_effect_test
```

## Law helpers

Use law checks for FP adapters:

```python
from di_effect_test.laws import assert_monad_left_identity
```
