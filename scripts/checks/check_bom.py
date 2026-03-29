"""Fail if UTF-8 BOM markers or CRLF/CR line endings are present in source files."""

# ============================================================================
# Imports
# ============================================================================

import hashlib
import sys
from pathlib import Path
from typing import Iterable
from typing import List
from typing import Optional
from typing import Tuple

from di_effect_stdlib.io.path_scan import DEFAULT_SKIP_PARTS
from di_effect_stdlib.io.path_scan import iter_paths_by_glob
from di_effect_tooling.cli.check_reporting import emit_check_skip
from di_effect_tooling.cli.check_reporting import emit_check_success
from di_effect_tooling.cli.output import emit_report
from di_effect_tooling.cli.presentation import render_report
from di_effect_tooling.cli.presentation import render_section
from di_effect_tooling.lint.text_suffixes import TEXT_SUFFIXES
from di_effect_tooling.repo.bom_policy import BOM_CACHE_ENABLE_ENV
from di_effect_tooling.repo.bom_policy import BOM_CACHE_PATH_ENV
from di_effect_tooling.repo.bom_policy import BOM_CACHE_VERSION
from di_effect_tooling.repo.bom_policy import BOM_DEFAULT_CACHE_PATH
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.root import repo_root
from di_effect_tooling.workflow.cache import load_cache_entries
from di_effect_tooling.workflow.cache import resolve_cache_enabled
from di_effect_tooling.workflow.cache import resolve_cache_path
from di_effect_tooling.workflow.cache import save_cache_entries

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))


EXCLUDED_PARTS = DEFAULT_SKIP_PARTS

CACHE_ENV = BOM_CACHE_ENABLE_ENV
CACHE_PATH_ENV = BOM_CACHE_PATH_ENV
CACHE_VERSION = BOM_CACHE_VERSION
DEFAULT_CACHE_PATH = Path(BOM_DEFAULT_CACHE_PATH)

# ============================================================================
# Helpers
# ============================================================================


def _should_scan(path: Path) -> bool:
    """Return True when the file suffix is eligible for scanning."""
    return path.suffix.lower() in TEXT_SUFFIXES


def _iter_scan_paths(root: Path) -> Iterable[Path]:
    """Yield repository paths that should be scanned."""
    for path in iter_paths_by_glob(root, ['*'], skip_parts=EXCLUDED_PARTS):
        if not _should_scan(path):
            continue
        yield path


def _scan_file(path: Path) -> Tuple[bool, bool]:
    """Return (has_bom, has_crlf) flags for a file."""
    try:
        data = path.read_bytes()
    except OSError:
        return False, False
    return data.startswith(b'\xef\xbb\xbf'), b'\r' in data


def _resolve_cache_enabled() -> bool:
    """Return True when BOM cache is enabled via env."""
    return resolve_cache_enabled(value=None, env_name=CACHE_ENV, default=False)


def _resolve_cache_path(root: Path) -> Path:
    """Return the cache path from env or default."""
    return resolve_cache_path(
        root=root,
        value=None,
        env_name=CACHE_PATH_ENV,
        default_path=DEFAULT_CACHE_PATH,
    )


def _load_cache(path: Path) -> dict:
    """Load cache entries from disk."""
    return load_cache_entries(path)


def _save_cache(path: Path, entries: dict) -> None:
    """Persist cache entries to disk."""
    save_cache_entries(path=path, entries=entries, version=CACHE_VERSION)


def _compute_fingerprint(paths: Iterable[Path]) -> str:
    """Compute a fingerprint for the scanned paths."""
    tokens = ['version:{0}'.format(CACHE_VERSION)]
    for path in sorted(paths):
        try:
            stat = path.stat()
        except OSError:
            continue
        tokens.append('{0}:{1}:{2}'.format(path.as_posix(), stat.st_mtime_ns, stat.st_size))
    return hashlib.sha256('\n'.join(tokens).encode('utf-8')).hexdigest()


def _iter_paths_for_dir(path: Path) -> Iterable[Path]:
    """Yield scannable files under a directory."""
    for candidate in iter_paths_by_glob(path, ['*'], skip_parts=EXCLUDED_PARTS):
        if not _should_scan(candidate):
            continue
        yield candidate


