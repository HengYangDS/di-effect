"""Tests for core constants and persistent maps."""

# ============================================================================
# Tests
# ============================================================================


def test_core_package_exports():
    import di_effect_core as core_pkg
    import di_effect_core.collections as collections_pkg
    import di_effect_core.config as config_pkg
    import di_effect_core.diagnostics as diagnostics_pkg
    import di_effect_core.exceptions as exceptions_pkg

    assert core_pkg.__all__ == []
    assert collections_pkg.__all__ == []
    assert config_pkg.__all__ == []
    assert diagnostics_pkg.__all__ == ['DiagnosticsReport']
    assert exceptions_pkg.__all__ == []


def test_core_constants_values():
    import di_effect_core.constants as core_constants

    assert core_constants.DEFAULT_ENCODING == 'utf-8'
    assert core_constants.DEFAULT_MAX_COLLECTION_SIZE > 0
    assert core_constants.DEFAULT_MAX_RECURSION_DEPTH > 0
    assert core_constants.JSON_MAX_SIZE > 0
    assert core_constants.MAX_DELIMITER_LENGTH > 0
    assert core_constants.MAX_RESOLUTION_DEPTH >= 1
    assert core_constants.MAX_DEPENDENCY_GRAPH_SIZE >= 1
    assert core_constants.DEFAULT_RESOLUTION_TIMEOUT_MS >= 1
    assert core_constants.MAX_FACTORY_EXECUTION_TIME_MS >= 1
    assert core_constants.MAX_SINGLETON_CACHE_SIZE >= 1


def test_pmap_helpers():
    import di_effect_compat.map_backend as pmap_mod

    data = {'alpha': 1}
    result = pmap_mod.map_backend(data)
    assert result['alpha'] == 1
    assert len(result) == 1
    empty = pmap_mod.map_backend(None)
    assert len(empty) == 0


def test_exception_types_smoke():
    import di_effect_core.exceptions.config as exc_config
    import di_effect_core.exceptions.optional as exc_optional

    config_error = exc_config.ConfigError('missing config')
    assert isinstance(config_error, Exception)
    dependency_error = exc_optional.DependencyError('missing optional')
    assert dependency_error.default_code == 'DI-OPT-001'
