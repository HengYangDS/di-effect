#!/usr/bin/env python
"""Enforce canonical action profile contracts for governed command surfaces."""

# ============================================================================
# Imports
# ============================================================================

import ast
from pathlib import Path
from typing import List
from typing import Optional
from typing import Tuple
from typing import cast

import di_effect_tooling.repo.policy.contracts.action_profiles as action_profile_contracts
from di_effect_compat.runtime.attrs import frozen
from di_effect_stdlib.io.text import read_text
from di_effect_tooling.cli.reporting.checks.root_issue_check import RootIssueCheck
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)
from di_effect_tooling.repo.runtime.command_plane_registry.resolution.lookup import (
    resolve_command_plane_command_spec_for_tool,
)
from di_effect_tooling.repo.runtime.entrypoints.delegation import extract_delegated_main_module_tree
from di_effect_tooling.repo.runtime.policy.profiles.action import load_action_profile

# ============================================================================
# Types and Constants
# ============================================================================

_ACTION_LOADER_MODULE = 'di_effect_tooling.repo.runtime.policy.profiles.action'
_ACTION_LOADER_FUNCTION = 'load_action_profile'
_ACTION_PROFILE_ID_NAMES = ('_ACTION_PROFILE_ID', 'ACTION_PROFILE_ID')
_PROFILE_LOADER_NAMES = ('_PROFILE', 'PROFILE')
_CONTRACT_MODULE_SUFFIXES = ('.defaults', '.profile', '.config', '._config')

# ============================================================================
# Public API
# ============================================================================


@frozen
class ActionProfileUsage:
    """Canonical action-profile usage extracted from one command surface."""

    loader_imported: bool = False
    loader_called: bool = False
    profile_id: Optional[str] = None
    profile_id_ref: Optional[str] = None


# ============================================================================
# Private Helpers
# ============================================================================


def _action_profile_contract_rows() -> Tuple[action_profile_contracts.ActionProfileContract, ...]:
    return cast(
        Tuple[action_profile_contracts.ActionProfileContract, ...],
        action_profile_contracts.ACTION_PROFILE_CONTRACT_ROWS,
    )


def _call_name(node: ast.AST) -> Optional[str]:
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        return node.attr
    return None


def _extract_string(node: Optional[ast.AST]) -> Optional[str]:
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return str(node.value).strip()
    return None


def _extract_assignment_name(node: ast.AST) -> Optional[str]:
    if (
        isinstance(node, ast.Assign)
        and len(node.targets) == 1
        and isinstance(node.targets[0], ast.Name)
    ):
        return node.targets[0].id
    if isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
        return node.target.id
    return None


def _extract_assignment_value(node: ast.AST) -> Optional[ast.AST]:
    if isinstance(node, ast.Assign):
        return node.value
    if isinstance(node, ast.AnnAssign):
        return node.value
    return None


def _loader_import_is_present(node: ast.AST) -> bool:
    return (
        isinstance(node, ast.ImportFrom)
        and node.module == _ACTION_LOADER_MODULE
        and any(alias.name == _ACTION_LOADER_FUNCTION for alias in node.names)
    )


def _extract_loader_call(module_tree: ast.Module) -> Optional[ast.Call]:
    for node in module_tree.body:
        if _extract_assignment_name(node) not in _PROFILE_LOADER_NAMES:
            continue
        value = _extract_assignment_value(node)
        if isinstance(value, ast.Call) and _call_name(value.func) == _ACTION_LOADER_FUNCTION:
            return value
    return None


def _loader_call_profile_id_ref(call: ast.Call) -> Optional[str]:
    action_id_node: Optional[ast.AST] = call.args[0] if call.args else None
    for keyword in call.keywords:
        if keyword.arg == 'action_id':
            action_id_node = keyword.value
            break
    if isinstance(action_id_node, ast.Name):
        return action_id_node.id
    return None


def _module_source_path(root: Path, module_name: str) -> Optional[Path]:
    module_rel = Path(*module_name.split('.'))
    candidates = [
        root / module_rel.with_suffix('.py'),
        root / module_rel / '__init__.py',
    ]
    packages_root = root / 'packages'
    if packages_root.is_dir():
        for src_root in sorted(packages_root.glob('*/src')):
            candidates.extend(
                (
                    src_root / module_rel.with_suffix('.py'),
                    src_root / module_rel / '__init__.py',
                )
            )
    for candidate in candidates:
        if candidate.is_file():
            return candidate
    return None


def _extract_imported_contract_modules(tree: ast.Module) -> Tuple[str, ...]:
    modules: List[str] = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.ImportFrom) or node.level != 0 or not node.module:
            continue
        module_name = str(node.module).strip()
        if any(module_name.endswith(suffix) for suffix in _CONTRACT_MODULE_SUFFIXES):
            modules.append(module_name)
    return tuple(modules)


