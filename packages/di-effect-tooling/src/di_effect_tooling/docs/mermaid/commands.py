"""Shared command builders for Mermaid docs runtimes.

Responsibility: build normalized Mermaid render-check command argv payloads.
Usage: import from docs quality planners and Mermaid runtime wrappers.
Boundary: command construction only; no subprocess execution or file mutation.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Sequence
from pathlib import Path

from di_effect_tooling.repo.runtime.commands.checks.docs.commands import (
    build_docs_quality_check_command,
)

# ============================================================================
# Public API
# ============================================================================


def build_mermaid_check_command(
    *,
    root: Path | str,
    jobs: int | None,
    cache: bool | None,
    mermaid_config: Path | str | None = None,
    output_dir: Path | str | None = None,
    forbid_inline_neutral_theme: bool = False,
    strip_default_renderer: bool = False,
    paths: Sequence[Path] = (),
) -> list[str]:
    """Build one Mermaid checker command with optional rendering overrides."""
    command = build_docs_quality_check_command('mermaid-render', '--root', str(root))
    if output_dir is not None:
        command.extend(['--output-dir', str(output_dir)])
    if mermaid_config is not None:
        command.extend(['--mermaid-config', str(mermaid_config)])
    if jobs is not None:
        command.extend(['--jobs', str(jobs)])
    if cache is not None:
        command.append('--cache' if cache else '--no-cache')
    if forbid_inline_neutral_theme:
        command.append('--forbid-inline-neutral-theme')
    if strip_default_renderer:
        command.append('--strip-default-renderer')
    if paths:
        command.extend(str(path) for path in paths)
    return command
