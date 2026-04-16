#!/usr/bin/env python
"""Run MCP smoke with repo PYTHONPATH bootstrapped first.

This wrapper accepts repository-specific diff-scoping flags and resolves them to the
generic ``--servers`` option understood by ``di_effect_tooling.mcp smoke``.
"""

# ============================================================================
# Imports
# ============================================================================

import sys
from pathlib import Path
from typing import List
from typing import Optional
from typing import Sequence
from typing import cast

from di_effect_tooling.git.commands import git_changed_files
from di_effect_tooling.process.commands import build_module_command
from di_effect_tooling.process.commands import run_command
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.mcp_service_scope import normalize_changed_paths
from di_effect_tooling.repo.mcp_service_scope import resolve_configured_required_services
from di_effect_tooling.repo.pythonpath import apply_pythonpath

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = cast(Path, bootstrap_script(Path(__file__)))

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


def _split_csv(raw: Optional[str]) -> List[str]:
    """Split one optional comma-separated option value into normalized tokens."""
    if not raw:
        return []
    return [token.strip() for token in str(raw).split(',') if token.strip()]


def _merge_servers(*groups: Sequence[str]) -> List[str]:
    """Merge server-name groups while preserving first-seen order."""
    merged: List[str] = []
    seen = set()
    for group in groups:
        for item in group:
            name = str(item).strip()
            if not name or name in seen:
                continue
            seen.add(name)
            merged.append(name)
    return merged


def _extract_option_value(tokens: Sequence[str], index: int) -> Optional[str]:
    """Return the value attached to one ``--flag`` token.

    Supports ``--flag=value`` and ``--flag value`` forms.
    """
    token = str(tokens[index])
    if '=' in token:
        return token.split('=', 1)[1]
    if index + 1 >= len(tokens):
        return None
    return str(tokens[index + 1])


def _remove_repo_specific_args(raw_args: Sequence[str]) -> List[str]:
    """Strip repo-local flags before forwarding to the generic MCP CLI."""
    filtered: List[str] = []
    index = 0
    while index < len(raw_args):
        token = str(raw_args[index])
        if token == '--required-services-from-diff':
            index += 1
            continue
        if token in {'--base', '--head'}:
            index += 2
            continue
        if token.startswith(('--base=', '--head=')):
            index += 1
            continue
        if token == '--servers':
            index += 2
            continue
        if token.startswith('--servers='):
            index += 1
            continue
        filtered.append(token)
        index += 1
    return filtered


def _resolve_repo_root_arg(raw_args: Sequence[str]) -> Path:
    """Resolve the repo root override from wrapper args when provided."""
    index = 0
    while index < len(raw_args):
        token = str(raw_args[index])
        if token == '--repo-root':
            value = _extract_option_value(raw_args, index)
            if value:
                return Path(value).resolve()
            break
        if token.startswith('--repo-root='):
            value = token.split('=', 1)[1].strip()
            if value:
                return Path(value).resolve()
            break
        index += 1
    return SCRIPT_ROOT


def _resolve_explicit_servers(raw_args: Sequence[str]) -> List[str]:
    """Extract explicit ``--servers`` names from wrapper args."""
    index = 0
    while index < len(raw_args):
        token = str(raw_args[index])
        if token == '--servers':
            return _split_csv(_extract_option_value(raw_args, index))
        if token.startswith('--servers='):
            return _split_csv(token.split('=', 1)[1])
        index += 1
    return []


def _resolve_diff_services(raw_args: Sequence[str], *, root: Path) -> List[str]:
    """Resolve required server names from changed repository paths."""
    required_from_diff = '--required-services-from-diff' in {str(arg) for arg in raw_args}
    if not required_from_diff:
        return []

    base = None
    head = None
    index = 0
    while index < len(raw_args):
        token = str(raw_args[index])
        if token == '--base':
            base = _extract_option_value(raw_args, index)
            index += 2
            continue
        if token.startswith('--base='):
            base = token.split('=', 1)[1].strip() or None
            index += 1
            continue
        if token == '--head':
            head = _extract_option_value(raw_args, index)
            index += 2
            continue
        if token.startswith('--head='):
            head = token.split('=', 1)[1].strip() or None
            index += 1
            continue
        index += 1

    changed = git_changed_files(root, base=base, head=head, include_untracked=True) or []
    normalized = normalize_changed_paths(changed)
    return cast(List[str], resolve_configured_required_services(normalized))


def _build_command(raw_args: Sequence[str]) -> List[str]:
    """Build the canonical MCP smoke command."""
    repo_root = _resolve_repo_root_arg(raw_args)
    explicit_servers = _resolve_explicit_servers(raw_args)
    diff_servers = _resolve_diff_services(raw_args, root=repo_root)
    merged_servers = _merge_servers(explicit_servers, diff_servers)
    remainder = _remove_repo_specific_args(_normalize_remainder(raw_args))
    if merged_servers:
        remainder.extend(['--servers', ','.join(merged_servers)])
    return cast(List[str], build_module_command('di_effect_tooling.mcp', 'smoke', *remainder))


def _run(raw_args: Sequence[str]) -> int:
    """Execute the MCP smoke command with repo PYTHONPATH applied."""
    if '--required-services-from-diff' in {str(arg) for arg in raw_args}:
        repo_root = _resolve_repo_root_arg(raw_args)
        explicit_servers = _resolve_explicit_servers(raw_args)
        diff_servers = _resolve_diff_services(raw_args, root=repo_root)
        if not explicit_servers and not diff_servers:
            print('No MCP services required by diff; skipping smoke.')
            return 0
    env = apply_pythonpath(root=SCRIPT_ROOT)
    result = run_command(
        _build_command(raw_args),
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
