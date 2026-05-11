"""Agent-directive fingerprint inputs.

Responsibility: compute cache fingerprints for tracked agent directive governance inputs.
Usage: import from the agent-directives CLI and policy preflight cache checks.
Boundary: filesystem stat projection only; directive issue collection stays in policy.py.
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

from di_effect_core.runtime.fingerprints.content import fingerprint_tokens
from di_effect_core.runtime.fingerprints.filesystem import append_path_stat_tokens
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


def compute_agent_directives_fingerprint(root: Path) -> Optional[str]:
    """Return a fingerprint for tracked agent-directive inputs."""
    tokens = [f'version:{CACHE_VERSION}']
    required_paths, optional_paths = _agent_directive_fingerprint_path_groups(root)
    if not append_path_stat_tokens(tokens, required_paths, label='agent-directives'):
        return None
    existing_optional_paths = tuple(path for path in optional_paths if path.exists())
    if not append_path_stat_tokens(tokens, existing_optional_paths, label='agent-directives'):
        return None
    return fingerprint_tokens(tokens)


# ============================================================================
# Private Helpers
# ============================================================================


def _agent_directive_fingerprint_path_groups(
    root: Path,
) -> Tuple[Tuple[Path, ...], Tuple[Path, ...]]:
    required_paths: List[Path] = []
    optional_paths: List[Path] = []
    directive_root = root / _DIRECTIVE_ROOT
    required_paths.append(directive_root)
    if directive_root.exists():
        required_paths.extend(sorted(directive_root.glob('*.json')))
    required_paths.append(root / 'rules/agents/directives.md')
    required_paths.append(root / CLI_COMMAND_PLANE_REGISTRY_CATALOG_REL_PATH)
    required_paths.append(root / CLI_COMMAND_PLANE_REGISTRY_MANIFEST_REL_PATH)
    optional_paths.extend(_registry_extension_fingerprint_paths(root))
    required_paths.extend(root / path for path in _SYNC_STATE_RUNTIME_GATE_PATHS)
    optional_paths.extend(_directive_import_scan_fingerprint_paths(root))
    optional_paths.extend(_directive_deleted_path_parent_fingerprint_paths(root))
    optional_paths.extend(sorted((root / '.githooks').rglob('*.py')))
    required_paths.extend(sorted(Path(__file__).resolve().parent.rglob('*.py')))
    return _dedupe_paths(required_paths), _dedupe_paths(optional_paths)


def _registry_extension_fingerprint_paths(root: Path) -> List[Path]:
    paths: List[Path] = []
    extension_dir = root / CLI_COMMAND_PLANE_REGISTRY_MANIFEST_REL_PATH.parent / 'extensions'
    if extension_dir.exists():
        paths.append(extension_dir)
        paths.extend(sorted(extension_dir.glob('*.json')))
    return paths


def _directive_import_scan_fingerprint_paths(root: Path) -> List[Path]:
    paths: List[Path] = []
    for boundary in _directive_module_boundaries_for_fingerprint(root):
        for rel in _string_sequence(boundary.get('import_scan_roots')):
            paths.extend(_import_scan_root_fingerprint_paths(root / rel))
    return paths


def _import_scan_root_fingerprint_paths(path: Path) -> List[Path]:
    if path.is_file():
        return [path] if path.suffix == '.py' else []
    if not path.is_dir():
        return []
    paths = [path]
    paths.extend(sorted(candidate for candidate in path.rglob('*') if candidate.is_dir()))
    paths.extend(_iter_python_files((path,)))
    return paths


def _directive_deleted_path_parent_fingerprint_paths(root: Path) -> List[Path]:
    paths: List[Path] = []
    for boundary in _directive_module_boundaries_for_fingerprint(root):
        for rel in _string_sequence(boundary.get('deleted_paths')):
            path = root / rel
            paths.append(path.parent)
            if path.exists():
                paths.append(path)
    return paths


def _directive_module_boundaries_for_fingerprint(root: Path) -> Tuple[Mapping[str, object], ...]:
    boundaries: List[Mapping[str, object]] = []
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
        for raw_boundary in module_boundaries.values():
            if isinstance(raw_boundary, Mapping):
                boundaries.append(cast(Mapping[str, object], raw_boundary))
    return tuple(boundaries)


def _dedupe_paths(paths: Sequence[Path]) -> Tuple[Path, ...]:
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


def _string_sequence(value: object) -> Tuple[str, ...]:
    if not isinstance(value, (list, tuple)):
        return ()
    return tuple(item.strip() for item in value if isinstance(item, str) and item.strip())


def _iter_python_files(roots: Sequence[Path]) -> Tuple[Path, ...]:
    paths: List[Path] = []
    seen = set()
    for root in roots:
        candidates = (root,) if root.is_file() else sorted(root.rglob('*.py'))
        for path in candidates:
            if not path.is_file() or path.suffix != '.py':
                continue
            resolved = path.resolve()
            if resolved in seen:
                continue
            seen.add(resolved)
            paths.append(path)
    return tuple(paths)
