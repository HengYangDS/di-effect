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
import os
from pathlib import Path
from typing import NoReturn

import pytest

import di_effect_stdlib.resources.resolver as resolver_module
from di_effect_stdlib.resources.index import ResourceRegistry
from di_effect_stdlib.resources.model.record import ResourceRecord
from di_effect_stdlib.resources.model.uri import ResourceUri
from di_effect_stdlib.resources.paths import DDB_RESOURCE_TYPE
from di_effect_stdlib.resources.paths import DEFAULT_SQL_DIALECT
from di_effect_stdlib.resources.paths import SQL_EXTENSION
from di_effect_stdlib.resources.paths import SQL_RESOURCE_TYPE
from di_effect_stdlib.resources.paths import build_ddb_relpath
from di_effect_stdlib.resources.paths import build_generic_relpath
from di_effect_stdlib.resources.paths import build_resource_relpath_from_uri
from di_effect_stdlib.resources.paths import build_sql_relpath
from di_effect_stdlib.resources.resolver import ResourceResolver
from di_effect_stdlib.resources.resolver import ResourceResolverConfig
from di_effect_stdlib.resources.resolver import is_cid
from di_effect_stdlib.resources.resolver import is_resource_uri
from di_effect_stdlib.resources.resolver import parse_resource_uri
from di_effect_stdlib.resources.resolver import resolve_resource_path
from tests._json import load_json_mapping_file
from tests._json import write_json_document_file
from tests._toml import write_toml_mapping_file

# ============================================================================
# Tests
# ============================================================================


def test_parse_resource_uri_sql() -> None:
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


def test_is_resource_uri_and_cid() -> None:
    assert is_resource_uri('res://test/pack/sql/common/demo/sample@v1') is True
    retired_uri = 'resource:' + '//' + 'test/pack/sql/common/demo/sample@v1'
    assert is_resource_uri(retired_uri) is False
    assert is_resource_uri('http://org/pack/sql/common/demo/sample') is False
    assert is_resource_uri(None) is False
    assert is_cid('sha256:abc') is True
    assert is_cid('cid:abc') is False
    assert is_cid('abc') is False
    assert is_cid(None) is False


def test_parse_resource_uri_validation_errors() -> None:
    with pytest.raises(ValueError):
        parse_resource_uri('http://org/pack/sql/common/demo/sample')
    with pytest.raises(ValueError):
        parse_resource_uri('res://test/pack/sql?')
    with pytest.raises(ValueError):
        parse_resource_uri('res://test/pack/sql/common/sample?')
    with pytest.raises(ValueError):
        parse_resource_uri('res://test/pack/config/sample?')


def test_parse_resource_uri_rejects_dos_type() -> None:
    uri = 'res:' + '//' + 'test/pack/dos/examples/sample@v1'
    with pytest.raises(ValueError):
        parse_resource_uri(uri)


def test_resource_record_from_dict_cid_and_tags() -> None:
    payload = {
        'uri': 'res://test/pack/sql/common/examples/sample@v1',
        'cid': 'sha256:abc',
        'type': 'sql',
        'pack': 'examples',
        'tags': ['alpha', 'beta'],
    }
    record = ResourceRecord.from_dict(payload)
    assert record.cid == 'sha256:abc'
    assert record.tags == ('alpha', 'beta')


def test_resource_record_from_dict_string_tag() -> None:
    payload = {
        'uri': 'res://test/pack/sql/common/examples/sample@v1',
        'cid': 'sha256:abc',
        'type': 'sql',
        'pack': 'examples',
        'tags': 'alpha',
    }
    record = ResourceRecord.from_dict(payload)
    assert record.tags == ('alpha',)


def test_resource_record_from_dict_empty_path() -> None:
    payload = {
        'uri': 'res://test/pack/sql/common/examples/sample@v1',
        'cid': 'sha256:abc',
        'type': 'sql',
        'pack': 'examples',
        'path': '',
    }
    record = ResourceRecord.from_dict(payload)
    assert record.path is None


def test_resource_registry_entries_sorted() -> None:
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


