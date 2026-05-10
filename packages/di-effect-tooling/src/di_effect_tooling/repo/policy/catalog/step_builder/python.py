"""Python quality-step helpers for the policy step-builder API.

Responsibility: Build Python-oriented policy steps with scoped-target fallback rules.
Usage: Import from policy step composition when assembling Python quality gates.
Boundary: Command construction only; execution and evidence emission stay outside this module.
"""

# ============================================================================
# Imports
# ============================================================================

import sys
from pathlib import Path
from typing import List
from typing import Optional

import di_effect_tooling.repo.policy.model.step_identity.contracts.imports as policy_step_identity_imports
import di_effect_tooling.repo.policy.model.step_identity.workflow.python as policy_step_identity_python
import di_effect_tooling.repo.policy.scope.targets as policy_targets
from di_effect_tooling.lint.paths.python import DOCSTR_COVERAGE_CONFIG
from di_effect_tooling.lint.paths.python import DOCSTR_COVERAGE_STRICT_CONFIG
from di_effect_tooling.repo.policy.catalog.registry.steps import build_policy_step
from di_effect_tooling.repo.policy.catalog.registry.steps import build_policy_tool_command
from di_effect_tooling.repo.runtime.commands.checks.repo.portability import (
    build_repo_portability_check_command,
)

from .commands import _append_changed_scope
from .commands import _extend_scoped_targets

# ============================================================================
# Private Helpers
# ============================================================================


def _append_pydoclint_step(
    steps: List[dict],
    *,
    root: Path,
    changed_only: bool,
    changed_files: Optional[List[str]],
) -> None:
    _ = changed_only
    pydoclint_targets: Optional[List[str]] = None
    if changed_files is not None:
        pydoclint_targets = policy_targets._collect_pydoclint_targets(root, changed_files)
        if not pydoclint_targets:
            return
    command = build_policy_tool_command('repo.check.quality.pydoclint')
    _extend_scoped_targets(command, pydoclint_targets, label='pydoclint', root=root)
    steps.append(
        build_policy_step(
            'Check pydoclint',
            command,
            requires=['python'],
            step_id=policy_step_identity_python.STEP_ID_PYDOCLINT,
        )
    )


def _append_docstr_coverage_step(
    steps: List[dict],
    *,
    root: Path,
    changed_only: bool,
    changed_files: Optional[List[str]],
) -> None:
    docstr_targets: Optional[List[str]] = None
    if changed_only and changed_files is not None:
        docstr_targets = policy_targets._collect_docstr_targets(root, changed_files)
        if not docstr_targets:
            return
    config_path = DOCSTR_COVERAGE_STRICT_CONFIG if changed_only else DOCSTR_COVERAGE_CONFIG
    command = build_policy_tool_command(
        'repo.check.quality.docstr-coverage',
        '--docstr-config',
        str(config_path),
    )
    _extend_scoped_targets(command, docstr_targets, label='docstring coverage', root=root)
    steps.append(
        build_policy_step(
            'Check docstring coverage',
            command,
            requires=['python'],
            step_id=policy_step_identity_python.STEP_ID_PYTHON_DOCSTRING_COVERAGE,
        )
    )


def _append_public_import_contracts_step(
    steps: List[dict],
    *,
    root: Path,
    changed_only: bool,
    changed_files: Optional[List[str]],
) -> None:
    _ = root
    targets: Optional[List[str]] = None
    if (
        changed_only
        and changed_files is not None
        and not policy_targets._requires_full_public_import_contracts_scan(changed_files)
    ):
        targets = policy_targets._collect_public_import_contract_targets(changed_files)
        if not targets:
            return
    command = build_policy_tool_command('repo.check.imports.public')
    _extend_scoped_targets(command, targets, label='public import contracts')
    steps.append(
        build_policy_step(
            'Check public import contracts',
            command,
            step_id=policy_step_identity_imports.STEP_ID_PUBLIC_IMPORT_CONTRACTS,
        )
    )


def _append_import_style_step(
    steps: List[dict],
    *,
    root: Path,
    changed_only: bool,
    changed_files: Optional[List[str]],
) -> None:
    _ = root
    targets: Optional[List[str]] = None
    if (
        changed_only
        and changed_files is not None
        and not policy_targets._requires_full_import_style_scan(changed_files)
    ):
        targets = policy_targets._collect_import_style_targets(root, changed_files)
        if not targets:
            return
    command = build_policy_tool_command('repo.check.imports.style')
    _extend_scoped_targets(command, targets, label='import style')
    steps.append(
        build_policy_step(
            'Check import style',
            command,
            requires=['python', 'markdown'],
            step_id=policy_step_identity_imports.STEP_ID_IMPORT_STYLE,
        )
    )


def _append_mypy_step(
    steps: List[dict],
    *,
    root: Path,
    changed_files: Optional[List[str]],
    mypy_changed_only: bool,
) -> None:
    mypy_targets: Optional[List[str]] = None
    if mypy_changed_only and changed_files is not None:
        mypy_targets = policy_targets._collect_changed_package_python_targets(root, changed_files)
        if not mypy_targets:
            return
    command = build_policy_tool_command(
        'repo.check.quality.mypy',
        '--no-daemon',
    )
    _extend_scoped_targets(command, mypy_targets, label='mypy', root=root)
    steps.append(
        build_policy_step(
            'Check mypy',
            command,
            requires=['python', 'pyproject'],
            step_id=policy_step_identity_python.STEP_ID_MYPY,
        )
    )


def _append_ty_step(
    steps: List[dict],
    *,
    root: Path,
    changed_files: Optional[List[str]],
    ty_changed_only: bool,
) -> None:
    if sys.version_info < (3, 8):
        return
    if ty_changed_only and changed_files is None:
        return
    ty_targets: Optional[List[str]] = None
    if ty_changed_only and changed_files is not None:
        ty_targets = policy_targets._collect_changed_package_python_targets(root, changed_files)
        if not ty_targets:
            return
    command = build_policy_tool_command('repo.check.quality.ty')
    _extend_scoped_targets(command, ty_targets, label='ty', root=root)
    steps.append(
        build_policy_step(
            'Check ty',
            command,
            requires=['python', 'pyproject'],
            step_id=policy_step_identity_python.STEP_ID_TY,
        )
    )


def _build_py36_step(
    root: Path,
    *,
    changed_only: bool,
    changed_files: Optional[List[str]],
    base: Optional[str],
    head: Optional[str],
) -> Optional[dict]:
    py36_targets: Optional[List[str]] = None
    if changed_only and changed_files is not None:
        py36_targets = policy_targets._collect_py36_targets(root, changed_files)
        if not py36_targets:
            return None
    command = build_repo_portability_check_command('py36')
    if py36_targets and not _extend_scoped_targets(
        command,
        py36_targets,
        label='Python 3.6 compatibility',
        root=root,
    ):
        _append_changed_scope(command, base=base, head=head)
    return build_policy_step(
        'Check Python 3.6 compatibility',
        command,
        requires=['python'],
        step_id=policy_step_identity_python.STEP_ID_PY36_COMPAT,
    )
