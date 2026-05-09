"""Shared CLI lifecycle helpers for repository issue checks.

Responsibility: parse small check command argument contracts and emit standard lifecycle reports.
Usage: import from check command modules that need reusable no-arg, parsed, changed-scope, or snapshot runners.
Boundary: command argument handling and report emission only; issue collection stays with check owners.
"""

# ============================================================================
# Imports
# ============================================================================

import sys
from pathlib import Path
from typing import Any
from typing import Callable
from typing import Mapping
from typing import Optional
from typing import Sequence
from typing import Tuple

from di_effect_tooling.cli.reporting.checks.report import emit_check_error
from di_effect_tooling.cli.reporting.checks.report import emit_check_failure_report
from di_effect_tooling.cli.reporting.checks.report import emit_check_success
from di_effect_tooling.cli.reporting.checks.report import emit_check_usage
from di_effect_tooling.cli.reporting.checks.result.cache import run_fingerprint_check
from di_effect_tooling.cli.runtime_support.parsing.arguments import parse_changed_scope_cli_args
from di_effect_tooling.cli.runtime_support.parsing.changed_scope import ChangedScopeCliArgs
from di_effect_tooling.repo.python.target_files import merge_scoped_target_strings

# ============================================================================
# Types and Constants
# ============================================================================

_TARGETS_FILE_OPTION = '--targets-file'
_TARGETS_FILE_APPEND_OPTIONS = {_TARGETS_FILE_OPTION: 'targets_files'}

# ============================================================================
# Public API
# ============================================================================


def expand_targets_file_args(tokens: Sequence[str]) -> Tuple[Tuple[str, ...], Optional[str]]:
    """Expand shared ``--targets-file`` tokens into positional target arguments."""
    expanded = []
    target_files = []
    index = 0
    while index < len(tokens):
        token = str(tokens[index])
        if token == _TARGETS_FILE_OPTION:
            if index + 1 >= len(tokens):
                return tuple(expanded), f'missing value for option: {_TARGETS_FILE_OPTION}'
            target_files.append(Path(str(tokens[index + 1])))
            index += 2
            continue
        expanded.append(token)
        index += 1
    merged = tuple(expanded)
    for target_file in target_files:
        merged = tuple(merge_scoped_target_strings(merged, targets_file=target_file))
    return merged, None


def handle_no_arg_check_cli(
    title: str,
    *,
    argv: Optional[Sequence[str]] = None,
    usage: Optional[str] = None,
    description: Optional[str] = None,
    allow_positional_args: bool = False,
) -> Optional[int]:
    """Handle help and reject unexpected arguments for no-argument check CLIs."""
    tokens = list(() if argv is None else argv)
    if not tokens:
        return None
    if any(token in {'-h', '--help'} for token in tokens):
        if usage is None:
            return None
        emit_check_usage(
            title,
            usage=usage,
            description=description,
        )
        return 0
    unsupported = [token for token in tokens if token.startswith('-')]
    if unsupported:
        emit_check_error(
            title,
            reason='unsupported option(s): {}'.format(' '.join(sorted(set(unsupported)))),
        )
        return 2
    if allow_positional_args:
        return None
    emit_check_error(
        title,
        reason='unexpected argument(s): {}'.format(' '.join(tokens)),
    )
    return 2


def run_no_arg_check_cli(
    title: str,
    argv: Optional[Sequence[str]],
    *,
    usage: str,
    description: str,
    run_check: Callable[[], int],
    allow_positional_args: bool = False,
    error_exit_code: int = 2,
) -> int:
    """Run one no-option check with standard help, argument, and error handling."""
    cli_exit_code = handle_no_arg_check_cli(
        title,
        argv=argv,
        usage=usage,
        description=description,
        allow_positional_args=allow_positional_args,
    )
    if cli_exit_code is not None:
        return cli_exit_code
    try:
        return run_check()
    except SystemExit as exc:
        emit_check_error(title, reason=str(exc).strip() or 'invalid arguments')
        return error_exit_code
    except (OSError, TypeError, ValueError, RuntimeError) as exc:
        emit_check_error(title, reason=str(exc))
        return error_exit_code


