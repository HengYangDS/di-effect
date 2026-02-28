"""Normalize line endings (LF) and optionally strip UTF-8 BOM markers."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace
from typing import Iterable
from typing import List
from typing import Optional
from typing import Tuple

from di_effect_cli.output import emit_line
from di_effect_cli.runtime import run_app
from di_effect_cli.runtime import typer
from di_effect_stdlib.io.path_scan import DEFAULT_SKIP_PARTS
from di_effect_stdlib.io.path_scan import iter_paths_by_glob
from scripts._shared._bootstrap import bootstrap_script
from scripts._shared._config import CONFIG_OPTION
from scripts._shared._config import CONFIG_SECTION_OPTION
from scripts._shared._config import LOG_JSON_OPTION
from scripts._shared._config import apply_cli_options
from scripts._shared._script_utils import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

TEXT_SUFFIXES = {
    '.py',
    '.pyi',
    '.md',
    '.rst',
    '.txt',
    '.toml',
    '.yaml',
    '.yml',
    '.json',
    '.cfg',
    '.ini',
    '.sh',
    '.bat',
    '.ps1',
}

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
    return path.suffix.lower() in TEXT_SUFFIXES


def _iter_scan_paths(root: Path) -> Iterable[Path]:
    for path in iter_paths_by_glob(root, ['*'], skip_parts=DEFAULT_SKIP_PARTS):
        if not _should_scan(path):
            continue
        yield path


def _iter_paths_for_dir(path: Path) -> Iterable[Path]:
    for candidate in iter_paths_by_glob(path, ['*'], skip_parts=DEFAULT_SKIP_PARTS):
        if not _should_scan(candidate):
            continue
        yield candidate


def _normalize_candidate(root: Path, raw: Optional[Path]) -> Optional[Path]:
    if raw is None:
        return None
    candidate = raw if raw.is_absolute() else root / raw
    try:
        if not candidate.exists():
            return None
    except OSError:
        return None
    return candidate


def _collect_dir_paths(path: Path, seen: set) -> List[Path]:
    resolved: List[Path] = []
    for entry in _iter_paths_for_dir(path):
        resolved_path = _safe_resolve(entry)
        if resolved_path in seen:
            continue
        seen.add(resolved_path)
        resolved.append(resolved_path)
    return resolved


def _collect_file_path(path: Path, seen: set) -> List[Path]:
    if not _should_scan(path):
        return []
    resolved_path = _safe_resolve(path)
    if resolved_path in seen:
        return []
    seen.add(resolved_path)
    return [resolved_path]


def _resolve_raw_path(root: Path, raw: Optional[Path], seen: set) -> List[Path]:
    candidate = _normalize_candidate(root, raw)
    if candidate is None:
        return []
    try:
        is_dir = candidate.is_dir()
    except OSError:
        return []
    if is_dir:
        return _collect_dir_paths(candidate, seen)
    return _collect_file_path(candidate, seen)


def _resolve_paths(root: Path, raw_paths: List[Path]) -> List[Path]:
    if not raw_paths:
        return list(_iter_scan_paths(root))
    resolved: List[Path] = []
    seen: set = set()
    for raw in raw_paths:
        resolved.extend(_resolve_raw_path(root, raw, seen))
    return resolved


def _safe_resolve(path: Path) -> Path:
    try:
        return path.resolve()
    except OSError:
        return path


def _normalize_bytes(data: bytes, *, strip_bom: bool) -> Tuple[bytes, bool, bool, bool]:
    original = data
    had_bom = data.startswith(BOM)
    if had_bom and strip_bom:
        data = data[len(BOM) :]
    had_crlf = b'\r\n' in data or b'\r' in data
    if had_crlf:
        data = data.replace(b'\r\n', b'\n').replace(b'\r', b'\n')
    changed = data != original
    return data, changed, had_bom, had_crlf


def _process_path(
    path: Path,
    *,
    root: Path,
    strip_bom: bool,
) -> Optional[Tuple[Path, bytes, bool, bool, bool]]:
    try:
        data = path.read_bytes()
    except OSError:
        return None
    normalized, changed, had_bom, had_crlf = _normalize_bytes(
        data,
        strip_bom=strip_bom,
    )
    return path.relative_to(root), normalized, changed, had_bom, had_crlf


def _write_bytes(path: Path, payload: bytes) -> None:
    try:
        path.write_bytes(payload)
    except OSError:
        return


def _collect_line_endings(
    paths: List[Path],
    root: Path,
    *,
    strip_bom: bool,
    check_only: bool,
) -> Tuple[List[Path], List[Path], List[Path]]:
    bom_offenders: List[Path] = []
    crlf_offenders: List[Path] = []
    changed_files: List[Path] = []
    for path in paths:
        result = _process_path(path, root=root, strip_bom=strip_bom)
        if result is None:
            continue
        rel_path, normalized, changed, had_bom, had_crlf = result
        if had_bom:
            bom_offenders.append(rel_path)
        if had_crlf:
            crlf_offenders.append(rel_path)
        if changed:
            changed_files.append(rel_path)
            if not check_only:
                _write_bytes(path, normalized)
    return bom_offenders, crlf_offenders, changed_files


def _emit_check_results(bom_offenders: List[Path], crlf_offenders: List[Path]) -> int:
    failed = False
    if bom_offenders:
        failed = True
        emit_line('UTF-8 BOM markers detected:')
        for path in bom_offenders:
            emit_line(f'- {path}')
    if crlf_offenders:
        failed = True
        emit_line('CRLF line endings detected:')
        for path in crlf_offenders:
            emit_line(f'- {path}')
    if failed:
        return 1
    emit_line('Line ending check passed.')
    return 0


def _run(args: SimpleNamespace) -> int:
    root = repo_root()
    paths = _resolve_paths(root, args.paths)
    bom_offenders, crlf_offenders, changed_files = _collect_line_endings(
        paths,
        root,
        strip_bom=args.strip_bom,
        check_only=args.check,
    )

    if args.check:
        return _emit_check_results(bom_offenders, crlf_offenders)

    emit_line(f'Normalized line endings in {len(changed_files)} file(s).')
    return 0


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
