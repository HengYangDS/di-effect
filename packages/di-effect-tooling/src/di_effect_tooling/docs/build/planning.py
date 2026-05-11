"""Docs build planning runtime.

Responsibility: build Sphinx command rows for documentation builds.
Usage: import from docs-build control and focused package tests.
Boundary: in-memory planning only; no command execution or CLI parsing.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import List

from di_effect_tooling.process.commands.argv import build_module_command
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_required_command_plane_tool_command,
)

# ============================================================================
# Public API
# ============================================================================


def build_docs_build_steps(
    *,
    builder: str,
    source_dir: Path,
    output_dir: Path,
    doctree_dir: Path,
    copy_source: bool,
    include_ssot_counts: bool,
) -> List[Dict[str, object]]:
    """Build the ordered docs-build step plan."""
    steps: List[Dict[str, object]] = []
    if include_ssot_counts:
        steps.append(
            {
                'label': 'Updating SSOT counts',
                'command': build_required_command_plane_tool_command('docs.sync.design-doc-counts'),
            }
        )
    steps.append(
        {
            'label': 'Building docs',
            'command': build_sphinx_command(
                builder=builder,
                source_dir=source_dir,
                output_dir=output_dir,
                doctree_dir=doctree_dir,
                copy_source=copy_source,
            ),
        }
    )
    return steps


def build_sphinx_command(
    *,
    builder: str,
    source_dir: Path,
    output_dir: Path,
    doctree_dir: Path,
    copy_source: bool,
) -> List[str]:
    """Build the Sphinx CLI command."""
    command = build_module_command(
        'sphinx',
        '-b',
        builder,
        '-d',
        str(doctree_dir),
        str(source_dir),
        str(output_dir),
    )
    if not copy_source:
        command.extend(['-D', 'html_copy_source=0'])
    return command