def test_resource_registry_from_dict_errors() -> None:
    with pytest.raises(TypeError):
        ResourceRegistry.from_dict(['not-a-dict'])
    with pytest.raises(TypeError):
        ResourceRegistry.from_dict({'resources': 123})


def test_resource_registry_from_json_and_load(tmp_path: Path) -> None:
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
    write_json_document_file(path, payload, indent=None)
    registry = ResourceRegistry.from_json(path.read_text(encoding='utf-8'))
    assert registry.get('res://test/pack/sql/common/examples/sample@v1') is not None
    registry = ResourceRegistry.load_json(str(path))
    assert registry.get('res://test/pack/sql/common/examples/sample@v1') is not None


def test_resource_registry_from_dict_entries_key() -> None:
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
    with pytest.raises(TypeError):
        ResourceRegistry.from_dict(payload)


def test_resource_registry_load_json_empty_path() -> None:
    with pytest.raises(ValueError):
        ResourceRegistry.load_json('')


def test_build_paths_generic_and_uri() -> None:
    relpath = build_generic_relpath(
        resource_type='config',
        name='settings',
        scope='app',
        domain=('core',),
    )
    assert relpath == 'config/app/core/settings'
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


def test_build_paths_sql_and_ddb_defaults() -> None:
    sql_path = build_sql_relpath(name='sample', scope='app', domain=())
    sql_expected = '/'.join(
        (SQL_RESOURCE_TYPE, DEFAULT_SQL_DIALECT, 'app', f'sample{SQL_EXTENSION}')
    )
    assert sql_path == sql_expected
    ddb_path = build_ddb_relpath(name='sample', scope='app')
    ddb_expected = '/'.join((DDB_RESOURCE_TYPE, 'app', 'sample.dos'))
    assert ddb_path == ddb_expected


def test_resolve_resource_uri_with_registry(tmp_path: Path) -> None:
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
    write_json_document_file(registry_path, registry, indent=None)
    config = ResourceResolverConfig(packs_root=packs_root, registry_path=registry_path)
    resolved = resolve_resource_path(uri, config=config)
    assert resolved == script_path


def test_resolve_relative_uses_canonical_resource_layout(tmp_path: Path) -> None:
    root = tmp_path / 'root'
    target = root / SQL_RESOURCE_TYPE / DEFAULT_SQL_DIALECT / ('foo' + SQL_EXTENSION)
    target.parent.mkdir(parents=True)
    target.write_text('select 1', encoding='utf-8')
    config = ResourceResolverConfig(roots=(root,))
    rel_path = build_sql_relpath(name='foo')
    resolved = resolve_resource_path(rel_path, config=config)
    assert resolved == target


def test_resolve_relative_ddb_uses_canonical_resource_layout(tmp_path: Path) -> None:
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
    )
    resolved = resolve_resource_path(rel_path, config=config)
    assert resolved == script_path


def test_resolve_resource_uri_uses_extra_pack_roots(tmp_path: Path) -> None:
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
    write_json_document_file(registry_path, registry, indent=None)
    config = ResourceResolverConfig(
        packs_root=None,
        extra_packs_roots=(extra_root,),
        registry_path=registry_path,
    )
    resolved = resolve_resource_path(uri, config=config)
    assert resolved == script_path


def test_resolve_resource_uri_requires_registry_when_strict(tmp_path: Path) -> None:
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


def test_resolve_resource_uri_fallback_missing_path(tmp_path: Path) -> None:
    packs_root = tmp_path / 'packs'
    (packs_root / 'examples').mkdir(parents=True)
    uri = 'res://test/examples/sql/common/examples/sample@v1'
    resolver = ResourceResolver(config=ResourceResolverConfig(packs_root=packs_root, strict=False))
    with pytest.raises(FileNotFoundError):
        resolver.resolve(uri)


