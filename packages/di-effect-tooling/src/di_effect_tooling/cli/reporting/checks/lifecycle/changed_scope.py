"""Changed-scope check CLI lifecycle helpers.

Responsibility: parse changed-scope check arguments and emit standard lifecycle reports.
Usage: import from check command modules that accept ``--changed-only`` or scoped paths.
Boundary: changed-scope command handling only; check-specific issue collection stays with callers.
"""

# ============================================================================
# Imports
# ============================================================================

import sys
from pathlib import Path
from typing import Callable
from typing import Mapping
from typing import Optional
from typing import Sequence
from typing import Tuple

from di_effect_tooling.cli.reporting.checks.lifecycle.targets import TARGETS_FILE_APPEND_OPTIONS
from di_effect_tooling.cli.reporting.checks.report import emit_check_error
from di_effect_tooling.cli.reporting.checks.report import emit_check_usage
from di_effect_tooling.cli.runtime_support.parsing.arguments import parse_changed_scope_cli_args
from di_effect_tooling.cli.runtime_support.parsing.changed_scope import ChangedScopeCliArgs
from di_effect_tooling.repo.python.target_files import merge_scoped_target_strings

# ============================================================================
# Public API
# ============================================================================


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
    allow_positionals: bool = True,
    missing_value_message: str = 'missing value for option: {option}',
    unsupported_option_message: str = 'unsupported option: {option}',
    unexpected_argument_message: str = 'unexpected argument: {argument}',
    error_exit_code: int = 2,
) -> int:
    """Parse and run one changed-scope check with standard help/error handling."""
    tokens = list(sys.argv[1:] if argv is None else argv)
    try:
        append_options = dict(TARGETS_FILE_APPEND_OPTIONS)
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
                allow_positionals=allow_positionals,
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
        return run_check(_expand_changed_scope_targets(parsed))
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
    allow_positionals: bool = True,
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
            allow_positionals=allow_positionals,
            missing_value_message=missing_value_message,
            unsupported_option_message=unsupported_option_message,
            unexpected_argument_message=unexpected_argument_message,
            error_exit_code=error_exit_code,
        )

    return main


# ============================================================================
# Private Helpers
# ============================================================================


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
