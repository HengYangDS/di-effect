"""Shared surface-normalization kernel for quality-tool inventory."""

# ============================================================================
# Imports
# ============================================================================

import re
import shlex
from pathlib import Path
from typing import Callable
from typing import Iterable
from typing import Iterator
from typing import List
from typing import Optional
from typing import Sequence
from typing import Set
from typing import Tuple
from typing import cast

from di_effect_tooling.repo.runtime.command_plane_registry.resolution.argv import (
    command_plane_path_from_argv,
)
from di_effect_tooling.repo.runtime.command_plane_registry.resolution.lookup import (
    resolve_command_plane_command_spec_for_module,
)
from di_effect_tooling.repo.runtime.command_plane_registry.resolution.lookup import (
    resolve_command_plane_command_spec_for_surface,
)
from di_effect_tooling.repo.runtime.command_plane_registry.resolution.lookup import (
    resolve_command_plane_command_spec_for_tool,
)
from di_effect_tooling.repo.runtime.command_plane_registry.resolution.lookup import (
    resolve_command_plane_command_spec_prefix,
)
from di_effect_tooling.repo.runtime.surface_registry.module_paths import surface_source_module_token
from di_effect_tooling.repo.runtime.surface_registry.projection import (
    canonical_surface_module_source_path,
)
from di_effect_tooling.repo.runtime.surface_registry.projection import canonical_surface_source_path
from di_effect_tooling.repo.runtime.surface_registry.projection import surface_module_source_path

from .text import safe_string

# ============================================================================
# Types and Constants
# ============================================================================

_REPO_PACKAGE_PREFIX = 'packages/'
_REPO_RESIDUES_DIRNAME = ''
_REPO_RESIDUE_PREFIX = '__retired_root_scripts__/'
_REPO_PYTHON_SOURCE_SUFFIX = '.py'
_ENTRYPOINT_PATH_SUFFIXES = (_REPO_PYTHON_SOURCE_SUFFIX, '/__main__.py', '/main.py')
_ENTRYPOINT_MODULE_SUFFIXES = ('/__main__', '/main')
_PYTHON_DIRECT_COMMAND_MIN_LEN = 2
_PYTHON_MODULE_COMMAND_MIN_LEN = 3
_REPO_COMMANDS_MODULE_PREFIX = 'di_effect_tooling.repo.commands.'
_REPO_MODULE_PREFIXES = (_REPO_COMMANDS_MODULE_PREFIX, 'di_effect_cli.', 'di_effect_tooling.')
_PACKAGE_MODULE_PREFIXES = ('di_effect_cli.', 'di_effect_tooling.')
_REPO_PATH_PREFIXES = (_REPO_PACKAGE_PREFIX,)
_COMMAND_PLANE_TOKEN_PREFIXES = ('control-plane.', 'repo.', 'workspace.')
_REPO_TOKEN_PREFIXES = _REPO_MODULE_PREFIXES + _REPO_PATH_PREFIXES + _COMMAND_PLANE_TOKEN_PREFIXES
_HOST_ENV_CONTROL_SPEC = (
    'packages/di-effect-tooling/src/di_effect_tooling/repo/host_env/control.py',
    'di_effect_tooling.repo.host_env.control',
)
_REQUIREMENTS_CONTROL_SPEC = (
    'packages/di-effect-tooling/src/di_effect_tooling/repo/requirements/control.py',
    'di_effect_tooling.repo.requirements.control',
)
_PUBLIC_ENV_COMMAND_SPECS = {
    'apply': _HOST_ENV_CONTROL_SPEC,
    'doctor': _HOST_ENV_CONTROL_SPEC,
    'install': _REQUIREMENTS_CONTROL_SPEC,
    'python': _HOST_ENV_CONTROL_SPEC,
}
_DOCS_CHECK_FAMILY_MODULE_TOOL_PREFIXES = {
    'di_effect_tooling.docs.checks.commands.content': 'docs.check.content',
    'di_effect_tooling.docs.checks.commands.governance': 'docs.check.governance',
    'di_effect_tooling.docs.checks.commands.quality': 'docs.check.quality',
}
_EXACT_TOOL_IDS_BY_MODULE_TOKEN = {
    'di_effect_tooling.repo.policy.checks.cli.layout.filesystem.githooks': 'repo.check.layout.githooks',
    'di_effect_tooling.repo.policy.checks.cli.layout.pyproject.package_pyproject': 'repo.check.layout.package-pyproject',
    'di_effect_tooling.repo.policy.checks.cli.layout.python.python_blank_lines': 'repo.check.layout.python-blank-lines',
    'di_effect_tooling.repo.policy.checks.cli.layout.filesystem.repo_root': 'repo.check.layout.repo-root',
    'di_effect_tooling.repo.policy.checks.cli.layout.pyproject.root_pyproject': 'repo.check.layout.root-pyproject',
    'di_effect_tooling.repo.policy.checks.cli.layout.filesystem.tests': 'repo.check.layout.tests',
    'di_effect_tooling.repo.policy.checks.cli.layout.filesystem.var': 'repo.check.layout.var',
}
_EXACT_RESIDUE_PATHS_BY_MODULE_TOKEN = {}
_REPO_LITERAL_PATTERNS = (
    re.compile(r'\b(?:di_effect_cli|di_effect_tooling)\.[A-Za-z0-9_\.]+\b'),
    re.compile(r'\bpackages/[A-Za-z0-9_\-/]+\.py\b'),
    re.compile(r'\b(?:control-plane|repo|workspace)(?:\.[A-Za-z0-9][A-Za-z0-9_\-]*)+\b'),
)
_COMMAND_LITERAL_PATTERNS = (
    re.compile(r'\bdi-effect(?:\s+[A-Za-z0-9][A-Za-z0-9._/\-]*)+'),
    re.compile(
        r'\bpython[0-9.]*\s+-m\s+(?:di_effect_cli|di_effect_tooling)\.[A-Za-z0-9_.]+'
        r'(?:\s+[^`\n|]+)?'
    ),
    re.compile(
        r'\bpython[0-9.]*\s+-m\s+repo_path_bootstrap(?:\s+[^`\n|]+)?'
        r'(?:\s+[^`\n|]+)?'
    ),
    re.compile(r'\bpython[0-9.]*\s+packages/[A-Za-z0-9_\-/]+\.py(?:\s+[^`\n|]+)?'),
)