def run_positional_check_cli(
    title: str,
    argv: Optional[Sequence[str]],
    *,
    usage: str,
    description: str,
    run_check: Callable[[Tuple[str, ...]], int],
    error_exit_code: int = 2,
) -> int:
    """Run one no-option check that accepts positional target arguments."""
    tokens = tuple(str(token) for token in (() if argv is None else argv))
    tokens, targets_file_error = expand_targets_file_args(tokens)
    if targets_file_error is not None:
        emit_check_error(title, reason=targets_file_error)
        return error_exit_code
    cli_exit_code = handle_no_arg_check_cli(
        title,
        argv=tokens,
        usage=usage,
        description=description,
        allow_positional_args=True,
    )
    if cli_exit_code is not None:
        return cli_exit_code
    try:
        return run_check(tokens)
    except SystemExit as exc:
        emit_check_error(title, reason=str(exc).strip() or 'invalid arguments')
        return error_exit_code
    except (OSError, TypeError, ValueError, RuntimeError) as exc:
        emit_check_error(title, reason=str(exc))
        return error_exit_code


def run_parsed_check_cli(
    title: str,
    argv: Optional[Sequence[str]],
    *,
    usage: str,
    description: str,
    parse_args: Callable[[Sequence[str]], object],
    run_check: Callable[[Any], int],
    help_tokens: Sequence[str] = ('-h', '--help'),
    error_exit_code: int = 2,
) -> int:
    """Parse and run one custom check with standard help, parse-error, and exception handling."""
    tokens = list(sys.argv[1:] if argv is None else argv)
    if any(token in set(help_tokens) for token in tokens):
        emit_check_usage(title, usage=usage, description=description)
        return 0
    try:
        parsed = parse_args(tokens)
        if isinstance(parsed, str):
            emit_check_error(title, reason=parsed)
            return error_exit_code
        error = getattr(parsed, 'error', None)
        if error is not None:
            emit_check_error(title, reason=str(error))
            return error_exit_code
        return run_check(parsed)
    except SystemExit as exc:
        emit_check_error(title, reason=str(exc).strip() or 'invalid arguments')
        return error_exit_code
    except (OSError, TypeError, ValueError, RuntimeError) as exc:
        emit_check_error(title, reason=str(exc))
        return error_exit_code


def run_changed_scope_check_cli(
    title: str,
    argv: Optional[Sequence[str]],
    *,
    usage: str,
    description: str,
    run_check: Callable[[ChangedScopeCliArgs], int],
    parse_args: Optional[Callable[[Sequence[str]], ChangedScopeCliArgs]] = None,
    flag_options: Optional[Mapping[str, Tuple[str, object]]] = None,
    value_options: Optional[Mapping[str, str]] = None,
    append_value_options: Optional[Mapping[str, str]] = None,
    defaults: Optional[Mapping[str, object]] = None,
    missing_value_message: str = 'missing value for option: {option}',
    unsupported_option_message: str = 'unsupported option: {option}',
    unexpected_argument_message: str = 'unexpected argument: {argument}',
    error_exit_code: int = 2,
) -> int:
    """Parse and run one changed-scope check with standard help/error handling."""
    tokens = list(sys.argv[1:] if argv is None else argv)
    try:
        append_options = dict(_TARGETS_FILE_APPEND_OPTIONS)
        append_options.update(append_value_options or {})
        parsed = (
            parse_args(tokens)
            if parse_args is not None
            else parse_changed_scope_cli_args(
                tokens,
                flag_options=flag_options,
                value_options=value_options,
                append_value_options=append_options,
                defaults=defaults,
                missing_value_message=missing_value_message,
                unsupported_option_message=unsupported_option_message,
                unexpected_argument_message=unexpected_argument_message,
            )
        )
        if bool(getattr(parsed, 'help_requested', False)):
            emit_check_usage(title, usage=usage, description=description)
            return 0
        error = getattr(parsed, 'error', None)
        if error is not None:
            emit_check_error(title, reason=str(error))
            return error_exit_code
        parsed = _expand_changed_scope_targets(parsed)
        return run_check(parsed)
    except SystemExit as exc:
        emit_check_error(title, reason=str(exc).strip() or 'invalid arguments')
        return error_exit_code
    except (OSError, TypeError, ValueError, RuntimeError) as exc:
        emit_check_error(title, reason=str(exc))
        return error_exit_code


def changed_scope_check_main(
    title: str,
    *,
    usage: str,
    description: str,
    run_check: Callable[[ChangedScopeCliArgs], int],
    parse_args: Optional[Callable[[Sequence[str]], ChangedScopeCliArgs]] = None,
    flag_options: Optional[Mapping[str, Tuple[str, object]]] = None,
    value_options: Optional[Mapping[str, str]] = None,
    append_value_options: Optional[Mapping[str, str]] = None,
    defaults: Optional[Mapping[str, object]] = None,
    missing_value_message: str = 'missing value for option: {option}',
    unsupported_option_message: str = 'unsupported option: {option}',
    unexpected_argument_message: str = 'unexpected argument: {argument}',
    error_exit_code: int = 2,
) -> Callable[[Optional[Sequence[str]]], int]:
    """Return a standard ``main(argv=None)`` callable for one changed-scope check."""

    def main(argv: Optional[Sequence[str]] = None) -> int:
        """CLI entrypoint."""
        return run_changed_scope_check_cli(
            title,
            argv,
            usage=usage,
            description=description,
            run_check=run_check,
            parse_args=parse_args,
            flag_options=flag_options,
            value_options=value_options,
            append_value_options=append_value_options,
            defaults=defaults,
            missing_value_message=missing_value_message,
            unsupported_option_message=unsupported_option_message,
            unexpected_argument_message=unexpected_argument_message,
            error_exit_code=error_exit_code,
        )

    return main


