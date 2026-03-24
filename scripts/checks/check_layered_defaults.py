#!/usr/bin/env python
"""Enforce layered TOML defaults for migrated automation scripts."""

# ============================================================================
# Imports
# ============================================================================

import ast
from pathlib import Path
from typing import Dict
from typing import List
from typing import Optional
from typing import Sequence
from typing import Tuple

from di_effect_stdlib.io.text import read_text
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.repo.layered_defaults_policy import (
    LAYERED_DEFAULTS_FORBIDDEN_CONSTANT_PREFIXES,
)
from di_effect_tooling.repo.layered_defaults_policy import LAYERED_DEFAULTS_LOADER_FUNCTION
from di_effect_tooling.repo.layered_defaults_policy import LAYERED_DEFAULTS_LOADER_MODULE
from di_effect_tooling.repo.layered_defaults_policy import LAYERED_DEFAULTS_LOADER_PACKAGE
from di_effect_tooling.repo.layered_defaults_policy import LAYERED_DEFAULTS_PROFILE_ROWS
from di_effect_tooling.repo.policy_loader import load_toml_pkgdata_profile_strict
from di_effect_tooling.repo.policy_loader import normalize_rel_path
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Types
# ============================================================================

ScriptContract = Dict[str, object]

# ============================================================================
# Helpers
# ============================================================================


def _call_name(node: ast.AST) -> Optional[str]:
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        return node.attr
    return None


def _extract_string(node: ast.AST) -> Optional[str]:
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return str(node.value).strip()
    return None


def _extract_path_value(node: ast.AST) -> Optional[str]:
    if not isinstance(node, ast.Call):
        return None
    if _call_name(node.func) != 'Path' or len(node.args) != 1:
        return None
    raw = _extract_string(node.args[0])
    if raw is None:
        return None
    return normalize_rel_path(raw)


def _extract_string_tuple(node: ast.AST) -> Optional[Tuple[str, ...]]:
    if not isinstance(node, (ast.Tuple, ast.List)):
        return None
    values = []
    for item in node.elts:
        text = _extract_string(item)
        if text is None:
            return None
        values.append(text)
    return tuple(values)


def _extract_assignment_name(node: ast.AST) -> Optional[str]:
    if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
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


def _extract_loader_call(module_tree: ast.Module) -> Optional[ast.Call]:
    for node in module_tree.body:
        name = _extract_assignment_name(node)
        if name != '_PROFILE':
            continue
        value = _extract_assignment_value(node)
        if isinstance(value, ast.Call) and _call_name(value.func) == LAYERED_DEFAULTS_LOADER_FUNCTION:
            return value
    return None


def _extract_script_contract(path: Path) -> ScriptContract:
    text = read_text(path, encoding='utf-8', errors='replace')
    tree = ast.parse(text, filename=path.as_posix())
    contract: ScriptContract = {
        'loader_imported': False,
        'loader_called': False,
        'loader_package': None,
        'loader_pkgdata_rel_ref': None,
        'loader_default_rel_ref': None,
        'loader_env_key_ref': None,
        'profile_env': None,
        'profile_default_rel': None,
        'profile_pkgdata_rel': None,
        'forbidden_constants': [],
    }

    for node in tree.body:
        if isinstance(node, ast.ImportFrom) and node.module == LAYERED_DEFAULTS_LOADER_MODULE:
            if any(alias.name == LAYERED_DEFAULTS_LOADER_FUNCTION for alias in node.names):
                contract['loader_imported'] = True

        name = _extract_assignment_name(node)
        if name is None:
            continue
        if any(name.startswith(prefix) for prefix in LAYERED_DEFAULTS_FORBIDDEN_CONSTANT_PREFIXES):
            forbidden = list(contract['forbidden_constants'])
            forbidden.append(name)
            contract['forbidden_constants'] = forbidden

        value = _extract_assignment_value(node)
        if value is None:
            continue
        if name == '_PROFILE_ENV':
            contract['profile_env'] = _extract_string(value)
        elif name == '_PROFILE_DEFAULT_REL':
            contract['profile_default_rel'] = _extract_path_value(value)
        elif name == '_PROFILE_PKGDATA_REL':
            contract['profile_pkgdata_rel'] = _extract_string_tuple(value)

    call = _extract_loader_call(tree)
    if call is None:
        return contract

    contract['loader_called'] = True
    for keyword in call.keywords:
        if keyword.arg == 'package':
            contract['loader_package'] = _extract_string(keyword.value)
        elif keyword.arg == 'pkgdata_rel' and isinstance(keyword.value, ast.Name):
            contract['loader_pkgdata_rel_ref'] = keyword.value.id
        elif keyword.arg == 'default_rel' and isinstance(keyword.value, ast.Name):
            contract['loader_default_rel_ref'] = keyword.value.id
        elif keyword.arg == 'env_key' and isinstance(keyword.value, ast.Name):
            contract['loader_env_key_ref'] = keyword.value.id
    return contract


