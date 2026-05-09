"""Pyreverse runtime for architecture graph generation.

Responsibility: build canonical pyreverse command lines and execute the external tool.
Usage: call `run_pyreverse(...)` from package CLI modules.
Boundary: local subprocess execution only; terminal output belongs in CLI modules.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import List
from typing import Optional
from typing import Sequence
from typing import Tuple

from di_effect_tooling.process.commands.discovery import require_executable
from di_effect_tooling.repo.paths.output import ensure_output_dir
from di_effect_tooling.repo.runtime.paths.pythonpath import apply_pythonpath
from di_effect_tooling.workflow.execution.support.steps import run_labeled_command

# ============================================================================
# Public API
# ============================================================================


def build_pyreverse_command(
    executable: str,
    *,
    packages: Sequence[str],
    output_dir: Path,
    project: str,
    output_format: str,
) -> List[str]:
    """Build the canonical pyreverse argv."""
    return [
        executable,
        '-o',
        output_format,
        '-p',
        project,
        '-d',
        str(output_dir),
        *tuple(packages),
    ]


def run_pyreverse(
    *,
    root: Path,
    packages: Sequence[str],
    output_dir: Path,
    project: str,
    output_format: str,
) -> Optional[Tuple[int, Path]]:
    """Run pyreverse and return the exit code plus output directory."""
    executable = require_executable('pyreverse', install_hint='Install pylint first.')
    if not executable:
        return None

    output_path = ensure_output_dir(output_dir)
    command = build_pyreverse_command(
        executable,
        packages=packages,
        output_dir=output_path,
        project=project,
        output_format=output_format,
    )
    exit_code = run_labeled_command(
        'Running pyreverse',
        command,
        cwd=root,
        env=apply_pythonpath(),
    )
    return exit_code, output_path
