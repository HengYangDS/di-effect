"""Tests for script registry helpers."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

from di_effect_data.script_registry import ScriptArtifact
from di_effect_data.script_registry import ScriptRegistry
from di_effect_data.script_registry import compute_hash_path
from di_effect_data.script_registry import compute_hash_text
from di_effect_data.script_registry import is_valid_hash
from di_effect_adapters.db.sql_builder import build_select_literal_sql

# ============================================================================
# Tests
# ============================================================================

SQL_RESOURCE_URI = 'res://di-effect/examples/sql/postgres/examples/orders/orders_extract@v1'


def test_script_hash_helpers():
    digest = compute_hash_text(build_select_literal_sql('1'))
    assert digest.startswith('sha256:')
    assert is_valid_hash(digest)
    assert is_valid_hash(1) is False
    assert is_valid_hash('bad') is False


def test_script_hash_path(tmp_path: Path):
    path = tmp_path / 'query.sql'
    path.write_text(build_select_literal_sql('1'), encoding='utf-8')
    digest = compute_hash_path(str(path))
    assert digest.startswith('sha256:')


def test_script_artifact_roundtrip():
    digest = compute_hash_text(build_select_literal_sql('1'))
    artifact = ScriptArtifact(
        script_id='orders_extract',
        path=SQL_RESOURCE_URI,
        hash=digest,
        owner='data-platform',
        params={'limit': 10},
        reads=('ds://raw/orders',),
        writes=('ds://curated/orders',),
        tags=('sql',),
    )
    payload = artifact.to_dict()
    restored = ScriptArtifact.from_dict(payload)
    assert restored.script_id == artifact.script_id
    assert restored.path == artifact.path
    assert restored.hash == artifact.hash
    assert restored.owner == artifact.owner
    assert restored.params == {'limit': 10}
    assert restored.reads == ('ds://raw/orders',)
    assert restored.writes == ('ds://curated/orders',)
    assert restored.tags == ('sql',)


def test_script_registry_save_load(tmp_path: Path):
    digest = compute_hash_text(build_select_literal_sql('1'))
    registry = ScriptRegistry(
        entries=[
            ScriptArtifact(
                script_id='orders_extract',
                path=SQL_RESOURCE_URI,
                hash=digest,
            )
        ]
    )
    path = tmp_path / 'registry.json'
    registry.save_json(str(path))
    loaded = ScriptRegistry.load_json(str(path))
    assert loaded.resolve('orders_extract').hash == digest


def test_script_registry_resolve_missing():
    registry = ScriptRegistry()
    with pytest.raises(KeyError):
        registry.resolve('missing')


def test_script_registry_get_missing_returns_none():
    registry = ScriptRegistry()
    assert registry.get('missing') is None


def test_script_artifact_invalid_inputs():
    digest = compute_hash_text(build_select_literal_sql('1'))
    with pytest.raises(ValueError):
        ScriptArtifact(script_id='x', path='y', hash='bad')
    with pytest.raises(TypeError):
        ScriptArtifact(script_id='x', path='y', hash=digest, params=['bad'])


def test_script_registry_from_dict_invalid_payload():
    with pytest.raises(TypeError):
        ScriptRegistry.from_dict('bad')  # type: ignore[arg-type]
    with pytest.raises(TypeError):
        ScriptRegistry.from_dict({'scripts': 'bad'})
    with pytest.raises(TypeError):
        ScriptRegistry.from_dict({'scripts': 123})
    with pytest.raises(ValueError):
        ScriptRegistry.from_dict({'scripts': [{'script.id': 'x'}]})
