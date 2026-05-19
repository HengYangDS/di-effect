"""Documentation naming policy scalar normalization.

Responsibility: validate regex, date, filename, root-path, and directory-segment policy scalars.
Usage: import from exception loading and focused policy tests.
Boundary: scalar normalization only; policy payload binding lives in defaults.
"""

# ============================================================================
# Imports
# ============================================================================

import re
from datetime import date

from di_effect_foundation.stdlib.datetime import date_fromisoformat
from di_effect_tooling.repo.runtime.policy.require_scalar import require_string

# ============================================================================
# Types and Constants
# ============================================================================

_DIR_SEGMENT_RE = re.compile(r'[a-z0-9_][a-z0-9_-]*$')

# ============================================================================
# Public API
# ============================================================================


def as_pattern(raw: object, *, label: str) -> str:
    """Return a validated regex pattern string."""
    token = require_string(raw, field=label)
    re.compile(token)
    return token


def as_iso_date(raw: object, *, label: str) -> date:
    """Return a validated ISO calendar date."""
    token = require_string(raw, field=label)
    try:
        return date_fromisoformat(token)
    except ValueError as exc:
        raise ValueError(f'{label} must use YYYY-MM-DD: {token!r}') from exc


def normalize_filename(raw: object, *, label: str) -> str:
    """Return a single Markdown filename policy token."""
    token = require_string(raw, field=label)
    if '/' in token or '\\' in token:
        raise ValueError(f'{label} must be a single filename, not a path: {token!r}')
    if not token.endswith('.md'):
        raise ValueError(f'{label} must name a Markdown file: {token!r}')
    return token


def normalize_repo_filename(raw: object, *, label: str) -> str:
    """Return a single repository filename policy token."""
    token = require_string(raw, field=label)
    if '/' in token or '\\' in token:
        raise ValueError(f'{label} must be a single repo filename, not a path: {token!r}')
    return token


def normalize_root_markdown_path(raw: object, *, label: str) -> str:
    """Return a repo-root Markdown path policy token."""
    token = require_string(raw, field=label).replace('\\', '/').strip('/')
    if '/' in token:
        raise ValueError(f'{label} must be repo-root relative without subdirectories: {token!r}')
    if not token.endswith('.md'):
        raise ValueError(f'{label} must name a Markdown file: {token!r}')
    return token


def normalize_rel_dir_path(raw: object, *, label: str) -> str:
    """Return a non-empty repository-relative directory path token."""
    token = require_string(raw, field=label).replace('\\', '/').strip('/')
    if not token:
        raise ValueError(f'{label} must be non-empty')
    return token


def normalize_dir_segment(raw: object, *, label: str) -> str:
    """Return a single lower-case directory segment policy token."""
    token = require_string(raw, field=label).replace('\\', '/').strip('/')
    if '/' in token:
        raise ValueError(f'{label} must be a single directory segment: {token!r}')
    if not _DIR_SEGMENT_RE.fullmatch(token):
        raise ValueError(f'{label} must be a lowercase directory segment: {token!r}')
    return token


def normalize_exception_value(raw: object, *, label: str, value_kind: str) -> str:
    """Return one normalized exception value for the declared exception kind."""
    if value_kind == 'filename':
        return normalize_filename(raw, label=label)
    if value_kind == 'repo_filename':
        return normalize_repo_filename(raw, label=label)
    if value_kind == 'root_markdown_path':
        return normalize_root_markdown_path(raw, label=label)
    if value_kind == 'dir_segment':
        return normalize_dir_segment(raw, label=label)
    raise ValueError(f'Unsupported doc naming exception kind: {value_kind}')
