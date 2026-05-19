"""Tests for core constants and persistent maps."""

# ============================================================================
# Tests
# ============================================================================


def test_core_package_exports() -> None:
    import di_effect_core as core_pkg
    import di_effect_core.collections as collections_pkg
    import di_effect_core.config as config_pkg
    import di_effect_core.diagnostics as diagnostics_pkg
    import di_effect_core.exceptions as exceptions_pkg

    for module in (core_pkg, collections_pkg, config_pkg, diagnostics_pkg, exceptions_pkg):
        assert '__all__' not in vars(module)


def test_core_constants_values() -> None:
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


def test_map_backend_helpers() -> None:
    import di_effect_foundation.runtime.map_backend as map_backend_module

    data = {'alpha': 1}
    result = map_backend_module.map_backend(data)
    assert result['alpha'] == 1
    assert len(result) == 1
    empty = map_backend_module.map_backend(None)
    assert len(empty) == 0


def test_exception_types_smoke() -> None:
    import di_effect_core.exceptions.configuration.config as exc_config
    import di_effect_core.exceptions.resolution.optional as exc_optional

    config_error = exc_config.ConfigError('missing config')
    assert isinstance(config_error, Exception)
    dependency_error = exc_optional.DependencyError('missing optional')
    assert dependency_error.default_code == 'DI-OPT-001'
