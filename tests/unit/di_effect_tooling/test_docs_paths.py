"""Tests for di_effect_tooling.docs.paths."""

from pathlib import Path
from unittest.mock import patch

import pytest

from di_effect_tooling.docs.paths import is_ssot_doc_path
from di_effect_tooling.docs.paths import is_translation_backup
from di_effect_tooling.docs.paths import partition_docs
from di_effect_tooling.docs.paths import rel_paths
from di_effect_tooling.docs.paths import resolve_docs_root
from di_effect_tooling.docs.paths import resolve_ssot_roots
from di_effect_tooling.docs.paths import resolve_worker_count
from di_effect_tooling.docs.paths import ssot_domain_prefixes

# ============================================================================
# partition_docs
# ============================================================================


class TestPartitionDocs:
    def test_empty_input(self, tmp_path: Path) -> None:
        docs_dir = tmp_path / 'docs'
        docs_dir.mkdir()
        docs, ssot = partition_docs(tmp_path, [])
        assert docs == []
        assert ssot == []

    def test_docs_only(self, tmp_path: Path) -> None:
        docs_dir = tmp_path / 'docs'
        docs_dir.mkdir()
        f = docs_dir / 'readme.md'
        f.touch()
        docs, ssot = partition_docs(tmp_path, [f])
        assert docs == [f]
        assert ssot == []

    def test_ssot_classified(self, tmp_path: Path) -> None:
        ssot_dir = tmp_path / 'docs' / 'ssot'
        ssot_dir.mkdir(parents=True)
        f = ssot_dir / 'core.md'
        f.touch()
        docs, ssot = partition_docs(tmp_path, [f])
        assert docs == [f]
        assert ssot == [f]

    def test_domain_root_ssot_classified(self, tmp_path: Path) -> None:
        ssot_dir = tmp_path / 'docs' / 'guides'
        ssot_dir.mkdir(parents=True)
        f = ssot_dir / 'guide.md'
        f.touch()
        docs, ssot = partition_docs(tmp_path, [f])
        assert docs == [f]
        assert ssot == [f]

    def test_outside_docs_skipped(self, tmp_path: Path) -> None:
        docs_dir = tmp_path / 'docs'
        docs_dir.mkdir()
        outside = tmp_path / 'rules' / 'readme.md'
        outside.parent.mkdir()
        outside.touch()
        docs, ssot = partition_docs(tmp_path, [outside])
        assert docs == []
        assert ssot == []


# ============================================================================
# rel_paths
# ============================================================================


class TestRelPaths:
    def test_basic(self, tmp_path: Path) -> None:
        f = tmp_path / 'docs' / 'readme.md'
        result = rel_paths(tmp_path, [f])
        assert result == ['docs/readme.md']

    def test_multiple(self, tmp_path: Path) -> None:
        a = tmp_path / 'docs' / 'a.md'
        b = tmp_path / 'docs' / 'b.md'
        result = rel_paths(tmp_path, [a, b])
        assert len(result) == 2


# ============================================================================
# resolve_worker_count
# ============================================================================


class TestResolveWorkerCount:
    def test_single_item(self) -> None:
        assert resolve_worker_count(0, 1, default_max=4) == 1

    def test_zero_items(self) -> None:
        assert resolve_worker_count(0, 0, default_max=4) == 0

    def test_explicit_jobs(self) -> None:
        assert resolve_worker_count(3, 10, default_max=8) == 3

    def test_explicit_jobs_capped_by_total(self) -> None:
        assert resolve_worker_count(10, 3, default_max=8) == 3

    def test_env_jobs(self) -> None:
        with patch('di_effect_tooling.docs.paths.get_env', return_value='2'):
            assert resolve_worker_count(0, 10, default_max=8) == 2

    def test_fallback_cpu(self) -> None:
        with patch('di_effect_tooling.docs.paths.get_env', return_value=None), patch(
            'os.cpu_count', return_value=4
        ):
            result = resolve_worker_count(0, 10, default_max=8)
        assert result == 4

    def test_env_invalid_falls_through(self) -> None:
        with patch('di_effect_tooling.docs.paths.get_env', return_value='invalid'), patch(
            'os.cpu_count', return_value=2
        ):
            result = resolve_worker_count(0, 10, default_max=8)
        assert result == 2


# ============================================================================
# is_translation_backup
# ============================================================================


class TestIsTranslationBackup:
    def test_positive(self) -> None:
        assert is_translation_backup(Path('docs/translation-backup-cn/readme.md'))

    def test_negative(self) -> None:
        assert not is_translation_backup(Path('docs/guides/readme.md'))


# ============================================================================
# resolve_docs_root
# ============================================================================


class TestResolveDocsRoot:
    def test_relative(self, tmp_path: Path) -> None:
        result = resolve_docs_root('docs', repo_root=tmp_path)
        assert result == (tmp_path / 'docs').resolve()

    def test_absolute(self, tmp_path: Path) -> None:
        abs_path = str(tmp_path / 'custom')
        result = resolve_docs_root(abs_path, repo_root=tmp_path)
        assert result == Path(abs_path)


class TestSsotHelpers:
    def test_ssot_domain_prefixes(self) -> None:
        assert ssot_domain_prefixes() == (
            'docs/architecture/',
            'docs/guides/',
            'docs/adr/',
            'docs/dec/',
            'docs/planning/',
        )

    @pytest.mark.parametrize(
        ('path', 'expected'),
        [
            ('docs/ssot/core/status.md', True),
            ('docs/guides/reference/spec-workflow.md', True),
            ('docs/dec/accepted/dec-001-open-spec-governance.md', True),
            ('docs/operations/ci-contract.md', False),
        ],
    )
    def test_is_ssot_doc_path(self, path: str, expected: bool) -> None:
        assert is_ssot_doc_path(path) is expected

    def test_resolve_ssot_roots_prefers_legacy_root(self, tmp_path: Path) -> None:
        legacy = tmp_path / 'docs' / 'ssot'
        legacy.mkdir(parents=True)
        (tmp_path / 'docs' / 'guides').mkdir()
        assert resolve_ssot_roots(repo_root=tmp_path) == (legacy.resolve(),)

    def test_resolve_ssot_roots_falls_back_to_domain_roots(self, tmp_path: Path) -> None:
        guides = tmp_path / 'docs' / 'guides'
        planning = tmp_path / 'docs' / 'planning'
        guides.mkdir(parents=True)
        planning.mkdir(parents=True)
        assert resolve_ssot_roots(repo_root=tmp_path) == (
            guides.resolve(),
            planning.resolve(),
        )
