"""Shared helpers for assertions against rendered CLI output."""

# ============================================================================
# Imports
# ============================================================================

import re
from typing import Mapping

from click.testing import Result
from typing_extensions import Protocol

# ============================================================================
# Test Data
# ============================================================================

ANSI_ESCAPE_RE = re.compile(r'\x1b\[[0-9;?]*[ -/]*[@-~]')
SOFT_WRAP_RE = re.compile(r'(?<=\S)\n[ \t]*(?=\S)')
STABLE_TERMINAL_WIDTH = 240


class CliRunnerProtocol(Protocol):
    """Runner protocol for the subset used by CLI output assertions."""

    def invoke(self, cli: object, args: object, **kwargs: object) -> Result:
        """Invoke one CLI command."""


# ============================================================================
# Public API
# ============================================================================


def plain_output(text: str) -> str:
    """Strip ANSI escape sequences from command output."""
    return ANSI_ESCAPE_RE.sub('', text)


def unwrapped_plain_output(text: str) -> str:
    """Strip ANSI sequences and collapse terminal soft wraps inside tokens."""
    return SOFT_WRAP_RE.sub('', plain_output(text))


def invoke_with_stable_terminal(
    runner: CliRunnerProtocol,
    cli: object,
    args: object,
    **kwargs: object,
) -> Result:
    """Invoke a CLI with a deterministic width for rendered help and panels."""
    raw_env = kwargs.pop('env', None)
    env = dict(raw_env) if isinstance(raw_env, Mapping) else {}
    env.setdefault('COLUMNS', str(STABLE_TERMINAL_WIDTH))
    kwargs['env'] = env
    kwargs.setdefault('terminal_width', STABLE_TERMINAL_WIDTH)
    return runner.invoke(cli, args, **kwargs)
