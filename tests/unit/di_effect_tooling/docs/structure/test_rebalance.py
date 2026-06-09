"""Tests for di_effect_tooling.docs.structure.rebalance."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.docs.structure.rebalance as rebalance_docs
from tests._factories import write_text_fixture

# ============================================================================
# Private Helpers
# ============================================================================


def _collect(root: Path, *docs: Path, exclude_glob: object = None) -> object:
    return rebalance_docs._collect_findings(  # noqa: SLF001
        list(docs),
        root=root,
        min_lines=40,
        min_chars=1200,
        max_merge_headings=2,
        max_lines=500,
        max_depth=6,
        max_directory_depth=3,
        max_flat_files=15,
        max_flat_subdirs=1,
        exclude_glob=exclude_glob or [],
    )


# ============================================================================
# Tests
# ============================================================================


def test_has_parent_aggregate_detects_extracted_section(tmp_path: Path) -> None:
    root = tmp_path
    write_text_fixture(root / 'guides' / 'section.md', '# Section\n')
    leaf = write_text_fixture(root / 'guides' / 'section' / 'part.md', '# Part\n\nx\n')
    assert rebalance_docs._has_parent_aggregate(leaf, root)  # noqa: SLF001


def test_collect_findings_skips_merge_when_parent_aggregate_exists(tmp_path: Path) -> None:
    root = tmp_path
    write_text_fixture(root / 'guides' / 'section.md', '# Section\n')
    leaf = write_text_fixture(root / 'guides' / 'section' / 'part.md', '# Part\n\nx\n')

    findings = _collect(root, leaf)
    assert findings == []


def test_collect_findings_reports_merge_without_parent_aggregate(tmp_path: Path) -> None:
    root = tmp_path
    leaf = write_text_fixture(root / 'guides' / 'section' / 'part.md', '# Part\n\nx\n')

    findings = _collect(root, leaf)
    assert len(findings) == 1
    assert findings[0]['kind'] == 'merge_candidate'


def test_collect_findings_respects_exclude_glob(tmp_path: Path) -> None:
    root = tmp_path
    leaf = write_text_fixture(root / 'REGISTRY.md', '# Registry\n\nx\n')

    findings = _collect(root, leaf, exclude_glob=['REGISTRY.md'])
    assert findings == []


def test_collect_findings_reports_directory_policy_violations(tmp_path: Path) -> None:
    root = tmp_path
    deep = write_text_fixture(root / 'guides' / 'a' / 'b' / 'c' / 'deep.md', '# Deep\n')
    flat_docs = [
        write_text_fixture(root / 'flat' / f'item-{index}.md', '# Item\n') for index in range(3)
    ]
    fanout_docs = [
        write_text_fixture(root / 'hub' / 'alpha' / 'item.md', '# Alpha\n'),
        write_text_fixture(root / 'hub' / 'beta' / 'item.md', '# Beta\n'),
    ]

    findings = rebalance_docs._collect_findings(  # noqa: SLF001
        [deep, *flat_docs, *fanout_docs],
        root=root,
        min_lines=0,
        min_chars=0,
        max_merge_headings=2,
        max_lines=500,
        max_depth=6,
        max_directory_depth=2,
        max_flat_files=2,
        max_flat_subdirs=1,
        exclude_glob=[],
    )

    assert any(item['kind'] == 'directory_depth_violation' for item in findings)
    assert any(item['kind'] == 'flat_directory_violation' for item in findings)
    assert any(item['kind'] == 'fanout_violation' for item in findings)


def test_collect_findings_excludes_generated_from_directory_profiles(tmp_path: Path) -> None:
    root = tmp_path
    docs = [
        write_text_fixture(root / '_generated' / f'item-{index}.md', '# Generated\n')
        for index in range(3)
    ]

    findings = rebalance_docs._collect_findings(  # noqa: SLF001
        docs,
        root=root,
        min_lines=0,
        min_chars=0,
        max_merge_headings=2,
        max_lines=500,
        max_depth=6,
        max_directory_depth=1,
        max_flat_files=1,
        max_flat_subdirs=0,
        exclude_glob=['_generated/**'],
    )

    assert findings == []


def test_apply_dispositions_moves_matching_findings_to_exceptions() -> None:
    findings = [
        {
            'kind': 'split_candidate',
            'path': 'guides/reference/glossary.md',
            'reason': 'above max_lines threshold',
        },
        {
            'kind': 'split_candidate',
            'path': 'guides/usage/basic-usage.md',
            'reason': 'above max_lines threshold',
        },
    ]
    dispositions = [
        {
            'kind': 'split_candidate',
            'path_glob': 'guides/reference/*.md',
            'disposition': 'reference-owner-retained',
            'owner': 'docs/guides/reference/README.md',
            'reason': 'Reference README owns navigation.',
        }
    ]

    actionable, justified = rebalance_docs._apply_dispositions(findings, dispositions)  # noqa: SLF001

    assert actionable == [findings[1]]
    assert justified == [
        {
            **findings[0],
            'disposition': 'reference-owner-retained',
            'owner': 'docs/guides/reference/README.md',
            'disposition_reason': 'Reference README owns navigation.',
        }
    ]


def test_load_rebalance_config_reads_section(tmp_path: Path) -> None:
    config = write_text_fixture(
        tmp_path / 'rebalance.toml',
        """[rebalance]
