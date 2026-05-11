"""Docs-specific repository runtime command builders.

Responsibility: build normalized docs automation, docs check, and docs build commands.
Usage: import from repo runtime workflows that own docs-focused execution planning.
Boundary: docs command vector construction only; subprocess execution stays elsewhere.
"""

# ============================================================================
# Imports
# ============================================================================

import sys
from typing import List
from typing import Optional

from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_required_prefixed_command_plane_tool_command,
)

# ============================================================================
# Types and Constants
# ============================================================================

Command = List[str]

# ============================================================================
# Public API
# ============================================================================


def build_docs_tool_command(
    tool_name: str,
    *args: str,
    python_executable: str = sys.executable,
    bootstrap_safe: bool = False,
) -> Command:
    """Build one canonical public docs command from a docs-local tool suffix."""
    return build_required_prefixed_command_plane_tool_command(
        'docs',
        tool_name,
        *args,
        python_executable=python_executable,
        bootstrap_safe=bootstrap_safe,
    )


def build_docs_automation_command(
    *,
    apply: Optional[bool] = None,
    checks: Optional[bool] = None,
    workflow_skip_likec4: Optional[bool] = None,
    compare_cache: Optional[bool] = None,
    fallback_full_scope: bool = False,
    fail_on_unfixed: bool = False,
) -> Command:
    """Build one docs-automation command with explicit boolean flags."""
    command = build_docs_tool_command('optimize')
    if apply is not None:
        command.append('--apply' if apply else '--detect-only')
    if checks is not None:
        command.append('--checks' if checks else '--no-checks')
    if workflow_skip_likec4 is not None:
        command.append(
            '--workflow-skip-likec4' if workflow_skip_likec4 else '--workflow-with-likec4'
        )
    if compare_cache is not None:
        command.append('--compare-cache' if compare_cache else '--no-compare-cache')
    if fallback_full_scope:
        command.append('--fallback-full-scope')
    if fail_on_unfixed:
        command.append('--fail-on-unfixed')
    return command


def build_docs_checks_command(mode: str) -> Optional[Command]:
    """Build the docs-check command for one mode."""
    if mode == 'none':
        return None
    if mode == 'fast':
        return build_docs_tool_command('check.fast')
    return build_docs_tool_command('check.run')


def build_docs_build_command() -> Command:
    """Build the canonical docs-build command."""
    return build_docs_tool_command('build')


def build_docs_content_check_command(command_name: str, *args: str) -> Command:
    """Build one public docs-content family command."""
    return build_docs_tool_command('check.content', command_name, *args)


def build_docs_governance_check_command(command_name: str, *args: str) -> Command:
    """Build one public docs-governance family command."""
    return build_docs_tool_command('check.governance', command_name, *args)


def build_docs_quality_check_command(command_name: str, *args: str) -> Command:
    """Build one public docs-quality family command."""
    return build_docs_tool_command('check.quality', command_name, *args)
