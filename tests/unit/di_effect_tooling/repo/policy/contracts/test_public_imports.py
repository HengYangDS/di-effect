"""Tests for public import contract policy helpers."""

# ============================================================================
# Imports
# ============================================================================

import importlib
from pathlib import Path

import pytest

import di_effect_tooling.repo.policy.contracts.imports.public.loading.contracts as public_import_contracts
import di_effect_tooling.repo.policy.contracts.imports.public.loading.style as public_import_style
from tests._toml import write_toml_mapping_text_file

# ============================================================================
# Tests
# ============================================================================


def test_defaults_are_loaded() -> None:
    assert 'README.md' in public_import_contracts.PUBLIC_IMPORT_CONTRACTS_TARGETS
    assert public_import_contracts.PUBLIC_IMPORT_CONTRACTS_CODE_FENCE_LANGUAGES == (
        'python',
        'pycon',
    )
    assert 'wrong' in public_import_contracts.PUBLIC_IMPORT_CONTRACTS_ALLOW_CONTEXT_TOKENS
    assert public_import_style.PUBLIC_IMPORT_STYLE_CHECK_TITLE == 'Import style'
    assert public_import_style.PUBLIC_IMPORT_STYLE_SYMBOL_IMPORT_FORM == (
        'from package.module import Symbol'
    )
    assert public_import_style.PUBLIC_IMPORT_STYLE_MODULE_IMPORT_FORM == (
        'import package.module as local_name'
    )
    assert public_import_style.PUBLIC_IMPORT_STYLE_FORBID_ABSOLUTE_MODULE_PROJECTION_EXAMPLES == (
        'from package import submodule',
        'from package.subpackage import module as alias',
    )
    assert public_import_style.PUBLIC_IMPORT_STYLE_ALLOWED_RELATIVE_MODULE_PROJECTION_EXAMPLES == (
        'from . import sibling',
        'from .subpackage import child as child_module',
    )
    assert public_import_style.PUBLIC_IMPORT_STYLE_CHECK_HINT == (
        'use `from package.module import Symbol` only for symbols; bind module namespaces with '
        '`import package.module as local_name`; do not use absolute projection forms such as '
        '`from package import submodule`; relative same-package forms such as '
        '`from . import sibling` remain allowed'
    )
    injector = public_import_contracts.PUBLIC_IMPORT_CONTRACTS_CONTRACTS[0]
    assert injector.symbol == 'Injector'
    assert injector.canonical_import == 'from di_effect_core.injector.variants.core import Injector'
    assert injector.forbidden_from == ('di_effect_core', 'di_effect_core.injector')


def test_defaults_include_foundational_boundary_contracts() -> None:
    contracts = {
        contract.symbol: contract
        for contract in public_import_contracts.PUBLIC_IMPORT_CONTRACTS_CONTRACTS
    }
    module_contracts = {
        contract.module for contract in public_import_contracts.PUBLIC_IMPORT_MODULE_CONTRACTS
    }

    assert contracts['StepSpec'].canonical_import == (
        'from di_effect_data.pipeline.spec.core import StepSpec'
    )
    assert contracts['StepSpec'].forbidden_from == ('di_effect_data',)
    assert contracts['pipeline'].canonical_import == (
        'from di_effect_data.pipeline.dsl.steps import pipeline'
    )
    assert contracts['pipeline'].forbidden_from == ('di_effect_data',)
    assert contracts['DependencyCycleError'].canonical_import == (
        'from di_effect_core.exceptions.resolution.cycle import DependencyCycleError'
    )
    assert contracts['DependencyCycleError'].forbidden_from == ('di_effect_core.exceptions',)
    assert contracts['tomllib'].canonical_import == (
        'from di_effect_foundation.packaging.toml import tomllib'
    )
    assert contracts['tomllib'].forbidden_from == ('di_effect_foundation',)
    assert {
        'di_effect_tooling.repo.opportunity.cli',
        'di_effect_tooling.repo.task_worktree.bootstrap',
        'di_effect_tooling.repo.task_worktree.integration',
        'di_effect_tooling.repo.task_worktree.post_create',
    }.issubset(module_contracts)


