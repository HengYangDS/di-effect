"""Chronicle path and input resolution helpers.

Responsibility: resolve shared chronicle paths and select repo-local chronicle inputs.
Usage: import from reporting and workflow code that needs chronicle discovery.
Boundary: path/input resolution only; no event projection or normalization.
"""

# ============================================================================
# Imports
# ============================================================================

import os
from pathlib import Path
from typing import Callable
from typing import Dict
from typing import Iterable
from typing import List
from typing import Optional
from typing import Tuple

from di_effect_contracts.repo.events.rows import event_task_id
from di_effect_tooling.repo.autonomy.artifacts.cycle import AUTONOMY_EVENTS_JSONL
from di_effect_tooling.repo.chronicle.loading import load_chronicle_rows
from di_effect_tooling.repo.chronicle.loading import load_runtime_chronicle_rows
from di_effect_tooling.repo.chronicle.paths import CHRONICLE_JSONL_REL
from di_effect_tooling.repo.control_plane.paths import looks_like_control_plane_checkout_root
from di_effect_tooling.repo.control_plane.paths import resolve_control_plane_state_root
from di_effect_tooling.runtime.shape import int_value
from di_effect_tooling.runtime.shape import mapping_sequence

# ============================================================================
# Public API
# ============================================================================


def resolve_shared_chronicle_file(
    root: Path,
    *,
    primary_root: Optional[Path] = None,
    primary_worktree_resolver: Optional[Callable[..., object]] = None,
) -> Path:
    """Return the canonical shared chronicle path for the active checkout."""
    effective_primary_root = primary_root or resolve_primary_worktree_root(
        root,
        primary_worktree_resolver=primary_worktree_resolver,
    )
    return (effective_primary_root or root) / CHRONICLE_JSONL_REL


def resolve_runtime_fact_rows(
    *,
    root: Path,
    runtime: str,
    fallback_path: Path,
    max_rows: int,
    fallback_loader: Callable[[Path, int], List[Dict[str, object]]],
    fallback_source: str = 'fallback',
    primary_root: Optional[Path] = None,
    primary_worktree_resolver: Optional[Callable[..., object]] = None,
) -> Tuple[List[Dict[str, object]], Dict[str, object]]:
    """Resolve runtime facts from shared chronicle first, then one fallback stream."""
    chronicle_path = resolve_shared_chronicle_file(
        root,
        primary_root=primary_root,
        primary_worktree_resolver=primary_worktree_resolver,
    )
    chronicle_exists = chronicle_path.exists()
    if chronicle_exists:
        chronicle_rows = load_runtime_chronicle_rows(
            chronicle_path,
            runtime=runtime,
            max_rows=max_rows,
        )
        if chronicle_rows:
            return chronicle_rows, {
                'source': 'chronicle',
                'path': chronicle_path,
                'available': True,
                'fallback_used': False,
                'chronicle_path': chronicle_path,
                'fallback_path': fallback_path,
            }

    fallback_rows = fallback_loader(fallback_path, max_rows)
    fallback_exists = fallback_path.exists()
    if fallback_rows or fallback_exists:
        return fallback_rows, {
            'source': str(fallback_source or 'fallback').strip() or 'fallback',
            'path': fallback_path,
            'available': fallback_exists,
            'fallback_used': chronicle_exists,
            'chronicle_path': chronicle_path,
            'fallback_path': fallback_path,
        }

    if chronicle_exists:
        return [], {
            'source': 'chronicle',
            'path': chronicle_path,
            'available': True,
            'fallback_used': False,
            'chronicle_path': chronicle_path,
            'fallback_path': fallback_path,
        }

    return [], {
        'source': 'none',
        'path': chronicle_path,
        'available': False,
        'fallback_used': False,
        'chronicle_path': chronicle_path,
        'fallback_path': fallback_path,
    }


def resolve_primary_worktree_root(
    root: Path,
    *,
    primary_worktree_resolver: Optional[Callable[..., object]] = None,
) -> Optional[Path]:
    """Return the primary worktree root when running from a linked checkout."""
    if _prefer_repo_local_chronicle_root():
        return None
    resolved_root = root.resolve()
    if primary_worktree_resolver is not None:
        if not (resolved_root / '.git').exists():
            return None
        try:
            status = primary_worktree_resolver(
                resolved_root,
                current_root=resolved_root,
            )
        except RuntimeError:
            return None
        primary_worktree = getattr(status, 'primary_worktree', None)
        primary_root = getattr(primary_worktree, 'path', None)
        if not isinstance(primary_root, Path):
            return None
        resolved_primary = primary_root.resolve()
    else:
        if not looks_like_control_plane_checkout_root(resolved_root):
            return None
        resolved_primary = resolve_control_plane_state_root(
            resolved_root,
            current_root=resolved_root,
        ).resolve()
    if resolved_primary == resolved_root:
        return None
    return resolved_primary


