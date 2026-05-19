"""Publication path resolution helpers.

Responsibility: resolve latest/archive/index path triples for runtime artifact publication.
Usage: import from workflow runtimes and repo-local scripts that publish latest, archive, and index artifacts.
Boundary: path resolution and directory creation only; no JSON IO or subprocess execution.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from di_effect_foundation.runtime.attrs import frozen
from di_effect_tooling.repo.paths.resolution import resolve_repo_path

# ============================================================================
# Public API
# ============================================================================


@frozen
class PublicationPaths:
    """Resolved latest/archive/index publication paths for one run."""

    latest_path: Path
    archive_dir: Path
    archive_path: Path
    index_path: Path


def resolve_publication_paths(
    root: Path,
    *,
    latest_output: str,
    archive_dir: str,
    archive_stem: str,
    run_id: str,
    index_file: str,
    archive_suffix: str = '.json',
) -> PublicationPaths:
    """Resolve one publication path bundle and ensure archive directory exists."""
    latest_path = resolve_repo_path(root, latest_output)
    archive_dir_path = resolve_repo_path(root, archive_dir)
    archive_dir_path.mkdir(parents=True, exist_ok=True)
    index_path = resolve_repo_path(root, index_file)
    archive_path = archive_dir_path / _archive_name(
        archive_stem=archive_stem,
        run_id=run_id,
        archive_suffix=archive_suffix,
    )
    return PublicationPaths(
        latest_path=latest_path,
        archive_dir=archive_dir_path,
        archive_path=archive_path,
        index_path=index_path,
    )


def resolve_run_directory(
    base_dir: Path,
    run_id: str,
    *,
    ensure_parent: bool = True,
) -> Path:
    """Resolve one run-scoped directory beneath a base directory."""
    run_dir = base_dir / str(run_id).strip()
    if ensure_parent:
        run_dir.mkdir(parents=True, exist_ok=True)
    return run_dir


# ============================================================================
# Private Helpers
# ============================================================================


def _archive_name(*, archive_stem: str, run_id: str, archive_suffix: str) -> str:
    stem = str(archive_stem or '').strip() or 'snapshot'
    suffix = str(archive_suffix or '').strip() or '.json'
    normalized_suffix = suffix if suffix.startswith('.') else f'.{suffix}'
    return f'{stem}.{str(run_id).strip()}{normalized_suffix}'
