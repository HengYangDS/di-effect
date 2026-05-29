"""Tests for optional dependencies policy helpers."""

# ============================================================================
# Imports
# ============================================================================

import importlib
from pathlib import Path

import pytest

import di_effect_tooling.repo.policy.checks.quality.optional_dependencies as optional_dependencies_policy
from tests._toml import load_toml_mapping_file
from tests._toml import write_toml_mapping_text_file

# ============================================================================
# Tests
# ============================================================================


def test_defaults_are_loaded() -> None:
    assert optional_dependencies_policy.OPTIONAL_DEPENDENCIES_SOURCE_HINTS == (
        'optional(',
        'require_optional(',
    )
    assert optional_dependencies_policy.OPTIONAL_DEPENDENCIES_IGNORE_UNUSED == {
        'di-effect-core': ('immutables',)
    }
    assert (
        optional_dependencies_policy.OPTIONAL_DEPENDENCIES_PYDANTIC_MODE
        == 'optional-runtime-present-validation'
    )
    assert optional_dependencies_policy.OPTIONAL_DEPENDENCIES_PYDANTIC_OWNER_PACKAGE == (
        'di-effect-stdlib'
    )
    assert optional_dependencies_policy.OPTIONAL_DEPENDENCIES_PYDANTIC_EXTRA == 'pydantic'
    assert optional_dependencies_policy.OPTIONAL_DEPENDENCIES_PYDANTIC_RUNTIME_FAMILY == 'pydantic2'
    assert (
        optional_dependencies_policy.OPTIONAL_DEPENDENCIES_PYDANTIC_REQUIRED_VALIDATOR
        == 'model_validate'
    )
    assert any(
        'import-baseline proof' in item
        for item in optional_dependencies_policy.OPTIONAL_DEPENDENCIES_PYDANTIC_PROMOTION_REQUIRES
    )


def test_pydantic_remains_optional_in_owner_package() -> None:
    owner_package = optional_dependencies_policy.OPTIONAL_DEPENDENCIES_PYDANTIC_OWNER_PACKAGE
    extra = optional_dependencies_policy.OPTIONAL_DEPENDENCIES_PYDANTIC_EXTRA
    package_pyproject = Path('packages') / owner_package / 'pyproject.toml'
    payload = load_toml_mapping_file(package_pyproject)
    required = tuple(str(item) for item in payload['project'].get('dependencies', ()))
    optional = tuple(str(item) for item in payload['project']['optional-dependencies'][extra])

    assert not any(item.startswith('pydantic') for item in required)
    assert any(item.startswith('pydantic>=2') for item in optional)


def test_policy_can_load_external_toml(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    policy_path = tmp_path / 'optional_dependencies.toml'
    write_toml_mapping_text_file(
        policy_path,
        '\n'.join(
            [
                '[scan]',
                'source_hints = ["optional(", "require_optional("]',
                '',
                '[pydantic]',
                'mode = "optional-runtime-present-validation"',
                'owner_package = "pkg-a"',
                'extra = "pydantic"',
                'runtime_family = "pydantic2"',
                'required_validator = "model_validate"',
                'promotion_requires = ["benchmark"]',
                '',
                '[[ignore_unused]]',
                'package = "pkg-a"',
                'deps = ["dep1", "dep2"]',
            ]
        )
        + '\n',
    )
    monkeypatch.setenv('DI_EFFECT_OPTIONAL_DEPENDENCIES_POLICY_PATH', str(policy_path))
    module = importlib.reload(optional_dependencies_policy)
    try:
        assert module.OPTIONAL_DEPENDENCIES_IGNORE_UNUSED == {'pkg-a': ('dep1', 'dep2')}
        assert module.OPTIONAL_DEPENDENCIES_SOURCE_HINTS == (
            'optional(',
            'require_optional(',
        )
        assert module.OPTIONAL_DEPENDENCIES_PYDANTIC_OWNER_PACKAGE == 'pkg-a'
        assert module.OPTIONAL_DEPENDENCIES_PYDANTIC_PROMOTION_REQUIRES == ('benchmark',)
    finally:
        monkeypatch.delenv('DI_EFFECT_OPTIONAL_DEPENDENCIES_POLICY_PATH', raising=False)
        importlib.reload(module)
