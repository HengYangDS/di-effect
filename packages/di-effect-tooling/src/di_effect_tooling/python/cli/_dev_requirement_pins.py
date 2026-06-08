"""Internal helpers for Python CLI tool dev-requirement pins.

Responsibility: read exact tool pins from the repository dev requirements surface.
Usage: import from package-owned Python quality CLI wrappers that need runtime pin parity.
Boundary: pyproject dev-requirement parsing only; no command execution or policy routing.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Iterable
from collections.abc import Mapping
from pathlib import Path
from typing import cast

from di_effect_stdlib.config.loaders.formats.toml import load_toml_mapping

# ============================================================================
# Types and Constants
# ============================================================================

_CONFIG_PATH = Path('pyproject.toml')

# ============================================================================
# Exceptions
# ============================================================================


class DevRequirementPinError(ValueError):
    """Raised when a required exact dev-requirement pin is absent."""


# ============================================================================
# Public API
# ============================================================================


def load_exact_dev_requirement_version(root: Path, requirement_name: str) -> str:
    """Return the exact ``name==version`` pin declared for one dev tool."""
    normalized_name = requirement_name.casefold()
    payload = load_toml_mapping(root / _CONFIG_PATH, encoding='utf-8')
    for requirement in _iter_dev_requirement_strings(payload):
        if _requirement_name(requirement) != normalized_name:
            continue
        version = _parse_exact_requirement_version(requirement)
        if version:
            return version
        break
    raise DevRequirementPinError(
        f'pyproject.toml dev requirements must include an exact {requirement_name}==<version> pin.'
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _parse_exact_requirement_version(requirement: str) -> str | None:
    base = requirement.split(';', 1)[0].strip()
    if '==' not in base:
        return None
    version = base.split('==', 1)[1].split(',', 1)[0].strip()
    return version or None


def _iter_dev_requirement_strings(payload: object) -> Iterable[str]:
    root = _mapping_or_none(payload)
    if root is None:
        return
    tool = _mapping_or_none(root.get('tool'))
    if tool is None:
        return
    di_effect = _mapping_or_none(tool.get('di_effect'))
    if di_effect is None:
        return
    dev_requirements = _mapping_or_none(di_effect.get('dev_requirements'))
    if dev_requirements is None:
        return
    requirements = _list_or_none(dev_requirements.get('requirements'))
    if requirements is not None:
        yield from _iter_string_items(requirements)
        return
    base = _list_or_none(dev_requirements.get('base'))
    if base is not None:
        yield from _iter_string_items(base)
    markers = _mapping_or_none(dev_requirements.get('markers'))
    if markers is None:
        return
    for marker_requirements in markers.values():
        requirements_list = _list_or_none(marker_requirements)
        if requirements_list is not None:
            yield from _iter_string_items(requirements_list)


def _iter_string_items(items: list[object]) -> Iterable[str]:
    for item in items:
        if isinstance(item, str):
            yield item


def _requirement_name(requirement: str) -> str | None:
    base = requirement.split(';', 1)[0].strip()
    if not base:
        return None
    name = base.split('[', 1)[0].strip()
    for separator in ('==', '>=', '<=', '!=', '~=', '<', '>'):
        if separator in name:
            name = name.split(separator, 1)[0].strip()
            break
    return name.casefold() if name else None


def _mapping_or_none(value: object) -> Mapping[str, object] | None:
    if isinstance(value, dict):
        return cast('Mapping[str, object]', value)
    return None


def _list_or_none(value: object) -> list[object] | None:
    if isinstance(value, list):
        return cast('list[object]', value)
    return None
