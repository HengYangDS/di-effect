"""Tests for compatibility aliases in internal_imports_policy."""

import di_effect_tooling.repo.internal_imports_policy as internal_imports_policy


def test_internal_imports_aliases_import_boundary_contracts():
    assert 'packages' in internal_imports_policy.INTERNAL_IMPORTS_SCAN_ROOTS
    assert (
        'di_effect_core.injector.plan_ops'
        in internal_imports_policy.INTERNAL_IMPORTS_LAYER4_INTERNAL_PREFIXES
    )
    assert 'Result' in internal_imports_policy.INTERNAL_IMPORTS_FORBIDDEN_CORE_PRIMITIVE_CLASS_NAMES
    assert internal_imports_policy.INTERNAL_IMPORTS_LAYER_MATRIX_ENABLED is False
    assert internal_imports_policy.INTERNAL_IMPORTS_PATH_LAYERS['tests/'] == 'prf:repo-tests'
    assert internal_imports_policy.INTERNAL_IMPORTS_ALLOWED_LAYER_IMPORTS == {}
    assert (
        'di-effect-tooling'
        in internal_imports_policy.INTERNAL_IMPORTS_PATH_ALLOWED_PACKAGES['scripts/']
    )
    assert internal_imports_policy.INTERNAL_IMPORTS_POLICY_PATH.endswith(
        'import_boundary_contracts.toml'
    )
