"""Stdlib resource helper tests.

Responsibility: Validate resource URI parsing and resolution helpers.
Usage: Run during unit test execution.
Boundary: Uses temporary filesystem fixtures only.
"""

# ============================================================================
# Imports
# ============================================================================

import hashlib
import json
from pathlib import Path

from di_effect_stdlib.resources import ResourceResolverConfig
from di_effect_stdlib.resources import parse_resource_uri
from di_effect_stdlib.resources import resolve_resource_path

# ============================================================================
# Tests
# ============================================================================


def test_parse_resource_uri_sql():
    uri = parse_resource_uri(
        'res://di-effect/examples/sql/common/examples/quant_scenarios/a_share_daily@v1'
    )
    assert uri.org == 'di-effect'
    assert uri.pack == 'examples'
    assert uri.type == 'sql'
    assert uri.dialect == 'common'
    assert uri.scope == 'examples'
    assert uri.domain == ('quant_scenarios',)
    assert uri.name == 'a_share_daily'
    assert uri.version == 'v1'


def test_resolve_resource_uri_with_registry(tmp_path: Path):
    packs_root = tmp_path / 'packs'
    pack_root = packs_root / 'examples'
    script_path = pack_root / 'scripts' / 'sql' / 'common' / 'examples' / 'demo' / 'sample.sql'
    script_path.parent.mkdir(parents=True)
    script_path.write_text('select 1', encoding='utf-8')
    digest = hashlib.sha256(script_path.read_bytes()).hexdigest()
    uri = 'res://di-effect/examples/sql/common/examples/demo/sample@v1'
    registry = {
        'schema_version': 1,
        'resources': [
            {
                'uri': uri,
                'cid': f'sha256:{digest}',
                'path': 'scripts/sql/common/examples/demo/sample.sql',
                'type': 'sql',
                'dialect': 'common',
                'pack': 'examples',
                'version': 'v1',
            }
        ],
    }
    registry_path = tmp_path / 'registry' / 'resources.json'
    registry_path.parent.mkdir(parents=True)
    registry_path.write_text(json.dumps(registry), encoding='utf-8')
    config = ResourceResolverConfig(packs_root=packs_root, registry_path=registry_path)
    resolved = resolve_resource_path(uri, config=config)
    assert resolved == script_path


def test_resolve_relative_uses_scripts_prefix(tmp_path: Path):
    root = tmp_path / 'root'
    target = root / 'scripts' / 'sql' / 'foo.sql'
    target.parent.mkdir(parents=True)
    target.write_text('select 1', encoding='utf-8')
    config = ResourceResolverConfig(roots=(root,))
    resolved = resolve_resource_path('sql/foo.sql', config=config)
    assert resolved == target
