"""Tests for public import contract scan helpers."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import List

import pytest

import di_effect_tooling.repo.policy.checks.surfaces.imports.public as module
import di_effect_tooling.repo.policy.contracts.imports.public.loading.contracts as public_import_policy
from di_effect_stdlib.io.text import write_text

# ============================================================================
# Private Helpers
# ============================================================================


def _write(path: Path, content: str) -> Path:
    write_text(path, content, encoding='utf-8', ensure_parent=True)
    return path


def _write_module(root: Path, package: str, module_name: str, content: str) -> Path:
    src_root = root / 'packages' / package / 'src'
    module_file = src_root.joinpath(*module_name.split('.')).with_suffix('.py')
    module_file.parent.mkdir(parents=True, exist_ok=True)
    package_parts = module_name.split('.')[:-1]
    for index in range(len(package_parts)):
        package_dir = src_root.joinpath(*package_parts[: index + 1])
        init_file = package_dir / '__init__.py'
        if not init_file.exists():
            write_text(init_file, '"""Boundary-only package."""\n', encoding='utf-8')
    write_text(module_file, content, encoding='utf-8')
    return module_file


def _scan_markdown(rel_path: str, text: str) -> List[str]:
    contracts_by_symbol = {
        contract.symbol: contract
        for contract in public_import_policy.PUBLIC_IMPORT_CONTRACTS_CONTRACTS
    }
    module_contracts_by_module = {
        contract.module: contract
        for contract in public_import_policy.PUBLIC_IMPORT_MODULE_CONTRACTS
    }
    return module._scan_markdown(  # noqa: SLF001
        rel_path,
        text,
        contracts_by_symbol=contracts_by_symbol,
        module_contracts_by_module=module_contracts_by_module,
    )


# ============================================================================
# Tests
# ============================================================================


def test_scan_markdown_flags_package_root_symbol_forwarding() -> None:
    issues = _scan_markdown(
        'README.md',
        '```python\nfrom di_effect_core import Injector\n```\n',
    )

    assert len(issues) == 1
    assert 'README.md:2:' in issues[0]
    assert 'from di_effect_core.injector.variants.core import Injector' in issues[0]


def test_scan_markdown_flags_multiple_package_root_symbol_forwarding() -> None:
    issues = _scan_markdown(
        'README.md',
        '```python\nfrom di_effect_data import StepSpec, pipeline\n```\n',
    )

    assert len(issues) == 2
    assert all('README.md:2:' in issue for issue in issues)
    assert any(
        'from di_effect_data.pipeline.spec.core import StepSpec' in issue for issue in issues
    )
    assert any(
        'from di_effect_data.pipeline.dsl.steps import pipeline' in issue for issue in issues
    )


def test_scan_markdown_flags_nested_exception_namespace_forwarding() -> None:
    issues = _scan_markdown(
        'README.md',
        '```python\nfrom di_effect_core.exceptions import DependencyCycleError\n```\n',
    )

    assert len(issues) == 1
    assert 'README.md:2:' in issues[0]
    assert (
        'from di_effect_core.exceptions.resolution.cycle import DependencyCycleError' in issues[0]
    )


def test_scan_markdown_allows_negative_example_context() -> None:
    issues = _scan_markdown(
        'README.md',
        '\n'.join(
            [
                '```python',
                '# wrong: package root does not forward Injector',
                'from di_effect_core import Injector',
                '```',
                '',
            ]
        ),
    )

    assert issues == []


def test_collect_issues_scans_python_files_when_explicitly_targeted(tmp_path: Path) -> None:
    source = _write(
        tmp_path / 'demo.py',
        'from di_effect_core.result import Result\n',
    )

    issues = module.collect_public_import_contract_issues(tmp_path, [source.as_posix()])

    assert len(issues) == 1
    assert 'demo.py:1:' in issues[0]
    assert 'from di_effect_core.result.base import Result' in issues[0]


def test_collect_issues_skips_target_removed_after_resolution(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    source = _write(
        tmp_path / 'demo.py',
        'from di_effect_core.result import Result\n',
    )
    monkeypatch.setattr(module, 'iter_supported_targets', lambda root, paths: (source,))
    source.unlink()

    issues = module.collect_public_import_contract_issues(tmp_path, ['demo.py'])

    assert issues == []


def test_collect_issues_skips_files_without_import_tokens(tmp_path: Path) -> None:
    source = _write(tmp_path / 'demo.py', 'value = "di_effect_core Result"\n')

    issues = module.collect_public_import_contract_issues(tmp_path, [source.as_posix()])

    assert issues == []


def test_collect_issues_ignores_module_namespace_style_cases(tmp_path: Path) -> None:
    _write_module(
        tmp_path,
        'di-effect-demo',
        'di_effect_demo.constants',
        '"""Concrete constants module."""\n',
    )
    source = _write(
        tmp_path / 'demo.py',
        'from di_effect_demo import constants\n',
    )

    issues = module.collect_public_import_contract_issues(tmp_path, [source.as_posix()])

    assert issues == []


def test_collect_issues_flags_task_worktree_bootstrap_root_symbol_import(tmp_path: Path) -> None:
    source = _write(
        tmp_path / 'demo.py',
        'from di_effect_tooling.repo.task_worktree.bootstrap import ensure_task_worktree\n',
    )

    issues = module.collect_public_import_contract_issues(tmp_path, [source.as_posix()])

    assert issues == [
        'demo.py:1: public symbol `ensure_task_worktree` must use `from di_effect_tooling.repo.task_worktree.bootstrap.control import ensure_task_worktree` instead of `from di_effect_tooling.repo.task_worktree.bootstrap import ensure_task_worktree`'
    ]


def test_collect_issues_flags_task_worktree_integration_root_symbol_import(
    tmp_path: Path,
) -> None:
    source = _write(
        tmp_path / 'demo.py',
        'from di_effect_tooling.repo.task_worktree.integration import ensure_integration_worktree\n',
    )

    issues = module.collect_public_import_contract_issues(tmp_path, [source.as_posix()])

    assert issues == [
        'demo.py:1: public symbol `ensure_integration_worktree` must use `from di_effect_tooling.repo.task_worktree.integration.control import ensure_integration_worktree` instead of `from di_effect_tooling.repo.task_worktree.integration import ensure_integration_worktree`'
    ]


def test_collect_issues_flags_task_worktree_post_create_root_symbol_import(
    tmp_path: Path,
) -> None:
    source = _write(
        tmp_path / 'demo.py',
        'from di_effect_tooling.repo.task_worktree.post_create import run_post_create_actions\n',
    )

    issues = module.collect_public_import_contract_issues(tmp_path, [source.as_posix()])

    assert issues == [
        'demo.py:1: public symbol `run_post_create_actions` must use `from di_effect_tooling.repo.task_worktree.post_create.control import run_post_create_actions` instead of `from di_effect_tooling.repo.task_worktree.post_create import run_post_create_actions`'
    ]


def test_collect_issues_flags_direct_boundary_package_import(tmp_path: Path) -> None:
    source = _write(
        tmp_path / 'demo.py',
        'import di_effect_tooling.repo.task_worktree.bootstrap\n',
    )

    issues = module.collect_public_import_contract_issues(tmp_path, [source.as_posix()])

    assert issues == [
        'demo.py:1: declaration-only boundary package '
        '`di_effect_tooling.repo.task_worktree.bootstrap` must import a concrete '
        'submodule instead of `import di_effect_tooling.repo.task_worktree.bootstrap`'
    ]


def test_collect_issues_flags_direct_boundary_package_import_with_alias(
    tmp_path: Path,
) -> None:
    source = _write(
        tmp_path / 'demo.py',
        'import di_effect_tooling.repo.task_worktree.integration as integration_worktree\n',
    )

    issues = module.collect_public_import_contract_issues(tmp_path, [source.as_posix()])

    assert issues == [
        'demo.py:1: declaration-only boundary package '
        '`di_effect_tooling.repo.task_worktree.integration` must import a concrete '
        'submodule instead of `import di_effect_tooling.repo.task_worktree.integration as integration_worktree`'
    ]


def test_collect_issues_flags_result_root_symbol_import(tmp_path: Path) -> None:
    source = _write(
        tmp_path / 'demo.py',
        'from di_effect_core.result import Result\n',
    )

    issues = module.collect_public_import_contract_issues(tmp_path, [source.as_posix()])

    assert issues == [
        'demo.py:1: public symbol `Result` must use `from di_effect_core.result.base import Result` instead of `from di_effect_core.result import Result`'
    ]


def test_collect_issues_flags_opportunity_cli_boundary_package_import(tmp_path: Path) -> None:
    source = _write(
        tmp_path / 'demo.py',
        'import di_effect_tooling.repo.opportunity.cli as opportunity_cli\n',
    )

    issues = module.collect_public_import_contract_issues(tmp_path, [source.as_posix()])

    assert issues == [
        'demo.py:1: declaration-only boundary package '
        '`di_effect_tooling.repo.opportunity.cli` must import a concrete '
        'submodule instead of `import di_effect_tooling.repo.opportunity.cli as opportunity_cli`'
    ]


def test_collect_issues_flags_dynamic_boundary_package_import(tmp_path: Path) -> None:
    module_name = 'di_effect_tooling.repo.task_worktree.post_create'
    source = _write(
        tmp_path / 'demo.py',
        f"bootstrap = importlib.import_module('{module_name}')\n",
    )

    issues = module.collect_public_import_contract_issues(tmp_path, [source.as_posix()])

    assert issues == [
        'demo.py:1: declaration-only boundary package '
        '`di_effect_tooling.repo.task_worktree.post_create` must import a concrete '
        f"submodule instead of `importlib.import_module('{module_name}')`"
    ]


def test_collect_issues_flags_boundary_package_star_import(tmp_path: Path) -> None:
    source = _write(
        tmp_path / 'demo.py',
        'from di_effect_tooling.repo.task_worktree.bootstrap import *\n',
    )

    issues = module.collect_public_import_contract_issues(tmp_path, [source.as_posix()])

    assert issues == [
        'demo.py:1: declaration-only boundary package '
        '`di_effect_tooling.repo.task_worktree.bootstrap` must import a concrete '
        'submodule instead of `from di_effect_tooling.repo.task_worktree.bootstrap import *`'
    ]
