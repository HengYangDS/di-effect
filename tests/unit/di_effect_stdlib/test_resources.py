"""Stdlib resource helper tests.

Responsibility: Validate resource URI parsing and resolution helpers.
Usage: Run during unit test execution.
Boundary: Uses temporary filesystem fixtures only.
"""

# ============================================================================
# Imports
# ============================================================================

import builtins
import hashlib
import json
import os
from pathlib import Path

import pytest

import di_effect_stdlib.resources.resolver as resolver_module
from di_effect_stdlib.resources import ResourceRecord
from di_effect_stdlib.resources import ResourceRegistry
from di_effect_stdlib.resources import ResourceResolver
from di_effect_stdlib.resources import ResourceResolverConfig
from di_effect_stdlib.resources import build_ddb_relpath
from di_effect_stdlib.resources import build_generic_relpath
from di_effect_stdlib.resources import build_resource_relpath_from_uri
from di_effect_stdlib.resources import build_sql_relpath
from di_effect_stdlib.resources import is_cid
from di_effect_stdlib.resources import is_resource_uri
from di_effect_stdlib.resources import parse_resource_uri
from di_effect_stdlib.resources import resolve_resource_path
from di_effect_stdlib.resources.paths import DDB_RESOURCE_TYPE
from di_effect_stdlib.resources.paths import SCRIPTS_DIR
from di_effect_stdlib.resources.paths import SQL_EXTENSION
from di_effect_stdlib.resources.paths import SQL_RESOURCE_TYPE
from di_effect_stdlib.resources.types import ResourceUri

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


def test_is_resource_uri_and_cid():
    assert is_resource_uri('res://test/pack/sql/common/demo/sample@v1') is True
    assert is_resource_uri('resource://test/pack/sql/common/demo/sample@v1') is True
    assert is_resource_uri('http://org/pack/sql/common/demo/sample') is False
    assert is_resource_uri(None) is False
    assert is_cid('sha256:abc') is True
    assert is_cid('cid:abc') is True
    assert is_cid('abc') is False
    assert is_cid(None) is False


def test_parse_resource_uri_validation_errors():
    with pytest.raises(ValueError):
        parse_resource_uri('http://org/pack/sql/common/demo/sample')
    with pytest.raises(ValueError):
        parse_resource_uri('res://test/pack/sql?')
    with pytest.raises(ValueError):
        parse_resource_uri('res://test/pack/sql/common/sample?')
    with pytest.raises(ValueError):
        parse_resource_uri('res://test/pack/config/sample?')


def test_parse_resource_uri_normalizes_dos_type():
    uri = parse_resource_uri('res://test/pack/dos/examples/sample@v1')
    assert uri.type == DDB_RESOURCE_TYPE
    assert uri.scope == 'examples'
    assert uri.name == 'sample'


def test_resource_record_from_dict_hash_and_tags():
    payload = {
        'uri': 'res://test/pack/sql/common/examples/sample@v1',
        'hash': 'sha256:abc',
        'type': 'sql',
        'pack': 'examples',
        'tags': ['alpha', 'beta'],
    }
    record = ResourceRecord.from_dict(payload)
    assert record.cid == 'sha256:abc'
    assert record.tags == ('alpha', 'beta')


def test_resource_record_from_dict_string_tag():
    payload = {
        'uri': 'res://test/pack/sql/common/examples/sample@v1',
        'cid': 'sha256:abc',
        'type': 'sql',
        'pack': 'examples',
        'tags': 'alpha',
    }
    record = ResourceRecord.from_dict(payload)
    assert record.tags == ('alpha',)


def test_resource_record_from_dict_empty_path():
    payload = {
        'uri': 'res://test/pack/sql/common/examples/sample@v1',
        'cid': 'sha256:abc',
        'type': 'sql',
        'pack': 'examples',
        'path': '',
    }
    record = ResourceRecord.from_dict(payload)
    assert record.path is None