# ============================================================================
# Private Helpers
# ============================================================================


def _clean_token(token: str) -> str:
    return safe_string(token).replace('\\', '/')


def _normalize_residue_token(token: str) -> str:
    cleaned = _clean_token(token)
    if cleaned.endswith(_REPO_PYTHON_SOURCE_SUFFIX) or not cleaned.startswith(
        _REPO_COMMANDS_MODULE_PREFIX
    ):
        return cleaned
    return surface_module_source_path(cleaned) or cleaned


def _normalized_residue_parts(token: str, *, prefix: str = '') -> Tuple[str, str, Tuple[str, ...]]:
    normalized = _normalize_residue_token(token)
    if not (
        normalized.endswith(_REPO_PYTHON_SOURCE_SUFFIX)
        and normalized.startswith(_REPO_RESIDUE_PREFIX)
    ) or (prefix and not normalized.startswith(prefix)):
        return ('', '', ())
    module_path = normalized[len(prefix) : -len(_REPO_PYTHON_SOURCE_SUFFIX)]
    for suffix in _ENTRYPOINT_MODULE_SUFFIXES:
        if module_path.endswith(suffix):
            module_path = module_path[: -len(suffix)]
            break
    return normalized, module_path, _split_nonempty(module_path, separator='/')


def _residue_path_candidates(token: str) -> Tuple[str, ...]:
    normalized, module_path, _parts = _normalized_residue_parts(token)
    return _entrypoint_path_candidates(module_path, current=normalized) if normalized else ()


def _residue_path_to_module_token(token: str) -> str:
    _normalized, module_path, parts = _normalized_residue_parts(token)
    return (
        _REPO_COMMANDS_MODULE_PREFIX + '.'.join(parts[1:])
        if len(parts) > 1 and module_path != _REPO_RESIDUES_DIRNAME
        else ''
    )


