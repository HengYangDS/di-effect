"""Process command discovery helpers.

Responsibility: resolve local executables, OpenSpec launchers, and config paths for process commands.
Usage: import from command builders and CLI surfaces that need canonical executable discovery.
Boundary: resolution only; command execution and human-facing reporting stay in sibling modules.
"""

# ============================================================================
# Imports
# ============================================================================

import os
import shutil
import sys
from pathlib import Path
from typing import List
from typing import Optional
from typing import Sequence
from typing import Tuple
from typing import overload

from typing_extensions import Literal

from di_effect_stdlib.io.paths import format_path
from di_effect_tooling.cli.reporting.presentation import section_payload
from di_effect_tooling.cli.reporting.structured import emit_structured_report

# ============================================================================
# Public API
# ============================================================================


def resolve_config_path(
    path: Path,
    *,
    root: Path,
    label: str = 'Config',
) -> Optional[Path]:
    """Resolve a config file path and report when missing."""
    config_file = Path(path).resolve()
    if config_file.exists():
        return config_file
    _emit_process_issue_report(
        f'{label} Not Found',
        rows=[('Path', format_path(config_file, root))],
    )
    return None


def require_executable(name: str, *, install_hint: str) -> Optional[str]:
    """Return the executable path or emit an install hint."""
    executable = find_executable(name)
    if executable:
        return executable
    _emit_process_issue_report(
        'Executable Not Available',
        rows=[('Name', name)],
        hint=install_hint,
    )
    return None


def find_executable(name: str) -> Optional[str]:
    """Return the executable path or ``None`` when missing."""
    return shutil.which(name) or _find_interpreter_sibling_executable(name)


def resolve_windows_powershell_host(*, required: bool = True) -> Optional[str]:
    """Return the preferred PowerShell host available on PATH."""
    for candidate in ('pwsh', 'powershell', 'powershell.exe'):
        resolved = find_executable(candidate)
        if resolved:
            return resolved
    if required:
        raise RuntimeError(
            'No PowerShell host found on PATH; install PowerShell or add pwsh/powershell to PATH.'
        )
    return None


def resolve_local_openspec_command(
    *,
    strict_powershell_host: bool = False,
) -> Optional[List[str]]:
    """Resolve the local OpenSpec CLI command for the current host."""
    for candidate in ('openspec.cmd', 'openspec.exe', 'openspec'):
        resolved = find_executable(candidate)
        if resolved:
            return [resolved]
    resolved_ps1 = find_executable('openspec.ps1')
    if not resolved_ps1:
        return None
    powershell = resolve_windows_powershell_host(required=False)
    if powershell:
        return [powershell, '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', resolved_ps1]
    if strict_powershell_host:
        raise RuntimeError(
            'Found openspec.ps1 but no PowerShell host is available on PATH. '
            'Install PowerShell or add pwsh/powershell to PATH.'
        )
    return None


def resolve_openspec_command(*, strict_powershell_host: bool = False) -> List[str]:
    """Resolve the preferred OpenSpec CLI command for the current host."""
    resolved = resolve_local_openspec_command(strict_powershell_host=strict_powershell_host)
    if resolved is not None:
        return resolved
    npx_openspec = resolve_npx_command(
        '@fission-ai/openspec',
        install_hint=(
            'Install OpenSpec CLI globally with `npm install -g @fission-ai/openspec` '
            'or ensure Node.js/npm is available so `npx --yes @fission-ai/openspec` can run.'
        ),
        required=False,
    )
    if npx_openspec is not None:
        return list(npx_openspec)
    raise RuntimeError(
        'OpenSpec CLI is not available. Install `@fission-ai/openspec` globally or ensure '
        '`npx --yes @fission-ai/openspec` can run on PATH.'
    )


def build_npx_command(
    package: str,
    *,
    exec_name: Optional[str] = None,
) -> Sequence[str]:
    """Build an npx-backed command without requiring the executable during planning."""
    if exec_name:
        executable = shutil.which(exec_name)
        if executable:
            return [executable]
    npx = shutil.which('npx')
    if npx:
        return [npx, '--yes', package]
    return ['npx', '--yes', package]


@overload
def resolve_npx_command(
    package: str,
    *,
    exec_name: Optional[str] = ...,
    install_hint: str,
    required: Literal[True] = ...,
) -> Sequence[str]:
    """Resolve a required npx-backed command."""


@overload
def resolve_npx_command(
    package: str,
    *,
    exec_name: Optional[str] = ...,
    install_hint: str,
    required: Literal[False],
) -> Optional[Sequence[str]]:
    """Resolve an optional npx-backed command."""


def resolve_npx_command(
    package: str,
    *,
    exec_name: Optional[str] = None,
    install_hint: str,
    required: bool = True,
) -> Optional[Sequence[str]]:
    """Resolve an npx command for a package."""
    if exec_name:
        executable = shutil.which(exec_name)
        if executable:
            return [executable]
    npx = shutil.which('npx')
    if npx:
        return [npx, '--yes', package]
    if not required:
        return None
    rows = [('Package', package)]
    if exec_name:
        rows.append(('Executable', exec_name))
    _emit_process_issue_report(
        'NPX Package Not Available',
        rows=rows,
        hint=install_hint,
    )
    raise SystemExit(1)


# ============================================================================
# Private Helpers
# ============================================================================


def _emit_process_issue_report(
    title: str,
    *,
    rows: Sequence[Tuple[str, object]],
    hint: Optional[str] = None,
) -> None:
    sections = [
        section_payload('Summary', rows=rows),
        *([] if not hint else [section_payload('Hint', bullets=[hint])]),
    ]
    emit_structured_report(
        title,
        sections,
        level='error',
        report_type='process_issue',
    )


def _find_interpreter_sibling_executable(name: str) -> Optional[str]:
    executable_name = str(name or '').strip()
    if not executable_name:
        return None
    executable_dirs = list(
        dict.fromkeys(
            (
                Path(sys.executable).expanduser().parent,
                Path(sys.executable).expanduser().resolve().parent,
            )
        )
    )
    for candidate_name in _interpreter_sibling_candidate_names(executable_name):
        for executable_dir in executable_dirs:
            candidate = executable_dir / candidate_name
            if candidate.is_file():
                return str(candidate)
    return None


def _interpreter_sibling_candidate_names(name: str) -> Tuple[str, ...]:
    candidates = [name]
    lowered = name.lower()
    if os.name == 'nt' and not lowered.endswith(('.exe', '.cmd', '.bat', '.com')):
        candidates.extend([name + '.exe', name + '.cmd'])
    return tuple(dict.fromkeys(candidates))