def test_resource_registry_entries_sorted():
    record_b = ResourceRecord(
        uri='res://test/pack/sql/common/examples/beta@v1',
        cid='sha256:bbb',
        type='sql',
        pack='examples',
    )
    record_a = ResourceRecord(
        uri='res://test/pack/sql/common/examples/alpha@v1',
        cid='sha256:aaa',
        type='sql',
        pack='examples',
    )
    registry = ResourceRegistry(entries=[record_b, record_a])
    assert registry.entries() == (record_a, record_b)
    assert registry.get(record_a.uri) is record_a
    assert registry.find_by_cid(record_b.cid) is record_b


def test_resource_registry_from_dict_errors():
    with pytest.raises(TypeError):
        ResourceRegistry.from_dict(['not-a-dict'])
    with pytest.raises(TypeError):
        ResourceRegistry.from_dict({'resources': 123})


def test_resource_registry_from_json_and_load(tmp_path: Path):
    payload = {
        'resources': [
            {
                'uri': 'res://test/pack/sql/common/examples/sample@v1',
                'cid': 'sha256:abc',
                'type': 'sql',
                'pack': 'examples',
            }
        ]
    }
    path = tmp_path / 'registry.json'
    path.write_text(json.dumps(payload), encoding='utf-8')
    registry = ResourceRegistry.from_json(path.read_text(encoding='utf-8'))
    assert registry.get('res://test/pack/sql/common/examples/sample@v1') is not None
    registry = ResourceRegistry.load_json(str(path))
    assert registry.get('res://test/pack/sql/common/examples/sample@v1') is not None


def test_resource_registry_from_dict_entries_key():
    payload = {
        'entries': [
            {
                'uri': 'res://test/pack/sql/common/examples/sample@v1',
                'cid': 'sha256:abc',
                'type': 'sql',
                'pack': 'examples',
            }
        ]
    }
    registry = ResourceRegistry.from_dict(payload)
    assert registry.get('res://test/pack/sql/common/examples/sample@v1') is not None


def test_resource_registry_load_json_empty_path():
    with pytest.raises(ValueError):
        ResourceRegistry.load_json('')


def test_build_paths_generic_and_uri():
    relpath = build_generic_relpath(
        resource_type='config',
        name='settings',
        scope='app',
        domain=('core',),
        include_scripts_root=True,
    )
    assert relpath == 'scripts/config/app/core/settings'
    uri = ResourceUri(
        raw='res://test/pack/config/app/core/settings@v1',
        org='org',
        pack='pack',
        type='config',
        scope='app',
        name='settings',
        domain=('core',),
    )
    assert build_resource_relpath_from_uri(uri) == relpath


def test_build_paths_sql_and_ddb_defaults():
    sql_path = build_sql_relpath(name='sample', scope='app', domain=(), include_scripts_root=True)
    sql_prefix = f'{SCRIPTS_DIR}/{SQL_RESOURCE_TYPE}/'
    assert sql_path.startswith(sql_prefix)
    assert sql_path.endswith(f'/app/sample{SQL_EXTENSION}')
    sql_no_scripts = build_sql_relpath(
        name='sample',
        scope='app',
        domain=(),
        include_scripts_root=False,
    )
    sql_expected = '/'.join((SQL_RESOURCE_TYPE, 'app', f'sample{SQL_EXTENSION}'))
    assert sql_no_scripts == sql_expected
    ddb_path = build_ddb_relpath(name='sample', scope='app', include_scripts_root=False)
    ddb_expected = '/'.join((DDB_RESOURCE_TYPE, 'app', 'sample.dos'))
    assert ddb_path == ddb_expected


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
    rel_path = build_sql_relpath(name='foo', include_scripts_root=False)
    resolved = resolve_resource_path(rel_path, config=config)
    assert resolved == target


def test_resolve_relative_ddb_uses_scripts_prefix(tmp_path: Path):
    root = tmp_path / 'root'
    relpath = build_ddb_relpath(
        name='derive_orders',
        scope='examples',
        domain=('orders',),
    )
    script_path = root / Path(relpath)
    script_path.parent.mkdir(parents=True)
    script_path.write_text('// ddb script', encoding='utf-8')
    config = ResourceResolverConfig(roots=(root,))
    rel_path = build_ddb_relpath(
        name='derive_orders',
        scope='examples',
        domain=('orders',),
        include_scripts_root=False,
    )
    resolved = resolve_resource_path(rel_path, config=config)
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


