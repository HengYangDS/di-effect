"""Canonical GitLab CI validation runtime helpers.

Responsibility: Resolve validator backends and build executable GitLab CI commands.
Usage: Import from CLI scripts and advisory planners that need GitLab validation logic.
Boundary: Read local tool availability and run validator commands; no CLI surface ownership.
"""

# ============================================================================
# Imports
# ============================================================================

import os
from pathlib import Path
from typing import Callable
from typing import List
from typing import Optional
from typing import Sequence
from typing import Tuple

from di_effect_tooling.process.commands import find_executable
from di_effect_tooling.process.commands import resolve_npx_command
from di_effect_tooling.process.commands import run_command
from di_effect_tooling.repo.external_quality_tool_catalog import DEFAULT_GITLAB_PIPELINE_FILES
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'GITLAB_VALIDATOR_TOOL_NAMES',
    'available_gitlab_validators',
    'build_gitlab_validation_command',
    'gitlab_ci_local_available',
    'gitlab_validator_available',
    'run_gitlab_validation',
]

# ============================================================================
# Types and Constants
# ============================================================================

LOCAL_GITLAB_VALIDATOR = 'gitlab-ci-local'
GITLAB_VALIDATOR_TOOL_NAMES = ('glab',)
VALID_GITLAB_VALIDATORS = frozenset({'auto', 'glab', LOCAL_GITLAB_VALIDATOR, 'none'})

# ============================================================================
# Public API
# ============================================================================


def gitlab_validator_available(
    name: str,
    *,
    resolver: Optional[Callable[[str], Optional[str]]] = None,
    npx_resolver: Optional[Callable[..., Optional[Sequence[str]]]] = None,
) -> bool:
    """Return whether one GitLab validation backend is available.

    Args:
        name (str): Requested GitLab validation backend.
        resolver (Optional[Callable[[str], Optional[str]]]):
            Optional executable resolver override.
        npx_resolver (Optional[Callable[..., Optional[Sequence[str]]]]):
            Optional ``npx`` command resolver override.

    Returns:
        bool: True when the requested backend is available.
    """
    normalized = str(name or '').strip().lower()
    if normalized == LOCAL_GITLAB_VALIDATOR:
        return gitlab_ci_local_available(resolver=resolver, npx_resolver=npx_resolver)
    if normalized not in GITLAB_VALIDATOR_TOOL_NAMES:
        return False
    resolve = find_executable if resolver is None else resolver
    return bool(resolve(normalized))


def available_gitlab_validators(
    *,
    resolver: Optional[Callable[[str], Optional[str]]] = None,
    npx_resolver: Optional[Callable[..., Optional[Sequence[str]]]] = None,
) -> Tuple[str, ...]:
    """Return available GitLab validation backends in preference order.

    Args:
        resolver (Optional[Callable[[str], Optional[str]]]):
            Optional executable resolver override.
        npx_resolver (Optional[Callable[..., Optional[Sequence[str]]]]):
            Optional ``npx`` command resolver override.

    Returns:
        Tuple[str, ...]: Available GitLab validation backends in preference order.
    """
    available = []
    if gitlab_validator_available('glab', resolver=resolver, npx_resolver=npx_resolver):
        available.append('glab')
    if gitlab_validator_available(
        LOCAL_GITLAB_VALIDATOR,
        resolver=resolver,
        npx_resolver=npx_resolver,
    ):
        available.append(LOCAL_GITLAB_VALIDATOR)
    return tuple(available)


def gitlab_ci_local_available(
    *,
    resolver: Optional[Callable[[str], Optional[str]]] = None,
    npx_resolver: Optional[Callable[..., Optional[Sequence[str]]]] = None,
) -> bool:
    """Return whether ``gitlab-ci-local`` can be launched.

    Args:
        resolver (Optional[Callable[[str], Optional[str]]]):
            Optional executable resolver override.
        npx_resolver (Optional[Callable[..., Optional[Sequence[str]]]]):
            Optional ``npx`` command resolver override.

    Returns:
        bool: True when ``gitlab-ci-local`` can be launched.
    """
    resolve = find_executable if resolver is None else resolver
    if resolve(LOCAL_GITLAB_VALIDATOR) or resolve('glci'):
        return True
    if npx_resolver is None:
        return (
            resolve_npx_command(
                LOCAL_GITLAB_VALIDATOR,
                install_hint='Install with `npm i -g gitlab-ci-local`.',
                required=False,
            )
            is not None
        )
    return (
        npx_resolver(
            LOCAL_GITLAB_VALIDATOR,
            install_hint='Install with `npm i -g gitlab-ci-local`.',
            required=False,
        )
        is not None
    )


