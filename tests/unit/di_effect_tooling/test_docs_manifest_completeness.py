"""Verify that agent_manifest.json paths all resolve to real files."""

# ============================================================================
# Imports
# ============================================================================

import pytest

from di_effect_tooling.repo.runtime.paths.root import repo_root
from tests._json import load_json_mapping_file

# ============================================================================
# Test Data
# ============================================================================

_ROOT = repo_root()
_MANIFEST = _ROOT / 'docs' / '_meta' / 'agent_manifest.json'

# ============================================================================
# Fixtures
# ============================================================================


@pytest.fixture
def manifest() -> object:
    if not _MANIFEST.exists():
        pytest.skip('agent_manifest.json not generated')
    return load_json_mapping_file(_MANIFEST)


# ============================================================================
# Tests
# ============================================================================


def test_stable_paths_all_exist(manifest: object) -> None:
    """Every stable path declared in the manifest must resolve to a real file."""
    missing = []
    for entry in manifest.get('stable_paths', []):
        p = _ROOT / entry['path']
        if not p.exists():
            missing.append(entry['path'])
    assert not missing, f'Stable paths not found on disk: {missing}'


def test_stable_paths_have_required_fields(manifest: object) -> None:
    """Each stable path entry must have path, reason, consumers."""
    for i, entry in enumerate(manifest.get('stable_paths', [])):
        assert 'path' in entry, f'Entry {i} missing path'
        assert 'reason' in entry, f'Entry {i} missing reason'
        assert 'consumers' in entry, f'Entry {i} missing consumers'


def test_manifest_has_generated_flag(manifest: object) -> None:
    """Manifest must declare it was auto-generated."""
    assert manifest.get('generated') is True


def test_no_duplicate_stable_paths(manifest: object) -> None:
    """No two stable path entries should share the same path."""
    paths = [e['path'] for e in manifest.get('stable_paths', [])]
    assert len(paths) == len(set(paths)), (
        f'Duplicate paths: {[p for p in paths if paths.count(p) > 1]}'
    )
