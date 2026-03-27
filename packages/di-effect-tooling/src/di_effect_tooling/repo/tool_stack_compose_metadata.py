"""Compose metadata helpers for tracked tool stacks.

Responsibility: Derive compose names and declared images from tracked compose assets.
Usage: Import in checks and automation when values must come from compose truth.
Boundary: Reads tracked repo files only; no process or network access.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Optional
from typing import Tuple

from di_effect_stdlib.io.text import read_text
from di_effect_tooling.repo.root import repo_root
from di_effect_tooling.repo.tool_stack_defaults import AUTONOMY_COMPOSE_REL
from di_effect_tooling.repo.tool_stack_defaults import TEMPORAL_COMPOSE_REL

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'autonomy_gate_image',
    'compose_declared_images',
    'compose_declared_name',
    'compose_project_name',
]

# ============================================================================
# Types and Constants
# ============================================================================

_INLINE_COMMENT_MARKER = ' #'
_QUOTE_PAIR_MIN_LEN = 2

# ============================================================================
# Public API
# ============================================================================


def compose_declared_name(compose_rel: str, *, root: Optional[Path] = None) -> Optional[str]:
    """Return the declared top-level compose name when present.

    Args:
        compose_rel (str): Relative compose file path.
        root (Optional[Path]): Repo root override.

    Returns:
        Optional[str]: Declared compose project name, if present.
    """
    base_root = _resolve_root(root)
    try:
        lines = _compose_text(base_root, compose_rel).splitlines()
    except OSError:
        return None
    for line in lines:
        value = _compose_key_value(line, 'name')
        if value:
            return value
    return None


def compose_project_name(
    compose_rel: str,
    *,
    fallback: str,
    root: Optional[Path] = None,
) -> str:
    """Return the compose project name from file declaration or fallback.

    Args:
        compose_rel (str): Relative compose file path.
        fallback (str): Fallback project name when the compose file omits ``name``.
        root (Optional[Path]): Repo root override.

    Returns:
        str: Canonical compose project name for the compose file.
    """
    return compose_declared_name(compose_rel, root=root) or str(fallback).strip()


def compose_declared_images(compose_rel: str, *, root: Optional[Path] = None) -> Tuple[str, ...]:
    """Return declared compose image values in source order without duplicates.

    Args:
        compose_rel (str): Relative compose file path.
        root (Optional[Path]): Repo root override.

    Returns:
        Tuple[str, ...]: Declared image references.
    """
    base_root = _resolve_root(root)
    values = []
    seen = set()
    for line in _compose_text(base_root, compose_rel).splitlines():
        value = _compose_key_value(line, 'image')
        if not value or value in seen:
            continue
        seen.add(value)
        values.append(value)
    return tuple(values)


def autonomy_gate_image(*, root: Optional[Path] = None) -> str:
    """Return the canonical autonomy gate image from tracked compose assets.

    The autonomy compose stack is the primary source of truth and must declare exactly one image.
    The temporal compose stack must reuse that same image so both runtime surfaces stay aligned.

    Args:
        root (Optional[Path]): Repo root override.

    Returns:
        str: Canonical autonomy gate image reference.

    Raises:
        RuntimeError: If the tracked compose assets are inconsistent.
    """
    base_root = _resolve_root(root)
    primary_images = compose_declared_images(AUTONOMY_COMPOSE_REL, root=base_root)
    if len(primary_images) != 1:
        message = 'Autonomy compose must declare exactly one gate image; found {0!r} in {1}.'
        raise RuntimeError(message.format(primary_images, AUTONOMY_COMPOSE_REL))
    image = primary_images[0]
    temporal_images = compose_declared_images(TEMPORAL_COMPOSE_REL, root=base_root)
    if image not in temporal_images:
        message = 'Autonomy gate image {0!r} from {1} must also be declared in {2}; found {3!r}.'
        raise RuntimeError(
            message.format(image, AUTONOMY_COMPOSE_REL, TEMPORAL_COMPOSE_REL, temporal_images)
        )
    return image


# ============================================================================
# Private Helpers
# ============================================================================


def _resolve_root(root: Optional[Path]) -> Path:
    """Return a resolved repo root for compose reads.

    Args:
        root (Optional[Path]): Input root.

    Returns:
        Path: Computed result.
    """
    return Path(root).resolve() if root is not None else repo_root()


def _compose_text(root: Path, compose_rel: str) -> str:
    """Return compose file text.

    Args:
        root (Path): Input root.
        compose_rel (str): Input compose rel.

    Returns:
        str: Computed result.
    """
    return read_text(root / compose_rel, encoding='utf-8-sig', errors='replace')


def _normalize_compose_scalar(value: str) -> str:
    """Normalize one scalar value from a simple compose ``key: value`` line.

    Args:
        value (str): Input value.

    Returns:
        str: Computed result.
    """
    text = str(value).strip()
    if _INLINE_COMMENT_MARKER in text:
        text = text.split(_INLINE_COMMENT_MARKER, 1)[0].rstrip()
    if len(text) >= _QUOTE_PAIR_MIN_LEN and text[0] == text[-1] and text[0] in {'"', "'"}:
        text = text[1:-1].strip()
    return text


def _compose_key_value(line: str, key: str) -> Optional[str]:
    """Return one normalized value for a simple compose key line.

    Args:
        line (str): Input line.
        key (str): Lookup key.

    Returns:
        Optional[str]: Computed result.
    """
    stripped = str(line).strip()
    prefix = '{0}:'.format(str(key).strip())
    if not stripped or stripped.startswith('#') or not stripped.startswith(prefix):
        return None
    value = _normalize_compose_scalar(stripped[len(prefix) :])
    return value or None