def run_snapshot_issue_check_cli(
    title: str,
    argv: Optional[Sequence[str]],
    *,
    usage: str,
    description: str,
    parse_args: Callable[[Sequence[str]], object],
    collect_snapshot: Callable[[Any], object],
    collect_issues: Callable[[Any, Any], Sequence[str]],
    render_success_detail: Callable[[Any, Any], Optional[str]],
    rows_provider: Callable[[Any, Any], Sequence[Tuple[str, object]]],
    hint: Optional[str] = None,
    root: Optional[Path] = None,
    cache_env: Optional[str] = None,
    cache_path_env: Optional[str] = None,
    default_path: Optional[Path] = None,
    cache_version: Optional[int] = None,
    cache_key: Optional[str] = None,
    fingerprint_provider: Optional[Callable[[Any], Optional[str]]] = None,
    error_exit_code: int = 2,
) -> int:
    """Parse and emit one snapshot-backed issue check with standard lifecycle."""
    tokens = list(sys.argv[1:] if argv is None else argv)
    if any(token in {'-h', '--help'} for token in tokens):
        emit_check_usage(title, usage=usage, description=description)
        return 0
    parsed = parse_args(tokens)
    if isinstance(parsed, str):
        emit_check_error(title, reason=parsed)
        return error_exit_code

    def _run_check(_cache_state: object) -> int:
        return _emit_snapshot_issue_check(
            title,
            parsed,
            collect_snapshot=collect_snapshot,
            collect_issues=collect_issues,
            rows_provider=rows_provider,
            render_success_detail=render_success_detail,
            hint=hint,
            error_exit_code=error_exit_code,
        )

    if cache_env is None:
        return _run_check(None)
    if (
        root is None
        or cache_path_env is None
        or default_path is None
        or cache_version is None
        or cache_key is None
        or fingerprint_provider is None
    ):
        emit_check_error(title, reason='snapshot cache contract is incomplete')
        return error_exit_code

    return run_fingerprint_check(
        title=title,
        root=root,
        cache_env=cache_env,
        cache_path_env=cache_path_env,
        default_path=default_path,
        cache_version=cache_version,
        cache_key=cache_key,
        fingerprint_provider=lambda: fingerprint_provider(parsed),
        run_check=_run_check,
    )


def _expand_changed_scope_targets(args: ChangedScopeCliArgs) -> ChangedScopeCliArgs:
    target_files = _value_sequence(args.values.get('targets_files'))
    if not target_files:
        return args
    paths = tuple(args.paths)
    for raw in target_files:
        paths = tuple(merge_scoped_target_strings(paths, targets_file=Path(str(raw))))
    return ChangedScopeCliArgs(
        values=dict(args.values),
        changed_only=args.changed_only,
        base=args.base,
        head=args.head,
        paths=paths,
        help_requested=args.help_requested,
        error=args.error,
    )


def _value_sequence(value: object) -> Tuple[object, ...]:
    if value is None:
        return ()
    if isinstance(value, tuple):
        return value
    if isinstance(value, list):
        return tuple(value)
    return (value,)


def _emit_snapshot_issue_check(
    title: str,
    parsed: object,
    *,
    collect_snapshot: Callable[[Any], object],
    collect_issues: Callable[[Any, Any], Sequence[str]],
    rows_provider: Callable[[Any, Any], Sequence[Tuple[str, object]]],
    render_success_detail: Callable[[Any, Any], Optional[str]],
    hint: Optional[str],
    error_exit_code: int,
) -> int:
    try:
        snapshot = collect_snapshot(parsed)
    except (OSError, TypeError, ValueError, RuntimeError) as exc:
        emit_check_error(title, reason=str(exc))
        return error_exit_code
    issues = tuple(collect_issues(snapshot, parsed))
    if issues:
        emit_check_failure_report(
            title,
            rows=rows_provider(snapshot, parsed),
            issues=issues,
            hint=hint,
        )
        return 1
    emit_check_success(title, detail=render_success_detail(snapshot, parsed))
    return 0