def test_resolve_resource_uri_requires_registry_when_strict(tmp_path: Path):
    packs_root = tmp_path / 'packs'
    pack_root = packs_root / 'examples'
    relpath = build_sql_relpath(
        name='sample',
        dialect='common',
        scope='examples',
        domain=(),
    )
    script_path = pack_root / Path(relpath)
    script_path.parent.mkdir(parents=True)
    script_path.write_text('select 1', encoding='utf-8')
    uri = 'res://test/examples/sql/common/examples/sample@v1'
    resolver = ResourceResolver(config=ResourceResolverConfig(packs_root=packs_root, strict=True))
    with pytest.raises(FileNotFoundError):
        resolver.resolve(uri)


def test_resolve_resource_uri_fallback_missing_path(tmp_path: Path):
    packs_root = tmp_path / 'packs'
    (packs_root / 'examples').mkdir(parents=True)
    uri = 'res://test/examples/sql/common/examples/sample@v1'
    resolver = ResourceResolver(config=ResourceResolverConfig(packs_root=packs_root, strict=False))
    with pytest.raises(FileNotFoundError):
        resolver.resolve(uri)


def test_resolve_record_path_mismatch(tmp_path: Path):
    packs_root = tmp_path / 'packs'
    (packs_root / 'examples').mkdir(parents=True)
    uri = 'res://test/examples/sql/common/examples/demo/sample@v1'
    record_path = build_sql_relpath(
        name='sample',
        dialect='common',
        scope='examples',
        domain=(),
        include_scripts_root=True,
    )
    record = ResourceRecord(
        uri=uri,
        cid='sha256:abc',
        type='sql',
        pack='examples',
        path=record_path,
    )
    registry = ResourceRegistry(entries=[record])
    resolver = ResourceResolver(
        config=ResourceResolverConfig(packs_root=packs_root), registry=registry
    )
    with pytest.raises(ValueError):
        resolver.resolve(uri)


def test_resolve_record_hash_mismatch(tmp_path: Path):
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
    uri = 'res://test/examples/sql/common/examples/demo/sample@v1'
    record = ResourceRecord(
        uri=uri,
        cid='sha256:deadbeef',
        type='sql',
        pack='examples',
    )
    registry = ResourceRegistry(entries=[record])
    resolver = ResourceResolver(
        config=ResourceResolverConfig(packs_root=packs_root), registry=registry
    )
    with pytest.raises(ValueError):
        resolver.resolve(uri)


def test_resolve_cid_uses_registry(tmp_path: Path):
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
    cid_value = f'sha256:{digest}'
    uri = 'res://test/examples/sql/common/examples/demo/sample@v1'
    record = ResourceRecord(uri=uri, cid=cid_value, type='sql', pack='examples')
    registry = ResourceRegistry(entries=[record])
    resolver = ResourceResolver(
        config=ResourceResolverConfig(packs_root=packs_root), registry=registry
    )
    resolved = resolver.resolve(cid_value)
    assert resolved.path == script_path
    assert resolved.source == 'registry'


def test_resolve_cid_missing_registry_entry():
    registry = ResourceRegistry(entries=[])
    resolver = ResourceResolver(config=ResourceResolverConfig(packs_root=None), registry=registry)
    with pytest.raises(FileNotFoundError):
        resolver.resolve('sha256:missing')


def test_resolve_file_uri(tmp_path: Path):
    target = tmp_path / 'data.txt'
    target.write_text('ok', encoding='utf-8')
    resolver = ResourceResolver(config=ResourceResolverConfig(packs_root=None))
    resolved = resolver.resolve(target.as_uri())
    assert resolved.path.resolve() == target.resolve()
    assert resolved.source == 'file'


def test_resolve_absolute_path(tmp_path: Path):
    target = tmp_path / 'data.txt'
    target.write_text('ok', encoding='utf-8')
    resolver = ResourceResolver(config=ResourceResolverConfig(packs_root=None))
    resolved = resolver.resolve(str(target))
    assert resolved.path == target
    assert resolved.source == 'absolute'


