"""Guards for MCP configuration schema ownership."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import List

from di_effect_tooling.repo.runtime.paths.root import resolve_repo_root

# ============================================================================
# Test Data
# ============================================================================

_REPO_ROOT = resolve_repo_root(__file__)
_MCP_CONFIG_ROOT = Path(
    'packages/di-effect-tooling/src/di_effect_tooling/mcp/runtime/configuration'
)
_SCHEMA_PACKAGE_FILES = (
    _MCP_CONFIG_ROOT / 'schema/__init__.py',
    _MCP_CONFIG_ROOT / 'schema/normalization.py',
    _MCP_CONFIG_ROOT / 'schema/requirements.py',
    _MCP_CONFIG_ROOT / 'schema/validation.py',
)
_FORBIDDEN_SCHEMA_FILES = (
    _MCP_CONFIG_ROOT / 'schema.py',
    _MCP_CONFIG_ROOT / 'schema_normalization.py',
    _MCP_CONFIG_ROOT / 'schema_requirements.py',
    _MCP_CONFIG_ROOT / 'schema_validation.py',
)
_FORBIDDEN_IMPORT_SNIPPETS = (
    'from di_effect_tooling.mcp.runtime.configuration.schema import ',
    'import di_effect_tooling.mcp.runtime.configuration.schema',
    'di_effect_tooling.mcp.runtime.configuration.schema_',
)

# ============================================================================
# Tests
# ============================================================================


def test_mcp_configuration_schema_uses_subpackage_owners() -> None:
    missing = [
        path.as_posix() for path in _SCHEMA_PACKAGE_FILES if not (_REPO_ROOT / path).exists()
    ]
    offenders = [
        path.as_posix() for path in _FORBIDDEN_SCHEMA_FILES if (_REPO_ROOT / path).exists()
    ]
    assert missing == []
    assert offenders == []


def test_mcp_configuration_schema_imports_use_subpackage_owners() -> None:
    scan_root = _REPO_ROOT / _MCP_CONFIG_ROOT.parent
    violations: List[str] = []
    for path in sorted(scan_root.rglob('*.py')):
        rel = path.relative_to(_REPO_ROOT).as_posix()
        text = path.read_text(encoding='utf-8')
        for snippet in _FORBIDDEN_IMPORT_SNIPPETS:
            if snippet in text:
                violations.append(f'{rel}: contains {snippet}')
    assert violations == []
