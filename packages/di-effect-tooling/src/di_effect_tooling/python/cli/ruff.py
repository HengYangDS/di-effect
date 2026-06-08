"""Package-owned CLI surface for Ruff.

Responsibility: expose the canonical Ruff CLI surface and execute scoped lint/format runs.
Usage: invoke via `di-effect repo check quality ruff`.
Boundary: command execution plus scoped target normalization only.
"""

# ============================================================================
# Imports
# ============================================================================

import os
import sys
from collections.abc import Iterable
from functools import partial
from importlib.metadata import PackageNotFoundError
from importlib.metadata import version as package_version
from pathlib import Path
from typing import Annotated

from di_effect_tooling.cli.reporting.output import emit_line
from di_effect_tooling.cli.runtime.frameworks.cyclopts import cyclopts
from di_effect_tooling.cli.runtime.frameworks.cyclopts import cyclopts_app_main
from di_effect_tooling.cli.runtime.frameworks.cyclopts import run_cyclopts_prepared_command
from di_effect_tooling.process.modules import require_module
from di_effect_tooling.python.cli._dev_requirement_pins import DevRequirementPinError
from di_effect_tooling.python.cli._dev_requirement_pins import load_exact_dev_requirement_version
from di_effect_tooling.repo.paths.output import ensure_output_file
from di_effect_tooling.repo.paths.resolution import resolve_repo_path
from di_effect_tooling.repo.python.target_files import apply_scoped_target_paths
from di_effect_tooling.repo.python.target_files import merge_scoped_target_paths
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)
from di_effect_tooling.repo.runtime.paths.root import repo_root
from di_effect_tooling.workflow.execution.primitives.steps import run_labeled_command

# ============================================================================
# Types and Constants
# ============================================================================

_SUPPORTED_MODES = frozenset({'check', 'format'})
_SUPPORTED_OUTPUT_FORMATS = frozenset(
    {
        'azure',
        'concise',
        'full',
        'github',
        'gitlab',
        'grouped',
        'json',
        'json-lines',
        'junit',
        'pylint',
        'rdjson',
        'sarif',
    }
)
PUBLIC_COMMAND = build_command_plane_tool_text('repo.check.quality.ruff')
_TOOL_NAME = 'ruff'
_EXPLICIT_OPTIONS = {
    'check': ('--check',),
    'exit_zero': ('--exit-zero',),
    'extend_select': ('--extend-select',),
    'fix': ('--fix',),
    'force_exclude': ('--force-exclude',),
    'ignore': ('--ignore',),
    'no_cache': ('--no-cache',),
    'output_file': ('--output-file',),
    'output_format': ('--output-format',),
    'ruff_config': ('--ruff-config',),
    'ruff_config_override': ('--ruff-config-override',),
    'select': ('--select',),
    'targets_file': ('--targets-file',),
    'unsafe_fixes': ('--unsafe-fixes',),
}

# ============================================================================
# CLI
# ============================================================================

app = cyclopts.App(
    name=PUBLIC_COMMAND,
    help='Run Ruff with repo defaults.',
    help_formatter='plain',
    version_flags=[],
)