def _resolve_command_plane_source_alias(
    token: str,
    *,
    known_paths: Optional[Set[str]] = None,
    root: Optional[Path] = None,
) -> str:
    for spec in (
        resolve_command_plane_command_spec_for_tool(token),
        resolve_command_plane_command_spec_for_surface(token),
        resolve_command_plane_command_spec_for_module(token),
        _resolve_command_plane_spec_for_dotted_token(token),
    ):
        if spec is None:
            continue
        resolved = _resolve_command_plane_source_spec(spec, known_paths=known_paths, root=root)
        if resolved:
            return resolved
    return _resolve_projected_surface_path(
        canonical_surface_source_path(token),
        known_paths=known_paths,
    )


def _resolve_command_plane_source_spec(
    spec: object, *, known_paths: Optional[Set[str]] = None, root: Optional[Path] = None
) -> str:
    modules = getattr(spec, 'bound_modules', None)
    if modules is None:
        modules = (getattr(spec, 'module', ''),)
    if not isinstance(modules, (list, tuple, set, frozenset)):
        modules = (modules,)
    for module_name in modules:
        module_token = _package_module_token(module_name)
        resolved = (
            _first_allowed_path(
                (
                    canonical_surface_module_source_path(module_token),
                    surface_module_source_path(module_token),
                ),
                known_paths=known_paths,
                root=root,
            )
            if module_token
            else ''
        ) or _resolve_projected_surface_path(
            surface_module_source_path(module_name),
            known_paths=known_paths,
            root=root,
        )
        if resolved:
            return resolved
    return ''


def _resolve_command_plane_spec_for_residue_path(_token: str) -> None:
    return None


def _resolve_command_plane_spec_for_dotted_token(token: str) -> object:
    cleaned = _clean_token(token)
    if (
        not cleaned
        or cleaned.startswith(_REPO_MODULE_PREFIXES + _REPO_PATH_PREFIXES)
        or '/' in cleaned
    ):
        return None
    parts = tuple(part for part in cleaned.split('.') if part)
    return resolve_command_plane_command_spec_prefix(parts) if len(parts) > 1 else None


def _resolve_projected_surface_path(
    canonical_path: str, *, known_paths: Optional[Set[str]] = None, root: Optional[Path] = None
) -> str:
    cleaned = canonical_surface_source_path(canonical_path)
    if not cleaned:
        return ''
    return _first_allowed_path(
        (cleaned,),
        known_paths=known_paths,
        root=root,
    )


def _first_allowed_path(
    paths: Iterable[str],
    *,
    known_paths: Optional[Set[str]] = None,
    root: Optional[Path] = None,
) -> str:
    return next(
        (path for path in paths if path and _path_allowed(path, known_paths, root=root)),
        '',
    )


def _first_repo_source_path(
    paths: Iterable[str],
    *,
    known_paths: Optional[Set[str]] = None,
    root: Optional[Path] = None,
) -> str:
    return next(
        (
            path
            for path in paths
            if _is_repo_python_source_path(path) and _path_allowed(path, known_paths, root=root)
        ),
        '',
    )


def _is_repo_python_source_path(path: str) -> bool:
    return path.endswith(_REPO_PYTHON_SOURCE_SUFFIX) and path.startswith(_REPO_PATH_PREFIXES)


def _split_nonempty(value: str, *, separator: str) -> Tuple[str, ...]:
    return tuple(part for part in value.split(separator) if part)


def _unique_strings(values: Iterable[str]) -> Tuple[str, ...]:
    return tuple(dict.fromkeys(value for value in values if value))


def _entrypoint_path_candidates(base_path: str, *, current: str = '') -> Tuple[str, ...]:
    return _unique_strings((current, *(base_path + suffix for suffix in _ENTRYPOINT_PATH_SUFFIXES)))


def _path_allowed(
    path: str,
    known_paths: Optional[Set[str]],
    *,
    root: Optional[Path] = None,
) -> bool:
    return (
        known_paths is None or path in known_paths or (root is not None and (root / path).is_file())
    )