def _resolve_scan_paths(  # noqa: C901 - path expansion handles multiple input forms
    root: Path, raw_paths: Iterable[str]
) -> List[Path]:
    """Resolve CLI-provided paths into scan targets."""
    resolved: List[Path] = []
    seen = set()
    for raw in raw_paths:
        if not raw:
            continue
        candidate = Path(raw)
        if not candidate.is_absolute():
            candidate = root / candidate
        try:
            if not candidate.exists():
                continue
        except OSError:
            continue
        try:
            is_dir = candidate.is_dir()
        except OSError:
            continue
        if is_dir:
            for entry in _iter_paths_for_dir(candidate):
                resolved_path = _safe_resolve(entry)
                if resolved_path in seen:
                    continue
                seen.add(resolved_path)
                resolved.append(resolved_path)
            continue
        if not _should_scan(candidate):
            continue
        resolved_path = _safe_resolve(candidate)
        if resolved_path in seen:
            continue
        seen.add(resolved_path)
        resolved.append(resolved_path)
    return resolved


def _safe_resolve(path: Path) -> Path:
    """Resolve a path, falling back to the original on error."""
    try:
        return path.resolve()
    except OSError:
        return path


def _prepare_scan(root: Path, raw_paths: List[str]) -> Tuple[List[Path], bool]:
    """Prepare scan targets and cache mode from CLI input."""
    if raw_paths:
        return _resolve_scan_paths(root, raw_paths), False
    return list(_iter_scan_paths(root)), _resolve_cache_enabled()


def _resolve_cache_state(root: Path, cache_enabled: bool) -> Tuple[Optional[Path], Optional[dict]]:
    """Resolve cache path and entries when caching is enabled."""
    if not cache_enabled:
        return None, None
    cache_path = _resolve_cache_path(root)
    return cache_path, _load_cache(cache_path)


def _check_cache(cache_entries: dict, paths: Iterable[Path]) -> Tuple[bool, str]:
    """Return (cache_hit, fingerprint) for the current paths."""
    fingerprint = _compute_fingerprint(paths)
    cached = cache_entries.get('bom', {})
    if cached.get('fingerprint') == fingerprint:
        emit_check_skip('BOM/line ending', reason='cache hit')
        return True, fingerprint
    return False, fingerprint


def _scan_paths(root: Path, paths: Iterable[Path]) -> Tuple[List[Path], List[Path]]:
    """Scan paths and return BOM and CRLF offenders."""
    offenders: List[Path] = []
    crlf_offenders: List[Path] = []
    for path in paths:
        has_bom, has_crlf = _scan_file(path)
        if has_bom:
            offenders.append(path.relative_to(root))
        if has_crlf:
            crlf_offenders.append(path.relative_to(root))
    return offenders, crlf_offenders


def _render_path_list(paths: Iterable[Path]) -> List[str]:
    """Render relative paths as repo-stable POSIX strings."""
    return [path.as_posix() for path in paths]


def _render_failure_report(
    *,
    bom_paths: Iterable[Path],
    crlf_paths: Iterable[Path],
) -> str:
    """Render one structured BOM/line-ending failure report."""
    bom_items = _render_path_list(bom_paths)
    crlf_items = _render_path_list(crlf_paths)
    sections = [
        render_section(
            'Summary',
            rows=[
                ('Status', 'failed'),
                ('UTF-8 BOM files', len(bom_items)),
                ('CRLF/CR files', len(crlf_items)),
            ],
        )
    ]
    if bom_items:
        sections.append(render_section('UTF-8 BOM files', bullets=bom_items))
    if crlf_items:
        sections.append(render_section('CRLF/CR files', bullets=crlf_items))
    sections.append(
        render_section(
            'Hint',
            bullets=['normalize text files to UTF-8 without BOM and LF line endings'],
        )
    )
    return render_report('BOM/line ending', sections)


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    root = repo_root()
    raw_paths = [arg for arg in sys.argv[1:] if arg]
    paths, cache_enabled = _prepare_scan(root, raw_paths)
    cache_path, cache_entries = _resolve_cache_state(root, cache_enabled)
    fingerprint = None
    if cache_entries is not None:
        cache_hit, fingerprint = _check_cache(cache_entries, paths)
        if cache_hit:
            return 0

    offenders, crlf_offenders = _scan_paths(root, paths)

    if offenders or crlf_offenders:
        emit_report(
            _render_failure_report(
                bom_paths=offenders,
                crlf_paths=crlf_offenders,
            ),
            level='error',
        )
        return 1

    emit_check_success('BOM/line ending')
    if cache_entries is not None and fingerprint:
        cache_entries['bom'] = {'fingerprint': fingerprint}
        _save_cache(cache_path, cache_entries)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