def resolve_chronicle_input(
    *,
    root: Path,
    configured_path: Path,
    task_prefix: Optional[str] = None,
    primary_root: Optional[Path] = None,
    primary_worktree_resolver: Optional[Callable[..., object]] = None,
) -> Dict[str, object]:
    """Resolve the best repo-local Chronicle input.

    When ``task_prefix`` is provided, the resolver prefers the first existing
    candidate that actually carries matching task outcome signals. Chronicle
    remains the canonical fact stream, with autonomy-cycle JSONL as the only
    fallback source for transitional local execution traces.
    """
    effective_primary_root = primary_root or resolve_primary_worktree_root(
        root,
        primary_worktree_resolver=primary_worktree_resolver,
    )
    candidates = [('configured', configured_path), ('chronicle', root / CHRONICLE_JSONL_REL)]
    if effective_primary_root is not None:
        candidates.append(
            ('primary_worktree_chronicle', effective_primary_root / CHRONICLE_JSONL_REL)
        )
    candidates.append(('autonomy_cycle', root / Path(AUTONOMY_EVENTS_JSONL)))
    return _select_chronicle_input(
        configured_path=configured_path,
        candidates=candidates,
        task_prefix=task_prefix,
    )


def resolve_chronicle_rows(
    *,
    root: Path,
    configured_path: Path,
    task_prefix: Optional[str] = None,
    primary_root: Optional[Path] = None,
    primary_worktree_resolver: Optional[Callable[..., object]] = None,
) -> Tuple[List[Dict[str, object]], Dict[str, object]]:
    """Resolve and load the selected Chronicle-backed rows in one call."""
    resolution = resolve_chronicle_input(
        root=root,
        configured_path=configured_path,
        task_prefix=task_prefix,
        primary_root=primary_root,
        primary_worktree_resolver=primary_worktree_resolver,
    )
    row_payload = resolution.get('rows')
    if isinstance(row_payload, list):
        rows = mapping_sequence(row_payload)
    else:
        rows = load_chronicle_rows(Path(str(resolution.get('path') or configured_path)))
    resolution['rows'] = rows
    return rows, resolution


def serialize_chronicle_input_resolution(resolution: Dict[str, object]) -> Dict[str, object]:
    """Serialize one Chronicle input resolution for report payloads."""
    return {
        'configured_path': str(resolution.get('configured_path') or ''),
        'resolved_path': str(resolution.get('path') or ''),
        'source': str(resolution.get('source') or 'configured'),
        'fallback_used': bool(resolution.get('fallback_used')),
        'signal_required': bool(resolution.get('signal_required')),
        'signal_status': str(resolution.get('signal_status') or 'not_requested'),
        'signal_match_count': int_value(resolution.get('signal_match_count'), default=0),
    }


# ============================================================================
# Private Helpers
# ============================================================================


def _select_chronicle_input(
    *,
    configured_path: Path,
    candidates: Iterable[Tuple[str, Path]],
    task_prefix: Optional[str] = None,
) -> Dict[str, object]:
    unique = _unique_candidates(candidates)
    signal_required = bool(task_prefix)
    fallback_resolution: Optional[Dict[str, object]] = None
    for source, candidate in unique:
        if not candidate.is_file():
            continue
        rows = load_chronicle_rows(candidate)
        signal_match_count = _count_task_signal_matches(rows, task_prefix=task_prefix)
        resolution = _build_chronicle_resolution(
            configured_path=configured_path,
            path=candidate,
            source=source,
            rows=rows,
            signal_required=signal_required,
            signal_match_count=signal_match_count,
            exists=True,
        )
        if not signal_required or signal_match_count > 0:
            resolution['signal_status'] = 'matched' if signal_required else 'not_requested'
            return resolution
        if fallback_resolution is None:
            fallback_resolution = resolution
    if fallback_resolution is not None:
        fallback_resolution['signal_status'] = 'missing'
        return fallback_resolution
    return _build_chronicle_resolution(
        configured_path=configured_path,
        path=configured_path,
        source='configured',
        rows=[],
        signal_required=signal_required,
        signal_match_count=0,
        exists=False,
    )


def _build_chronicle_resolution(
    *,
    configured_path: Path,
    path: Path,
    source: str,
    rows: List[Dict[str, object]],
    signal_required: bool,
    signal_match_count: int,
    exists: bool,
) -> Dict[str, object]:
    return {
        'configured_path': configured_path,
        'path': path,
        'source': source,
        'fallback_used': source != 'configured' or path != configured_path,
        'exists': exists,
        'signal_required': signal_required,
        'signal_status': 'not_requested' if not signal_required else 'missing',
        'signal_match_count': signal_match_count,
        'rows': rows,
    }


def _count_task_signal_matches(
    rows: Iterable[Dict[str, object]],
    *,
    task_prefix: Optional[str] = None,
) -> int:
    if not task_prefix:
        return 0
    matches = 0
    for row in rows:
        if event_task_id(row).startswith(task_prefix):
            matches += 1
    return matches


def _unique_candidates(candidates: Iterable[Tuple[str, Path]]) -> List[Tuple[str, Path]]:
    unique: List[Tuple[str, Path]] = []
    seen = set()
    for source, candidate in candidates:
        key = str(candidate)
        if key in seen:
            continue
        unique.append((source, candidate))
        seen.add(key)
    return unique


def _prefer_repo_local_chronicle_root() -> bool:
    """Return whether Chronicle should stay inside the active checkout root.

    Notes:
        Docker gate containers mount the task worktree at ``/workspace`` but may not
        expose the primary checkout root. Redirecting Chronicle output to the primary
        worktree in that environment would escape the mounted filesystem and fail.
    """
    return str(os.environ.get('DI_EFFECT_IN_DOCKER_GATE') or '').strip() == '1'