def _extract_repo_refs(
    value: str,
    *,
    known_paths: Optional[Set[str]],
    root: Optional[Path],
    resolver: object,
) -> Set[str]:
    text = _clean_token(value)
    if not text:
        return set()
    resolver_fn = cast(Callable[..., str], resolver)
    return {
        path
        for token in (
            text,
            *(
                match.group(0)
                for pattern in _REPO_LITERAL_PATTERNS
                for match in pattern.finditer(text)
                if match.group(0).startswith(_REPO_TOKEN_PREFIXES)
            ),
        )
        for path in (resolver_fn(token, known_paths=known_paths, root=root),)
        if path
    }


def _normalize_command_token(token: str, *, index: int, root_prefix: str) -> str:
    cleaned = _clean_token(token)
    if not cleaned:
        return ''
    if root_prefix and cleaned.lower().startswith(root_prefix.lower()):
        cleaned = cleaned[len(root_prefix) :]
    return 'python' if index == 0 and Path(cleaned).name.lower().startswith('python') else cleaned


def _split_shell_like_command(command: str) -> List[str]:
    text = _clean_token(command)
    if not text:
        return []
    try:
        return shlex.split(text)
    except ValueError:
        return text.split()


def _tool_token_from_normalized_command(command: Sequence[str]) -> str:
    if not command:
        return ''
    public_env_tool_token = _public_env_spec_from_command(command)[1]
    if public_env_tool_token:
        return public_env_tool_token
    spec = _command_plane_spec_from_command(command)
    if spec is not None:
        return safe_string(getattr(spec, 'tool_token', '') or getattr(spec, 'module', ''))
    if len(command) >= _PYTHON_MODULE_COMMAND_MIN_LEN and command[1] == '-m':
        module_token = safe_string(command[2])
        if module_token in _EXACT_TOOL_IDS_BY_MODULE_TOKEN:
            return _EXACT_TOOL_IDS_BY_MODULE_TOKEN[module_token]
        subcommand = (
            safe_string(command[_PYTHON_MODULE_COMMAND_MIN_LEN])
            if len(command) > _PYTHON_MODULE_COMMAND_MIN_LEN
            else ''
        )
        family_prefix = _DOCS_CHECK_FAMILY_MODULE_TOOL_PREFIXES.get(module_token)
        if family_prefix and subcommand and not subcommand.startswith('-'):
            return f'{family_prefix}.{subcommand}'
        return module_token
    if len(command) >= _PYTHON_DIRECT_COMMAND_MIN_LEN and command[1].endswith(
        _REPO_PYTHON_SOURCE_SUFFIX
    ):
        return _normalize_residue_token(command[1])
    return Path(safe_string(command[0])).name


def _command_plane_spec_from_command(command: Sequence[str]) -> object:
    prefix = command_plane_path_from_argv(command)
    return resolve_command_plane_command_spec_prefix(prefix) if prefix else None


def _iter_command_candidates(text: str) -> Iterator[str]:
    for pattern in _COMMAND_LITERAL_PATTERNS:
        for match in pattern.finditer(text):
            yield match.group(0)


def _public_env_spec_from_command(command: Sequence[str]) -> Tuple[str, str]:
    prefix = command_plane_path_from_argv(command)
    if len(prefix) < _PYTHON_DIRECT_COMMAND_MIN_LEN or prefix[0] != 'env':
        return ('', '')
    return _PUBLIC_ENV_COMMAND_SPECS.get(prefix[1], ('', ''))


def _package_module_token(token: str) -> str:
    return (
        token
        if token.startswith(_PACKAGE_MODULE_PREFIXES)
        else (
            surface_source_module_token(token)
            if token.startswith(_REPO_PACKAGE_PREFIX) and token.endswith(_REPO_PYTHON_SOURCE_SUFFIX)
            else ''
        )
    )


def _package_module_residue_path_candidates(token: str) -> Tuple[str, ...]:
    source_path = surface_module_source_path(token)
    return (source_path,) if source_path else ()


def _resolve_residue_package_source_alias(
    token: str,
    *,
    known_paths: Optional[Set[str]] = None,
    root: Optional[Path] = None,
) -> str:
    del token, known_paths, root
    return ''
