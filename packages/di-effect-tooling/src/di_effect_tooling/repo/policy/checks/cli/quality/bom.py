"""BOM and line-ending CLI.

Responsibility: fail when governed repository text files contain UTF-8 BOM or CRLF/CR endings.
Usage: invoke via `di-effect repo check quality bom`.
Boundary: scan planning, cache handling, and reporting only; policy defaults stay package-owned.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Iterable
from typing import List
from typing import Optional
from typing import Tuple

from di_effect_core.runtime.fingerprints.content import digest_tokens
from di_effect_core.runtime.fingerprints.filesystem import path_stat_token
from di_effect_core.runtime.fingerprints.filesystem import resolve_fingerprint_path
from di_effect_stdlib.io.path_scan import DEFAULT_SKIP_PARTS
from di_effect_stdlib.io.path_scan import iter_paths_by_glob
from di_effect_tooling.cli.reporting.checks.report import emit_structured_check_outcome
from di_effect_tooling.cli.reporting.checks.result.cache import run_fingerprint_check
from di_effect_tooling.cli.reporting.presentation import section_payload
from di_effect_tooling.cli.runtime_support.command import run_local_prepared_command
from di_effect_tooling.cli.runtime_support.config import CONFIG_OPTION
from di_effect_tooling.cli.runtime_support.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.runtime_support.config import LOG_JSON_OPTION
from di_effect_tooling.cli.runtime_support.contracts.targets import TARGETS_FILE_OPTION
from di_effect_tooling.cli.runtime_support.entrypoint import typer
from di_effect_tooling.cli.runtime_support.entrypoint import typer_app_main
from di_effect_tooling.lint.text_suffixes import TEXT_SUFFIXES
from di_effect_tooling.repo.policy.checks.quality.bom import BOM_CACHE_ENABLE_ENV
from di_effect_tooling.repo.policy.checks.quality.bom import BOM_CACHE_PATH_ENV
from di_effect_tooling.repo.policy.checks.quality.bom import BOM_CACHE_VERSION
from di_effect_tooling.repo.policy.checks.quality.bom import BOM_DEFAULT_CACHE_PATH
from di_effect_tooling.repo.python.target_files import apply_scoped_target_strings
from di_effect_tooling.repo.runtime.arguments.namespace import require_runtime_namespace
from di_effect_tooling.repo.runtime.arguments.sequences import namespace_str_list
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Types and Constants
# ============================================================================

EXCLUDED_PARTS = set(DEFAULT_SKIP_PARTS)
CACHE_ENV = BOM_CACHE_ENABLE_ENV
CACHE_PATH_ENV = BOM_CACHE_PATH_ENV
CACHE_VERSION = BOM_CACHE_VERSION
DEFAULT_CACHE_PATH = Path(BOM_DEFAULT_CACHE_PATH)

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Fail on UTF-8 BOM markers and CRLF/CR line endings in governed text files.',
    add_completion=False,
)

PATHS_ARGUMENT = typer.Argument(None, help='Optional files or directories to scan.')


@app.command()
def run(
    ctx: typer.Context,
    paths: List[str] = PATHS_ARGUMENT,
    targets_file: Optional[Path] = TARGETS_FILE_OPTION,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Fail on UTF-8 BOM markers and CRLF/CR line endings in governed text files."""
    return run_local_prepared_command(
        locals(),
        post_prepare=apply_scoped_target_strings,
        runner=_run_bom_check,
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _run_bom_check(args: object) -> int:
    runtime_args = require_runtime_namespace(args)
    raw_paths = namespace_str_list(runtime_args, 'paths')
    root = repo_root()
    paths, cache_allowed = _prepare_scan(root, raw_paths)
    return run_fingerprint_check(
        title='BOM/line ending',
        root=root,
        cache_env=CACHE_ENV,
        cache_path_env=CACHE_PATH_ENV,
        default_path=DEFAULT_CACHE_PATH,
        cache_version=CACHE_VERSION,
        cache_key='bom',
        fingerprint_provider=lambda: _compute_fingerprint(paths),
        run_check=lambda _cache_state: _run_bom_scan(root, paths),
        value=cache_allowed,
        check_version=False,
    )


def _failure_report_sections(
    *,
    bom_paths: Iterable[Path],
    crlf_paths: Iterable[Path],
) -> List[dict]:
    bom_items = _render_path_list(bom_paths)
    crlf_items = _render_path_list(crlf_paths)
    sections = [
        section_payload(
            'Summary',
            rows=[
                ('Status', 'failed'),
                ('UTF-8 BOM files', len(bom_items)),
                ('CRLF/CR files', len(crlf_items)),
            ],
        )
    ]
    if bom_items:
        sections.append(section_payload('UTF-8 BOM files', bullets=bom_items))
    if crlf_items:
        sections.append(section_payload('CRLF/CR files', bullets=crlf_items))
    sections.append(
        section_payload(
            'Hint',
            bullets=['normalize text files to UTF-8 without BOM and LF line endings'],
        )
    )
    return sections


def _should_scan(path: Path) -> bool:
    return path.suffix.lower() in TEXT_SUFFIXES


def _iter_scan_paths(root: Path) -> Iterable[Path]:
    for path in iter_paths_by_glob(root, ['*'], skip_parts=EXCLUDED_PARTS):
        if not _should_scan(path):
            continue
        yield path


def _scan_file(path: Path) -> Tuple[bool, bool]:
    try:
        data = path.read_bytes()
    except OSError:
        return False, False
    return data.startswith(b'\xef\xbb\xbf'), b'\r' in data


def _compute_fingerprint(paths: Iterable[Path]) -> str:
    tokens = [f'version:{CACHE_VERSION}']
    for path in sorted(paths):
        token = path_stat_token(path)
        if token is None:
            continue
        tokens.append(token)
    return digest_tokens(tokens)


def _iter_paths_for_dir(path: Path) -> Iterable[Path]:
    for candidate in iter_paths_by_glob(path, ['*'], skip_parts=EXCLUDED_PARTS):
        if not _should_scan(candidate):
            continue
        yield candidate


def _resolve_scan_paths(  # noqa: C901 - path expansion handles multiple input forms
    root: Path, raw_paths: Iterable[str]
) -> List[Path]:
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
                resolved_path = resolve_fingerprint_path(entry)
                if resolved_path in seen:
                    continue
                seen.add(resolved_path)
                resolved.append(resolved_path)
            continue
        if not _should_scan(candidate):
            continue
        resolved_path = resolve_fingerprint_path(candidate)
        if resolved_path in seen:
            continue
        seen.add(resolved_path)
        resolved.append(resolved_path)
    return resolved


def _prepare_scan(root: Path, raw_paths: List[str]) -> Tuple[List[Path], bool]:
    if raw_paths:
        return _resolve_scan_paths(root, raw_paths), False
    return list(_iter_scan_paths(root)), True


def _scan_paths(root: Path, paths: Iterable[Path]) -> Tuple[List[Path], List[Path]]:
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
    return [path.as_posix() for path in paths]


def _run_bom_scan(root: Path, paths: Iterable[Path]) -> int:
    offenders, crlf_offenders = _scan_paths(root, paths)
    failed = bool(offenders or crlf_offenders)
    sections = (
        _failure_report_sections(
            bom_paths=offenders,
            crlf_paths=crlf_offenders,
        )
        if failed
        else ()
    )
    return emit_structured_check_outcome(
        'BOM/line ending',
        failed=failed,
        sections=sections,
        report_type='bom_line_endings',
    )


# ============================================================================
# Main
# ============================================================================

main = typer_app_main(app)
