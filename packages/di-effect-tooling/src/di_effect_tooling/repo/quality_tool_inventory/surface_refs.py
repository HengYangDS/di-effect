"""Concrete text-reference owner for quality-tool inventory surfaces."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Optional
from typing import Set

from ._surface_core import _clean_token
from ._surface_core import _extract_repo_refs
from ._surface_core import _iter_command_candidates
from ._surface_core import _split_shell_like_command
from .surface_commands import command_tokens_to_repo_surface_paths
from .surface_paths import resolve_repo_residue_path
from .surface_paths import resolve_repo_surface_path

# ============================================================================
# Public API
# ============================================================================


def extract_repo_residue_refs(
    value: str,
    *,
    root: Optional[Path] = None,
    known_paths: Optional[Set[str]] = None,
) -> Set[str]:
    """Extract repo-relative residue paths from one text payload."""
    text = _clean_token(value)
    if not text:
        return set()
    refs = _extract_repo_refs(
        value,
        known_paths=known_paths,
        root=root,
        resolver=_resolve_repo_residue_ref,
    )
    refs.update(
        command_tokens_to_repo_surface_paths(
            _split_shell_like_command(text),
            root=root,
            known_paths=known_paths,
        )
    )
    for candidate in _iter_command_candidates(text):
        refs.update(
            command_tokens_to_repo_surface_paths(
                _split_shell_like_command(candidate),
                root=root,
                known_paths=known_paths,
            )
        )
    return refs


def extract_repo_surface_refs(
    value: str,
    *,
    root: Optional[Path] = None,
    known_paths: Optional[Set[str]] = None,
) -> Set[str]:
    """Extract canonical repo surface paths from one text payload."""
    text = _clean_token(value)
    if not text:
        return set()
    refs = _extract_repo_refs(
        text,
        known_paths=known_paths,
        root=root,
        resolver=resolve_repo_surface_path,
    )
    refs.update(
        command_tokens_to_repo_surface_paths(
            _split_shell_like_command(text),
            root=root,
            known_paths=known_paths,
        )
    )
    for candidate in _iter_command_candidates(text):
        refs.update(
            command_tokens_to_repo_surface_paths(
                _split_shell_like_command(candidate),
                root=root,
                known_paths=known_paths,
            )
        )
    return refs


# ============================================================================
# Private Helpers
# ============================================================================


def _resolve_repo_residue_ref(
    token: str,
    *,
    known_paths: Optional[Set[str]],
    root: Optional[Path],
) -> str:
    del root
    return resolve_repo_residue_path(token, known_paths=known_paths)