def test_resource_resolver_config_from_env_defaults(tmp_path: Path, monkeypatch):
    root = tmp_path
    packs_root = root / 'resources' / 'packs'
    packs_root.mkdir(parents=True)
    monkeypatch.chdir(root)
    for key in (
        'DI_EFFECT_PACKS_ROOT',
        'DI_EFFECT_RESOURCE_REGISTRY',
        'DI_EFFECT_RESOURCE_LOCK',
        'DI_EFFECT_PACK_SOURCES_FILE',
        'DI_EFFECT_PACKS_ROOTS',
        'DI_EFFECT_RESOURCE_ROOTS',
        'DI_EFFECT_SCRIPTS_ROOTS',
        'DI_EFFECT_RESOURCE_STRICT',
        'DI_EFFECT_RESOURCE_NO_VERIFY',
    ):
        monkeypatch.delenv(key, raising=False)
    config = ResourceResolverConfig.from_env()
    assert config.packs_root == packs_root.resolve()
    assert config.registry_path is None
    assert config.lock_path is None
    assert config.roots == ()
    assert config.strict is True
    assert config.verify is True


def test_resource_resolver_config_from_env_flags(tmp_path: Path, monkeypatch):
    root = tmp_path
    packs_root = root / 'packs'
    registry_path = root / 'registry' / 'resources.json'
    lock_path = root / 'locks' / 'resources.lock'
    roots = [root / 'one', root / 'two']
    monkeypatch.setenv('DI_EFFECT_PACKS_ROOT', str(packs_root))
    monkeypatch.setenv('DI_EFFECT_RESOURCE_REGISTRY', str(registry_path))
    monkeypatch.setenv('DI_EFFECT_RESOURCE_LOCK', str(lock_path))
    monkeypatch.setenv('DI_EFFECT_RESOURCE_ROOTS', os.pathsep.join(str(path) for path in roots))
    monkeypatch.setenv('DI_EFFECT_RESOURCE_STRICT', '0')
    monkeypatch.setenv('DI_EFFECT_RESOURCE_NO_VERIFY', '1')
    config = ResourceResolverConfig.from_env()
    assert config.packs_root == packs_root.resolve()
    assert config.registry_path == registry_path.resolve()
    assert config.lock_path == lock_path.resolve()
    assert config.roots == tuple(path.resolve() for path in roots)
    assert config.strict is False
    assert config.verify is False


def test_resource_resolver_config_from_env_scripts_roots(tmp_path: Path, monkeypatch):
    root_one = tmp_path / 'one'
    root_two = tmp_path / 'two'
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv('DI_EFFECT_RESOURCE_ROOTS', raising=False)
    monkeypatch.setenv('DI_EFFECT_SCRIPTS_ROOTS', os.pathsep.join([str(root_one), str(root_two)]))
    config = ResourceResolverConfig.from_env()
    assert config.roots == (root_one.resolve(), root_two.resolve())


def test_resource_resolution_audit_writes_jsonl(tmp_path: Path, monkeypatch):
    root = tmp_path / 'root'
    target = root / SCRIPTS_DIR / SQL_RESOURCE_TYPE / ('foo' + SQL_EXTENSION)
    target.parent.mkdir(parents=True)
    target.write_text('select 1', encoding='utf-8')
    audit_path = tmp_path / 'audit.jsonl'
    monkeypatch.setenv('DI_EFFECT_RESOURCE_AUDIT_PATH', str(audit_path))
    config = ResourceResolverConfig(roots=(root,))
    rel_path = build_sql_relpath(name='foo', include_scripts_root=False)
    resolved = resolve_resource_path(rel_path, config=config)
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


def test_resolve_file_uri_with_netloc():
    resolver = ResourceResolver(config=ResourceResolverConfig())
    resolved = resolver.resolve('file://server/share/file.txt')
    path_value = str(resolved.path).replace('\\', '/')
    assert path_value.startswith('//server/')
    assert path_value.endswith('/share/file.txt')
    assert resolved.source == 'file'


