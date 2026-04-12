"""Repo dev requirements helpers (SSOT).

Responsibility: Load and normalize ``[tool.di_effect.dev_requirements]`` from root pyproject.
Usage: Import collect_dev_requirements()/load_dev_requirements_config() for repo tooling.
Boundary: Reads root pyproject.toml only; no writes or subprocess execution.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import Iterable
from typing import List
from typing import Tuple

from di_effect_compat.attrs import frozen
from di_effect_tooling.repo.root_pyproject import require_repo_pyproject_mapping

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'DevRequirementsConfig',
    'collect_dev_requirements',
    'iter_dev_requirements',
    'load_dev_requirements_config',
]

# ============================================================================
# Types
# ============================================================================


@frozen
class DevRequirementsConfig:
    """Normalized dev requirements config."""

    base: Tuple[str, ...]
    markers: Dict[str, Tuple[str, ...]]


# ============================================================================
# Private Helpers
# ============================================================================


def _require_mapping(value: object, message: str) -> Dict[str, object]:
    """Return the mapping value or raise."""
    if not isinstance(value, dict):
        raise TypeError(message)
    return value


def _require_str_tuple(value: object, message: str) -> Tuple[str, ...]:
    """Return the string tuple value or raise."""
    if not isinstance(value, list) or not all(isinstance(item, str) for item in value):
        raise TypeError(message)
    return tuple(value)


def _load_dev_requirements_section(root: Path) -> Dict[str, object]:
    """Return the raw ``tool.di_effect.dev_requirements`` section."""
    return require_repo_pyproject_mapping(
        root,
        path=('tool', 'di_effect', 'dev_requirements'),
        message='pyproject.toml dev requirements section is missing or invalid',
    )


# ============================================================================
# Public API
# ============================================================================


def load_dev_requirements_config(root: Path) -> DevRequirementsConfig:
    """Return normalized root dev requirements config."""
    current = _load_dev_requirements_section(root)

    requirements = current.get('requirements')
    if requirements is not None:
        return DevRequirementsConfig(
            base=_require_str_tuple(
                requirements,
                'pyproject.toml dev requirements must be a list of strings',
            ),
            markers={},
        )

    base = _require_str_tuple(
        current.get('base', []),
        'pyproject.toml dev requirements base must be a list of strings',
    )
    raw_markers = _require_mapping(
        current.get('markers', {}),
        'pyproject.toml dev requirements markers must be a table',
    )

    markers: Dict[str, Tuple[str, ...]] = {}
    for marker, items in raw_markers.items():
        if not isinstance(marker, str) or not marker:
            raise TypeError('pyproject.toml dev requirements markers must have string keys')
        markers[marker] = _require_str_tuple(
            items,
            f'pyproject.toml dev requirements marker {marker!r} must be a list of strings',
        )
    return DevRequirementsConfig(base=base, markers=markers)


def iter_dev_requirements(config: DevRequirementsConfig) -> Iterable[str]:
    """Iterate normalized dev requirements in source order."""
    for requirement in config.base:
        yield requirement

    for marker, requirements in config.markers.items():
        for requirement in requirements:
            if ';' in requirement:
                raise ValueError(
                    f'pyproject.toml dev requirement {requirement!r} should not include markers'
                )
            yield f'{requirement}; {marker}'


def collect_dev_requirements(root: Path) -> List[str]:
    """Return normalized root dev requirements in source order."""
    return list(iter_dev_requirements(load_dev_requirements_config(root)))