@app.default
def run_command(
    mode: Annotated[
        str,
        cyclopts.Parameter(
            name='MODE',
            help='Ruff mode to run (`check` or `format`).',
        ),
    ],
    /,
    *paths: Annotated[
        Path,
        cyclopts.Parameter(
            name='PATHS',
            help='Files or directories to lint/format.',
        ),
    ],
    check: Annotated[
        bool,
        cyclopts.Parameter(
            name='--check',
            negative=False,
            help='Pass `--check` when running `ruff format`.',
            show_default=False,
        ),
    ] = False,
    targets_file: Annotated[
        Path | None,
        cyclopts.Parameter(
            name='--targets-file',
            help='File containing newline-delimited target paths.',
            show_default=False,
        ),
    ] = None,
    output_format: Annotated[
        str | None,
        cyclopts.Parameter(
            name='--output-format',
            help='Ruff check output format for CI annotations or machine-readable reports.',
            show_default=False,
        ),
    ] = None,
    output_file: Annotated[
        Path | None,
        cyclopts.Parameter(
            name='--output-file',
            help='File path for Ruff check diagnostics, useful for CI artifacts.',
            show_default=False,
        ),
    ] = None,
    ruff_config: Annotated[
        str | None,
        cyclopts.Parameter(
            name='--ruff-config',
            help='Ruff TOML config path passed to the underlying Ruff process.',
            show_default=False,
        ),
    ] = None,
    ruff_config_override: Annotated[
        list[str] | None,
        cyclopts.Parameter(
            name='--ruff-config-override',
            help='Inline Ruff config override passed as an additional Ruff --config value.',
            show_default=False,
        ),
    ] = None,
    select: Annotated[
        list[str] | None,
        cyclopts.Parameter(
            name='--select',
            help='Ruff rule selectors for check mode; repeat or use comma-separated values.',
            show_default=False,
        ),
    ] = None,
    extend_select: Annotated[
        list[str] | None,
        cyclopts.Parameter(
            name='--extend-select',
            help='Additional Ruff rule selectors for check mode; repeat or use comma-separated values.',
            show_default=False,
        ),
    ] = None,
    ignore: Annotated[
        list[str] | None,
        cyclopts.Parameter(
            name='--ignore',
            help='Ruff rule selectors to ignore for check mode; repeat or use comma-separated values.',
            show_default=False,
        ),
    ] = None,
    exit_zero: Annotated[
        bool,
        cyclopts.Parameter(
            name='--exit-zero',
            negative=False,
            help='Return success from Ruff check even when diagnostics are found.',
            show_default=False,
        ),
    ] = False,
    fix: Annotated[
        bool,
        cyclopts.Parameter(
            name='--fix',
            negative=False,
            help='Apply Ruff fixes when running check mode.',
            show_default=False,
        ),
    ] = False,
    unsafe_fixes: Annotated[
        bool,
        cyclopts.Parameter(
            name='--unsafe-fixes',
            negative=False,
            help='Include Ruff fixes classified as unsafe when running check mode.',
            show_default=False,
        ),
    ] = False,
    no_cache: Annotated[
        bool,
        cyclopts.Parameter(
            name='--no-cache',
            negative=False,
            help='Disable Ruff cache reads for this invocation.',
            show_default=False,
        ),
    ] = False,
    force_exclude: Annotated[
        bool,
        cyclopts.Parameter(
            name='--force-exclude',
            negative=False,
            help='Respect configured excludes even for explicitly passed paths.',
            show_default=False,
        ),
    ] = False,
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
            help='TOML table path for config defaults.',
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
    """Run the command."""
    return run_cyclopts_prepared_command(
        locals(),
        explicit_options=_EXPLICIT_OPTIONS,
        runner=run,
        post_prepare=partial(
            apply_scoped_target_paths,
            merge_target_paths=merge_scoped_target_paths,
        ),
        ignore=('mode', 'paths'),
    )


# ============================================================================
# Public API
# ============================================================================


def run(args: object) -> int:
    """Execute one prepared Ruff payload."""
    if not require_module(
        'ruff',
        install_hint='ruff not installed; install dev requirements to enable',
    ):
        return 1

    mode = _normalize_mode(getattr(args, 'mode', ''))
    if mode is None:
        emit_line('Unsupported Ruff mode. Expected one of: check, format.')
        return 2

    option_error = _check_only_option_error(mode, args)
    if option_error is not None:
        emit_line(option_error)
        return 2
    try:
        output_format = _resolve_output_format(getattr(args, 'output_format', None))
    except ValueError as exc:
        emit_line(str(exc))
        return 2

    root = repo_root()
    _warn_if_ruff_version_mismatch(root)
    check = bool(getattr(args, 'check', False))
    no_cache = bool(getattr(args, 'no_cache', False))
    force_exclude = bool(getattr(args, 'force_exclude', False))
    ruff_config = _normalize_optional_token(getattr(args, 'ruff_config', None))
    ruff_config_override = _normalize_config_overrides(getattr(args, 'ruff_config_override', None))
    select = _normalize_rule_selectors(getattr(args, 'select', None))
    extend_select = _normalize_rule_selectors(getattr(args, 'extend_select', None))
    ignore = _normalize_rule_selectors(getattr(args, 'ignore', None))
    exit_zero = bool(getattr(args, 'exit_zero', False))
    fix = bool(getattr(args, 'fix', False))
    unsafe_fixes = bool(getattr(args, 'unsafe_fixes', False))
    output_file = _resolve_output_file(root, getattr(args, 'output_file', None))
    paths = list(getattr(args, 'paths', None) or [])
    return run_labeled_command(
        _label_for_mode(mode),
        _build_command(
            mode,
            paths,
            check=check,
            output_format=output_format,
            output_file=output_file,
            ruff_config=ruff_config,
            ruff_config_override=ruff_config_override,
            select=select,
            extend_select=extend_select,
            ignore=ignore,
            exit_zero=exit_zero,
            fix=fix,
            unsafe_fixes=unsafe_fixes,
            no_cache=no_cache,
            force_exclude=force_exclude,
        ),
        cwd=root,
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _normalize_mode(raw: object) -> str | None:
    if not isinstance(raw, str):
        return None
    token = raw.strip().lower()
    return token if token in _SUPPORTED_MODES else None


def _label_for_mode(mode: str) -> str:
    return f'Running ruff {mode}'


def _normalize_optional_token(raw: object) -> str | None:
    if raw is None:
        return None
    token = str(raw).strip()
    return token or None


def _normalize_config_overrides(raw: object) -> tuple[str, ...]:
    if raw is None:
        return ()
    raw_values = raw if isinstance(raw, (list, tuple)) else (raw,)
    overrides = []
    seen = set()
    for raw_value in raw_values:
        token = str(raw_value or '').strip()
        if token and token not in seen:
            overrides.append(token)
            seen.add(token)
    return tuple(overrides)


def _has_explicit_output_format(args: object) -> bool:
    raw = getattr(args, 'output_format', None)
    return isinstance(raw, str) and bool(raw.strip())


def _has_explicit_output_file(args: object) -> bool:
    return _normalize_optional_token(getattr(args, 'output_file', None)) is not None


def _has_rule_control_args(args: object) -> bool:
    return any(
        _normalize_rule_selectors(getattr(args, field, None))
        for field in ('select', 'extend_select', 'ignore')
    )


def _has_fix_control_args(args: object) -> bool:
    return bool(getattr(args, 'fix', False)) or bool(getattr(args, 'unsafe_fixes', False))


def _check_only_option_error(mode: str, args: object) -> str | None:
    if mode == 'check':
        return None
    if _has_explicit_output_format(args):
        return 'Ruff --output-format is only supported by the repository wrapper for check mode.'
    if _has_explicit_output_file(args):
        return 'Ruff --output-file is only supported by the repository wrapper for check mode.'
    if _has_rule_control_args(args):
        return 'Ruff rule selector options are only supported by the repository wrapper for check mode.'
    if bool(getattr(args, 'exit_zero', False)):
        return 'Ruff --exit-zero is only supported by the repository wrapper for check mode.'
    if _has_fix_control_args(args):
        return 'Ruff fix options are only supported by the repository wrapper for check mode.'
    return None


def _resolve_output_format(raw: object) -> str | None:
    if raw is None or (isinstance(raw, str) and not raw.strip()):
        return _ci_output_format()
    token = str(raw).strip().lower()
    if token in _SUPPORTED_OUTPUT_FORMATS:
        return token
    expected = ', '.join(sorted(_SUPPORTED_OUTPUT_FORMATS))
    raise ValueError(f'Unsupported Ruff output format: {token}. Expected one of: {expected}.')


def _ci_output_format() -> str | None:
    if _env_flag('GITHUB_ACTIONS'):
        return 'github'
    if _env_flag('GITLAB_CI'):
        return 'gitlab'
    return None


def _env_flag(name: str) -> bool:
    value = os.environ.get(name, '').strip().lower()
    return value in {'1', 'true', 'yes', 'on'}


def _warn_if_ruff_version_mismatch(root: Path) -> None:
    expected_version = _load_expected_ruff_version(root)
    installed_version = _installed_ruff_version()
    if installed_version is None:
        emit_line(
            f'ADVISORY: Ruff package metadata is unavailable for interpreter {sys.executable}; '
            f'expected version {expected_version} declared in pyproject.toml. '
            'Install/update the dev requirements environment.',
            file=sys.stderr,
        )
        return
    if installed_version == expected_version:
        return
    emit_line(
        f'ADVISORY: Ruff interpreter {sys.executable} reports {installed_version}; '
        f'expected version {expected_version} declared in pyproject.toml. '
        'Install/update the dev requirements environment.',
        file=sys.stderr,
    )


def _load_expected_ruff_version(root: Path) -> str:
    try:
        return load_exact_dev_requirement_version(root, _TOOL_NAME)
    except DevRequirementPinError as exc:
        emit_line(str(exc), file=sys.stderr)
        raise SystemExit(1) from exc


def _installed_ruff_version() -> str | None:
    try:
        return package_version(_TOOL_NAME).strip()
    except PackageNotFoundError:
        return None


def _resolve_output_file(root: Path, raw: object) -> Path | None:
    token = _normalize_optional_token(raw)
    if token is None:
        return None
    return ensure_output_file(resolve_repo_path(root, token))


def _normalize_rule_selectors(raw: object) -> tuple[str, ...]:
    if raw is None:
        return ()
    raw_values = raw if isinstance(raw, (list, tuple)) else (raw,)
    selectors: list[str] = []
    seen = set()
    for raw_value in raw_values:
        for token in str(raw_value or '').split(','):
            selector = token.strip().upper()
            if selector and selector not in seen:
                selectors.append(selector)
                seen.add(selector)
    return tuple(selectors)


def _build_command(
    mode: str,
    paths: Iterable[object],
    *,
    check: bool,
    output_format: str | None = None,
    output_file: Path | None = None,
    ruff_config: str | None = None,
    ruff_config_override: Iterable[str] = (),
    select: Iterable[str] = (),
    extend_select: Iterable[str] = (),
    ignore: Iterable[str] = (),
    exit_zero: bool = False,
    fix: bool = False,
    unsafe_fixes: bool = False,
    no_cache: bool = False,
    force_exclude: bool = False,
) -> list[str]:
    command = [sys.executable, '-m', 'ruff', mode]
    if ruff_config:
        command.extend(['--config', ruff_config])
    for override in ruff_config_override:
        command.extend(['--config', override])
    if no_cache:
        command.append('--no-cache')
    if force_exclude:
        command.append('--force-exclude')
    if mode == 'check':
        _append_check_options(
            command,
            output_format=output_format,
            output_file=output_file,
            select=select,
            extend_select=extend_select,
            ignore=ignore,
            exit_zero=exit_zero,
            fix=fix,
            unsafe_fixes=unsafe_fixes,
        )
    elif check:
        command.append('--check')
    command.extend(_path_tokens(paths))
    return command


def _append_check_options(
    command: list[str],
    *,
    output_format: str | None,
    output_file: Path | None,
    select: Iterable[str],
    extend_select: Iterable[str],
    ignore: Iterable[str],
    exit_zero: bool,
    fix: bool,
    unsafe_fixes: bool,
) -> None:
    command.extend(_rule_selector_args('--select', select))
    command.extend(_rule_selector_args('--extend-select', extend_select))
    command.extend(_rule_selector_args('--ignore', ignore))
    if exit_zero:
        command.append('--exit-zero')
    if fix:
        command.append('--fix')
    if unsafe_fixes:
        command.append('--unsafe-fixes')
    if output_format:
        command.extend(['--output-format', output_format])
    if output_file is not None:
        command.extend(['--output-file', str(output_file)])


def _rule_selector_args(option: str, selectors: Iterable[str]) -> list[str]:
    normalized = _normalize_rule_selectors(list(selectors))
    if not normalized:
        return []
    return [option, ','.join(normalized)]


def _path_tokens(paths: Iterable[object]) -> list[str]:
    tokens: list[str] = []
    for raw in paths:
        if isinstance(raw, Path):
            tokens.append(raw.as_posix())
            continue
        token = str(raw).strip()
        if token:
            tokens.append(token)
    return tokens


# ============================================================================
# Main
# ============================================================================

main = cyclopts_app_main(app)
