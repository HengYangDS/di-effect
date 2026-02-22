"""Shared typer import for repo scripts."""

# ============================================================================
# Imports
# ============================================================================

import click
import typer

from scripts._shared._cli import CLIError
from scripts._shared._cli import debug_enabled
from scripts._shared._cli import report_cli_error

# ============================================================================
# Exports
# ============================================================================

__all__ = ['run_app', 'typer']

# ============================================================================
# Public API
# ============================================================================


def run_app(app) -> int:
    try:
        result = app(standalone_mode=False)
        return 0 if result is None else result
    except CLIError as exc:
        return report_cli_error(exc.message, exit_code=exc.exit_code, hint=exc.hint)
    except click.ClickException as exc:
        exc.show()
        return exc.exit_code
    except click.exceptions.Exit as exc:
        return exc.exit_code
    except KeyboardInterrupt:
        return report_cli_error('Interrupted.', exit_code=130)
    except SystemExit as exc:
        if exc.code is None:
            return 0
        return exc.code if isinstance(exc.code, int) else 1
    except (AttributeError, KeyError, OSError, RuntimeError, TypeError, ValueError) as exc:
        if debug_enabled():
            raise
        return report_cli_error(str(exc))
