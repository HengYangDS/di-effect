"""Policy step helpers for Python quality gates."""

# ============================================================================
# Imports
# ============================================================================

import sys
from pathlib import Path
from typing import List
from typing import Optional

from di_effect_tooling.lint.paths import DOCSTR_COVERAGE_CONFIG
from di_effect_tooling.lint.paths import DOCSTR_COVERAGE_STRICT_CONFIG
from scripts.run.policy.shared import make_step
from scripts.run.policy.targets import collect_changed_package_python_targets
from scripts.run.policy.targets import collect_docstr_targets
from scripts.run.policy.targets import collect_pydoclint_targets
from scripts.run.policy.targets import collect_py36_targets

# ============================================================================
# Public API
# ============================================================================


def append_pydoclint_step(
    steps: List[dict],
    *,
    root: Path,
    changed_only: bool,
    changed_files: Optional[List[str]],
) -> None:
    """Append pydoclint step when scoped targets exist."""
    _append_pydoclint_step(
        steps, root=root, changed_only=changed_only, changed_files=changed_files
    )


def append_docstr_coverage_step(
    steps: List[dict],
    *,
    root: Path,
    changed_only: bool,
    changed_files: Optional[List[str]],
) -> None:
    """Append docstring-coverage step when scoped targets exist."""
    _append_docstr_coverage_step(
        steps, root=root, changed_only=changed_only, changed_files=changed_files
    )


def append_mypy_step(
    steps: List[dict],
    *,
    root: Path,
    changed_files: Optional[List[str]],
    mypy_changed_only: bool,
) -> None:
    """Append mypy step for changed package targets."""
    _append_mypy_step(
        steps,
        root=root,
        changed_files=changed_files,
        mypy_changed_only=mypy_changed_only,
    )


def append_ty_step(
    steps: List[dict],
    *,
    root: Path,
    changed_files: Optional[List[str]],
    ty_changed_only: bool,
) -> None:
    """Append ty step for changed package targets."""
    _append_ty_step(
        steps,
        root=root,
        changed_files=changed_files,
        ty_changed_only=ty_changed_only,
    )


def build_py36_step(
    root: Path,
    *,
    changed_only: bool,
    changed_files: Optional[List[str]],
) -> Optional[dict]:
    """Build py36 compatibility step when applicable."""
    return _build_py36_step(root, changed_only=changed_only, changed_files=changed_files)


# ============================================================================
# Helpers
# ============================================================================


def _append_pydoclint_step(
    steps: List[dict],
    *,
    root: Path,
    changed_only: bool,
    changed_files: Optional[List[str]],
) -> None:
    """Append pydoclint step when scoped targets exist."""
    pydoclint_targets: Optional[List[str]] = None
    if changed_only and changed_files is not None:
        pydoclint_targets = collect_pydoclint_targets(root, changed_files)
        if not pydoclint_targets:
            return
    command = [sys.executable, 'scripts/run/run_pydoclint.py']
    if pydoclint_targets:
        command.extend(pydoclint_targets)
    steps.append(make_step('Check pydoclint', command, requires=['python']))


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
        docstr_targets = collect_docstr_targets(root, changed_files)
        if not docstr_targets:
            return
    config_path = DOCSTR_COVERAGE_STRICT_CONFIG if changed_only else DOCSTR_COVERAGE_CONFIG
    command = [
        sys.executable,
        'scripts/run/run_docstr_coverage.py',
        '--docstr-config',
        str(config_path),
    ]
    if docstr_targets:
        command.extend(docstr_targets)
    steps.append(make_step('Check docstring coverage', command, requires=['python']))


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
        mypy_targets = collect_changed_package_python_targets(root, changed_files)
        if not mypy_targets:
            return
    command = [sys.executable, 'scripts/run/run_mypy.py']
    if mypy_targets:
        command.extend(mypy_targets)
    steps.append(make_step('Check mypy', command, requires=['python', 'pyproject']))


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
        ty_targets = collect_changed_package_python_targets(root, changed_files)
        if not ty_targets:
            return
    command = [sys.executable, 'scripts/run/run_ty.py']
    if ty_targets:
        command.extend(ty_targets)
    steps.append(make_step('Check ty', command, requires=['python', 'pyproject']))


def _build_py36_step(
    root: Path,
    *,
    changed_only: bool,
    changed_files: Optional[List[str]],
) -> Optional[dict]:
    """Build py36 compatibility step when applicable."""
    py36_targets: Optional[List[str]] = None
    if changed_only and changed_files is not None:
        py36_targets = collect_py36_targets(root, changed_files)
        if not py36_targets:
            return None
    command = [sys.executable, 'scripts/checks/check_py36_compat.py']
    if py36_targets:
        command.extend(py36_targets)
    return make_step(
        'Check Python 3.6 compatibility',
        command,
        requires=['python'],
    )
