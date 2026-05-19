"""Coverage reload tests for foundation modules."""

# ============================================================================
# Imports
# ============================================================================

import importlib

# ============================================================================
# Tests
# ============================================================================


def test_foundation_init_reload() -> None:
    import di_effect_foundation as foundation_pkg

    foundation_pkg = importlib.reload(foundation_pkg)
    assert '__all__' not in vars(foundation_pkg)


def test_foundation_surface_modules_reload() -> None:
    module_names = (
        'di_effect_foundation.packaging.distribution',
        'di_effect_foundation.packaging.resources',
        'di_effect_foundation.packaging.toml',
        'di_effect_foundation.runtime.cache',
        'di_effect_foundation.runtime.dispatch',
        'di_effect_foundation.stdlib.contextlib',
        'di_effect_foundation.stdlib.zoneinfo',
    )
    for module_name in module_names:
        module = importlib.import_module(module_name)
        assert importlib.reload(module) is module
