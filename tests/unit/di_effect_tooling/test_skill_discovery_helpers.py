"""Tests for skill-discovery helper modules."""

# ============================================================================
# Imports
# ============================================================================

import os
from datetime import datetime
from datetime import timedelta
from datetime import timezone

import pytest

from di_effect_tooling.repo.skill_discovery.catalog import parse_skill_frontmatter
from di_effect_tooling.repo.skill_discovery.health import load_assumptions
from di_effect_tooling.repo.skill_discovery.health import summarize_input_health
from di_effect_tooling.repo.skill_discovery.quality import extract_coverage_hotspots
from tests._json import write_json_document_file

# ============================================================================
# Tests
# ============================================================================


def test_parse_frontmatter_supports_yaml_folded_scalars(tmp_path):
    skill_md = tmp_path / 'SKILL.md'
    skill_md.write_text(
        '\n'.join(
            [
                '---',
                'name: demo-skill',
                'description: >-',
                '  first line',
                '  second line',
                '---',
                '',
                '# Demo',
            ]
        )
        + '\n',
        encoding='utf-8',
    )

    frontmatter = parse_skill_frontmatter(skill_md)

    assert frontmatter['name'] == 'demo-skill'
    assert frontmatter['description'] == 'first line second line'


def test_parse_frontmatter_rejects_utf8_bom(tmp_path):
    skill_md = tmp_path / 'SKILL.md'
    skill_md.write_bytes(
        '\n'.join(
            [
                '\ufeff---',
                'name: demo-skill',
                'description: demo',
                '---',
            ]
        ).encode('utf-8')
    )

    with pytest.raises(UnicodeDecodeError, match='UTF-8 BOM'):
        parse_skill_frontmatter(skill_md)


def test_load_assumptions_filters_by_mtime_cutoff(tmp_path):
    evidence_root = tmp_path / 'var' / 'evidence'
    old_path = evidence_root / 'run-old' / 'assumptions.json'
    old_path.parent.mkdir(parents=True, exist_ok=True)
    write_json_document_file(old_path, [{'context': 'old-signal'}], indent=None, ensure_ascii=True)

    new_path = evidence_root / 'run-new' / 'assumptions.json'
    new_path.parent.mkdir(parents=True, exist_ok=True)
    write_json_document_file(new_path, [{'context': 'new-signal'}], indent=None, ensure_ascii=True)

    now = datetime.now(timezone.utc)
    old_ts = (now - timedelta(days=10)).timestamp()
    new_ts = (now - timedelta(hours=1)).timestamp()
    os.utime(old_path, (old_ts, old_ts))
    os.utime(new_path, (new_ts, new_ts))

    rows = load_assumptions(evidence_root, cutoff=now - timedelta(days=1))

    assert rows == [{'context': 'new-signal'}]


def test_load_assumptions_prefers_embedded_timestamp_over_file_mtime(tmp_path):
    evidence_root = tmp_path / 'var' / 'evidence'
    path = evidence_root / 'run-1' / 'assumptions.json'
    path.parent.mkdir(parents=True, exist_ok=True)
    write_json_document_file(
        path,
        [
            {
                'context': 'recent-by-timestamp',
                'timestamp': '2099-01-01T00:00:00Z',
            }
        ],
        indent=None,
        ensure_ascii=True,
    )

    old_ts = (datetime.now(timezone.utc) - timedelta(days=30)).timestamp()
    os.utime(path, (old_ts, old_ts))

    rows = load_assumptions(
        evidence_root,
        cutoff=datetime(2098, 1, 1, tzinfo=timezone.utc),
    )

    assert rows == [{'context': 'recent-by-timestamp', 'timestamp': '2099-01-01T00:00:00Z'}]


def test_load_assumptions_filters_each_record_by_id_timestamp(tmp_path):
    evidence_root = tmp_path / 'var' / 'evidence'
    path = evidence_root / 'run-1' / 'assumptions.json'
    path.parent.mkdir(parents=True, exist_ok=True)
    write_json_document_file(
        path,
        [
            {
                'id': '2098-01-01T00:00:00Z-auto-1',
                'context': 'old-by-id',
            },
            {
                'id': '2099-01-01T00:00:00Z-auto-2',
                'context': 'new-by-id',
            },
        ],
        indent=None,
        ensure_ascii=True,
    )

    fresh_ts = datetime.now(timezone.utc).timestamp()
    os.utime(path, (fresh_ts, fresh_ts))

    rows = load_assumptions(
        evidence_root,
        cutoff=datetime(2098, 6, 1, tzinfo=timezone.utc),
    )

    assert rows == [{'id': '2099-01-01T00:00:00Z-auto-2', 'context': 'new-by-id'}]


def test_extract_coverage_hotspots_reads_missed_lines(tmp_path):
    coverage_xml = tmp_path / 'coverage.xml'
    coverage_xml.write_text(
        '\n'.join(
            [
                '<coverage line-rate="0.80">',
                '  <packages>',
                '    <package name="pkg">',
                '      <classes>',
                '        <class filename="packages/a.py">',
                '          <lines>',
                '            <line number="1" hits="1"/>',
                '            <line number="2" hits="0"/>',
                '            <line number="3" hits="0"/>',
                '          </lines>',
                '        </class>',
                '      </classes>',
                '    </package>',
                '  </packages>',
                '</coverage>',
            ]
        ),
        encoding='utf-8',
    )

    ratio, hotspots = extract_coverage_hotspots(coverage_xml)

    assert ratio == 0.8
    assert hotspots == [{'file': 'packages/a.py', 'missed_lines': 2}]


def test_summarize_input_health_downgrades_empty_assumptions_root_to_advisory():
    summary = summarize_input_health(
        {
            'chronicle': {'status': 'recent'},
            'assumptions_root': {'status': 'empty'},
            'tests_summary': {'status': 'recent'},
            'coverage_xml': {'status': 'recent'},
            'sync_task_report': {'status': 'recent'},
        }
    )

    assert summary['inputs_status'] == 'healthy'
    assert summary['degraded_inputs'] == ['assumptions_root']
    assert summary['warning_inputs'] == []
    assert summary['advisory_inputs'] == ['assumptions_root']


def test_summarize_input_health_keeps_missing_assumptions_root_as_warning():
    summary = summarize_input_health(
        {
            'chronicle': {'status': 'recent'},
            'assumptions_root': {'status': 'missing'},
            'tests_summary': {'status': 'recent'},
            'coverage_xml': {'status': 'recent'},
            'sync_task_report': {'status': 'recent'},
        }
    )

    assert summary['inputs_status'] == 'warning'
    assert summary['degraded_inputs'] == ['assumptions_root']
    assert summary['warning_inputs'] == ['assumptions_root']
    assert summary['advisory_inputs'] == []
