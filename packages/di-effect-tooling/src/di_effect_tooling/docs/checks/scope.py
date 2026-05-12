"""Scope-planning helpers for documentation checks.

Responsibility: build stable step rows and Windows-safe path batches for doc checks.
Usage: imported from docs-check planning modules and their focused unit tests.
Boundary: pure in-memory scope normalization and step assembly only.
"""

# ============================================================================
# Imports
# ============================================================================

import os
from typing import Iterable
from typing import List
from typing import Sequence
from typing import Tuple

from di_effect_tooling.repo.paths.strings import normalize_repo_path
from di_effect_tooling.repo.policy.model.constants import MAX_INLINE_TARGETS_LEN

from ._catalog import _MAX_INLINE_DOC_COUNT
from ._catalog import ScopeCommandBuilder
from ._catalog import Step

# ============================================================================
# Public API
# ============================================================================


def make_step(label: str, command: List[str]) -> Step:
    """Return one normalized step mapping."""
    return {'label': label, 'command': command}


def build_steps_for_scope(
    scope: Sequence[str],
    specs: Sequence[Tuple[str, ScopeCommandBuilder]],
) -> List[Step]:
    """Build one ordered step list from reusable scoped command specs."""
    steps = []
    for label, command_builder in specs:
        steps.extend(build_chunked_steps(label, scope, command_builder))
    return steps


def build_chunked_steps(
    label: str,
    scope: Sequence[str],
    command_builder: ScopeCommandBuilder,
) -> List[Step]:
    """Build one or more steps for a scope, preserving path-limited semantics."""
    chunks = _iter_scope_chunks(scope)
    total = len(chunks)
    return [
        make_step(
            label if total == 1 else f'{label} [{index}/{total}]',
            command_builder(chunk),
        )
        for index, chunk in enumerate(chunks, start=1)
    ]


def scope_touches_repo_guidance(
    scope: Sequence[str],
    *,
    exact_paths: Iterable[str],
    prefixes: Iterable[str],
) -> bool:
    """Return True when one markdown scope intersects a repo-wide guidance surface."""
    exact = frozenset(_normalize_scope_tokens(exact_paths))
    normalized_prefixes = tuple(_normalize_scope_tokens(prefixes))
    for normalized in _normalize_scope_tokens(scope):
        if normalized in exact:
            return True
        if any(normalized.startswith(prefix) for prefix in normalized_prefixes):
            return True
    return False


# ============================================================================
# Private Helpers
# ============================================================================


def _should_chunk_scope(paths: Sequence[str]) -> bool:
    if not _is_windows() or not paths:
        return False
    total_chars = sum(len(item) + 1 for item in paths)
    return total_chars > MAX_INLINE_TARGETS_LEN or len(paths) > _MAX_INLINE_DOC_COUNT


def _is_windows() -> bool:
    return os.name == 'nt'


def _iter_scope_chunks(paths: Sequence[str]) -> List[List[str]]:
    items = list(paths)
    if not items:
        return [[]]
    if not _should_chunk_scope(items):
        return [items]

    chunks = []
    chunk = []
    chunk_chars = 0
    for item in items:
        item_chars = len(item) + 1
        if chunk and (
            len(chunk) >= _MAX_INLINE_DOC_COUNT or chunk_chars + item_chars > MAX_INLINE_TARGETS_LEN
        ):
            chunks.append(chunk)
            chunk = []
            chunk_chars = 0
        chunk.append(item)
        chunk_chars += item_chars
    if chunk:
        chunks.append(chunk)
    return chunks


def _normalize_scope_tokens(items: Iterable[str]) -> List[str]:
    tokens: List[str] = []
    for item in items:
        token = normalize_repo_path(item)
        if token:
            tokens.append(token)
    return tokens
