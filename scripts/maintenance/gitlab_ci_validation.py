"""Shared GitLab CI validation helpers for official and local backends."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import List
from typing import Optional
from typing import Sequence
from typing import Tuple

from di_effect_tooling.process.commands import find_executable
from di_effect_tooling.process.commands import run_command
from scripts.maintenance import external_quality_tools

# ============================================================================
# Config
# ============================================================================

VALID_GITLAB_VALIDATORS = frozenset(
    {'auto', *external_quality_tools.GITLAB_VALIDATOR_TOOL_NAMES, 'none'}
)
DEFAULT_GITLAB_PIPELINE_FILES = external_quality_tools.DEFAULT_GITLAB_PIPELINE_FILES

# ============================================================================
# Helpers
# ============================================================================


def _list_gitlab_ci_targets(root: Path) -> List[Path]:
    """List repo-relative GitLab CI pipeline targets that exist."""
    return external_quality_tools._list_gitlab_ci_targets(root)


def _gitlab_validator_available(name: str) -> bool:
    """Return True when a validator backend executable is available."""
    return external_quality_tools._gitlab_validator_available(name, resolver=find_executable)


def _available_gitlab_validators() -> Tuple[str, ...]:
    """Return available GitLab validation backends in preference order."""
    return external_quality_tools._available_gitlab_validators(resolver=find_executable)


def _resolve_gitlab_validator_backend(
    requested: str,
    *,
    dry_run: bool = False,
    include_jobs: bool = False,
    ref: str = '',
) -> str:
    """Resolve requested backend to a concrete validator."""
    normalized = str(requested or '').strip().lower() or 'auto'
    if normalized not in VALID_GITLAB_VALIDATORS:
        raise ValueError('validator must be one of: auto, glab, none')
    if normalized == 'none':
        return 'none'
    _ = (dry_run, include_jobs, ref)
    if not _gitlab_validator_available('glab'):
        raise SystemExit(127)
    return 'glab'


def _build_gitlab_validation_command(
    *,
    root: Path,
    validator: str,
    pipeline_file: str,
    dry_run: bool = False,
    include_jobs: bool = False,
    ref: str = '',
    extra_args: Optional[Sequence[str]] = None,
) -> List[str]:
    """Build a GitLab CI validation command for the selected backend."""
    _ = root
    backend = _resolve_gitlab_validator_backend(
        validator,
        dry_run=dry_run,
        include_jobs=include_jobs,
        ref=ref,
    )
    pipeline = str(Path(str(pipeline_file).strip() or DEFAULT_GITLAB_PIPELINE_FILES[0].as_posix()))
    args = []
    for item in list(extra_args or []):
        token = str(item).strip()
        if token:
            args.append(token)
    _ = backend
    executable = find_executable('glab')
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


def _run_gitlab_validation(
    *,
    root: Path,
    validator: str,
    pipeline_file: str,
    dry_run: bool = False,
    include_jobs: bool = False,
    ref: str = '',
    extra_args: Optional[Sequence[str]] = None,
) -> int:
    """Execute GitLab CI validation via the selected backend."""
    command = _build_gitlab_validation_command(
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


def __getattr__(name: str):
    """Provide compatibility access for legacy GitLab CI helper names."""
    legacy_members = (
        ('list_gitlab_ci_targets', _list_gitlab_ci_targets),
        ('gitlab_validator_available', _gitlab_validator_available),
        ('available_gitlab_validators', _available_gitlab_validators),
        ('resolve_gitlab_validator_backend', _resolve_gitlab_validator_backend),
        ('build_gitlab_validation_command', _build_gitlab_validation_command),
        ('run_gitlab_validation', _run_gitlab_validation),
    )
    for key, value in legacy_members:
        if name == key:
            return value
    raise AttributeError(name)
