"""Tests for public import contract policy helpers."""

# ============================================================================
# Imports
# ============================================================================

import importlib

import di_effect_tooling.repo.public_import_contracts_policy as public_import_contracts_policy
from tests._toml import write_toml_mapping_text_file

# ============================================================================
# Tests
# ============================================================================


def test_defaults_are_loaded():
    assert 'README.md' in public_import_contracts_policy.PUBLIC_IMPORT_CONTRACTS_TARGETS
    assert public_import_contracts_policy.PUBLIC_IMPORT_CONTRACTS_CODE_FENCE_LANGUAGES == (
        'python',
        'pycon',
    )
    assert 'wrong' in public_import_contracts_policy.PUBLIC_IMPORT_CONTRACTS_ALLOW_CONTEXT_TOKENS
    injector = public_import_contracts_policy.PUBLIC_IMPORT_CONTRACTS_CONTRACTS[0]
    assert injector.symbol == 'Injector'
    assert injector.canonical_import == 'from di_effect_core.injector.core import Injector'
    assert injector.forbidden_from == ('di_effect_core', 'di_effect_core.injector')


def test_defaults_include_foundational_boundary_contracts():
    contracts = {
        contract.symbol: contract
        for contract in public_import_contracts_policy.PUBLIC_IMPORT_CONTRACTS_CONTRACTS
    }

    assert contracts['StepSpec'].canonical_import == (
        'from di_effect_data.pipeline.spec.core import StepSpec'
    )
    assert contracts['StepSpec'].forbidden_from == ('di_effect_data',)
    assert contracts['pipeline'].canonical_import == (
        'from di_effect_data.pipeline.steps import pipeline'
    )
    assert contracts['pipeline'].forbidden_from == ('di_effect_data',)
    assert contracts['DependencyCycleError'].canonical_import == (
        'from di_effect_core.exceptions.cycle import DependencyCycleError'
    )
    assert contracts['DependencyCycleError'].forbidden_from == ('di_effect_core.exceptions',)
    assert contracts['tomllib'].canonical_import == ('from di_effect_compat.toml import tomllib')
    assert contracts['tomllib'].forbidden_from == ('di_effect_compat',)


def test_policy_can_load_external_toml(monkeypatch, tmp_path):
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
                '[[contract]]',
                'symbol = "Thing"',
                'canonical_import = "from pkg.module import Thing"',
                'forbidden_from = ["pkg"]',
                '',
            ]
        ),
    )
    monkeypatch.setenv('DI_EFFECT_PUBLIC_IMPORT_CONTRACTS_POLICY_PATH', str(policy_path))
    module = importlib.reload(public_import_contracts_policy)
    try:
        assert module.PUBLIC_IMPORT_CONTRACTS_TARGETS == ('docs/**/*.md',)
        assert module.PUBLIC_IMPORT_CONTRACTS_CODE_FENCE_LANGUAGES == ('python',)
        assert module.PUBLIC_IMPORT_CONTRACTS_ALLOW_CONTEXT_TOKENS == ('invalid',)
        assert len(module.PUBLIC_IMPORT_CONTRACTS_CONTRACTS) == 1
        assert module.PUBLIC_IMPORT_CONTRACTS_CONTRACTS[0].symbol == 'Thing'
        assert module.PUBLIC_IMPORT_CONTRACTS_CONTRACTS[0].canonical_import == (
            'from pkg.module import Thing'
        )
        assert module.PUBLIC_IMPORT_CONTRACTS_CONTRACTS[0].forbidden_from == ('pkg',)
    finally:
        monkeypatch.delenv('DI_EFFECT_PUBLIC_IMPORT_CONTRACTS_POLICY_PATH', raising=False)
        importlib.reload(module)
