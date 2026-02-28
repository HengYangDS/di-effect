# 11.3 Layered BaseConfig Loader

- **Status**: Active

- **Last Updated**: 2026-02-28

- **Reference map**:
  [../03_APPLICATION_LAYER_MINIMIZATION_PATTERNS.md](../03_APPLICATION_LAYER_MINIMIZATION_PATTERNS.md)

- **Example ID**: `APP-CONFIG-002`

- **Document references**: guides/usage/03_ENTERPRISE_POSITIONING.md §9.2

```python
from di_effect_stdlib.config.base import BaseConfig
from di_effect_stdlib.config.loaders.core import load_config


class AppConfig(BaseConfig):
    PORT: int = 8000
    NAME: str = "app"
    DEBUG: bool = False


config = load_config(
    AppConfig,
    files=["settings.json"],
    mappings=[{"DEBUG": True}],
    overrides={"PORT": 9000},
)
```
