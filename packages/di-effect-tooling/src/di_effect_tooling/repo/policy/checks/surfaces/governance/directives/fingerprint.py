"""Agent-directive fingerprint inputs.

Responsibility: compute cache fingerprints for tracked agent directive governance inputs.
Usage: import from the agent-directives CLI and policy preflight cache checks.
Boundary: filesystem stat projection only; directive issue collection stays in policy.py.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping
from collections.abc import Sequence
from pathlib import Path
from typing import cast

from di_effect_core.runtime.fingerprints.content import fingerprint_tokens
from di_effect_core.runtime.fingerprints.filesystem_content import file_content_digest
from di_effect_stdlib.config.loaders.formats.json.load import load_json_mapping
from di_effect_tooling.repo.runtime.command_plane_registry.manifest import (
    CLI_COMMAND_PLANE_REGISTRY_CATALOG_REL_PATH,
)
from di_effect_tooling.repo.runtime.command_plane_registry.manifest import (
    CLI_COMMAND_PLANE_REGISTRY_MANIFEST_REL_PATH,
)

# ============================================================================
# Types and Constants
# ============================================================================

CACHE_ENV = 'DI_EFFECT_AGENT_DIRECTIVES_CACHE'
CACHE_PATH_ENV = 'DI_EFFECT_AGENT_DIRECTIVES_CACHE_PATH'
CACHE_VERSION = 1
CACHE_KEY = 'agent-directives'
DEFAULT_CACHE_PATH = Path('var/cache/repo/agent_directives.json')
_DIRECTIVE_ROOT = Path('docs/_meta/agent_directives')
_SYNC_STATE_RUNTIME_GATE_PATHS = (
    Path(
        'packages/di-effect-cli/src/di_effect_cli/control_plane/commands/operations/'
        'observation/command.py'
    ),
    Path('packages/di-effect-tooling/src/di_effect_tooling/mcp/runtime/control_plane/preflight.py'),
)

# ============================================================================
# Public API
# ============================================================================


def compute_agent_directives_fingerprint(root: Path) -> str | None:
    """Return a fingerprint for tracked agent-directive inputs."""
    tokens = [f'version:{CACHE_VERSION}']
    required_paths, optional_paths = _agent_directive_fingerprint_path_groups(root)
    if not _append_input_tokens(tokens, root, required_paths, required=True):
        return None
    existing_optional_paths = tuple(path for path in optional_paths if path.exists())
    if not _append_input_tokens(tokens, root, existing_optional_paths, required=False):
        return None
    return fingerprint_tokens(tokens)


# ============================================================================
# Private Helpers
# ============================================================================


def _agent_directive_fingerprint_path_groups(
    root: Path,
) -> tuple[tuple[Path, ...], tuple[Path, ...]]:
    required_paths: list[Path] = []
    optional_paths: list[Path] = []
    directive_root = root / _DIRECTIVE_ROOT
    required_paths.append(directive_root)
    if directive_root.exists():
        required_paths.extend(sorted(directive_root.glob('*.json')))
    required_paths.append(root / 'rules/agents/directives/active.md')
    required_paths.append(root / CLI_COMMAND_PLANE_REGISTRY_CATALOG_REL_PATH)
    required_paths.append(root / CLI_COMMAND_PLANE_REGISTRY_MANIFEST_REL_PATH)
    optional_paths.extend(_registry_extension_fingerprint_paths(root))
    required_paths.extend(root / path for path in _SYNC_STATE_RUNTIME_GATE_PATHS)
    optional_paths.extend(_directive_import_scan_fingerprint_paths(root))
    optional_paths.extend(_directive_deleted_path_parent_fingerprint_paths(root))
    optional_paths.extend(sorted((root / '.githooks').rglob('*.py')))
    required_paths.extend(sorted(Path(__file__).resolve().parent.rglob('*.py')))
    return _dedupe_paths(required_paths), _dedupe_paths(optional_paths)


def _registry_extension_fingerprint_paths(root: Path) -> list[Path]:
    paths: list[Path] = []
    extension_dir = root / CLI_COMMAND_PLANE_REGISTRY_MANIFEST_REL_PATH.parent / 'extensions'
    if extension_dir.exists():
        paths.append(extension_dir)
        paths.extend(sorted(extension_dir.glob('*.json')))
    return paths


def _directive_import_scan_fingerprint_paths(root: Path) -> list[Path]:
    paths: list[Path] = []
    for boundary in _directive_module_boundaries_for_fingerprint(root):
        for rel in _string_sequence(boundary.get('import_scan_roots')):
            paths.extend(_import_scan_root_fingerprint_paths(root / rel))
    return paths


def _import_scan_root_fingerprint_paths(path: Path) -> list[Path]:
    if path.is_file():
        return [path] if path.suffix == '.py' and not _is_runtime_cache_path(path) else []
    if not path.is_dir():
        return []
    return list(_iter_python_files((path,)))


def _directive_deleted_path_parent_fingerprint_paths(root: Path) -> list[Path]:
    paths: list[Path] = []
    for boundary in _directive_module_boundaries_for_fingerprint(root):
        for rel in _string_sequence(boundary.get('deleted_paths')):
            path = root / rel
            paths.append(path)
    return paths


def _directive_module_boundaries_for_fingerprint(root: Path) -> tuple[Mapping[str, object], ...]:
    boundaries: list[Mapping[str, object]] = []
    directive_root = root / _DIRECTIVE_ROOT
    if not directive_root.is_dir():
        return ()
    for path in sorted(directive_root.glob('*.json')):
        try:
            payload = load_json_mapping(path)
        except (OSError, TypeError, ValueError):
            continue
        module_boundaries = _mapping_at(payload, ('runtime_projection', 'module_boundaries'))
        if module_boundaries is None:
            continue
        boundaries.extend(
            cast('Mapping[str, object]', raw_boundary)
            for raw_boundary in module_boundaries.values()
            if isinstance(raw_boundary, Mapping)
        )
    return tuple(boundaries)


def _dedupe_paths(paths: Sequence[Path]) -> tuple[Path, ...]:
    deduped = []
    seen = set()
    for path in paths:
        try:
            key = path.resolve()
        except OSError:
            key = path
        if key in seen:
            continue
        seen.add(key)
        deduped.append(key)
    return tuple(sorted(deduped))


def _append_input_tokens(
    tokens: list[str],
    root: Path,
    paths: Sequence[Path],
    *,
    required: bool,
) -> bool:
    for path in paths:
        if not path.exists():
            if required:
                return False
            continue
        path_tokens = _input_tokens(root, path)
        if not path_tokens:
            return False
        tokens.extend(path_tokens)
    return True


def _input_tokens(root: Path, path: Path) -> tuple[str, ...]:
    label = _path_label(root, path)
    if path.is_dir():
        return (f'agent-directives:dir:{label}',)
    digest = file_content_digest(path)
    if digest is None:
        return ()
    return (f'agent-directives:file:{label}:{digest}',)


def _path_label(root: Path, path: Path) -> str:
    try:
        return path.resolve().relative_to(root.resolve()).as_posix()
    except ValueError:
        return path.resolve().as_posix()


def _mapping_at(
    payload: Mapping[str, object],
    keys: Sequence[str],
) -> Mapping[str, object] | None:
    current: object = payload
    for key in keys:
        if not isinstance(current, Mapping):
            return None
        current = cast('Mapping[str, object]', current).get(key)
    if isinstance(current, Mapping):
        return cast('Mapping[str, object]', current)
    return None


def _string_sequence(value: object) -> tuple[str, ...]:
    if not isinstance(value, (list, tuple)):
        return ()
    return tuple(item.strip() for item in value if isinstance(item, str) and item.strip())


def _iter_python_files(roots: Sequence[Path]) -> tuple[Path, ...]:
    paths: list[Path] = []
    seen = set()
    for root in roots:
        candidates = (root,) if root.is_file() else sorted(root.rglob('*.py'))
        for path in candidates:
            if not path.is_file() or path.suffix != '.py' or _is_runtime_cache_path(path):
                continue
            resolved = path.resolve()
            if resolved in seen:
                continue
            seen.add(resolved)
            paths.append(path)
    return tuple(paths)


def _is_runtime_cache_path(path: Path) -> bool:
    return any(
        part in {'__pycache__', '.mypy_cache', '.pytest_cache', '.ruff_cache'}
        for part in path.parts
    )
