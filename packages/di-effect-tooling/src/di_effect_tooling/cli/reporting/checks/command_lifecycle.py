"""Shared CLI lifecycle helpers for repository issue checks.

Responsibility: parse small check command argument contracts and emit standard lifecycle reports.
Usage: import from check command modules that need reusable no-arg, positional, or parsed runners.
Boundary: command argument handling and report emission only; issue collection stays with check owners.
"""

# ============================================================================
# Imports
# ============================================================================

import sys
from typing import Any
from typing import Callable
from typing import Optional
from typing import Sequence
from typing import Tuple

from di_effect_tooling.cli.reporting.checks.lifecycle.targets import expand_targets_file_args
from di_effect_tooling.cli.reporting.checks.report import emit_check_error
from di_effect_tooling.cli.reporting.checks.report import emit_check_usage
from di_effect_tooling.repo.runtime.arguments.namespace import RuntimeNamespace

# ============================================================================
# Public API
# ============================================================================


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


def parse_flag_check_args(
    argv: Sequence[str],
    *,
    flag: str,
    attr: str,
) -> object:
    """Parse one boolean flag for a standard parsed check."""
    unsupported = tuple(arg for arg in argv if arg != flag)
    if unsupported:
        return 'unsupported argument(s): {}'.format(' '.join(unsupported))
    return RuntimeNamespace(**{attr: flag in argv})


def parsed_check_main(
    title: str,
    *,
    usage: str,
    description: str,
    parse_args: Callable[[Sequence[str]], object],
    run_check: Callable[[Any], int],
    help_tokens: Sequence[str] = ('-h', '--help'),
    error_exit_code: int = 2,
) -> Callable[[Optional[Sequence[str]]], int]:
    """Return a standard ``main(argv=None)`` callable for one parsed check."""

    def main(argv: Optional[Sequence[str]] = None) -> int:
        """CLI entrypoint."""
        return run_parsed_check_cli(
            title,
            argv,
            usage=usage,
            description=description,
            parse_args=parse_args,
            run_check=run_check,
            help_tokens=help_tokens,
            error_exit_code=error_exit_code,
        )

    return main
