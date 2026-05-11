"""Repository surface-registry module/path conversion helpers.

Responsibility: convert tracked surface module tokens and source paths without
depending on higher-level registries.
Usage: import from surface registries that need stable module-to-path or
path-to-module normalization.
Boundary: pure string/path normalization only; no registry assembly, filesystem
inspection, or command execution.
"""

# ============================================================================
# Types and Constants
# ============================================================================

_PACKAGE_MODULE_SOURCE_ROOTS = (
    ('di_effect_cli.', 'packages/di-effect-cli/src/'),
    ('di_effect_tooling.', 'packages/di-effect-tooling/src/'),
)
_EXPLICIT_MODULE_SOURCE_PATHS = {
    'di_effect_cli.control_plane': 'packages/di-effect-cli/src/di_effect_cli/control_plane/__main__.py',
    'di_effect_tooling.mcp': 'packages/di-effect-tooling/src/di_effect_tooling/mcp/__main__.py',
    'di_effect_tooling.python.cli.mypy': (
        'packages/di-effect-tooling/src/di_effect_tooling/python/cli/mypy/__main__.py'
    ),
}
_EXPLICIT_SOURCE_PATH_MODULES = {
    path: module for module, path in _EXPLICIT_MODULE_SOURCE_PATHS.items()
}
_PYTHON_SOURCE_SUFFIX = '.py'
_PACKAGE_MAIN_SUFFIX = '/__main__.py'

# ============================================================================
# Public API
# ============================================================================


def surface_module_source_path(module: str) -> str:
    """Return one repo-relative source path for a package module token."""
    token = str(module or '').strip()
    if not token:
        return ''
    explicit_path = _EXPLICIT_MODULE_SOURCE_PATHS.get(token, '')
    if explicit_path:
        return explicit_path
    for prefix, source_root in _PACKAGE_MODULE_SOURCE_ROOTS:
        if token.startswith(prefix):
            return source_root + token.replace('.', '/') + _PYTHON_SOURCE_SUFFIX
    return ''


def surface_source_module_token(path: str) -> str:
    """Return one dotted module token for a tracked surface source path when resolvable."""
    normalized = str(path or '').strip().replace('\\', '/')
    if not normalized:
        return ''
    explicit_token = _EXPLICIT_SOURCE_PATH_MODULES.get(normalized, '')
    if explicit_token:
        return explicit_token
    for _module_prefix, source_root in _PACKAGE_MODULE_SOURCE_ROOTS:
        if not normalized.startswith(source_root) or not normalized.endswith(_PYTHON_SOURCE_SUFFIX):
            continue
        module_path = normalized[len(source_root) : -len(_PYTHON_SOURCE_SUFFIX)]
        if module_path.endswith(_PACKAGE_MAIN_SUFFIX[: -len(_PYTHON_SOURCE_SUFFIX)]):
            module_path = module_path[: -len(_PACKAGE_MAIN_SUFFIX[: -len(_PYTHON_SOURCE_SUFFIX)])]
        module_path = module_path.strip('/')
        if not module_path:
            return ''
        return module_path.replace('/', '.')
    return ''