def test_policy_can_load_external_toml(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    policy_path = tmp_path / 'public_import_contracts.toml'
    write_toml_mapping_text_file(
        policy_path,
        '\n'.join(
            [
                '[scan]',
                'targets = ["docs/**/*.md"]',
                'code_fence_languages = ["python"]',
                'allow_context_tokens = ["invalid"]',
                '',
                '[import_style]',
                'check_title = "Import style"',
                'symbol_import_form = "from pkg.module import Thing"',
                'module_import_form = "import pkg.module as thing_module"',
                'forbidden_absolute_module_projection_examples = ["from pkg import module"]',
                'allowed_relative_module_projection_examples = ["from . import sibling"]',
                '',
                '[[contract]]',
                'symbol = "Thing"',
                'canonical_import = "from pkg.module import Thing"',
                'forbidden_from = ["pkg"]',
                '',
                '[[module_contract]]',
                'module = "pkg.boundary"',
                '',
            ]
        ),
    )
    monkeypatch.setenv('DI_EFFECT_PUBLIC_IMPORT_CONTRACTS_POLICY_PATH', str(policy_path))
    contract_module = importlib.reload(public_import_contracts)
    style_module = importlib.reload(public_import_style)
    try:
        assert contract_module.PUBLIC_IMPORT_CONTRACTS_TARGETS == ('docs/**/*.md',)
        assert contract_module.PUBLIC_IMPORT_CONTRACTS_CODE_FENCE_LANGUAGES == ('python',)
        assert contract_module.PUBLIC_IMPORT_CONTRACTS_ALLOW_CONTEXT_TOKENS == ('invalid',)
        assert style_module.PUBLIC_IMPORT_STYLE_CHECK_TITLE == 'Import style'
        assert style_module.PUBLIC_IMPORT_STYLE_SYMBOL_IMPORT_FORM == 'from pkg.module import Thing'
        assert style_module.PUBLIC_IMPORT_STYLE_MODULE_IMPORT_FORM == (
            'import pkg.module as thing_module'
        )
        assert style_module.PUBLIC_IMPORT_STYLE_FORBID_ABSOLUTE_MODULE_PROJECTION_EXAMPLES == (
            'from pkg import module',
        )
        assert style_module.PUBLIC_IMPORT_STYLE_ALLOWED_RELATIVE_MODULE_PROJECTION_EXAMPLES == (
            'from . import sibling',
        )
        assert style_module.PUBLIC_IMPORT_STYLE_CHECK_HINT == (
            'use `from pkg.module import Thing` only for symbols; bind module namespaces with '
            '`import pkg.module as thing_module`; do not use absolute projection forms such as '
            '`from pkg import module`; relative same-package forms such as `from . import '
            'sibling` remain allowed'
        )
        assert len(contract_module.PUBLIC_IMPORT_CONTRACTS_CONTRACTS) == 1
        assert contract_module.PUBLIC_IMPORT_CONTRACTS_CONTRACTS[0].symbol == 'Thing'
        assert contract_module.PUBLIC_IMPORT_CONTRACTS_CONTRACTS[0].canonical_import == (
            'from pkg.module import Thing'
        )
        assert contract_module.PUBLIC_IMPORT_CONTRACTS_CONTRACTS[0].forbidden_from == ('pkg',)
        assert len(contract_module.PUBLIC_IMPORT_MODULE_CONTRACTS) == 1
        assert contract_module.PUBLIC_IMPORT_MODULE_CONTRACTS[0].module == 'pkg.boundary'
    finally:
        monkeypatch.delenv('DI_EFFECT_PUBLIC_IMPORT_CONTRACTS_POLICY_PATH', raising=False)
        importlib.reload(contract_module)
        importlib.reload(style_module)
