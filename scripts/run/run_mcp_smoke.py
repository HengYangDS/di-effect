#!/usr/bin/env python
"""Run MCP smoke with repo PYTHONPATH bootstrapped first."""

# ============================================================================
# Imports
# ============================================================================

import sys
from pathlib import Path
from typing import List
from typing import Optional
from typing import Sequence

from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.git.commands import git_changed_files
from di_effect_tooling.process.commands import build_module_command
from di_effect_tooling.process.commands import run_command
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.mcp_service_scope import normalize_changed_paths
from di_effect_tooling.repo.mcp_service_scope import resolve_required_services
from di_effect_tooling.repo.pythonpath import apply_pythonpath

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
_REQUIRED_SERVICES_FROM_DIFF_FLAG = '--required-services-from-diff'
_BASE_FLAG = '--base'
_HEAD_FLAG = '--head'

# ============================================================================
# Helpers
# ============================================================================


def _normalize_remainder(raw_args: Sequence[str]) -> List[str]:
    """Normalize CLI remainder forwarded to the MCP smoke command."""
    remainder = [str(token) for token in raw_args if str(token)]
    if remainder and remainder[0] == 'run':
        remainder = remainder[1:]
    if remainder and remainder[0] == '--':
        remainder = remainder[1:]
    return remainder


def _extract_diff_scope_options(
    remainder: Sequence[str],
) -> tuple:
    """Extract run_mcp_smoke wrapper options from forwarded remainder args."""
    forwarded: List[str] = []
    require_from_diff = False
    base: Optional[str] = None
    head: Optional[str] = None
    index = 0
    items = list(remainder)
    while index < len(items):
        token = str(items[index])
        if token == _REQUIRED_SERVICES_FROM_DIFF_FLAG:
            require_from_diff = True
            index += 1
            continue
        if token in (_BASE_FLAG, _HEAD_FLAG):
            if index + 1 >= len(items):
                message = '{0} requires a value'.format(token)
                raise ValueError(message)
            value = str(items[index + 1])
            if token == _BASE_FLAG:
                base = value
            else:
                head = value
            index += 2
            continue
        if token.startswith(_BASE_FLAG + '='):
            base = token.split('=', 1)[1]
            index += 1
            continue
        if token.startswith(_HEAD_FLAG + '='):
            head = token.split('=', 1)[1]
            index += 1
            continue
        forwarded.append(token)
        index += 1
    return forwarded, require_from_diff, base, head


def _has_explicit_servers(remainder: Sequence[str]) -> bool:
    """Return whether forwarded args already set explicit MCP servers."""
    return any(token == '--servers' or str(token).startswith('--servers=') for token in remainder)


def _resolve_required_servers_for_diff(
    *,
    base: Optional[str],
    head: Optional[str],
) -> Optional[List[str]]:
    """Resolve required MCP servers for the current diff scope."""
    changed = git_changed_files(
        SCRIPT_ROOT,
        str(base or '').strip() or None,
        str(head or '').strip() or None,
    )
    if changed is None:
        return None
    return resolve_required_services(normalize_changed_paths(changed))


def _append_servers(remainder: Sequence[str], servers: Sequence[str]) -> List[str]:
    """Append one canonical --servers argument to the forwarded remainder args."""
    return [*remainder, '--servers', ','.join(str(item) for item in servers)]


def _build_command(remainder: Sequence[str]) -> List[str]:
    """Build the canonical MCP smoke command."""
    return build_module_command('di_effect_tooling.mcp', 'smoke', *remainder)


def _run(raw_args: Sequence[str]) -> int:
    """Execute the MCP smoke command with repo PYTHONPATH applied."""
    remainder = _normalize_remainder(raw_args)
    try:
        remainder, require_from_diff, base, head = _extract_diff_scope_options(remainder)
    except ValueError as exc:
        emit_line('MCP smoke error: {0}.'.format(exc))
        return 2
    if require_from_diff:
        if _has_explicit_servers(remainder):
            emit_line(
                'MCP smoke error: cannot combine --required-services-from-diff with --servers.'
            )
            return 2
        servers = _resolve_required_servers_for_diff(base=base, head=head)
        if servers is None:
            emit_line(
                'MCP smoke error: unable to resolve changed files from git for diff-scoped services.'
            )
            return 2
        if not servers:
            emit_line('MCP smoke skipped: no MCP-sensitive service changes.')
            return 0
        emit_line('MCP smoke diff scope: required services: {0}.'.format(', '.join(servers)))
        remainder = _append_servers(remainder, servers)
    env = apply_pythonpath(root=SCRIPT_ROOT)
    result = run_command(
        _build_command(remainder),
        cwd=SCRIPT_ROOT,
        env=env,
        check=False,
    )
    return int(result.returncode)


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """Module entrypoint."""
    return _run(sys.argv[1:])


if __name__ == '__main__':
    raise SystemExit(main())
