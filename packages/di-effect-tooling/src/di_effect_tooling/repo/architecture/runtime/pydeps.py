"""Pydeps runtime for architecture graph generation.

Responsibility: build canonical pydeps command lines and execute the external tool.
Usage: call `run_pydeps(...)` from package CLI modules.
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
from di_effect_tooling.repo.paths.output import ensure_output_file
from di_effect_tooling.repo.runtime.paths.pythonpath import apply_pythonpath
from di_effect_tooling.workflow.execution.support.steps import run_labeled_command

# ============================================================================
# Public API
# ============================================================================


def build_pydeps_command(
    executable: str,
    *,
    targets: Sequence[str],
    dot_output: Path,
    no_output: bool,
    no_show: bool,
    pylib: bool,
    max_bacon: Optional[int],
    max_module_depth: Optional[int],
) -> List[str]:
    """Build the canonical pydeps argv."""
    command = [executable, *tuple(targets), '--dot-output', str(dot_output)]
    if no_output:
        command.append('--no-output')
    if no_show:
        command.append('--no-show')
    if pylib:
        command.append('--pylib')
    if max_bacon is not None:
        command.extend(['--max-bacon', str(max_bacon)])
    if max_module_depth is not None:
        command.extend(['--max-module-depth', str(max_module_depth)])
    return command


def run_pydeps(
    *,
    root: Path,
    targets: Sequence[str],
    dot_output: Path,
    no_output: bool,
    no_show: bool,
    pylib: bool,
    max_bacon: Optional[int],
    max_module_depth: Optional[int],
) -> Optional[Tuple[int, Path]]:
    """Run pydeps and return the exit code plus output path."""
    executable = require_executable('pydeps', install_hint='Install pydeps first.')
    if not executable:
        return None

    output_path = ensure_output_file(dot_output)
    command = build_pydeps_command(
        executable,
        targets=targets,
        dot_output=output_path,
        no_output=no_output,
        no_show=no_show,
        pylib=pylib,
        max_bacon=max_bacon,
        max_module_depth=max_module_depth,
    )
    exit_code = run_labeled_command(
        'Running pydeps',
        command,
        cwd=root,
        env=apply_pythonpath(),
    )
    return exit_code, output_path
