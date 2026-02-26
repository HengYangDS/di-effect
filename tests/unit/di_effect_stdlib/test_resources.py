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
from di_effect_stdlib.resources import build_ddb_logical_path
from di_effect_stdlib.resources import build_ddb_relpath
from di_effect_stdlib.resources import build_sql_logical_path
from di_effect_stdlib.resources import build_sql_relpath
from di_effect_stdlib.resources import parse_resource_uri
from di_effect_stdlib.resources import resolve_resource_path
from di_effect_stdlib.resources.paths import SCRIPTS_DIR
from di_effect_stdlib.resources.paths import SQL_EXTENSION
from di_effect_stdlib.resources.paths import SQL_RESOURCE_TYPE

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
    relpath = build_sql_relpath(
        name='sample',
        dialect='common',
        scope='examples',
        domain=('demo',),
    )
    script_path = pack_root / Path(relpath)
    script_path.parent.mkdir(parents=True)
    script_path.write_text('select 1', encoding='utf-8')
    digest = hashlib.sha256(script_path.read_bytes()).hexdigest()
    uri = 'res://test/examples/sql/common/examples/demo/sample@v1'
    registry = {
        'schema_version': 1,
        'resources': [
            {
                'uri': uri,
                'cid': f'sha256:{digest}',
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
    target = root / SCRIPTS_DIR / SQL_RESOURCE_TYPE / ('foo' + SQL_EXTENSION)
    target.parent.mkdir(parents=True)
    target.write_text('select 1', encoding='utf-8')
    config = ResourceResolverConfig(roots=(root,))
    legacy_path = build_sql_logical_path(name='foo')
    resolved = resolve_resource_path(legacy_path, config=config)
    assert resolved == target


def test_resolve_legacy_ddb_single_segment_uses_pack_domain(tmp_path: Path):
    packs_root = tmp_path / 'packs'
    pack_root = packs_root / 'examples'
    relpath = build_ddb_relpath(
        name='derive_orders',
        scope='examples',
        domain=('orders',),
    )
    script_path = pack_root / Path(relpath)
    script_path.parent.mkdir(parents=True)
    script_path.write_text('// legacy ddb', encoding='utf-8')
    config = ResourceResolverConfig(packs_root=packs_root, allow_legacy=True)
    legacy_path = build_ddb_logical_path(name='derive_orders')
    resolved = resolve_resource_path(legacy_path, config=config)
    assert resolved == script_path


def test_legacy_resolution_disabled_by_default(tmp_path: Path):
    packs_root = tmp_path / 'packs'
    pack_root = packs_root / 'examples'
    relpath = build_ddb_relpath(
        name='derive_orders',
        scope='examples',
        domain=('orders',),
    )
    script_path = pack_root / Path(relpath)
    script_path.parent.mkdir(parents=True)
    script_path.write_text('// legacy ddb', encoding='utf-8')
    config = ResourceResolverConfig(packs_root=packs_root)
    legacy_path = build_ddb_logical_path(name='derive_orders')
    try:
        resolve_resource_path(legacy_path, config=config)
    except FileNotFoundError:
        assert True
    else:
        raise AssertionError('expected legacy resolution to fail without allow_legacy')


def test_resolve_legacy_sql_single_segment_uses_pack_domain(tmp_path: Path):
    packs_root = tmp_path / 'packs'
    pack_root = packs_root / 'examples'
    relpath = build_sql_relpath(
        name='orders_extract',
        dialect='postgres',
        scope='examples',
        domain=('orders',),
    )
    script_path = pack_root / Path(relpath)
    script_path.parent.mkdir(parents=True)
    script_path.write_text('select 1', encoding='utf-8')
    config = ResourceResolverConfig(packs_root=packs_root, allow_legacy=True)
    legacy_path = build_sql_logical_path(name='orders_extract')
    resolved = resolve_resource_path(legacy_path, config=config)
    assert resolved == script_path


def test_resolve_resource_uri_uses_extra_pack_roots(tmp_path: Path):
    extra_root = tmp_path / 'extra-packs'
    pack_root = extra_root / 'examples'
    relpath = build_sql_relpath(
        name='sample',
        dialect='common',
        scope='examples',
        domain=('demo',),
    )
    script_path = pack_root / Path(relpath)
    script_path.parent.mkdir(parents=True)
    script_path.write_text('select 1', encoding='utf-8')
    digest = hashlib.sha256(script_path.read_bytes()).hexdigest()
    uri = 'res://test/examples/sql/common/examples/demo/sample@v1'
    registry = {
        'schema_version': 1,
        'resources': [
            {
                'uri': uri,
                'cid': f'sha256:{digest}',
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
    config = ResourceResolverConfig(
        packs_root=None,
        extra_packs_roots=(extra_root,),
        registry_path=registry_path,
    )
    resolved = resolve_resource_path(uri, config=config)
    assert resolved == script_path


def test_resource_resolution_audit_writes_jsonl(tmp_path: Path, monkeypatch):
    root = tmp_path / 'root'
    target = root / SCRIPTS_DIR / SQL_RESOURCE_TYPE / ('foo' + SQL_EXTENSION)
    target.parent.mkdir(parents=True)
    target.write_text('select 1', encoding='utf-8')
    audit_path = tmp_path / 'audit.jsonl'
    monkeypatch.setenv('DI_EFFECT_RESOURCE_AUDIT_PATH', str(audit_path))
    config = ResourceResolverConfig(roots=(root,))
    resolved = resolve_resource_path(build_sql_logical_path(name='foo'), config=config)
    assert resolved == target
    payload = json.loads(audit_path.read_text(encoding='utf-8'))
    assert payload['path'] == str(target)
    assert payload['source'] == 'relative'


def test_resolve_resource_uses_pack_sources_file(tmp_path: Path, monkeypatch):
    packs_root = tmp_path / 'extra-packs'
    pack_root = packs_root / 'examples'
    relpath = build_sql_relpath(
        name='sample',
        dialect='common',
        scope='examples',
        domain=('demo',),
    )
    script_path = pack_root / Path(relpath)
    script_path.parent.mkdir(parents=True)
    script_path.write_text('select 1', encoding='utf-8')
    digest = hashlib.sha256(script_path.read_bytes()).hexdigest()
    uri = 'res://test/examples/sql/common/examples/demo/sample@v1'
    registry = {
        'schema_version': 1,
        'resources': [
            {
                'uri': uri,
                'cid': f'sha256:{digest}',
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
    sources_path = tmp_path / 'pack-sources.toml'
    sources_path.write_text(
        f'schema_version = 1\nroots = ["{packs_root.as_posix()}"]\n',
        encoding='utf-8',
    )
    monkeypatch.setenv('DI_EFFECT_PACK_SOURCES_FILE', str(sources_path))
    monkeypatch.setenv('DI_EFFECT_RESOURCE_REGISTRY', str(registry_path))
    monkeypatch.setenv('DI_EFFECT_PACKS_ROOT', str(tmp_path / 'missing'))
    config = ResourceResolverConfig.from_env()
    resolved = resolve_resource_path(uri, config=config)
    assert resolved == script_path


def test_resolve_resource_uses_default_pack_sources(tmp_path: Path, monkeypatch):
    root = tmp_path
    packs_root = root / 'resources' / 'packs'
    packs_root.mkdir(parents=True)
    extra_root = root / 'extra-packs'
    pack_root = extra_root / 'examples'
    relpath = build_sql_relpath(
        name='sample',
        dialect='common',
        scope='examples',
        domain=('demo',),
    )
    script_path = pack_root / Path(relpath)
    script_path.parent.mkdir(parents=True)
    script_path.write_text('select 1', encoding='utf-8')
    digest = hashlib.sha256(script_path.read_bytes()).hexdigest()
    uri = 'res://test/examples/sql/common/examples/demo/sample@v1'
    registry = {
        'schema_version': 1,
        'resources': [
            {
                'uri': uri,
                'cid': f'sha256:{digest}',
                'type': 'sql',
                'dialect': 'common',
                'pack': 'examples',
                'version': 'v1',
            }
        ],
    }
    registry_path = root / 'registry' / 'resources.json'
    registry_path.parent.mkdir(parents=True)
    registry_path.write_text(json.dumps(registry), encoding='utf-8')
    sources_path = root / 'resources' / 'pack-sources.toml'
    sources_path.write_text(
        f'schema_version = 1\nroots = ["{extra_root.as_posix()}"]\n',
        encoding='utf-8',
    )
    monkeypatch.chdir(root)
    monkeypatch.setenv('DI_EFFECT_RESOURCE_REGISTRY', str(registry_path))
    config = ResourceResolverConfig.from_env()
    resolved = resolve_resource_path(uri, config=config)
    assert resolved == script_path
