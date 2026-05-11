"""Host-env module re-execution helpers.

Responsibility: re-run package-owned module CLIs under the canonical host-env interpreter when
needed.
Usage: import from command modules that must execute in the tracked host env but should remain
package-owned surfaces.
Boundary: interpreter selection and subprocess delegation only; CLI/business logic stays with the
caller.
"""

# ============================================================================
# Imports
# ============================================================================

import os
import sys
from pathlib import Path
from typing import Optional
from typing import Sequence

from di_effect_tooling.process.commands.execution.run import run_command
from di_effect_tooling.process.commands.results.access import command_exit_code
from di_effect_tooling.repo.host_env.contract import load_host_env_contract
from di_effect_tooling.repo.host_env.runtime.interpreter import query_env_python_path
from di_effect_tooling.repo.runtime.paths.pythonpath import apply_pythonpath

# ============================================================================
# Types and Constants
# ============================================================================

_DOCKER_GATE_MARKER_ENV = 'DI_EFFECT_IN_DOCKER_GATE'

# ============================================================================
# Public API
# ============================================================================


def prefer_active_interpreter() -> bool:
    """Return whether the current runtime must keep using its active interpreter."""
    return str(os.environ.get(_DOCKER_GATE_MARKER_ENV) or '').strip() == '1'


def resolve_preferred_python_executable(root: Path) -> str:
    """Return the canonical host-env Python when it is discoverable."""
    if prefer_active_interpreter():
        return sys.executable
    try:
        contract = load_host_env_contract(root)
        python_path = query_env_python_path(contract, contract.manager)
    except (RuntimeError, TypeError, ValueError):
        return sys.executable
    return python_path or sys.executable


def maybe_reexec_module_in_host_env(
    module: str,
    argv: Sequence[str],
    *,
    root: Path,
    reexec_env: str,
    env: Optional[dict] = None,
) -> Optional[int]:
    """Re-run one package-owned module under the canonical host-env interpreter when needed."""
    if os.environ.get(reexec_env) == '1':
        return None
    python_executable = resolve_preferred_python_executable(root)
    if python_executable == sys.executable:
        return None
    target_env = apply_pythonpath(root=root) if env is None else dict(env)
    target_env[reexec_env] = '1'
    completed = run_command(
        [python_executable, '-m', module, *list(argv)],
        cwd=str(root),
        check=False,
        env=target_env,
    )
    return int(command_exit_code(completed))
