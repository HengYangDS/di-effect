"""Runtime smoke tests for installed pydantic dependency tracks."""

# ============================================================================
# Imports
# ============================================================================

import pytest

from di_effect_stdlib.config.loaders.core import load_pydantic2_model
from di_effect_stdlib.config.loaders.core import load_pydantic_any_model
from di_effect_stdlib.config.loaders.core import load_pydantic_model
from di_effect_stdlib.interop.validation import validate_pydantic
from di_effect_stdlib.interop.validation import validate_pydantic2
from di_effect_stdlib.interop.validation import validate_pydantic_any

pydantic = pytest.importorskip('pydantic')

# ============================================================================
# Private Helpers
# ============================================================================


class RuntimePydanticModel(pydantic.BaseModel):  # type: ignore[name-defined]
    value: int


def _pydantic_major() -> int:
    version = str(getattr(pydantic, 'VERSION', getattr(pydantic, '__version__', '0')))
    return int(version.split('.', 1)[0])


# ============================================================================
# Tests
# ============================================================================


def test_validate_pydantic_any_uses_installed_runtime() -> None:
    result = validate_pydantic_any(RuntimePydanticModel, {'value': '7'})

    assert result.is_success()
    assert result.value.value == 7


def test_load_pydantic_any_uses_installed_runtime() -> None:
    loaded = load_pydantic_any_model(RuntimePydanticModel, {'value': '8'})

    assert loaded.value == 8


def test_version_specific_validation_adapter_matches_installed_runtime() -> None:
    if _pydantic_major() >= 2:
        result = validate_pydantic2(RuntimePydanticModel, {'value': '9'})
    else:
        result = validate_pydantic(RuntimePydanticModel, {'value': '9'})

    assert result.is_success()
    assert result.value.value == 9


def test_version_specific_config_loader_matches_installed_runtime() -> None:
    if _pydantic_major() >= 2:
        loaded = load_pydantic2_model(RuntimePydanticModel, {'value': '10'})
    else:
        loaded = load_pydantic_model(RuntimePydanticModel, {'value': '10'})

    assert loaded.value == 10
