"""Runtime smoke tests for installed pydantic dependency tracks."""

# ============================================================================
# Imports
# ============================================================================

import pytest

from di_effect_stdlib.config.loaders.core import load_pydantic_model
from di_effect_stdlib.interop.validation import validate_pydantic

pydantic = pytest.importorskip("pydantic")

# ============================================================================
# Private Helpers
# ============================================================================


class RuntimePydanticModel(pydantic.BaseModel):  # type: ignore[name-defined]
    value: int


def test_installed_runtime_is_terminal_pydantic() -> None:
    version = str(getattr(pydantic, "VERSION", getattr(pydantic, "__version__", "0")))
    assert version.split(".", 1)[0] == "2"


def test_validate_pydantic_uses_installed_runtime() -> None:
    result = validate_pydantic(RuntimePydanticModel, {"value": "7"})

    assert result.is_success()
    assert result.value.value == 7


def test_load_pydantic_uses_installed_runtime() -> None:
    loaded = load_pydantic_model(RuntimePydanticModel, {"value": "8"})

    assert loaded.value == 8
