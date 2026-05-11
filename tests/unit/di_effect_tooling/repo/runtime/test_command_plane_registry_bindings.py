"""Tests for command-plane registry binding convergence."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import List
from typing import Mapping
from typing import Sequence

from di_effect_tooling.repo.runtime.command_plane_registry.manifest import (
    CLI_COMMAND_PLANE_REGISTRY_EXTENSION_DIR_REL_PATH,
)
from di_effect_tooling.repo.runtime.command_plane_registry.manifest import (
    CLI_COMMAND_PLANE_REGISTRY_MANIFEST_REL_PATH,
)
from tests._json import load_json_mapping_file

# ============================================================================
# Private Helpers
# ============================================================================


def _registry_payload_paths() -> Sequence[Path]:
    return (
        CLI_COMMAND_PLANE_REGISTRY_MANIFEST_REL_PATH,
        *sorted(CLI_COMMAND_PLANE_REGISTRY_EXTENSION_DIR_REL_PATH.glob('*.json')),
    )


def _cli_check_override_locations(value: object, *, path: str) -> List[str]:
    if isinstance(value, Mapping):
        locations: List[str] = []
        if value.get('callable_attr') == 'CLI_CHECK':
            locations.append(path)
        for key, item in value.items():
            locations.extend(_cli_check_override_locations(item, path=f'{path}.{key}'))
        return locations
    if isinstance(value, list):
        locations = []
        for index, item in enumerate(value):
            locations.extend(_cli_check_override_locations(item, path=f'{path}[{index}]'))
        return locations
    return []


# ============================================================================
# Tests
# ============================================================================


def test_command_plane_registry_json_rejects_cli_check_callable_overrides() -> None:
    """Registry JSON must not preserve check declarations through CLI_CHECK overrides."""
    override_locations = []
    for payload_path in _registry_payload_paths():
        payload = load_json_mapping_file(payload_path)
        override_locations.extend(
            _cli_check_override_locations(payload, path=payload_path.as_posix())
        )

    assert override_locations == []
