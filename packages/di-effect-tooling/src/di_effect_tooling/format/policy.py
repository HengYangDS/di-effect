"""Format selection policy helpers.

Responsibility: Share format policy rules across scripts and CLI helpers.
Usage: Import to validate format selection rules or emit guidance.
Boundary: Does not access the filesystem.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import Set

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'DISALLOWED_JSON',
    'EXT_ALLOWLIST',
    'INI_PREFIXES',
    'JSONL_PREFIXES',
    'JSON_ALLOWED_FILES',
    'JSON_ALLOWED_PREFIXES',
    'LOG_PREFIXES',
    'ROOT_ALLOWED_FILES',
    'TOOL_PREFIXES',
    'TXT_ALLOWED_FILES',
    'TXT_PREFIXES',
    'XML_PREFIXES',
    'YAML_PREFIXES',
    'allowed_prefixes_for_extension',
    'is_extension_allowed',
    'is_json_allowed',
    'is_lock_path',
    'is_runtime_artifact_path',
    'is_schema_path',
    'is_test_path',
    'is_txt_allowed',
    'is_tool_bound_prefix',
]

# ============================================================================
# Types and Constants
# ============================================================================

ROOT_ALLOWED_FILES = {
    '.gitlab-ci.yml',
    '.pre-commit-config.yaml',
    '.readthedocs.yml',
    'tox.ini',
}

YAML_PREFIXES = {'.config/', '.github/', 'rules/', 'skills/', 'tools/'}
XML_PREFIXES = {'.config/'}
INI_PREFIXES = {'.config/'}
TOOL_PREFIXES = {'.ai/', '.config/', '.github/', 'tools/'}
LOG_PREFIXES = {'var/'}
JSONL_PREFIXES = {'var/'}
TXT_PREFIXES = {
    '.config/requirements/',
    'docs/ssot/',
    'packages/',
    'tests/snapshots/',
    'tools/',
    'var/',
}

TXT_ALLOWED_FILES = {
    'docs/ssot/.size_exemptions.txt',
}

DISALLOWED_JSON = {
    '.config/ci/test-impact-map.json': 'Use .config/ci/test-impact-map.toml instead.',
    'examples/governance_and_quality/data_map_health_overrides.sample.json': (
        'Use examples/governance_and_quality/data_map_health_overrides.sample.toml instead.'
    ),
}

JSON_ALLOWED_FILES = {
    '.ai/mcp/mcp.json',
    '.config/lint/markdown/mermaid.json',
    'packages/di-effect-data/src/di_effect_data/pkgdata/policy/registry.json',
    'resources/locks/format-compliance.baseline.json',
    'resources/locks/release.lock.json',
    'resources/locks/section-governance.baseline.json',
    'resources/packs/examples/manifest.json',
    'resources/registry/resources.json',
    'rules/lint/baselines/pydoclint-baseline.json',
    'rules/lint/baselines/vale-baseline.json',
    'rules/lint/module_layout.schema.json',
    'tests/allure_categories.json',
    'tools/likec4/package.json',
    'tools/likec4/package-lock.json',
    'tools/mcp/mcp.gitlab.shared.example.json',
    'tools/mcp/mcp.docs-memory.shared.example.json',
    'tools/mcp/mcp.docs.shared.example.json',
    'tools/mcp/mcp.memory-base.shared.example.json',
    'tools/mcp/mcp.memory.shared.example.json',
    'tools/mcp/mcp.skills.shared.example.json',
    'tools/mcp/mcp.data-platform.shared.example.json',
    'packages/di-effect-tooling/src/di_effect_tooling/pkgdata/mcp/mcp.json',
    'packages/di-effect-tooling/src/di_effect_tooling/pkgdata/mcp/mcp.shared.json',
    'packages/di-effect-tooling/src/di_effect_tooling/pkgdata/mcp/mcp.docs.shared.json',
    'packages/di-effect-tooling/src/di_effect_tooling/pkgdata/mcp/mcp.memory-base.shared.json',
    'packages/di-effect-tooling/src/di_effect_tooling/pkgdata/mcp/mcp.memory.shared.json',
    'packages/di-effect-tooling/src/di_effect_tooling/pkgdata/mcp/mcp.skills.shared.json',
    'packages/di-effect-tooling/src/di_effect_tooling/pkgdata/mcp/mcp.gitlab.shared.json',
    'packages/di-effect-tooling/src/di_effect_tooling/pkgdata/mcp/mcp.data-platform.shared.json',
}

JSON_ALLOWED_PREFIXES = {
    'resources/schema/',
    'rules/lint/',
    'tests/snapshots/',
    'tools/likec4/',
    'tools/monitoring/grafana/dashboards/',
}

EXT_ALLOWLIST: Dict[str, Set[str]] = {
    '.yaml': YAML_PREFIXES,
    '.yml': YAML_PREFIXES,
    '.xml': XML_PREFIXES,
    '.ini': INI_PREFIXES,
    '.cfg': INI_PREFIXES,
    '.txt': TXT_PREFIXES,
    '.log': LOG_PREFIXES,
    '.jsonl': JSONL_PREFIXES,
    '.json5': TOOL_PREFIXES,
    '.jsonc': TOOL_PREFIXES,
    '.hcl': TOOL_PREFIXES,
    '.cue': TOOL_PREFIXES,
    '.dhall': TOOL_PREFIXES,
    '.jsonnet': TOOL_PREFIXES,
    '.nickel': TOOL_PREFIXES,
    '.star': TOOL_PREFIXES,
    '.proto': TOOL_PREFIXES,
    '.avsc': TOOL_PREFIXES,
    '.avdl': TOOL_PREFIXES,
    '.fbs': TOOL_PREFIXES,
    '.capnp': TOOL_PREFIXES,
}

# ============================================================================
# Public API
# ============================================================================


def allowed_prefixes_for_extension(ext: str) -> Set[str]:
    """Return allowed prefixes for an extension.

    Args:
        ext (str): File extension (lowercase, leading dot).

    Returns:
        Set[str]: Allowed path prefixes.
    """
    return set(EXT_ALLOWLIST.get(ext, set()))


def is_extension_allowed(rel: str, ext: str) -> bool:
    """Return whether the extension is allowed for the path.

    Args:
        rel (str): Path relative to the repo root.
        ext (str): File extension (lowercase, leading dot).

    Returns:
        bool: True when the extension is allowed for the path.
    """
    if ext == '.txt':
        return is_txt_allowed(rel)
    if ext in ('.log', '.jsonl'):
        return is_runtime_artifact_path(rel)
    if rel in ROOT_ALLOWED_FILES:
        return True
    prefixes = EXT_ALLOWLIST.get(ext)
    if not prefixes:
        return True
    return any(rel.startswith(prefix) for prefix in prefixes)


def is_json_allowed(rel: str) -> bool:
    """Return whether JSON is allowed for the path.

    Args:
        rel (str): Path relative to the repo root.

    Returns:
        bool: True when the JSON file is allowlisted.
    """
    if rel in JSON_ALLOWED_FILES:
        return True
    return any(rel.startswith(prefix) for prefix in JSON_ALLOWED_PREFIXES)


def is_tool_bound_prefix(rel: str) -> bool:
    """Return whether the path is under a tool-bound prefix.

    Args:
        rel (str): Path relative to the repo root.

    Returns:
        bool: True when the path is tool-bound.
    """
    return any(rel.startswith(prefix) for prefix in TOOL_PREFIXES)


def is_runtime_artifact_path(rel: str) -> bool:
    """Return whether the path is a runtime-artifact location.

    Args:
        rel (str): Path relative to the repo root.

    Returns:
        bool: True when the path is a runtime artifact under ``var/``.
    """
    return rel.startswith('var/')


def is_txt_allowed(rel: str) -> bool:
    """Return whether plain text is allowed for the path.

    Args:
        rel (str): Path relative to the repo root.

    Returns:
        bool: True when the path is an approved plain-text contract.

    Plain text is intentionally narrow to avoid ambiguous ad-hoc documents.
    """
    if rel in TXT_ALLOWED_FILES:
        return True
    if rel.startswith('tests/snapshots/'):
        return True
    if is_runtime_artifact_path(rel):
        return True
    if rel.startswith('.config/requirements/'):
        return True
    return rel.endswith('/requirements.txt') and rel.startswith(('packages/', 'tools/'))


def is_schema_path(rel: str) -> bool:
    """Return True when the path looks like a schema artifact.

    Args:
        rel (str): Path relative to the repo root.

    Returns:
        bool: True when the path targets a schema artifact.
    """
    return rel.endswith('.schema.json') or '/schema/' in rel


def is_lock_path(rel: str) -> bool:
    """Return True when the path looks like a lock artifact.

    Args:
        rel (str): Path relative to the repo root.

    Returns:
        bool: True when the path targets a lock artifact.
    """
    return rel.endswith('.lock.json') or 'lock' in Path(rel).name


def is_test_path(rel: str) -> bool:
    """Return True when the path looks like a test artifact.

    Args:
        rel (str): Path relative to the repo root.

    Returns:
        bool: True when the path targets a test artifact.
    """
    return rel.startswith('tests/') or '/tests/' in rel