def test_registry_path_uses_packs_root(tmp_path: Path):
    packs_root = tmp_path / 'resources' / 'packs'
    packs_root.mkdir(parents=True)
    resolver = ResourceResolver(config=ResourceResolverConfig(packs_root=packs_root))
    expected = packs_root.parent / 'registry' / 'resources.json'
    assert resolver._registry_path() == expected


def test_candidate_roots_falls_back_to_cwd():
    resolver = ResourceResolver(config=ResourceResolverConfig(packs_root=None))
    roots = resolver._candidate_roots()
    assert any(root == Path.cwd() for root in roots)


def test_is_absolute_path_runtime_error(monkeypatch):
    def _boom(self):
        raise RuntimeError('boom')

    monkeypatch.setattr(resolver_module.Path, 'is_absolute', _boom)
    assert resolver_module._is_absolute_path('nope') is False


def test_audit_ignores_write_error(tmp_path: Path, monkeypatch):
    target = tmp_path / 'scripts' / 'sql' / 'foo.sql'
    target.parent.mkdir(parents=True)
    target.write_text('select 1', encoding='utf-8')
    monkeypatch.setenv('DI_EFFECT_RESOURCE_AUDIT_PATH', str(tmp_path / 'audit.jsonl'))
    monkeypatch.setattr(
        builtins,
        'open',
        lambda *_args, **_kwargs: (_ for _ in ()).throw(OSError('boom')),
    )
    resolver = ResourceResolver(config=ResourceResolverConfig(roots=(tmp_path,)))
    resolved = resolver.resolve(str(Path('scripts') / 'sql' / 'foo.sql'))
    assert resolved.path == target


def test_env_paths_multiple(monkeypatch, tmp_path):
    first = tmp_path / 'first'
    second = tmp_path / 'second'
    env_value = '{0}{1}{2}'.format(first, os.pathsep, second)
    monkeypatch.setenv('DI_EFFECT_PACKS_ROOTS', env_value)
    paths = resolver_module._env_paths('DI_EFFECT_PACKS_ROOTS')
    assert paths[0] == first.resolve()
    assert paths[1] == second.resolve()


def test_load_pack_sources_payload_invalid(tmp_path: Path):
    path = tmp_path / 'pack-sources.toml'
    path.write_text('=', encoding='utf-8')
    assert resolver_module._load_pack_sources_payload(path) is None


def test_extract_pack_source_roots_filters():
    payload = {
        'roots': ['/a', '', 1],
        'sources': [{'root': '/b'}, {'root': ' '}, 'bad'],
    }
    assert resolver_module._extract_pack_source_roots(payload) == ('/a', '/b')


def test_resolve_pack_source_paths(tmp_path: Path):
    rel = 'packs'
    abs_path = (tmp_path / 'abs').resolve()
    roots = resolver_module._resolve_pack_source_paths([rel, str(abs_path)], tmp_path)
    assert roots[0] == (tmp_path / 'packs')
    assert roots[1] == abs_path


def test_load_pack_sources_file_empty(tmp_path: Path):
    path = tmp_path / 'pack-sources.toml'
    path.write_text('schema_version = 1\n', encoding='utf-8')
    assert resolver_module._load_pack_sources_file(path) == ()


def test_iter_pack_roots_non_dir(tmp_path: Path):
    file_path = tmp_path / 'packs'
    file_path.write_text('no', encoding='utf-8')
    assert resolver_module._iter_pack_roots(file_path) == ()


def test_normalize_cid_prefixes():
    assert resolver_module._normalize_cid('cid:abc') == 'sha256:abc'
    assert resolver_module._normalize_cid('sha256:def') == 'sha256:def'
    assert resolver_module._normalize_cid('xyz') == 'sha256:xyz'


def test_normalize_rel_path_slashes():
    assert resolver_module._normalize_rel_path('\\foo\\bar.sql') == 'foo/bar.sql'
    assert resolver_module._normalize_rel_path('/foo/bar.sql') == 'foo/bar.sql'