exclude_glob = ["_generated/**"]

[[rebalance.dispositions]]
kind = "split_candidate"
path_glob = "guides/reference/*.md"
disposition = "reference-owner-retained"
""",
    )

    loaded = rebalance_docs._load_rebalance_config(  # noqa: SLF001
        tmp_path,
        config_path=str(config),
        config_section='rebalance',
    )

    assert loaded['exclude_glob'] == ['_generated/**']
    assert rebalance_docs._config_dispositions(loaded) == [  # noqa: SLF001
        {
            'kind': 'split_candidate',
            'path_glob': 'guides/reference/*.md',
            'disposition': 'reference-owner-retained',
        }
    ]


def test_report_writers_use_shared_helpers(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    calls = {}
    json_path = tmp_path / 'var' / 'reports' / 'docos' / 'rebalance.json'
    markdown_path = tmp_path / 'var' / 'reports' / 'docos' / 'rebalance.md'
    payload = {
        'generated_at': '2026-04-19T00:00:00Z',
        'scan_root': 'docs',
        'summary': {
            'total_docs': 1,
            'raw_findings': 1,
            'findings': 0,
            'justified_exceptions': 1,
            'merge_candidates': 0,
            'split_candidates': 0,
            'depth_violations': 0,
            'directory_depth_violations': 0,
            'flat_directory_violations': 0,
            'fanout_violations': 0,
        },
        'findings': [],
        'justified_exceptions': [
            {
                'kind': 'split_candidate',
                'path': 'guides/reference/glossary.md',
                'disposition': 'reference-owner-retained',
                'disposition_reason': 'Reference README owns navigation.',
            }
        ],
    }

    def _fake_write_json_mapping_path(target: object, data: object, **kwargs: object) -> object:  # noqa: ANN001
        calls['json'] = (target, data, dict(kwargs))
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text('{"summary": {"findings": 0}}\n', encoding='utf-8')
        return target

    def _fake_write_text_path(target: object, content: object, **kwargs: object) -> object:  # noqa: ANN001
        calls['markdown'] = (target, content, dict(kwargs))
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding='utf-8')
        return target

    monkeypatch.setattr(rebalance_docs, 'write_json_mapping_path', _fake_write_json_mapping_path)
    monkeypatch.setattr(rebalance_docs, 'write_text_path', _fake_write_text_path)

    rebalance_docs._write_json(json_path, payload)  # noqa: SLF001
    rebalance_docs._write_markdown(markdown_path, payload)  # noqa: SLF001

    assert calls['json'] == (
        json_path,
        payload,
        {'indent': 2, 'sort_keys': True, 'encoding': 'utf-8'},
    )
    assert calls['markdown'] == (
        markdown_path,
        '# DocOS Rebalance Report\n\n- Generated At: 2026-04-19T00:00:00Z\n- Scan Root: docs\n- Total Docs: 1\n- Raw Findings: 1\n- Findings: 0\n- Justified Exceptions: 1\n- Merge Candidates: 0\n- Split Candidates: 0\n- Depth Violations: 0\n- Directory Depth Violations: 0\n- Flat Directory Violations: 0\n- Fanout Violations: 0\n\n## Findings\n\nNo findings.\n\n## Justified Exceptions\n\n- `split_candidate` guides/reference/glossary.md -> `reference-owner-retained`: Reference README owns navigation.\n',
        {'encoding': 'utf-8', 'newline': '\n'},
    )
