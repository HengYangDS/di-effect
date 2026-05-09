"""Declarative container runtime plan executor.

Responsibility: execute provider container startup plans from one reusable kernel.
Usage: stack-specific ``di-effect tools ...`` commands declare plans and delegate here.
Boundary: generic env validation, package bootstrap, process launch, and exec semantics only.
"""

# ============================================================================
# Imports
# ============================================================================

import os
import subprocess
import sys
import time
from pathlib import Path
from typing import Callable
from typing import Mapping
from typing import MutableMapping
from typing import Optional
from typing import Sequence
from typing import Tuple

from di_effect_compat.runtime.attrs import frozen
from di_effect_core.normalize.tokens.sequences.text import collect_text_tokens
from di_effect_tooling.cli.reporting.output import emit_line
from di_effect_tooling.process.commands.results.access import command_exit_code
from di_effect_tooling.repo.paths.packages import package_src_paths
from di_effect_tooling.repo.runtime.paths.root import repo_root
from di_effect_tooling.tools.runtime.container.packages import ensure_python_packages
from di_effect_tooling.tools.runtime.container.packages import package_tokens_from_env

# ============================================================================
# Public API
# ============================================================================


@frozen
class CommandStep:
    """One external command in a container runtime plan."""

    argv: Tuple[str, ...]
    tolerate_failure: bool = False


@frozen
class ContainerRuntimePlan:
    """Declarative provider container startup plan."""

    summary: str
    required_env: Tuple[str, ...]
    final: CommandStep
    bootstrap_packages_env: str = ''
    bootstrap_package_defaults: Tuple[str, ...] = ()
    bootstrap_required_modules: Tuple[str, ...] = ()
    before: Tuple[CommandStep, ...] = ()
    background: Tuple[CommandStep, ...] = ()
    initial_delay_env: str = ''
    cwd: str = ''
    include_repo_pythonpath: bool = True


def run_container_plan(
    plan: ContainerRuntimePlan,
    argv: Optional[Sequence[str]] = None,
    *,
    command_name: str,
    env: Optional[MutableMapping[str, str]] = None,
) -> int:
    """Run one declarative container runtime plan."""
    tokens = tuple(sys.argv[1:] if argv is None else argv)
    if any(token in {'-h', '--help'} for token in tokens):
        emit_line(f'Usage: {command_name}\n\n{plan.summary}')
        return 0
    if tokens:
        emit_line('Unsupported argument(s): {}'.format(' '.join(tokens)), file=sys.stderr)
        return 2

    active_env = os.environ if env is None else env
    root = repo_root()
    _require_env(plan.required_env, active_env)
    if plan.include_repo_pythonpath:
        _prepend_repo_pythonpath(root, active_env)
    _sleep_initial_delay(plan.initial_delay_env, active_env)
    _install_bootstrap_packages(plan, active_env)
    cwd = _resolve_cwd(plan.cwd, root)
    for step in plan.before:
        _run_step(step, env=active_env, cwd=cwd)
    for step in plan.background:
        _start_background(step, env=active_env, cwd=cwd)
    _exec_step(plan.final, env=active_env, cwd=cwd)
    return 127


def container_plan_main(
    plan: ContainerRuntimePlan,
    *,
    command_name: str,
) -> Callable[..., int]:
    """Return the standard command-plane callable for one container runtime plan."""

    def main(
        argv: Optional[Sequence[str]] = None,
        *,
        command_name: Optional[str] = None,
    ) -> int:
        """Run the declared container runtime plan."""
        return run_container_plan(
            plan,
            argv,
            command_name=command_name or default_command_name,
        )

    default_command_name = command_name
    return main


# ============================================================================
# Private Helpers
# ============================================================================


def _require_env(names: Sequence[str], env: Mapping[str, str]) -> None:
    missing = [name for name in names if not str(env.get(name, '') or '').strip()]
    if missing:
        message = 'missing required environment variable(s): {}'.format(', '.join(missing))
        raise RuntimeError(message)


def _prepend_repo_pythonpath(root: Path, env: MutableMapping[str, str]) -> None:
    entries = [str(root), *(str(path) for path in package_src_paths(root))]
    current = str(env.get('PYTHONPATH', '') or '')
    if current:
        entries.append(current)
    env['PYTHONPATH'] = ':'.join(collect_text_tokens(entries))


def _sleep_initial_delay(key: str, env: Mapping[str, str]) -> None:
    if not key:
        return
    raw = str(env.get(key, '') or '').strip()
    if not raw:
        return
    time.sleep(float(raw))


def _install_bootstrap_packages(plan: ContainerRuntimePlan, env: Mapping[str, str]) -> None:
    packages = tuple(plan.bootstrap_package_defaults)
    if plan.bootstrap_packages_env:
        packages = package_tokens_from_env(
            env,
            plan.bootstrap_packages_env,
            defaults=plan.bootstrap_package_defaults,
        )
    ensure_python_packages(
        packages,
        env=env,
        required_modules=plan.bootstrap_required_modules,
    )


def _run_step(step: CommandStep, *, env: Mapping[str, str], cwd: Path) -> None:
    argv = _render_argv(step.argv, env)
    completed = subprocess.run(  # noqa: S603 - argv comes from package-owned runtime plans.
        argv, cwd=str(cwd), env=dict(env), check=False
    )
    exit_code = command_exit_code(completed)
    if exit_code and not step.tolerate_failure:
        raise SystemExit(exit_code)


def _start_background(step: CommandStep, *, env: Mapping[str, str], cwd: Path) -> None:
    argv = _render_argv(step.argv, env)
    subprocess.Popen(  # noqa: S603 - argv comes from package-owned runtime plans.
        argv, cwd=str(cwd), env=dict(env)
    )


def _exec_step(step: CommandStep, *, env: Mapping[str, str], cwd: Path) -> None:
    argv = _render_argv(step.argv, env)
    os.chdir(cwd)
    os.execvpe(argv[0], argv, dict(env))  # noqa: S606 - final exec is the container contract.


def _render_argv(argv: Sequence[str], env: Mapping[str, str]) -> Tuple[str, ...]:
    return tuple(str(token).format_map(_EnvFormat(env)) for token in argv)


def _resolve_cwd(raw: str, root: Path) -> Path:
    if not raw:
        return Path.cwd()
    path = Path(raw)
    if path.is_absolute():
        return path
    return root / path


class _EnvFormat(dict):
    """Strict environment formatter for plan command templates."""

    def __init__(self, env: Mapping[str, str]) -> None:
        super().__init__()
        self._env = env

    def __missing__(self, key: str) -> str:
        value = str(self._env.get(key, '') or '')
        if not value:
            raise RuntimeError(f'missing required environment variable: {key}')
        return value