def build_gitlab_validation_command(
    *,
    root: Path,
    validator: str,
    pipeline_file: str,
    dry_run: bool = False,
    include_jobs: bool = False,
    ref: str = '',
    extra_args: Optional[Sequence[str]] = None,
    resolver: Optional[Callable[[str], Optional[str]]] = None,
    npx_resolver: Optional[Callable[..., Optional[Sequence[str]]]] = None,
    auth_checker: Optional[Callable[[Optional[Path]], bool]] = None,
) -> List[str]:
    """Build a GitLab CI validation command for the selected backend.

    Args:
        root (Path): Repository root.
        validator (str): Requested validator backend.
        pipeline_file (str): Pipeline file to validate.
        dry_run (bool): Whether to request dry-run mode.
        include_jobs (bool): Whether to include job details.
        ref (str): Optional Git ref for API-backed validation.
        extra_args (Optional[Sequence[str]]): Optional extra CLI arguments.
        resolver (Optional[Callable[[str], Optional[str]]]):
            Optional executable resolver override.
        npx_resolver (Optional[Callable[..., Optional[Sequence[str]]]]):
            Optional ``npx`` command resolver override.
        auth_checker (Optional[Callable[[Optional[Path]], bool]]):
            Optional authentication usability checker override.

    Returns:
        List[str]: Executable command tokens for the selected backend.

    Raises:
        SystemExit: If the requested backend cannot be resolved to an executable command.
    """
    backend = _resolve_gitlab_validator_backend(
        validator,
        root=root,
        dry_run=dry_run,
        include_jobs=include_jobs,
        ref=ref,
        resolver=resolver,
        npx_resolver=npx_resolver,
        auth_checker=auth_checker,
    )
    pipeline = str(Path(str(pipeline_file).strip() or DEFAULT_GITLAB_PIPELINE_FILES[0].as_posix()))
    args = _normalized_extra_args(extra_args)
    resolve = find_executable if resolver is None else resolver
    if backend == 'glab':
        executable = resolve('glab')
        if not executable:
            raise SystemExit(127)
        command = [executable, 'ci', 'lint', pipeline]
        if dry_run:
            command.append('--dry-run')
        if include_jobs:
            command.append('--include-jobs')
        ref_token = str(ref or '').strip()
        if ref_token:
            command.extend(['--ref', ref_token])
        command.extend(args)
        return command
    command = [
        *_resolve_gitlab_ci_local_command(resolver=resolver, npx_resolver=npx_resolver),
        '--file',
        pipeline,
        '--list',
    ]
    command.extend(args)
    return command


def run_gitlab_validation(
    *,
    root: Path,
    validator: str,
    pipeline_file: str,
    dry_run: bool = False,
    include_jobs: bool = False,
    ref: str = '',
    extra_args: Optional[Sequence[str]] = None,
) -> int:
    """Execute GitLab CI validation via the selected backend.

    Args:
        root (Path): Repository root.
        validator (str): Requested validator backend.
        pipeline_file (str): Pipeline file to validate.
        dry_run (bool): Whether to request dry-run mode.
        include_jobs (bool): Whether to include job details.
        ref (str): Optional Git ref for API-backed validation.
        extra_args (Optional[Sequence[str]]): Optional extra CLI arguments.

    Returns:
        int: Subprocess exit code from the selected validator backend.
    """
    command = build_gitlab_validation_command(
        root=root,
        validator=validator,
        pipeline_file=pipeline_file,
        dry_run=dry_run,
        include_jobs=include_jobs,
        ref=ref,
        extra_args=extra_args,
    )
    result = run_command(command, cwd=root, check=False)
    return int(result.returncode)


# ============================================================================
# Private Helpers
# ============================================================================


def _resolve_gitlab_ci_local_command(
    *,
    resolver: Optional[Callable[[str], Optional[str]]] = None,
    npx_resolver: Optional[Callable[..., Optional[Sequence[str]]]] = None,
) -> List[str]:
    """Resolve the ``gitlab-ci-local`` launcher command.

    Args:
        resolver (Optional[Callable[[str], Optional[str]]]):
            Optional executable resolver override.
        npx_resolver (Optional[Callable[..., Optional[Sequence[str]]]]):
            Optional ``npx`` command resolver override.

    Returns:
        List[str]: Executable command tokens for ``gitlab-ci-local``.

    Raises:
        SystemExit: If ``gitlab-ci-local`` cannot be resolved.
    """
    resolve = find_executable if resolver is None else resolver
    primary = resolve(LOCAL_GITLAB_VALIDATOR)
    if primary:
        return [primary]
    alias = resolve('glci')
    if alias:
        return [alias]
    if npx_resolver is None:
        resolved = resolve_npx_command(
            LOCAL_GITLAB_VALIDATOR,
            install_hint='Install with `npm i -g gitlab-ci-local`.',
            required=False,
        )
    else:
        resolved = npx_resolver(
            LOCAL_GITLAB_VALIDATOR,
            install_hint='Install with `npm i -g gitlab-ci-local`.',
            required=False,
        )
    if resolved is None:
        raise SystemExit(127)
    return list(resolved)


