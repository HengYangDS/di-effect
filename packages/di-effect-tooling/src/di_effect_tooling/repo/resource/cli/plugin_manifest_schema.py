"""Check plugin manifest schema consistency."""

# ============================================================================
# Imports
# ============================================================================

import json
from pathlib import Path
from typing import List
from typing import Optional

from di_effect_core.runtime.fingerprints.content import fingerprint_tokens
from di_effect_core.runtime.fingerprints.filesystem import append_path_stat_tokens
from di_effect_tooling.cli.reporting.checks.result.cache import run_fingerprint_issue_check
from di_effect_tooling.repo.runtime.paths.pythonpath import apply_sys_path
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Types and Constants
# ============================================================================

CACHE_ENV = 'DI_EFFECT_PLUGIN_MANIFEST_CACHE'
CACHE_PATH_ENV = 'DI_EFFECT_PLUGIN_MANIFEST_CACHE_PATH'
CACHE_VERSION = 1
DEFAULT_CACHE_PATH = Path('var/cache/plugin_manifest_schema.json')

# ============================================================================
# Private Helpers
# ============================================================================


def _append_error(errors: List[str], message: str) -> None:
    errors.append(message)


def _check_schema(errors: List[str]) -> None:
    from di_effect_core.events.constants import EVENT_SCHEMA_VERSION
    from di_effect_core.hooks.plugins import manifest_schema
    from di_effect_core.hooks.plugins import manifest_schema_json

    schema = manifest_schema()
    if not isinstance(schema, dict):
        _append_error(errors, 'Schema must be a dict.')
        return
    required = set(schema.get('required', []))
    if 'name' not in required:
        _append_error(errors, 'Schema must require "name".')
    any_of = schema.get('anyOf', [])
    if not any_of:
        _append_error(errors, 'Schema must define anyOf for plugin_type/adapter_type.')
    properties = schema.get('properties', {})
    if not isinstance(properties, dict):
        _append_error(errors, 'Schema properties must be a dict.')
        return
    schema_version = properties.get('schema_version', {})
    enum_values = schema_version.get('enum') if isinstance(schema_version, dict) else None
    if enum_values is None or EVENT_SCHEMA_VERSION not in enum_values:
        _append_error(errors, 'Schema schema_version must include current EVENT_SCHEMA_VERSION.')
    try:
        json.loads(manifest_schema_json())
    except json.JSONDecodeError:
        _append_error(errors, 'Schema JSON must be valid.')


def _check_validation(errors: List[str]) -> None:
    from di_effect_core.hooks.plugins import Manifest
    from di_effect_core.hooks.plugins import validate_manifest_payload

    sample = Manifest(
        name='demo',
        plugin_type='cli',
        capabilities=('doctor.plan',),
        events=('di.*',),
        version='0.1.0',
    )
    if validate_manifest_payload(sample.to_dict()):
        _append_error(errors, 'Valid manifest payload should not produce errors.')
    invalid_errors = validate_manifest_payload(
        {'name': '', 'plugin_type': '', 'schema_version': 'bad', 'events': ['']}
    )
    if not invalid_errors:
        _append_error(errors, 'Invalid manifest payload should produce errors.')


def _cache_key() -> str:
    return 'plugin_manifest_schema'


def _compute_fingerprint(root: Path) -> Optional[str]:
    tokens = [f'version:{CACHE_VERSION}']
    paths = [
        Path(__file__).resolve(),
        root / 'packages/di-effect-core/src/di_effect_core/hooks/plugins.py',
        root / 'packages/di-effect-core/src/di_effect_core/events/constants.py',
    ]
    if not append_path_stat_tokens(tokens, paths):
        return None
    return fingerprint_tokens(tokens)


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """Run the plugin manifest schema check."""
    root = repo_root()
    apply_sys_path(root)
    errors: List[str] = []

    def _collect_errors() -> List[str]:
        _check_schema(errors)
        _check_validation(errors)
        return errors

    return run_fingerprint_issue_check(
        title='Plugin manifest schema',
        root=root,
        cache_env=CACHE_ENV,
        cache_path_env=CACHE_PATH_ENV,
        default_path=DEFAULT_CACHE_PATH,
        cache_version=CACHE_VERSION,
        cache_key=_cache_key(),
        fingerprint_provider=lambda: _compute_fingerprint(root),
        collect_issues=_collect_errors,
        rows_provider=lambda cache_state: [('Cache enabled', cache_state.path is not None)],
        hint='Keep plugin manifest schema and validation helpers aligned in di_effect_core.hooks.plugins.',
    )