def test_resolve_record_path_mismatch(tmp_path: Path) -> None:
    packs_root = tmp_path / 'packs'
    (packs_root / 'examples').mkdir(parents=True)
    uri = 'res://test/examples/sql/common/examples/demo/sample@v1'
    record_path = build_sql_relpath(
        name='sample',
        dialect='common',
        scope='examples',
        domain=(),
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


def test_resolve_record_hash_mismatch(tmp_path: Path) -> None:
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


def test_resolve_cid_uses_registry(tmp_path: Path) -> None:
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


def test_resolve_cid_missing_registry_entry() -> None:
    registry = ResourceRegistry(entries=[])
    resolver = ResourceResolver(config=ResourceResolverConfig(packs_root=None), registry=registry)
    with pytest.raises(FileNotFoundError):
        resolver.resolve('sha256:missing')


def test_resolve_file_uri(tmp_path: Path) -> None:
    target = tmp_path / 'data.txt'
    target.write_text('ok', encoding='utf-8')
    resolver = ResourceResolver(config=ResourceResolverConfig(packs_root=None))
    resolved = resolver.resolve(target.as_uri())
    assert resolved.path.resolve() == target.resolve()
    assert resolved.source == 'file'


def test_resolve_absolute_path(tmp_path: Path) -> None:
    target = tmp_path / 'data.txt'
    target.write_text('ok', encoding='utf-8')
    resolver = ResourceResolver(config=ResourceResolverConfig(packs_root=None))
    resolved = resolver.resolve(str(target))
    assert resolved.path == target
    assert resolved.source == 'absolute'


def test_resource_resolver_config_from_env_defaults(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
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


def test_resource_resolver_config_from_env_flags(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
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


def test_resource_resolution_audit_writes_jsonl(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = tmp_path / 'root'
    target = root / SQL_RESOURCE_TYPE / DEFAULT_SQL_DIALECT / ('foo' + SQL_EXTENSION)
    target.parent.mkdir(parents=True)
    target.write_text('select 1', encoding='utf-8')
    audit_path = tmp_path / 'audit.jsonl'
    monkeypatch.setenv('DI_EFFECT_RESOURCE_AUDIT_PATH', str(audit_path))
    config = ResourceResolverConfig(roots=(root,))
    rel_path = build_sql_relpath(name='foo')
    resolved = resolve_resource_path(rel_path, config=config)
    assert resolved == target
    payload = load_json_mapping_file(audit_path)
    assert payload['path'] == str(target)
    assert payload['source'] == 'relative'


def test_resolve_resource_uses_pack_sources_file(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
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
    write_json_document_file(registry_path, registry, indent=None)
    sources_path = tmp_path / 'pack-sources.toml'
    write_toml_mapping_file(
        sources_path,
        {
            'schema_version': 1,
            'roots': [packs_root.as_posix()],
        },
    )
    monkeypatch.setenv('DI_EFFECT_PACK_SOURCES_FILE', str(sources_path))
    monkeypatch.setenv('DI_EFFECT_RESOURCE_REGISTRY', str(registry_path))
    monkeypatch.setenv('DI_EFFECT_PACKS_ROOT', str(tmp_path / 'missing'))
    config = ResourceResolverConfig.from_env()
    resolved = resolve_resource_path(uri, config=config)
    assert resolved == script_path


def test_resolve_resource_uses_default_pack_sources(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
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
    write_json_document_file(registry_path, registry, indent=None)
    sources_path = root / 'resources' / 'pack-sources.toml'
    write_toml_mapping_file(
        sources_path,
        {
            'schema_version': 1,
            'roots': [extra_root.as_posix()],
        },
    )
    monkeypatch.chdir(root)
    monkeypatch.setenv('DI_EFFECT_RESOURCE_REGISTRY', str(registry_path))
    config = ResourceResolverConfig.from_env()
    resolved = resolve_resource_path(uri, config=config)
    assert resolved == script_path


def test_resolve_file_uri_with_netloc() -> None:
    resolver = ResourceResolver(config=ResourceResolverConfig())
    resolved = resolver.resolve('file://server/share/file.txt')
    path_value = str(resolved.path).replace('\\', '/')
    assert path_value.startswith('//server/')
    assert path_value.endswith('/share/file.txt')
    assert resolved.source == 'file'


def test_registry_path_uses_packs_root(tmp_path: Path) -> None:
    packs_root = tmp_path / 'resources' / 'packs'
    packs_root.mkdir(parents=True)
    resolver = ResourceResolver(config=ResourceResolverConfig(packs_root=packs_root))
    expected = packs_root.parent / 'registry' / 'resources.json'
    assert resolver._registry_path() == expected


def test_candidate_roots_falls_back_to_cwd() -> None:
    resolver = ResourceResolver(config=ResourceResolverConfig(packs_root=None))
    roots = resolver._candidate_roots()
    assert any(root == Path.cwd() for root in roots)


def test_is_absolute_path_runtime_error(monkeypatch: pytest.MonkeyPatch) -> None:
    def _boom(self: Path) -> NoReturn:
        raise RuntimeError('boom')

    monkeypatch.setattr(resolver_module.Path, 'is_absolute', _boom)
    assert resolver_module._is_absolute_path('nope') is False


def test_audit_ignores_write_error(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    target = tmp_path / 'resources' / 'sql' / 'foo.sql'
    target.parent.mkdir(parents=True)
    target.write_text('select 1', encoding='utf-8')
    monkeypatch.setenv('DI_EFFECT_RESOURCE_AUDIT_PATH', str(tmp_path / 'audit.jsonl'))
    monkeypatch.setattr(
        builtins,
        'open',
        lambda *_args, **_kwargs: (_ for _ in ()).throw(OSError('boom')),
    )
    resolver = ResourceResolver(config=ResourceResolverConfig(roots=(tmp_path,)))
    resolved = resolver.resolve(str(Path('resources') / 'sql' / 'foo.sql'))
    assert resolved.path == target


def test_env_paths_multiple(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    first = tmp_path / 'first'
    second = tmp_path / 'second'
    env_value = f'{first}{os.pathsep}{second}'
    monkeypatch.setenv('DI_EFFECT_PACKS_ROOTS', env_value)
    paths = resolver_module._env_paths('DI_EFFECT_PACKS_ROOTS')
    assert paths[0] == first.resolve()
    assert paths[1] == second.resolve()


def test_load_pack_sources_payload_invalid(tmp_path: Path) -> None:
    path = tmp_path / 'pack-sources.toml'
    # Intentionally invalid TOML: allow_direct_toml_write
    path.write_text('=', encoding='utf-8')
    assert resolver_module._load_pack_sources_payload(path) is None


def test_extract_pack_source_roots_filters() -> None:
    payload = {
        'roots': ['/a', '', 1],
        'sources': [{'root': '/b'}, {'root': ' '}, 'bad'],
    }
    assert resolver_module._extract_pack_source_roots(payload) == ('/a', '/b')


def test_resolve_pack_source_paths(tmp_path: Path) -> None:
    rel = 'packs'
    abs_path = (tmp_path / 'abs').resolve()
    roots = resolver_module._resolve_pack_source_paths([rel, str(abs_path)], tmp_path)
    assert roots[0] == (tmp_path / 'packs')
    assert roots[1] == abs_path


def test_load_pack_sources_file_empty(tmp_path: Path) -> None:
    path = tmp_path / 'pack-sources.toml'
    write_toml_mapping_file(path, {'schema_version': 1})
    assert resolver_module._load_pack_sources_file(path) == ()


def test_iter_pack_roots_non_dir(tmp_path: Path) -> None:
    file_path = tmp_path / 'packs'
    file_path.write_text('no', encoding='utf-8')
    assert resolver_module._iter_pack_roots(file_path) == ()


def test_normalize_cid_prefixes() -> None:
    assert resolver_module._normalize_cid('sha256:def') == 'sha256:def'
    with pytest.raises(ValueError):
        resolver_module._normalize_cid('cid:abc')
    with pytest.raises(ValueError):
        resolver_module._normalize_cid('xyz')


def test_normalize_rel_path_slashes() -> None:
    assert resolver_module._normalize_rel_path('\\foo\\bar.sql') == 'foo/bar.sql'
    assert resolver_module._normalize_rel_path('/foo/bar.sql') == 'foo/bar.sql'
