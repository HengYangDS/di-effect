"""Tracked package build execution helpers.

Responsibility: build one tracked package into its artifact directory and report concrete outputs.
Usage: import from package build control workflows and focused execution tests.
Boundary: single-package build execution only; package selection and manifest writing live elsewhere.
"""

# ============================================================================
# Imports
# ============================================================================

import shutil
from pathlib import Path
from typing import Dict
from typing import List

from di_effect_stdlib.io.paths import format_path
from di_effect_tooling.cli.reporting.output import emit_line
from di_effect_tooling.cli.runtime_support.entrypoint import CLIError
from di_effect_tooling.process.commands.argv import build_module_command
from di_effect_tooling.process.commands.execution.run import run_command
from di_effect_tooling.process.commands.results.access import command_ok
from di_effect_tooling.process.commands.results.checked import command_failure_detail
from di_effect_tooling.repo.package.inventory.records import PackageRecord
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)

# ============================================================================
# Types and Constants
# ============================================================================

ARTIFACT_PATTERNS = ('*.whl', '*.tar.gz')
_HOST_ENV_APPLY_COMMAND = build_command_plane_tool_text('env.apply')
_HOST_ENV_PYTHON_ENSURE_COMMAND = build_command_plane_tool_text('env.python', '--ensure')
_BUILD_FAILURE_HINT = (
    'refresh the canonical host env with "{0}" and retry the build with the interpreter from "{1}"'
).format(
    _HOST_ENV_APPLY_COMMAND,
    _HOST_ENV_PYTHON_ENSURE_COMMAND,
)

# ============================================================================
# Public API
# ============================================================================


def build_command(
    package_dir: Path,
    output_dir: Path,
    *,
    sdist: bool,
    wheel: bool,
    no_isolation: bool,
) -> List[str]:
    """Return the standard package build command."""
    command = build_module_command('build')
    command.extend(['--outdir', str(output_dir)])
    if no_isolation:
        command.append('--no-isolation')
    if sdist:
        command.append('--sdist')
    if wheel:
        command.append('--wheel')
    command.append(str(package_dir))
    return command


def build_package(
    *,
    root: Path,
    package: PackageRecord,
    output_root: Path,
    clean: bool,
    sdist: bool,
    wheel: bool,
    no_isolation: bool,
) -> Dict[str, object]:
    """Build one tracked package and return its manifest entry."""
    output_dir = output_root / package.directory_name
    if clean and output_dir.exists():
        shutil.rmtree(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    command = build_command(
        package.directory,
        output_dir,
        sdist=sdist,
        wheel=wheel,
        no_isolation=no_isolation,
    )
    result = run_command(command, cwd=root, capture_output=True)
    if not command_ok(result):
        detail = command_failure_detail(result, default_detail='package build failed')
        detail_lines = [line.strip() for line in detail.splitlines() if line.strip()]
        message = 'package build failed for {0}: {1}'.format(package.name, detail)
        if detail_lines:
            message = 'package build failed for {0}: {1}'.format(package.name, detail_lines[-1])
        raise CLIError(message, hint=_BUILD_FAILURE_HINT)

    artifacts = _collect_artifacts(output_dir)
    if not artifacts:
        message = 'package build completed without artifacts for {0}'.format(package.name)
        raise CLIError(
            message,
            hint='check package metadata/build targets and retry the build',
        )

    emit_line(
        'Built {0}: {1} artifact(s) -> {2}'.format(
            package.name,
            len(artifacts),
            format_path(output_dir, root),
        )
    )
    return {
        'package_dir': format_path(package.directory, root),
        'package_name': package.name,
        'artifacts': [format_path(path, root) for path in artifacts],
        'artifact_dir': format_path(output_dir, root),
    }


# ============================================================================
# Private Helpers
# ============================================================================


def _collect_artifacts(output_dir: Path) -> List[Path]:
    artifacts: List[Path] = []
    for pattern in ARTIFACT_PATTERNS:
        artifacts.extend(sorted(output_dir.glob(pattern)))
    return sorted(artifacts)
