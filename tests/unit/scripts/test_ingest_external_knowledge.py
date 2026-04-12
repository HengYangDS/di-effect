"""Tests for scripts.maintenance.ingest_external_knowledge."""

# ============================================================================
# Imports
# ============================================================================

import sqlite3
from pathlib import Path
from types import SimpleNamespace

from scripts.maintenance import ingest_external_knowledge as ingest
from tests._json import load_json_mapping_file
from tests._toml import write_toml_mapping_text_file

# ============================================================================
# Tests
# ============================================================================


def test_is_allowlisted_matches_exact_and_suffix():
    allowlist = ['docs.python.org', 'example.com']
    assert ingest._is_allowlisted('docs.python.org', allowlist)  # noqa: SLF001
    assert ingest._is_allowlisted('sub.example.com', allowlist)  # noqa: SLF001
    assert not ingest._is_allowlisted('evil.org', allowlist)  # noqa: SLF001


def test_ingest_one_skips_non_allowlisted(tmp_path: Path):
    record = ingest._ingest_one(  # noqa: SLF001
        url='https://unknown.test/path',
        allowlist=['docs.python.org'],
        output_dir=tmp_path,
        timeout_seconds=1,
    )
    assert record['status'] == 'skipped'
    assert record['reason'] == 'host_not_allowlisted'


def test_run_writes_report_and_memory(monkeypatch, tmp_path: Path):
    config = tmp_path / '.config' / 'tooling' / 'automation' / 'learning.toml'
    config.parent.mkdir(parents=True, exist_ok=True)
    write_toml_mapping_text_file(
        config,
        '\n'.join(
            [
                '[learning]',
                'allowlist = ["docs.python.org"]',
                'sources = ["https://docs.python.org/3/"]',
            ]
        )
        + '\n',
    )
    monkeypatch.setattr(
        ingest,
        '_fetch_url',
        lambda _url, timeout_seconds=10: '<html><title>Doc</title><body>Hello</body></html>',
    )
    monkeypatch.setattr(ingest, 'repo_root', lambda: tmp_path)
    args = SimpleNamespace(
        sources_path='.config/tooling/automation/learning.toml',
        allowlist_path='.config/tooling/automation/learning.toml',
        output_dir='var/artifacts/learning/snapshots',
        report_path='var/artifacts/learning/ingest_report.json',
        events_path='var/artifacts/learning/ingest_events.jsonl',
        memory_db_path='var/tools/autonomy/memory/learning_memory.sqlite',
        max_sources=5,
        timeout_seconds=5,
    )
    code = ingest._run(args)  # noqa: SLF001
    assert code == 0
    report_path = tmp_path / 'var' / 'artifacts' / 'learning' / 'ingest_report.json'
    report = load_json_mapping_file(report_path)
    assert report['ok'] == 1
    db_path = tmp_path / 'var' / 'tools' / 'autonomy' / 'memory' / 'learning_memory.sqlite'
    with sqlite3.connect(db_path) as conn:
        count = conn.execute('SELECT COUNT(*) FROM learning_memory').fetchone()[0]
    assert count == 1
