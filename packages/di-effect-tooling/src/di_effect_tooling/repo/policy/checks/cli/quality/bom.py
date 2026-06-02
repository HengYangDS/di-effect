"""BOM and line-ending CLI.

Responsibility: fail when governed repository text files contain UTF-8 BOM or CRLF/CR endings.
Usage: invoke via `di-effect repo check quality bom`.
Boundary: scan planning, cache handling, and reporting only; policy defaults stay package-owned.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Iterable
from pathlib import Path
from typing import Annotated

from di_effect_core.runtime.fingerprints.content import digest_tokens
from di_effect_core.runtime.fingerprints.filesystem_content import path_content_token
from di_effect_core.runtime.fingerprints.filesystem_paths import resolve_fingerprint_path
from di_effect_stdlib.io.path_scan import DEFAULT_SKIP_PARTS
from di_effect_stdlib.io.path_scan import iter_paths_by_glob
from di_effect_tooling.cli.reporting.checks.report import emit_structured_check_outcome
from di_effect_tooling.cli.reporting.checks.result.cache import run_fingerprint_check
from di_effect_tooling.cli.reporting.presentation import section_payload
from di_effect_tooling.cli.runtime_support.frameworks.cyclopts import cyclopts
from di_effect_tooling.cli.runtime_support.frameworks.cyclopts import cyclopts_app_main
from di_effect_tooling.cli.runtime_support.frameworks.cyclopts import prepare_cyclopts_callback_args
from di_effect_tooling.lint.text_suffixes import TEXT_SUFFIXES
from di_effect_tooling.repo.policy.checks.quality.bom import BOM_CACHE_ENABLE_ENV
from di_effect_tooling.repo.policy.checks.quality.bom import BOM_CACHE_PATH_ENV
from di_effect_tooling.repo.policy.checks.quality.bom import BOM_CACHE_VERSION
from di_effect_tooling.repo.policy.checks.quality.bom import BOM_DEFAULT_CACHE_PATH
from di_effect_tooling.repo.python.target_files import apply_scoped_target_strings
from di_effect_tooling.repo.runtime.arguments.namespace import require_runtime_namespace
from di_effect_tooling.repo.runtime.arguments.sequences import namespace_str_list
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Types and Constants
# ============================================================================

EXCLUDED_PARTS = set(DEFAULT_SKIP_PARTS)
CACHE_ENV = BOM_CACHE_ENABLE_ENV
CACHE_PATH_ENV = BOM_CACHE_PATH_ENV
CACHE_VERSION = BOM_CACHE_VERSION
DEFAULT_CACHE_PATH = Path(BOM_DEFAULT_CACHE_PATH)
PUBLIC_COMMAND = build_command_plane_tool_text('repo.check.quality.bom')
_EXPLICIT_OPTIONS = {
    'targets_file': ('--targets-file',),
}

# ============================================================================
# CLI
# ============================================================================

app = cyclopts.App(
    name=PUBLIC_COMMAND,
    help='Fail on UTF-8 BOM markers and CRLF/CR line endings in governed text files.',
    help_formatter='plain',
    version_flags=[],
)


@app.default
def run_command(
    paths: Annotated[
        tuple[str, ...],
        cyclopts.Parameter(
            name='*',
            help='Optional files or directories to scan.',
            show_default=False,
        ),
    ] = (),
    *,
    targets_file: Annotated[
        Path | None,
        cyclopts.Parameter(
            name='--targets-file',
            help='Read additional scoped targets from a newline-delimited file.',
            show_default=False,
        ),
    ] = None,
    config_path: Annotated[
        str | None,
        cyclopts.Parameter(
            name='--config',
            help='Config file path (prefer TOML; JSON only for tool-native machine mappings).',
            show_default=False,
        ),
    ] = None,
    config_section: Annotated[
        str | None,
        cyclopts.Parameter(
            name='--config-section',
            help='Config section path (TOML tables; JSON key path only for compatibility).',
            show_default=False,
        ),
    ] = None,
    log_json: Annotated[
        bool,
        cyclopts.Parameter(
            name='--log-json',
            negative=False,
            help='Emit JSON logs.',
            show_default=False,
        ),
    ] = False,
) -> int:
    """Fail on UTF-8 BOM markers and CRLF/CR line endings in governed text files."""
    raw_paths = tuple(paths)
    args = prepare_cyclopts_callback_args(locals(), explicit_options=_EXPLICIT_OPTIONS)
    if raw_paths:
        args.paths = raw_paths
    return run(apply_scoped_target_strings(args))


# ============================================================================
# Public API
# ============================================================================


def run(args: object) -> int:
    """Run the BOM and line-ending check from a prepared namespace."""
    return _run_bom_check(args)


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
        fingerprint_provider=lambda: _compute_fingerprint(root, paths),
        run_check=lambda _cache_state: _run_bom_scan(root, paths),
        value=cache_allowed,
        check_version=False,
    )


def _failure_report_sections(
    *,
    bom_paths: Iterable[Path],
    crlf_paths: Iterable[Path],
) -> list[dict]:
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


def _scan_file(path: Path) -> tuple[bool, bool]:
    try:
        data = path.read_bytes()
    except OSError:
        return False, False
    return data.startswith(b'\xef\xbb\xbf'), b'\r' in data


def _compute_fingerprint(root: Path, paths: Iterable[Path]) -> str:
    tokens = [f'version:{CACHE_VERSION}']
    for path in sorted(paths):
        token = path_content_token(path, root=root)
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
) -> list[Path]:
    resolved: list[Path] = []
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


def _prepare_scan(root: Path, raw_paths: list[str]) -> tuple[list[Path], bool]:
    if raw_paths:
        return _resolve_scan_paths(root, raw_paths), False
    return list(_iter_scan_paths(root)), True


def _scan_paths(root: Path, paths: Iterable[Path]) -> tuple[list[Path], list[Path]]:
    offenders: list[Path] = []
    crlf_offenders: list[Path] = []
    for path in paths:
        has_bom, has_crlf = _scan_file(path)
        if has_bom:
            offenders.append(path.relative_to(root))
        if has_crlf:
            crlf_offenders.append(path.relative_to(root))
    return offenders, crlf_offenders


def _render_path_list(paths: Iterable[Path]) -> list[str]:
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

main = cyclopts_app_main(app)
