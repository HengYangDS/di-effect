"""Concrete command owner for quality-tool inventory surface normalization."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import List
from typing import Optional
from typing import Sequence
from typing import Set
from typing import Union

from di_effect_compat.stdlib.shlex import shell_join
from di_effect_tooling.cli.command_plane_projection import canonicalize_command_plane_tokens

from ._surface_core import _clean_token
from ._surface_core import _command_plane_spec_from_command
from ._surface_core import _normalize_command_token
from ._surface_core import _public_env_spec_from_command
from ._surface_core import _resolve_command_plane_source_spec
from ._surface_core import _split_shell_like_command
from ._surface_core import _tool_token_from_normalized_command
from .surface_paths import resolve_repo_surface_path

# ============================================================================
# Public API
# ============================================================================


def normalize_command_tokens(
    command: Sequence[str],
    *,
    root: Optional[Path] = None,
    known_paths: Optional[Set[str]] = None,
) -> List[str]:
    """Normalize command tokens for cross-platform stable inventory rendering."""
    del known_paths
    root_prefix = f'{root.resolve().as_posix().rstrip("/")}/' if root is not None else ''
    normalized = [
        cleaned
        for index, token in enumerate(command)
        for cleaned in (_normalize_command_token(token, index=index, root_prefix=root_prefix),)
        if cleaned
    ]
    return canonicalize_command_plane_tokens(normalized)


def normalize_command_string(
    command: str,
    *,
    root: Optional[Path] = None,
    known_paths: Optional[Set[str]] = None,
) -> str:
    """Normalize one shell-like command string."""
    text = _clean_token(command)
    if not text:
        return ''
    normalized = normalize_command_tokens(
        _split_shell_like_command(text),
        root=root,
        known_paths=known_paths,
    )
    return shell_join(normalized) if normalized else text


def command_tokens_to_repo_surface_paths(
    command: Sequence[str],
    *,
    root: Optional[Path] = None,
    known_paths: Optional[Set[str]] = None,
) -> List[str]:
    """Resolve one command token sequence to canonical repo surface paths."""
    return _normalized_command_surface_paths(
        normalize_command_tokens(command, root=root, known_paths=known_paths),
        root=root,
        known_paths=known_paths,
    )


def command_tokens_to_tool_token(
    command: Sequence[str],
    *,
    root: Optional[Path] = None,
    known_paths: Optional[Set[str]] = None,
) -> str:
    """Extract one representative tool token from a command token sequence."""
    return _tool_token_from_normalized_command(
        normalize_command_tokens(command, root=root, known_paths=known_paths)
    )


def command_string_to_tool_token(
    command: str,
    *,
    root: Optional[Path] = None,
    known_paths: Optional[Set[str]] = None,
) -> str:
    """Extract one representative tool token from a shell-like command string."""
    return command_tokens_to_tool_token(
        _split_shell_like_command(command),
        root=root,
        known_paths=known_paths,
    )


def describe_command(
    command: Union[str, Sequence[str]],
    *,
    root: Optional[Path] = None,
    known_paths: Optional[Set[str]] = None,
) -> Dict[str, object]:
    """Normalize one command and collect inventory-facing metadata in one pass."""
    if isinstance(command, str):
        text = _clean_token(command)
        if not text:
            return {'command': '', 'tool': '', 'surface_paths': []}
        normalized = normalize_command_tokens(
            _split_shell_like_command(text),
            root=root,
            known_paths=known_paths,
        )
        return {
            'command': shell_join(normalized) if normalized else text,
            'tool': _tool_token_from_normalized_command(normalized),
            'surface_paths': [],
        }
    normalized = normalize_command_tokens(command, root=root, known_paths=known_paths)
    return {
        'command': normalized,
        'tool': _tool_token_from_normalized_command(normalized),
        'surface_paths': _normalized_command_surface_paths(
            normalized,
            root=root,
            known_paths=known_paths,
        ),
    }


# ============================================================================
# Private Helpers
# ============================================================================


def _normalized_command_surface_paths(
    normalized: Sequence[str],
    *,
    root: Optional[Path] = None,
    known_paths: Optional[Set[str]] = None,
) -> List[str]:
    refs = {
        path
        for token in normalized
        for path in (resolve_repo_surface_path(token, known_paths=known_paths, root=root),)
        if path
    }
    env_source_path = _public_env_spec_from_command(normalized)[0]
    if env_source_path and (known_paths is None or env_source_path in known_paths):
        refs.add(env_source_path)
    spec = _command_plane_spec_from_command(normalized)
    if spec is not None:
        resolved = _resolve_command_plane_source_spec(spec, known_paths=known_paths, root=root)
        if resolved:
            refs.add(resolved)
    return sorted(refs)
