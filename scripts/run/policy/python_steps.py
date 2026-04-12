"""Policy step helpers for Python quality gates."""

# ============================================================================
# Imports
# ============================================================================

import sys
from pathlib import Path
from typing import TYPE_CHECKING
from typing import List
from typing import Optional

from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.lint.paths import DOCSTR_COVERAGE_CONFIG
from di_effect_tooling.lint.paths import DOCSTR_COVERAGE_STRICT_CONFIG
from scripts.run.policy import shared as policy_shared
from scripts.run.policy import targets as policy_targets

# ============================================================================
# Type Checking
# ============================================================================

if TYPE_CHECKING:
    from typing import Any

    append_docstr_coverage_step: Any
    append_mypy_step: Any
    append_public_import_contracts_step: Any
    append_pydoclint_step: Any
    append_ty_step: Any
    build_py36_step: Any

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'append_docstr_coverage_step',
    'append_mypy_step',
    'append_public_import_contracts_step',
    'append_pydoclint_step',
    'append_ty_step',
    'build_py36_step',
]

# ============================================================================
# Helpers
# ============================================================================


def _append_diff_window(command: List[str], *, base: Optional[str], head: Optional[str]) -> None:
    """Append diff-window flags in stable order."""
    if base:
        command.extend(['--base', base])
    if head:
        command.extend(['--head', head])


def _append_changed_scope(command: List[str], *, base: Optional[str], head: Optional[str]) -> None:
    """Append changed-only flags with optional diff window."""
    command.append('--changed-only')
    _append_diff_window(command, base=base, head=head)


def _extend_scoped_targets(
    command: List[str],
    targets: Optional[List[str]],
    *,
    label: str,
) -> bool:
    """Extend a command with inline targets when still under the shared budget."""
    if not targets:
        return False
    if policy_targets.should_inline_targets(targets):
        command.extend(targets)
        return True
    emit_line('{0} targets too long for inline args; using full-scope fallback.'.format(label))
    return False


def _append_pydoclint_step(
    steps: List[dict],
    *,
    root: Path,
    changed_only: bool,
    changed_files: Optional[List[str]],
) -> None:
    """Append pydoclint step when scoped targets exist or full-scope fallback is required."""
    _ = changed_only
    pydoclint_targets: Optional[List[str]] = None
    if changed_files is not None:
        pydoclint_targets = policy_targets.collect_pydoclint_targets(root, changed_files)
        if not pydoclint_targets:
            return
    command = [sys.executable, 'scripts/run/run_pydoclint.py']
    _extend_scoped_targets(command, pydoclint_targets, label='pydoclint')
    steps.append(policy_shared.make_step('Check pydoclint', command, requires=['python']))


def _append_docstr_coverage_step(
    steps: List[dict],
    *,
    root: Path,
    changed_only: bool,
    changed_files: Optional[List[str]],
) -> None:
    """Append docstring-coverage step when scoped targets exist."""
    docstr_targets: Optional[List[str]] = None
    if changed_only and changed_files is not None:
        docstr_targets = policy_targets.collect_docstr_targets(root, changed_files)
        if not docstr_targets:
            return
    config_path = DOCSTR_COVERAGE_STRICT_CONFIG if changed_only else DOCSTR_COVERAGE_CONFIG
    command = [
        sys.executable,
        'scripts/run/run_docstr_coverage.py',
        '--docstr-config',
        str(config_path),
    ]
    _extend_scoped_targets(command, docstr_targets, label='docstring coverage')
    steps.append(policy_shared.make_step('Check docstring coverage', command, requires=['python']))


def _append_public_import_contracts_step(
    steps: List[dict],
    *,
    root: Path,
    changed_only: bool,
    changed_files: Optional[List[str]],
) -> None:
    """Append public import contract step for relevant markdown and Python changes."""
    _ = root
    targets: Optional[List[str]] = None
    if changed_only and changed_files is not None:
        allowed_paths = ('docs/', 'examples/', 'packages/', 'scripts/', 'tests/', 'tools/')
        targets = sorted(
            {
                path
                for path in changed_files
                if path == 'README.md'
                or (
                    path.endswith('.md')
                    and (
                        path.startswith(('docs/', 'examples/', 'packages/')) or path == 'README.md'
                    )
                )
                or (path.endswith('.py') and path.startswith(allowed_paths))
            }
        )
        if not targets:
            return
    command = [sys.executable, 'scripts/checks/check_public_import_contracts.py']
    _extend_scoped_targets(command, targets, label='public import contracts')
    steps.append(policy_shared.make_step('Check public import contracts', command))


def _append_mypy_step(
    steps: List[dict],
    *,
    root: Path,
    changed_files: Optional[List[str]],
    mypy_changed_only: bool,
) -> None:
    """Append mypy step for changed package targets."""
    mypy_targets: Optional[List[str]] = None
    if mypy_changed_only and changed_files is not None:
        mypy_targets = policy_targets.collect_changed_package_python_targets(root, changed_files)
        if not mypy_targets:
            return
    command = [sys.executable, 'scripts/run/run_mypy.py']
    _extend_scoped_targets(command, mypy_targets, label='mypy')
    steps.append(policy_shared.make_step('Check mypy', command, requires=['python', 'pyproject']))


def _append_ty_step(
    steps: List[dict],
    *,
    root: Path,
    changed_files: Optional[List[str]],
    ty_changed_only: bool,
) -> None:
    """Append ty step for changed package targets."""
    if sys.version_info < (3, 8):
        return
    if ty_changed_only and changed_files is None:
        return
    ty_targets: Optional[List[str]] = None
    if ty_changed_only and changed_files is not None:
        ty_targets = policy_targets.collect_changed_package_python_targets(root, changed_files)
        if not ty_targets:
            return
    command = [sys.executable, 'scripts/run/run_ty.py']
    _extend_scoped_targets(command, ty_targets, label='ty')
    steps.append(policy_shared.make_step('Check ty', command, requires=['python', 'pyproject']))


def _build_py36_step(
    root: Path,
    *,
    changed_only: bool,
    changed_files: Optional[List[str]],
    base: Optional[str],
    head: Optional[str],
) -> Optional[dict]:
    """Build py36 compatibility step when applicable."""
    py36_targets: Optional[List[str]] = None
    if changed_only and changed_files is not None:
        py36_targets = policy_targets.collect_py36_targets(root, changed_files)
        if not py36_targets:
            return None
    command = [sys.executable, 'scripts/checks/check_py36_compat.py']
    if py36_targets and not _extend_scoped_targets(
        command,
        py36_targets,
        label='Python 3.6 compatibility',
    ):
        _append_changed_scope(command, base=base, head=head)
    return policy_shared.make_step(
        'Check Python 3.6 compatibility',
        command,
        requires=['python'],
    )


def __getattr__(name: str):
    """Expose stable Python-step helpers without public alias shims."""
    if name in {
        'append_docstr_coverage_step',
        'append_mypy_step',
        'append_public_import_contracts_step',
        'append_pydoclint_step',
        'append_ty_step',
        'build_py36_step',
    }:
        return globals()['_' + name]
    raise AttributeError(name)


# ============================================================================
# Module State
# ============================================================================

globals()['append_docstr_coverage_step'] = _append_docstr_coverage_step
globals()['append_mypy_step'] = _append_mypy_step
globals()['append_public_import_contracts_step'] = _append_public_import_contracts_step
globals()['append_pydoclint_step'] = _append_pydoclint_step
globals()['append_ty_step'] = _append_ty_step
globals()['build_py36_step'] = _build_py36_step
