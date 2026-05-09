"""Package-owned runtime for pytest benchmark execution.

Responsibility: resolve repo-standard pytest-benchmark defaults and execute the canonical command.
Usage: call `run(args)` from stable script wrappers or package workflows.
Boundary: CLI/reporting plus subprocess execution only; public invocation stays on `di-effect`.
"""

# ============================================================================
# Imports
# ============================================================================

import sys
from pathlib import Path
from typing import List
from typing import Optional
from typing import Sequence

from di_effect_stdlib.io.paths import format_path
from di_effect_tooling.cli.reporting.output import emit_line
from di_effect_tooling.repo.paths.output import ensure_output_file
from di_effect_tooling.repo.runtime.arguments.access import namespace_bool
from di_effect_tooling.repo.runtime.arguments.access import namespace_path
from di_effect_tooling.repo.runtime.arguments.namespace import require_runtime_namespace
from di_effect_tooling.repo.runtime.arguments.sequences import namespace_str_list
from di_effect_tooling.repo.runtime.paths.pythonpath import apply_pythonpath
from di_effect_tooling.repo.runtime.paths.root import repo_root
from di_effect_tooling.workflow.execution.support.steps import run_labeled_command

# ============================================================================
# Types and Constants
# ============================================================================

DEFAULT_OUTPUT = Path('var/benchmarks/latest.json')
_RUN_LABEL = 'Running pytest benchmarks'

# ============================================================================
# Public API
# ============================================================================


def run(args: object) -> int:
    """Execute pytest benchmarks with repo-standard defaults."""
    runtime_args = require_runtime_namespace(args)
    root = repo_root()
    output_path = _resolve_output_path(namespace_path(runtime_args, 'output', DEFAULT_OUTPUT))
    command = build_benchmark_command(
        output_path=output_path,
        benchmark_only=namespace_bool(runtime_args, 'benchmark_only'),
        pytest_args=namespace_str_list(runtime_args, 'pytest_args'),
        remainder=namespace_str_list(runtime_args, 'remainder'),
    )
    if namespace_bool(runtime_args, 'print_only'):
        emit_line(' '.join(command))
        return 0
    exit_code = run_labeled_command(
        _RUN_LABEL,
        command,
        cwd=root,
        env=apply_pythonpath(),
    )
    emit_line(f'Output: {format_path(output_path, root)}')
    return exit_code


def build_benchmark_command(
    *,
    output_path: Path,
    benchmark_only: bool,
    pytest_args: Sequence[str],
    remainder: Sequence[str],
) -> List[str]:
    """Build the canonical pytest-benchmark argv."""
    command = [
        sys.executable,
        '-m',
        'pytest',
        'tests/benchmarks',
        '-o',
        'addopts=',
        '--import-mode=importlib',
        '--benchmark-storage=file://./var/benchmarks',
        '--benchmark-json',
        str(output_path),
    ]
    if benchmark_only:
        command.append('--benchmark-only')
    command.extend(pytest_args)
    command.extend(remainder)
    return command


def normalize_remainder(raw_args: Sequence[str]) -> List[str]:
    """Normalize extra CLI remainder args."""
    remainder = [str(item) for item in raw_args]
    if remainder and remainder[0] == 'run':
        remainder = remainder[1:]
    if remainder and remainder[0] == '--':
        remainder = remainder[1:]
    return remainder


# ============================================================================
# Private Helpers
# ============================================================================


def _resolve_output_path(output: Optional[Path]) -> Path:
    return ensure_output_file(output or DEFAULT_OUTPUT)


def _normalize_list(values: Optional[Sequence[object]]) -> List[str]:
    if not values:
        return []
    return [str(item) for item in values]