def _glab_auth_usable(
    root: Optional[Path] = None,
    *,
    resolver: Optional[Callable[[str], Optional[str]]] = None,
) -> bool:
    """Return whether ``glab`` authentication is usable for API-backed linting.

    Args:
        root (Optional[Path]): Optional repository root used for the auth status command.
        resolver (Optional[Callable[[str], Optional[str]]]):
            Optional executable resolver override.

    Returns:
        bool: True when ``glab auth status`` succeeds.
    """
    resolve = find_executable if resolver is None else resolver
    executable = resolve('glab')
    if not executable:
        return False
    result = run_command(
        [executable, 'auth', 'status'],
        cwd=root if root is not None else repo_root(),
        check=False,
        capture_output=True,
    )
    return int(result.returncode) == 0


def _resolve_gitlab_validator_backend(
    requested: str,
    *,
    root: Optional[Path] = None,
    dry_run: bool = False,
    include_jobs: bool = False,
    ref: str = '',
    resolver: Optional[Callable[[str], Optional[str]]] = None,
    npx_resolver: Optional[Callable[..., Optional[Sequence[str]]]] = None,
    auth_checker: Optional[Callable[[Optional[Path]], bool]] = None,
) -> str:
    """Resolve one requested backend into a concrete validator token.

    Args:
        requested (str): Requested validator backend token.
        root (Optional[Path]): Optional repository root used for auth checks.
        dry_run (bool): Whether the caller requested dry-run mode.
        include_jobs (bool): Whether the caller requested job details.
        ref (str): Optional Git ref for API-backed validation.
        resolver (Optional[Callable[[str], Optional[str]]]):
            Optional executable resolver override.
        npx_resolver (Optional[Callable[..., Optional[Sequence[str]]]]):
            Optional ``npx`` command resolver override.
        auth_checker (Optional[Callable[[Optional[Path]], bool]]):
            Optional authentication usability checker override.

    Returns:
        str: Concrete validator backend token.

    Raises:
        SystemExit: If no runnable validator backend is available.
        ValueError: If the requested backend token is invalid.
    """
    normalized = str(requested or '').strip().lower() or 'auto'
    if normalized not in VALID_GITLAB_VALIDATORS:
        raise ValueError('validator must be one of: auto, glab, gitlab-ci-local, none')
    _ = (dry_run, include_jobs, ref)
    if normalized == 'none':
        return 'none'
    if normalized == 'auto':
        if gitlab_validator_available(
            'glab',
            resolver=resolver,
            npx_resolver=npx_resolver,
        ) and (auth_checker(root) if auth_checker is not None else _glab_auth_usable(root)):
            return 'glab'
        if _gitlab_ci_local_auto_usable(
            root=root,
            resolver=resolver,
            npx_resolver=npx_resolver,
        ):
            return LOCAL_GITLAB_VALIDATOR
        raise SystemExit(127)
    if normalized == 'glab':
        if not gitlab_validator_available(
            'glab',
            resolver=resolver,
            npx_resolver=npx_resolver,
        ):
            raise SystemExit(127)
        return 'glab'
    if not gitlab_validator_available(
        LOCAL_GITLAB_VALIDATOR,
        resolver=resolver,
        npx_resolver=npx_resolver,
    ):
        raise SystemExit(127)
    return LOCAL_GITLAB_VALIDATOR


def _gitlab_ci_local_auto_usable(
    *,
    root: Optional[Path] = None,
    resolver: Optional[Callable[[str], Optional[str]]] = None,
    npx_resolver: Optional[Callable[..., Optional[Sequence[str]]]] = None,
) -> bool:
    """Return whether auto-selection may safely choose ``gitlab-ci-local``.

    Args:
        root (Optional[Path]): Optional repository root used for docker checks.
        resolver (Optional[Callable[[str], Optional[str]]]):
            Optional executable resolver override.
        npx_resolver (Optional[Callable[..., Optional[Sequence[str]]]]):
            Optional ``npx`` command resolver override.

    Returns:
        bool: True when the local emulator is usable for auto-selection.
    """
    if not gitlab_validator_available(
        LOCAL_GITLAB_VALIDATOR,
        resolver=resolver,
        npx_resolver=npx_resolver,
    ):
        return False
    if not _is_hosted_ci_environment():
        return True
    resolve = find_executable if resolver is None else resolver
    docker = resolve('docker')
    if not docker:
        return False
    result = run_command(
        [docker, 'info'],
        cwd=root if root is not None else repo_root(),
        check=False,
        capture_output=True,
    )
    return int(result.returncode) == 0


def _is_hosted_ci_environment() -> bool:
    """Return whether the current process is running in hosted CI.

    Returns:
        bool: True when hosted CI environment variables are active.
    """
    return (
        os.environ.get('CI') == 'true'
        or os.environ.get('GITHUB_ACTIONS') == 'true'
        or os.environ.get('GITLAB_CI') == 'true'
    )


def _normalized_extra_args(extra_args: Optional[Sequence[str]]) -> List[str]:
    """Return normalized non-empty CLI extra args.

    Args:
        extra_args (Optional[Sequence[str]]): Optional raw CLI extra arguments.

    Returns:
        List[str]: Normalized non-empty CLI extra arguments.
    """
    args = []
    for item in list(extra_args or []):
        token = str(item).strip()
        if token:
            args.append(token)
    return args
