"""Tests for scripts.sync.sync_package_metadata_policy."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace

from di_effect_tooling.repo.package_catalog import PackageRecord
from scripts.sync import sync_package_metadata_policy
from tests._toml import write_toml_mapping_text_file

# ============================================================================
# Helpers
# ============================================================================


def _render_empty_policy_doc() -> str:
    """Return doc content matching empty extras tables."""
    return '\n'.join(
        [
            '# Package Metadata Policy',
            '',
            sync_package_metadata_policy.SHARED_START,
            '| Extra | Packages | Notes |',
            '| --- | --- | --- |',
            '| none | none | none |',
            sync_package_metadata_policy.SHARED_END,
            '',
            sync_package_metadata_policy.PER_PACKAGE_START,
            '| Package | Shared extras | Unique extras |',
            '| --- | --- | --- |',
            sync_package_metadata_policy.PER_PACKAGE_END,
            '',
        ]
    )


# ============================================================================
# Tests
# ============================================================================


def test_collect_extras_uses_package_catalog_records(monkeypatch, tmp_path: Path) -> None:
    compat_pyproject = tmp_path / 'packages' / 'compat-local' / 'pyproject.toml'
    compat_pyproject.parent.mkdir(parents=True, exist_ok=True)
    write_toml_mapping_text_file(
        compat_pyproject,
        '[project]\n'
        'name = "di-effect-compat"\n'
        '[project.optional-dependencies]\n'
        'all = ["di-effect-compat[pydantic]"]\n'
        'pydantic = ["pydantic>=2"]\n'
        'redis = ["redis>=5"]\n',
    )
    package_record = PackageRecord(
        name='di-effect-compat',
        directory=compat_pyproject.parent,
        pyproject_path=compat_pyproject,
        project={
            'name': 'di-effect-compat',
            'optional-dependencies': {
                'all': ['di-effect-compat[pydantic]'],
                'pydantic': ['pydantic>=2'],
                'redis': ['redis>=5'],
            },
        },
        data={
            'project': {
                'name': 'di-effect-compat',
                'optional-dependencies': {
                    'all': ['di-effect-compat[pydantic]'],
                    'pydantic': ['pydantic>=2'],
                    'redis': ['redis>=5'],
                },
            }
        },
    )
    monkeypatch.setattr(
        sync_package_metadata_policy,
        'collect_package_records_or_raise',
        lambda *, root: [package_record],  # noqa: ARG005
    )

    assert sync_package_metadata_policy._collect_extras(tmp_path) == {  # noqa: SLF001
        'di-effect-compat': ['pydantic', 'redis'],
    }


def test_is_relevant_changed_path_matches_doc_and_package_pyproject():
    assert sync_package_metadata_policy._is_relevant_changed_path(  # noqa: SLF001
        'docs/guides/reference/package-metadata-policy.md'
    )
    assert sync_package_metadata_policy._is_relevant_changed_path(  # noqa: SLF001
        'packages/di-effect-core/pyproject.toml'
    )
    assert not sync_package_metadata_policy._is_relevant_changed_path(  # noqa: SLF001
        'packages/di-effect-core/src/di_effect_core/__init__.py'
    )


def test_sync_doc_skips_mdformat_when_content_already_current(tmp_path: Path, monkeypatch):
    doc = tmp_path / sync_package_metadata_policy.DOC_PATH
    doc.parent.mkdir(parents=True, exist_ok=True)
    doc.write_text(_render_empty_policy_doc(), encoding='utf-8')

    monkeypatch.setattr(sync_package_metadata_policy, '_collect_extras', lambda _root: {})
    monkeypatch.setattr(
        sync_package_metadata_policy,
        'format_markdown',
        lambda *_args, **_kwargs: (_ for _ in ()).throw(
            AssertionError('format_markdown should not run')
        ),
    )
    monkeypatch.setattr(
        sync_package_metadata_policy,
        'resolve_mdformat_config_dir',
        lambda _root: tmp_path,
    )

    assert sync_package_metadata_policy._sync_doc(tmp_path, check=True) == 0  # noqa: SLF001


def test_run_changed_only_skips_when_no_relevant_inputs(monkeypatch):
    monkeypatch.setattr(sync_package_metadata_policy, 'repo_root', lambda: Path('/tmp/repo'))
    monkeypatch.setattr(
        sync_package_metadata_policy,
        '_resolve_relevant_changed_paths',
        lambda _root, base, head, paths=None: [],  # noqa: ARG005
    )
    monkeypatch.setattr(sync_package_metadata_policy, '_sync_doc', lambda _root, check: 1)
    args = SimpleNamespace(check=True, changed_only=True, base=None, head=None)
    assert sync_package_metadata_policy._run(args) == 0  # noqa: SLF001
