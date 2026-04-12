"""Tests for di_effect_tooling.docs.control_plane."""

from pathlib import Path

from di_effect_tooling.docs.control_plane import iter_registry_documents
from di_effect_tooling.docs.control_plane import load_redirect_entries
from di_effect_tooling.docs.control_plane import load_toml_payload
from di_effect_tooling.docs.control_plane import resolve_redirect_target
from di_effect_tooling.docs.control_plane import resolve_repo_path
from di_effect_tooling.docs.control_plane import utc_now_timestamp
from di_effect_tooling.docs.control_plane import utc_today
from di_effect_tooling.docs.control_plane import utc_today_iso
from tests._toml import write_toml_mapping_text_file

# ============================================================================
# load_toml_payload
# ============================================================================


class TestLoadTomlPayload:
    def test_missing_file(self, tmp_path: Path) -> None:
        result = load_toml_payload(tmp_path / 'missing.toml')
        assert result == {}

    def test_valid_toml(self, tmp_path: Path) -> None:
        f = tmp_path / 'test.toml'
        write_toml_mapping_text_file(f, '[meta]\nversion = 1\n')
        result = load_toml_payload(f)
        assert result == {'meta': {'version': 1}}


# ============================================================================
# iter_registry_documents
# ============================================================================


class TestIterRegistryDocuments:
    def test_documents_key(self) -> None:
        payload = {'documents': [{'path': 'a.md'}, {'path': 'b.md'}]}
        result = iter_registry_documents(payload)
        assert len(result) == 2
        assert result[0]['path'] == 'a.md'

    def test_docs_fallback_key(self) -> None:
        payload = {'docs': [{'path': 'c.md'}]}
        result = iter_registry_documents(payload)
        assert len(result) == 1

    def test_entries_fallback_key(self) -> None:
        payload = {'entries': [{'path': 'legacy.md'}]}
        result = iter_registry_documents(payload)
        assert len(result) == 1
        assert result[0]['path'] == 'legacy.md'

    def test_empty_payload(self) -> None:
        assert iter_registry_documents({}) == []

    def test_non_dict_items_filtered(self) -> None:
        payload = {'documents': [{'path': 'a.md'}, 'bad', 42]}
        result = iter_registry_documents(payload)
        assert len(result) == 1

    def test_non_list_documents(self) -> None:
        payload = {'documents': 'not a list'}
        result = iter_registry_documents(payload)
        assert result == []


# ============================================================================
# load_redirect_entries
# ============================================================================


class TestLoadRedirectEntries:
    def test_missing_file(self, tmp_path: Path) -> None:
        result = load_redirect_entries(tmp_path / 'missing.toml')
        assert result == []

    def test_valid_redirects(self, tmp_path: Path) -> None:
        f = tmp_path / 'redirects.toml'
        write_toml_mapping_text_file(
            f,
            '[[redirects]]\nfrom = "old/path.md"\nto = "new/path.md"\nmatch = "exact"\n'
            '[[redirects]]\nfrom = "docs/architecture/"\nto = "docs/"\nmatch = "prefix"\n',
        )
        result = load_redirect_entries(f)
        assert len(result) == 2
        # exact before prefix
        assert result[0]['match'] == 'exact'
        assert result[1]['match'] == 'prefix'

    def test_valid_redirects_normalize_windows_and_dot_prefixes(self, tmp_path: Path) -> None:
        f = tmp_path / 'redirects.toml'
        write_toml_mapping_text_file(
            f,
            '[[redirects]]\nfrom = ".\\\\old\\\\path.md"\nto = ".\\\\new\\\\path.md"\nmatch = "exact"\n',
        )
        result = load_redirect_entries(f)
        assert result == [{'from': 'old/path.md', 'to': 'new/path.md', 'match': 'exact'}]

    def test_invalid_match_filtered(self, tmp_path: Path) -> None:
        f = tmp_path / 'redirects.toml'
        write_toml_mapping_text_file(f, '[[redirects]]\nfrom = "a"\nto = "b"\nmatch = "regex"\n')
        result = load_redirect_entries(f)
        assert result == []

    def test_empty_from_filtered(self, tmp_path: Path) -> None:
        f = tmp_path / 'redirects.toml'
        write_toml_mapping_text_file(f, '[[redirects]]\nfrom = ""\nto = "b"\nmatch = "exact"\n')
        result = load_redirect_entries(f)
        assert result == []

    def test_non_dict_items_skipped(self, tmp_path: Path) -> None:
        f = tmp_path / 'redirects.toml'
        write_toml_mapping_text_file(f, 'redirects = ["not_a_dict"]\n')
        result = load_redirect_entries(f)
        assert result == []


# ============================================================================
# resolve_redirect_target
# ============================================================================


class TestResolveRedirectTarget:
    def test_no_redirects(self) -> None:
        assert resolve_redirect_target('docs/a.md', []) == 'docs/a.md'

    def test_exact_redirect(self) -> None:
        redirects = [{'from': 'old.md', 'to': 'new.md', 'match': 'exact'}]
        assert resolve_redirect_target('old.md', redirects) == 'new.md'

    def test_prefix_redirect(self) -> None:
        redirects = [{'from': 'docs/architecture/', 'to': 'docs/', 'match': 'prefix'}]
        result = resolve_redirect_target('docs/architecture/core/readme.md', redirects)
        assert result == 'docs/core/readme.md'

    def test_anchor_preserved(self) -> None:
        redirects = [{'from': 'old.md', 'to': 'new.md', 'match': 'exact'}]
        result = resolve_redirect_target('old.md#section', redirects)
        assert result == 'new.md#section'

    def test_no_match(self) -> None:
        redirects = [{'from': 'other.md', 'to': 'new.md', 'match': 'exact'}]
        assert resolve_redirect_target('unrelated.md', redirects) == 'unrelated.md'

    def test_chain_redirect(self) -> None:
        redirects = [
            {'from': 'a.md', 'to': 'b.md', 'match': 'exact'},
            {'from': 'b.md', 'to': 'c.md', 'match': 'exact'},
        ]
        assert resolve_redirect_target('a.md', redirects) == 'c.md'

    def test_max_hops(self) -> None:
        # Create a chain longer than 8 hops — should stop
        redirects = [{'from': f'{i}.md', 'to': f'{i + 1}.md', 'match': 'exact'} for i in range(20)]
        result = resolve_redirect_target('0.md', redirects)
        # Should stop at hop 8
        assert result == '8.md'


# ============================================================================
# resolve_repo_path
# ============================================================================


class TestResolveRepoPath:
    def test_relative(self, tmp_path: Path) -> None:
        result = resolve_repo_path(tmp_path, 'docs/readme.md')
        assert result.is_absolute()


# ============================================================================
# utc helpers
# ============================================================================


class TestUtcHelpers:
    def test_utc_today_returns_date(self) -> None:
        from datetime import date

        assert isinstance(utc_today(), date)

    def test_utc_today_iso_format(self) -> None:
        iso = utc_today_iso()
        assert len(iso) == 10
        assert iso[4] == '-'

    def test_utc_now_timestamp_format(self) -> None:
        ts = utc_now_timestamp()
        assert ts.endswith('Z')
        assert 'T' in ts
