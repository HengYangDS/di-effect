"""Normalize line endings (LF) and optionally strip UTF-8 BOM markers."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace
from typing import Iterable
from typing import List
from typing import NamedTuple
from typing import Optional
from typing import Tuple

from di_effect_stdlib.io.path_scan import DEFAULT_SKIP_PARTS
from di_effect_stdlib.io.path_scan import iter_paths_by_glob
from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import apply_cli_options
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.lint.text_suffixes import TEXT_SUFFIXES
from di_effect_tooling.repo.bootstrap import bootstrap_script

# ============================================================================
# Config
# ============================================================================

ROOT = bootstrap_script(Path(__file__))

BOM = b'\xef\xbb\xbf'

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Normalize line endings for text files.', add_completion=False)

PATHS_ARGUMENT = typer.Argument(
    None,
    help='Files or directories to normalize (defaults to repo scan).',
)


@app.command()
def run(
    ctx: typer.Context,
    check: bool = typer.Option(False, '--check', help='Check only; do not modify files.'),
    strip_bom: bool = typer.Option(
        True,
        '--strip-bom/--keep-bom',
        help='Strip UTF-8 BOM markers when present.',
    ),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
    paths: List[Path] = PATHS_ARGUMENT,
) -> int:
    """Normalize line endings and optional BOM markers.

    Args:
        ctx (typer.Context): Typer context.
        check (bool): Whether to run in check-only mode.
        strip_bom (bool): Whether to strip UTF-8 BOM markers.
        config_path (Optional[str]): Optional config path override.
        config_section (Optional[str]): Optional config section override.
        log_json (bool): Whether to emit JSON logs.
        paths (List[Path]): Files or directories to normalize.

    Returns:
        int: Exit code.
    """
    args = SimpleNamespace(
        check=check,
        strip_bom=strip_bom,
        paths=paths,
    )
    apply_cli_options(
        ctx,
        args,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    return _run(args)


# ============================================================================
# Helpers
# ============================================================================


def _should_scan(path: Path) -> bool:
    """Return whether the path should be scanned.

    Args:
        path (Path): Path to inspect.

    Returns:
        bool: True when the suffix is a known text type.

    Notes:
        Internal helper.
    """
    return path.suffix.lower() in TEXT_SUFFIXES


def _iter_scan_paths(root: Path) -> Iterable[Path]:
    """Iterate text files under the repo root.

    Args:
        root (Path): Repo root path.

    Yields:
        Path: Candidate file paths.

    Notes:
        Internal helper.
    """
    for path in iter_paths_by_glob(root, ['*'], skip_parts=DEFAULT_SKIP_PARTS):
        if not _should_scan(path):
            continue
        yield path


def _iter_paths_for_dir(path: Path) -> Iterable[Path]:
    """Iterate text files under a directory.

    Args:
        path (Path): Directory path.

    Yields:
        Path: Candidate file paths.

    Notes:
        Internal helper.
    """
    for candidate in iter_paths_by_glob(path, ['*'], skip_parts=DEFAULT_SKIP_PARTS):
        if not _should_scan(candidate):
            continue
        yield candidate


def _safe_exists(path: Path) -> bool:
    """Return whether a path exists without raising.

    Args:
        path (Path): Path to check.

    Returns:
        bool: True when the path exists.

    Notes:
        Internal helper.
    """
    try:
        return path.exists()
    except OSError:
        return False


def _safe_is_dir(path: Path) -> bool:
    """Return whether a path is a directory without raising.

    Args:
        path (Path): Path to check.

    Returns:
        bool: True when the path is a directory.

    Notes:
        Internal helper.
    """
    try:
        return path.is_dir()
    except OSError:
        return False


def _safe_resolve(path: Path) -> Path:
    """Resolve a path without raising on errors.

    Args:
        path (Path): Path to resolve.

    Returns:
        Path: Resolved path when possible, otherwise the input path.

    Notes:
        Internal helper.
    """
    try:
        return path.resolve()
    except OSError:
        return path


def _normalize_candidate(root: Path, raw: Optional[Path]) -> Optional[Path]:
    """Normalize a raw path candidate to an existing path.

    Args:
        root (Path): Repo root.
        raw (Optional[Path]): Raw path value.

    Returns:
        Optional[Path]: Normalized path or None when missing.

    Notes:
        Internal helper.
    """
    if raw is None:
        return None
    candidate = raw if raw.is_absolute() else root / raw
    if not _safe_exists(candidate):
        return None
    return candidate


def _collect_dir_paths(path: Path, seen: set) -> List[Path]:
    """Collect normalized scan paths under a directory.

    Args:
        path (Path): Directory path.
        seen (set): Resolved paths already collected.

    Returns:
        List[Path]: Unique resolved file paths.

    Notes:
        Internal helper.
    """
    resolved: List[Path] = []
    for entry in _iter_paths_for_dir(path):
        resolved_path = _safe_resolve(entry)
        if resolved_path in seen:
            continue
        seen.add(resolved_path)
        resolved.append(resolved_path)
    return resolved


def _collect_file_path(path: Path, seen: set) -> List[Path]:
    """Collect a normalized file path when eligible.

    Args:
        path (Path): File path to inspect.
        seen (set): Resolved paths already collected.

    Returns:
        List[Path]: Single-item list or empty list when skipped.

    Notes:
        Internal helper.
    """
    if not _should_scan(path):
        return []
    resolved_path = _safe_resolve(path)
    if resolved_path in seen:
        return []
    seen.add(resolved_path)
    return [resolved_path]


def _expand_paths(root: Path, raw: Optional[Path], seen: set) -> List[Path]:
    """Expand a raw path into normalized scan paths.

    Args:
        root (Path): Repo root.
        raw (Optional[Path]): Raw path value.
        seen (set): Resolved paths already collected.

    Returns:
        List[Path]: Normalized file paths.

    Notes:
        Internal helper.
    """
    candidate = _normalize_candidate(root, raw)
    if candidate is None:
        return []
    if _safe_is_dir(candidate):
        return _collect_dir_paths(candidate, seen)
    return _collect_file_path(candidate, seen)


def _resolve_paths(root: Path, raw_paths: List[Path]) -> List[Path]:
    """Resolve CLI paths into scan targets.

    Args:
        root (Path): Repo root.
        raw_paths (List[Path]): Raw CLI paths.

    Returns:
        List[Path]: Normalized file paths.

    Notes:
        Internal helper.
    """
    if not raw_paths:
        return list(_iter_scan_paths(root))
    resolved: List[Path] = []
    seen: set = set()
    for raw in raw_paths:
        resolved.extend(_expand_paths(root, raw, seen))
    return resolved


def _normalize_bytes(data: bytes, *, strip_bom: bool) -> Tuple[bytes, bool, bool, bool]:
    """Normalize line endings and optional BOM markers.

    Args:
        data (bytes): File bytes.
        strip_bom (bool): Whether to strip UTF-8 BOM markers.

    Returns:
        Tuple[bytes, bool, bool, bool]: Normalized bytes, changed flag, BOM flag, CRLF flag.

    Notes:
        Internal helper.
    """
    original = data
    had_bom = data.startswith(BOM)
    if had_bom and strip_bom:
        data = data[len(BOM) :]
    had_crlf = b'\r\n' in data or b'\r' in data
    if had_crlf:
        data = data.replace(b'\r\n', b'\n').replace(b'\r', b'\n')
    changed = data != original
    return data, changed, had_bom, had_crlf


class _ScanResult(NamedTuple):
    """Normalized scan result for a single file.

    Attributes:
        path (Path): Absolute file path.
        rel_path (Path): Path relative to repo root.
        normalized (bytes): Normalized file bytes.
        changed (bool): Whether normalization changed the file.
        had_bom (bool): Whether the file had a BOM marker.
        had_crlf (bool): Whether the file had CRLF or CR line endings.
    """

    path: Path
    rel_path: Path
    normalized: bytes
    changed: bool
    had_bom: bool
    had_crlf: bool


def _process_path(
    path: Path,
    *,
    root: Path,
    strip_bom: bool,
) -> Optional[_ScanResult]:
    """Read and normalize a file path."""
    try:
        data = path.read_bytes()
    except OSError:
        return None
    normalized, changed, had_bom, had_crlf = _normalize_bytes(data, strip_bom=strip_bom)
    return _ScanResult(
        path=path,
        rel_path=path.relative_to(root),
        normalized=normalized,
        changed=changed,
        had_bom=had_bom,
        had_crlf=had_crlf,
    )


def _collect_results(paths: List[Path], *, root: Path, strip_bom: bool) -> List[_ScanResult]:
    """Collect scan results for target paths.

    Args:
        paths (List[Path]): File paths to scan.
        root (Path): Repo root.
        strip_bom (bool): Whether to strip UTF-8 BOM markers.

    Returns:
        List[_ScanResult]: Scan results.

    Notes:
        Internal helper.
    """
    results: List[_ScanResult] = []
    for path in paths:
        result = _process_path(path, root=root, strip_bom=strip_bom)
        if result is None:
            continue
        results.append(result)
    return results


def _summarize_results(
    results: List[_ScanResult],
) -> Tuple[List[Path], List[Path], List[Path]]:
    """Summarize scan results into offender lists."""
    bom_offenders = [result.rel_path for result in results if result.had_bom]
    crlf_offenders = [result.rel_path for result in results if result.had_crlf]
    changed_files = [result.rel_path for result in results if result.changed]
    return bom_offenders, crlf_offenders, changed_files


def _emit_check_results(bom_offenders: List[Path], crlf_offenders: List[Path]) -> int:
    """Emit check-only results and return status.

    Args:
        bom_offenders (List[Path]): Files with BOM markers.
        crlf_offenders (List[Path]): Files with CRLF/CR line endings.

    Returns:
        int: Exit code.

    Notes:
        Internal helper.
    """
    failed = False
    if bom_offenders:
        failed = True
        emit_line('UTF-8 BOM markers detected:')
        for path in bom_offenders:
            emit_line(f'- {path}')
    if crlf_offenders:
        failed = True
        emit_line('CRLF/CR line endings detected:')
        for path in crlf_offenders:
            emit_line(f'- {path}')
    if failed:
        return 1
    emit_line('Line ending check passed.')
    return 0


def _apply_changes(results: List[_ScanResult]) -> None:
    """Write normalized bytes for changed files.

    Args:
        results (List[_ScanResult]): Scan results to apply.

    Notes:
        Internal helper.
    """
    for result in results:
        if not result.changed:
            continue
        try:
            result.path.write_bytes(result.normalized)
        except OSError:
            continue


def _run(args: SimpleNamespace) -> int:
    """Run the normalization workflow.

    Args:
        args (SimpleNamespace): Parsed CLI args.

    Returns:
        int: Exit code.

    Notes:
        Internal helper.
    """
    root = ROOT
    paths = _resolve_paths(root, args.paths)
    results = _collect_results(paths, root=root, strip_bom=args.strip_bom)
    bom_offenders, crlf_offenders, changed_files = _summarize_results(results)

    if args.check:
        return _emit_check_results(bom_offenders, crlf_offenders)

    _apply_changes(results)
    emit_line(f'Normalized line endings in {len(changed_files)} file(s).')
    return 0


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """Run the line ending normalization CLI."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
