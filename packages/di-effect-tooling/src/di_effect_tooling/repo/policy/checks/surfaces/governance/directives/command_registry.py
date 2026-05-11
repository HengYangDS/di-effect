"""Command-registry authority checks for agent directives.

Responsibility: validate that command-plane directives point at the CLI-owned registry authority.
Usage: call collect_command_registry_authority_issues from directive policy orchestration.
Boundary: repository inspection only; no terminal emission, mutation, or directive identity checks.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import List
from typing import Mapping
from typing import Optional
from typing import Sequence
from typing import Tuple
from typing import cast

from di_effect_stdlib.io.text import read_text
from di_effect_tooling.repo.runtime.command_plane_registry.manifest import (
    CLI_COMMAND_PLANE_REGISTRY_CATALOG_REL_PATH,
)
from di_effect_tooling.repo.runtime.command_plane_registry.manifest import (
    CLI_COMMAND_PLANE_REGISTRY_MANIFEST_REL_PATH,
)
from di_effect_tooling.repo.runtime.command_plane_registry.manifest import (
    CLI_COMMAND_PLANE_REGISTRY_OWNER_REL_PATH,
)
from di_effect_tooling.repo.runtime.command_plane_registry.manifest import (
    load_command_plane_manifest,
)
from di_effect_tooling.repo.runtime.command_plane_registry.manifest import (
    load_command_plane_registry_payloads,
)
from di_effect_tooling.repo.runtime.command_plane_registry.model.constants import (
    COMMAND_PLANE_PUBLIC_ENTRYPOINT,
)

# ============================================================================
# Types and Constants
# ============================================================================

_COMMAND_PLANE_DIRECTIVE_ID = 'repo.command_plane_convergence'
_COMMAND_REGISTRY_EXPECTED_PATH = CLI_COMMAND_PLANE_REGISTRY_OWNER_REL_PATH.as_posix()
_TOOLING_COMMAND_REGISTRY_FRAGMENTS = Path(
    'packages/di-effect-tooling/src/di_effect_tooling/repo/runtime/command_plane_registry/fragments'
)
_TOOLING_COMMAND_REGISTRY_CATALOG = Path(
    'packages/di-effect-tooling/src/di_effect_tooling/repo/runtime/command_plane_registry/catalog.py'
)
_REQUIRED_COMMAND_REGISTRY_TOOLS = (
    'docs.release.bump',
    'docs.release.prepare',
    'docs.release.scaffold',
)
_RegistryPayloadEntries = Tuple[Tuple[Path, Mapping[str, object]], ...]

# ============================================================================
# Public API
# ============================================================================


def collect_command_registry_authority_issues(
    root: Path,
    rel_path: Path,
    payload: Mapping[str, object],
) -> List[str]:
    """Collect command-registry authority drift for the command-plane directive."""
    if payload.get('directive_id') != _COMMAND_PLANE_DIRECTIVE_ID:
        return []
    issues: List[str] = []
    issues.extend(_collect_command_registry_end_state_issues(rel_path, payload))
    issues.extend(_collect_cli_command_registry_file_issues(root, rel_path))
    issues.extend(_collect_tooling_command_registry_fragment_issues(root, rel_path))
    issues.extend(_collect_tooling_command_registry_catalog_issues(root, rel_path))
    return issues


# ============================================================================
# Private Helpers
# ============================================================================


def _collect_command_registry_end_state_issues(
    rel_path: Path,
    payload: Mapping[str, object],
) -> List[str]:
    end_state = _mapping_at(payload, ('end_state',)) or {}
    issues = []
    public_entrypoint = _optional_string(end_state.get('public_entrypoint'))
    if public_entrypoint != COMMAND_PLANE_PUBLIC_ENTRYPOINT:
        issues.append(
            f'{rel_path.as_posix()}: end_state.public_entrypoint must be {COMMAND_PLANE_PUBLIC_ENTRYPOINT}'
        )
    command_registry_path = _optional_string(end_state.get('command_registry_path'))
    if command_registry_path != _COMMAND_REGISTRY_EXPECTED_PATH:
        issues.append(
            f'{rel_path.as_posix()}: end_state.command_registry_path must be {_COMMAND_REGISTRY_EXPECTED_PATH}'
        )
    return issues


def _collect_cli_command_registry_file_issues(root: Path, rel_path: Path) -> List[str]:
    issues: List[str] = []
    manifest_path = root / CLI_COMMAND_PLANE_REGISTRY_MANIFEST_REL_PATH
    catalog_path = root / CLI_COMMAND_PLANE_REGISTRY_CATALOG_REL_PATH
    if not catalog_path.is_file():
        issues.append(
            f'{rel_path.as_posix()}: missing CLI command registry catalog: {CLI_COMMAND_PLANE_REGISTRY_CATALOG_REL_PATH.as_posix()}'
        )
    if not manifest_path.is_file():
        issues.append(
            f'{rel_path.as_posix()}: missing CLI command registry manifest: {CLI_COMMAND_PLANE_REGISTRY_MANIFEST_REL_PATH.as_posix()}'
        )
    else:
        payload_entries = _load_registry_payload_entries(rel_path, manifest_path, issues)
        if payload_entries:
            issues.extend(
                _collect_command_registry_manifest_issues(
                    rel_path,
                    manifest_path,
                    payload_entries=payload_entries,
                )
            )
            issues.extend(
                _collect_registry_cli_check_override_issues(
                    root,
                    rel_path,
                    payload_entries=payload_entries,
                )
            )
    return issues


def _collect_tooling_command_registry_fragment_issues(root: Path, rel_path: Path) -> List[str]:
    issues: List[str] = []
    fragment_paths = sorted((root / _TOOLING_COMMAND_REGISTRY_FRAGMENTS).rglob('*.py'))
    for path in fragment_paths:
        issues.append(
            f'{rel_path.as_posix()}: tooling command registry fragment must not exist: {path.relative_to(root).as_posix()}'
        )
    return issues


def _collect_tooling_command_registry_catalog_issues(root: Path, rel_path: Path) -> List[str]:
    issues: List[str] = []
    tooling_catalog = root / _TOOLING_COMMAND_REGISTRY_CATALOG
    if not tooling_catalog.is_file():
        return issues
    try:
        catalog_source = read_text(tooling_catalog, encoding='utf-8')
    except OSError as exc:
        issues.append(
            f'{rel_path.as_posix()}: tooling command registry catalog unreadable: {_TOOLING_COMMAND_REGISTRY_CATALOG.as_posix()}: {exc}'
        )
        return issues
    if _tooling_catalog_uses_static_fragments(catalog_source):
        issues.append(
            f'{rel_path.as_posix()}: tooling command registry catalog must load the CLI-owned manifest, '
            'not static fragments'
        )
    return issues


def _tooling_catalog_uses_static_fragments(source: str) -> bool:
    return 'command_plane_registry.fragments' in source or 'from .fragments' in source


def _load_registry_payload_entries(
    rel_path: Path,
    manifest_path: Path,
    issues: List[str],
) -> _RegistryPayloadEntries:
    try:
        return load_command_plane_registry_payloads(manifest_path)
    except (OSError, TypeError, ValueError) as exc:
        issues.append(
            f'{rel_path.as_posix()}: invalid CLI command registry manifest {CLI_COMMAND_PLANE_REGISTRY_MANIFEST_REL_PATH.as_posix()}: {exc}'
        )
        return ()


def _collect_command_registry_manifest_issues(
    rel_path: Path,
    manifest_path: Path,
    *,
    payload_entries: _RegistryPayloadEntries,
) -> List[str]:
    issues: List[str] = []
    payload = payload_entries[0][1]
    if (
        _optional_string(payload.get('authority'))
        != CLI_COMMAND_PLANE_REGISTRY_MANIFEST_REL_PATH.as_posix()
    ):
        issues.append(
            f'{rel_path.as_posix()}: CLI command registry manifest authority must be {CLI_COMMAND_PLANE_REGISTRY_MANIFEST_REL_PATH.as_posix()}'
        )
    if _optional_string(payload.get('public_entrypoint')) != COMMAND_PLANE_PUBLIC_ENTRYPOINT:
        issues.append(
            f'{rel_path.as_posix()}: CLI command registry manifest public_entrypoint must be {COMMAND_PLANE_PUBLIC_ENTRYPOINT}'
        )
    if issues:
        return issues
    try:
        _groups, commands = load_command_plane_manifest(manifest_path)
    except (OSError, TypeError, ValueError) as exc:
        issues.append(
            f'{rel_path.as_posix()}: invalid CLI command registry manifest {CLI_COMMAND_PLANE_REGISTRY_MANIFEST_REL_PATH.as_posix()}: {exc}'
        )
        return issues
    if not commands:
        issues.append(
            f'{rel_path.as_posix()}: CLI command registry manifest must publish non-empty commands'
        )
        return issues
    tool_ids = {command.tool_id for command in commands}
    for tool_id in _REQUIRED_COMMAND_REGISTRY_TOOLS:
        if tool_id not in tool_ids:
            issues.append(
                f'{rel_path.as_posix()}: CLI command registry manifest missing tool_id {tool_id}'
            )
    return issues


def _collect_registry_cli_check_override_issues(
    root: Path,
    rel_path: Path,
    *,
    payload_entries: _RegistryPayloadEntries,
) -> List[str]:
    issues: List[str] = []
    for path, payload in payload_entries:
        registry_rel = _relative_registry_path(root, path)
        for location in _callable_attr_cli_check_locations(payload):
            issues.append(
                f'{rel_path.as_posix()}: CLI command registry JSON must not use '
                f'callable_attr CLI_CHECK: {registry_rel}:{location}'
            )
    return issues


def _relative_registry_path(root: Path, path: Path) -> str:
    try:
        return path.relative_to(root).as_posix()
    except ValueError:
        return path.as_posix()


def _callable_attr_cli_check_locations(value: object, *, path: str = '$') -> List[str]:
    if isinstance(value, Mapping):
        locations: List[str] = []
        if value.get('callable_attr') == 'CLI_CHECK':
            locations.append(path)
        for key, item in value.items():
            locations.extend(_callable_attr_cli_check_locations(item, path=f'{path}.{key}'))
        return locations
    if isinstance(value, list):
        locations = []
        for index, item in enumerate(value):
            locations.extend(_callable_attr_cli_check_locations(item, path=f'{path}[{index}]'))
        return locations
    return []


def _mapping_at(
    payload: Mapping[str, object],
    keys: Sequence[str],
) -> Optional[Mapping[str, object]]:
    current: object = payload
    for key in keys:
        if not isinstance(current, Mapping):
            return None
        current = cast(Mapping[str, object], current).get(key)
    if isinstance(current, Mapping):
        return cast(Mapping[str, object], current)
    return None


def _optional_string(value: object) -> str:
    if isinstance(value, str):
        return value.strip()
    return ''
