"""Canonical strict mdformat audit mode.

Responsibility: validate Markdown files with the repository mdformat runtime.
Usage: called by the strict quality audit orchestration surface.
Boundary: mdformat comparison only; scope expansion and mode selection stay in the caller.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Sequence

from di_effect_stdlib.io.text import read_text
from di_effect_tooling.cli.reporting.output import emit_line
from di_effect_tooling.docs.runtime.mdformat import format_strict_markdown
from di_effect_tooling.repo.runtime.artifacts.writing.text import write_text_path

# ============================================================================
# Public API
# ============================================================================


def run_strict_mdformat_check(
    *,
    root: Path,
    config: str,
    files: Sequence[str],
) -> int:
    """Return non-zero when any selected Markdown file needs canonical formatting."""
    return run_strict_mdformat(root=root, config=config, files=files, check=True)


def apply_strict_mdformat(
    *,
    root: Path,
    config: str,
    files: Sequence[str],
) -> int:
    """Write canonical mdformat output for selected Markdown files."""
    return run_strict_mdformat(root=root, config=config, files=files, check=False)


def run_strict_mdformat(
    *,
    root: Path,
    config: str,
    files: Sequence[str],
    check: bool,
) -> int:
    """Check or write canonical mdformat output for selected Markdown files."""
    config_path = _resolve_config_path(root, config)
    exit_code = 0
    for raw_path in files:
        path = _resolve_file_path(root, raw_path)
        text = read_text(path, encoding='utf-8')
        formatted = format_strict_markdown(
            path,
            text,
            config_dir=config_path.parent,
            config_path=config_path,
        )
        if formatted == text:
            continue
        if check:
            emit_line(f'Error: File "{path}" is not formatted.')
            exit_code = 1
            continue
        write_text_path(path, formatted, encoding='utf-8', newline='\n')
        emit_line(f'Formatted: {path.relative_to(root)}')
    return exit_code


# ============================================================================
# Private Helpers
# ============================================================================


def _resolve_config_path(root: Path, config: str) -> Path:
    path = Path(config)
    return path if path.is_absolute() else root / path


def _resolve_file_path(root: Path, raw_path: str) -> Path:
    path = Path(raw_path)
    return path if path.is_absolute() else root / path