def _validate_loader_contract(
    *,
    contract: ScriptContract,
    script: str,
    env_key: str,
    repo_profile: str,
    pkgdata_rel: Tuple[str, ...],
) -> List[str]:
    issues: List[str] = []
    if not bool(contract['loader_imported']):
        issues.append(f'{script}: missing direct import for {LAYERED_DEFAULTS_LOADER_FUNCTION}')
    if not bool(contract['loader_called']):
        issues.append(f'{script}: missing _PROFILE loader call')
        return issues

    if contract['loader_package'] != LAYERED_DEFAULTS_LOADER_PACKAGE:
        issues.append(
            f'{script}: loader package must be {LAYERED_DEFAULTS_LOADER_PACKAGE!r}, '
            f'got {contract["loader_package"]!r}'
        )
    if contract['loader_pkgdata_rel_ref'] != '_PROFILE_PKGDATA_REL':
        issues.append(f'{script}: loader pkgdata_rel must reference _PROFILE_PKGDATA_REL')
    if contract['loader_default_rel_ref'] != '_PROFILE_DEFAULT_REL':
        issues.append(f'{script}: loader default_rel must reference _PROFILE_DEFAULT_REL')
    if contract['loader_env_key_ref'] != '_PROFILE_ENV':
        issues.append(f'{script}: loader env_key must reference _PROFILE_ENV')

    if contract['profile_env'] != env_key:
        issues.append(f'{script}: _PROFILE_ENV must be {env_key!r}')
    if contract['profile_default_rel'] != repo_profile:
        issues.append(f'{script}: _PROFILE_DEFAULT_REL must be Path({repo_profile!r})')
    if contract['profile_pkgdata_rel'] != pkgdata_rel:
        issues.append(f'{script}: _PROFILE_PKGDATA_REL must be {pkgdata_rel!r}')

    for constant_name in list(contract['forbidden_constants']):
        issues.append(
            f'{script}: remove script-local collaboration default constant {constant_name}; '
            f'use layered TOML profile data instead'
        )
    return issues


def _validate_profile_files(
    *,
    root: Path,
    script: str,
    repo_profile: str,
    pkgdata_rel: Tuple[str, ...],
) -> List[str]:
    issues: List[str] = []
    profile_path = root / repo_profile
    if not profile_path.is_file():
        issues.append(f'{script}: missing repo override profile {repo_profile}')
        return issues
    if profile_path.suffix != '.toml':
        issues.append(f'{script}: repo override profile must be TOML: {repo_profile}')
        return issues
    try:
        load_toml_pkgdata_profile_strict(
            package=LAYERED_DEFAULTS_LOADER_PACKAGE,
            pkgdata_rel=pkgdata_rel,
            default_rel=Path(repo_profile),
        )
    except Exception as exc:  # noqa: BLE001 - surface policy failure to CI
        issues.append(f'{script}: invalid layered profile contract: {exc}')
    return issues


def _collect_issues(root: Path) -> List[str]:
    issues: List[str] = []
    for script, env_key, repo_profile, pkgdata_rel in LAYERED_DEFAULTS_PROFILE_ROWS:
        script_path = root / script
        if not script_path.is_file():
            issues.append(f'missing script: {script}')
            continue
        try:
            contract = _extract_script_contract(script_path)
        except (OSError, SyntaxError, UnicodeDecodeError) as exc:
            issues.append(f'{script}: unable to inspect script contract: {exc}')
            continue
        issues.extend(
            _validate_loader_contract(
                contract=contract,
                script=script,
                env_key=env_key,
                repo_profile=repo_profile,
                pkgdata_rel=pkgdata_rel,
            )
        )
        issues.extend(
            _validate_profile_files(
                root=root,
                script=script,
                repo_profile=repo_profile,
                pkgdata_rel=pkgdata_rel,
            )
        )
    return issues


# ============================================================================
# Main
# ============================================================================


def main(argv: Optional[Sequence[str]] = None) -> int:
    """CLI entrypoint."""
    _ = argv
    root = repo_root()
    issues = _collect_issues(root)
    if issues:
        emit_line('Layered defaults check failed:')
        for issue in issues:
            emit_line(f'- {issue}')
        emit_line('')
        emit_line(
            'Use pkgdata baseline TOML + tracked repo TOML override + optional env override; '
            'do not keep collaboration defaults as script-local constants.'
        )
        return 1
    emit_line('Layered defaults check passed.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
