"""Tests for runtime manifest-binding kernels."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from di_effect_tooling.repo.runtime.artifacts.manifest_binding import ManifestBindingSpec
from di_effect_tooling.repo.runtime.artifacts.manifest_binding import load_bound_manifest_payload
from di_effect_tooling.repo.runtime.artifacts.manifest_binding import (
    materialize_bound_manifest_payload,
)
from di_effect_tooling.repo.runtime.artifacts.manifest_binding import resolve_bound_manifest_path
from tests._json import load_json_mapping_file
from tests._json import write_json_mapping_file

# ============================================================================
# Private Helpers
# ============================================================================


def _binding_spec(
    *,
    manifest_rel: str = 'var/tools/demo/payload.json',
) -> ManifestBindingSpec:
    return ManifestBindingSpec(
        resolve_default_path=lambda root, _env: root / manifest_rel,
        normalize_payload=lambda payload: {
            'name': str(payload.get('name') or '').strip(),
            'count': int(payload.get('count') or 0),
        },
    )


# ============================================================================
# Tests
# ============================================================================


def test_resolve_bound_manifest_path_uses_declared_default_binding(tmp_path: Path) -> None:
    resolved = resolve_bound_manifest_path(
        tmp_path,
        spec=_binding_spec(),
    )

    assert resolved == tmp_path / 'var/tools/demo/payload.json'


def test_materialize_bound_manifest_payload_writes_declared_output(tmp_path: Path) -> None:
    payload, manifest_rel = materialize_bound_manifest_payload(
        tmp_path,
        spec=_binding_spec(),
        payload={'name': 'demo', 'count': 2},
        output_path='var/tools/demo/payload.json',
    )

    assert manifest_rel == 'var/tools/demo/payload.json'
    assert payload == {'name': 'demo', 'count': 2}
    assert load_json_mapping_file(tmp_path / manifest_rel) == payload


def test_load_bound_manifest_payload_normalizes_explicit_manifest(tmp_path: Path) -> None:
    manifest_path = tmp_path / 'var/tools/demo/payload.json'
    write_json_mapping_file(
        manifest_path,
        {'name': ' demo ', 'count': '3'},
        ensure_parent=True,
    )

    loaded = load_bound_manifest_payload(
        tmp_path,
        spec=_binding_spec(),
        manifest_path='var/tools/demo/payload.json',
    )

    assert loaded == {'name': 'demo', 'count': 3}


def test_load_bound_manifest_payload_returns_none_for_invalid_normalized_payload(
    tmp_path: Path,
) -> None:
    manifest_path = tmp_path / 'var/tools/demo/payload.json'
    write_json_mapping_file(
        manifest_path,
        {'name': 'demo', 'count': 'not-an-int'},
        ensure_parent=True,
    )

    loaded = load_bound_manifest_payload(
        tmp_path,
        spec=_binding_spec(),
        manifest_path='var/tools/demo/payload.json',
    )

    assert loaded is None