def _contract_source_paths(root: Path, surface_path: Path) -> Tuple[Path, ...]:
    sources: List[Path] = []
    seen = set()

    def _add_source(path: Optional[Path]) -> None:
        if path is None or path in seen or not path.is_file():
            return
        seen.add(path)
        sources.append(path)
        for sibling_name in ('_config.py', 'config.py', 'defaults.py', 'profile.py'):
            _add_source(path.parent / sibling_name)

    _add_source(surface_path)
    index = 0
    while index < len(sources):
        source_path = sources[index]
        index += 1
        tree = ast.parse(read_text(source_path, encoding='utf-8'), filename=source_path.as_posix())
        for module_name in _extract_imported_contract_modules(tree):
            _add_source(_module_source_path(root, module_name))
        delegated_module = extract_delegated_main_module_tree(tree)
        if delegated_module:
            _add_source(_module_source_path(root, delegated_module))
    return tuple(sources)


def _extract_surface_usage(root: Path, path: Path) -> ActionProfileUsage:
    loader_imported = False
    loader_called = False
    profile_id: Optional[str] = None
    profile_id_ref: Optional[str] = None
    for source_path in _contract_source_paths(root, path):
        tree = ast.parse(read_text(source_path, encoding='utf-8'), filename=source_path.as_posix())
        loader_imported = loader_imported or any(
            _loader_import_is_present(node) for node in tree.body
        )
        for node in tree.body:
            if _extract_assignment_name(node) in _ACTION_PROFILE_ID_NAMES:
                profile_id = _extract_string(_extract_assignment_value(node)) or profile_id
        call = _extract_loader_call(tree)
        if call is not None:
            loader_called = True
            profile_id_ref = _loader_call_profile_id_ref(call) or profile_id_ref
    return ActionProfileUsage(
        loader_imported=loader_imported,
        loader_called=loader_called,
        profile_id=profile_id,
        profile_id_ref=profile_id_ref,
    )


def _resolve_surface_source_path(root: Path, surface: str) -> Optional[Path]:
    kind, separator, ref = str(surface or '').partition(':')
    if separator != ':' or not ref:
        return None
    if kind == 'command':
        spec = resolve_command_plane_command_spec_for_tool(ref)
        if spec is None:
            return None
        return _module_source_path(root, spec.module)
    return None


def _validate_usage(
    row: action_profile_contracts.ActionProfileContract,
    usage: ActionProfileUsage,
) -> List[str]:
    issues: List[str] = []
    if not usage.loader_imported:
        issues.append(f'{row.surface}: missing direct import for {_ACTION_LOADER_FUNCTION}')
    if not usage.loader_called:
        issues.append(
            f'{row.surface}: missing _PROFILE = {_ACTION_LOADER_FUNCTION}(_ACTION_PROFILE_ID)'
        )
    if usage.profile_id != row.action_id:
        issues.append(
            f'{row.surface}: ACTION_PROFILE_ID/_ACTION_PROFILE_ID must be {row.action_id!r}'
        )
    if usage.loader_called and usage.profile_id_ref not in _ACTION_PROFILE_ID_NAMES:
        issues.append(
            f'{row.surface}: {_ACTION_LOADER_FUNCTION} must reference one of '
            f'{", ".join(_ACTION_PROFILE_ID_NAMES)}'
        )
    return issues


def _validate_profile_file(
    root: Path,
    row: action_profile_contracts.ActionProfileContract,
) -> List[str]:
    profile_path = root / row.repo_profile
    if not profile_path.is_file():
        return [f'{row.surface}: missing repo override profile {row.repo_profile}']
    if profile_path.suffix != '.toml':
        return [f'{row.surface}: repo override profile must be TOML: {row.repo_profile}']
    try:
        load_action_profile(row.action_id)
    except Exception as exc:  # noqa: BLE001 - surface policy failure to CI
        return [f'{row.surface}: invalid action profile contract: {exc}']
    return []


def _collect_issues(root: Path) -> List[str]:
    issues: List[str] = []
    for row in _action_profile_contract_rows():
        source_path = _resolve_surface_source_path(root, row.surface)
        if source_path is None or not source_path.is_file():
            issues.append(f'missing surface: {row.surface}')
            continue
        try:
            usage = _extract_surface_usage(root, source_path)
        except (OSError, SyntaxError, UnicodeDecodeError) as exc:
            issues.append(f'{row.surface}: unable to inspect action surface contract: {exc}')
            continue
        issues.extend(_validate_usage(row, usage))
        issues.extend(_validate_profile_file(root, row))
    return issues


def _summary_rows(_root: Path) -> Tuple[Tuple[str, object], ...]:
    return (('Surfaces', len(_action_profile_contract_rows())),)


# ============================================================================
# Module State
# ============================================================================

CLI_CHECK = RootIssueCheck(
    'Action Profile Contract',
    collect_issues=_collect_issues,
    rows_provider=_summary_rows,
    hint='Use the action-profile SSOT through load_action_profile(_ACTION_PROFILE_ID).',
    success_title='Action profile contract',
    usage=build_command_plane_tool_text('repo.check.governance.action-profile-contracts'),
    description='Enforce action profile contracts for governed automation surfaces.',
)
