"""Tests for code artifact registry helpers."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

from di_effect_adapters.database.sql.builders.statements import build_select_literal_sql
from di_effect_data.artifacts.code.hashing import compute_hash_path
from di_effect_data.artifacts.code.hashing import compute_hash_text
from di_effect_data.artifacts.code.hashing import is_valid_hash
from di_effect_data.artifacts.code.model import CodeArtifact
from di_effect_data.artifacts.code.registry import CodeArtifactRegistry

# ============================================================================
# Test Data
# ============================================================================

SQL_RESOURCE_URI = 'res://di-effect/examples/sql/postgres/examples/orders/orders_extract@v1'

# ============================================================================
# Tests
# ============================================================================


def test_code_hash_helpers() -> None:
    digest = compute_hash_text(build_select_literal_sql('1'))
    assert digest.startswith('sha256:')
    assert is_valid_hash(digest)
    assert is_valid_hash(1) is False
    assert is_valid_hash('bad') is False


def test_code_hash_path(tmp_path: Path) -> None:
    path = tmp_path / 'query.sql'
    path.write_text(build_select_literal_sql('1'), encoding='utf-8')
    digest = compute_hash_path(str(path))
    assert digest.startswith('sha256:')


def test_code_artifact_roundtrip() -> None:
    digest = compute_hash_text(build_select_literal_sql('1'))
    artifact = CodeArtifact(
        artifact_id='orders_extract',
        path=SQL_RESOURCE_URI,
        hash=digest,
        owner='data-platform',
        params={'limit': 10},
        reads=('ds://raw/orders',),
        writes=('ds://curated/orders',),
        tags=('sql',),
    )
    payload = artifact.to_dict()
    restored = CodeArtifact.from_dict(payload)
    assert restored.artifact_id == artifact.artifact_id
    assert restored.path == artifact.path
    assert restored.hash == artifact.hash
    assert restored.owner == artifact.owner
    assert restored.params == {'limit': 10}
    assert restored.reads == ('ds://raw/orders',)
    assert restored.writes == ('ds://curated/orders',)
    assert restored.tags == ('sql',)


def test_code_artifacts_save_load(tmp_path: Path) -> None:
    digest = compute_hash_text(build_select_literal_sql('1'))
    registry = CodeArtifactRegistry(
        entries=[
            CodeArtifact(
                artifact_id='orders_extract',
                path=SQL_RESOURCE_URI,
                hash=digest,
            )
        ]
    )
    path = tmp_path / 'registry.json'
    registry.save_json(str(path))
    loaded = CodeArtifactRegistry.load_json(str(path))
    assert loaded.resolve('orders_extract').hash == digest


def test_code_artifacts_resolve_missing() -> None:
    registry = CodeArtifactRegistry()
    with pytest.raises(KeyError):
        registry.resolve('missing')


def test_code_artifacts_get_missing_returns_none() -> None:
    registry = CodeArtifactRegistry()
    assert registry.get('missing') is None


def test_code_artifact_invalid_inputs() -> None:
    digest = compute_hash_text(build_select_literal_sql('1'))
    with pytest.raises(ValueError):
        CodeArtifact(artifact_id='x', path='y', hash='bad')
    with pytest.raises(TypeError):
        CodeArtifact(artifact_id='x', path='y', hash=digest, params=['bad'])


def test_code_artifacts_from_dict_invalid_payload() -> None:
    with pytest.raises(TypeError):
        CodeArtifactRegistry.from_dict('bad')  # type: ignore[arg-type]
    with pytest.raises(TypeError):
        CodeArtifactRegistry.from_dict({'artifacts': 'bad'})
    with pytest.raises(TypeError):
        CodeArtifactRegistry.from_dict({'artifacts': 123})
    with pytest.raises(ValueError):
        CodeArtifactRegistry.from_dict({'artifacts': [{'code.id': 'x'}]})
