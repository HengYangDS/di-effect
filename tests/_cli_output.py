"""Shared helpers for assertions against rendered CLI output."""

# ============================================================================
# Imports
# ============================================================================

import re
from collections.abc import Mapping
from collections.abc import Sequence
from typing import Protocol

# ============================================================================
# Test Data
# ============================================================================

ANSI_ESCAPE_RE = re.compile(r"\x1b\[[0-9;?]*[ -/]*[@-~]")
SOFT_WRAP_RE = re.compile(r"(?<=\S)\n[ \t]*(?=\S)")
STABLE_TERMINAL_WIDTH = 240

# ============================================================================
# Public API
# ============================================================================


class CliRunnerProtocol[AppT, ResultT](Protocol):
    """Native runner contract preserving its own app and result identities."""

    def invoke(
        self,
        app: AppT,
        args: str | Sequence[str] | None,
        /,
        *,
        env: Mapping[str, str | None],
        terminal_width: int,
    ) -> ResultT:
        """Invoke the native CLI with explicit terminal settings."""


def plain_output(text: str) -> str:
    """Strip ANSI escape sequences from command output."""
    return ANSI_ESCAPE_RE.sub("", text)


def unwrapped_plain_output(text: str) -> str:
    """Strip ANSI sequences and collapse terminal soft wraps inside tokens."""
    return SOFT_WRAP_RE.sub("", plain_output(text))


def invoke_with_stable_terminal[AppT, ResultT](
    runner: CliRunnerProtocol[AppT, ResultT],
    cli: AppT,
    args: str | Sequence[str] | None,
    *,
    env: Mapping[str, str | None] | None = None,
    terminal_width: int = STABLE_TERMINAL_WIDTH,
) -> ResultT:
    """Invoke a CLI with a deterministic width for rendered help and panels."""
    selected_env = dict(env or {})
    selected_env.setdefault("COLUMNS", str(terminal_width))
    return runner.invoke(cli, args, env=selected_env, terminal_width=terminal_width)
