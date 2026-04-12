"""Tests for scripts.run.run_planning_archive_candidate_queue_dry_run."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace

from scripts.run import run_planning_archive_candidate_queue_dry_run as module
from tests._json import load_json_mapping_file

# ============================================================================
# Helpers
# ============================================================================


def _write(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding='utf-8')


def _seed_required_files(tmp_path: Path) -> None:
    _write(
        tmp_path / module.QUEUE_DOC,
        '\n'.join(
            [
                '# queue',
                '## 2. 队列范围',
                '## 3. 执行批次模板',
                '## 5. Evidence 与回滚',
            ]
        ),
    )
    _write(
        tmp_path / module.PLANNING_INDEX_PATH,
        '\n'.join(
            [
                '# planning index',
                '## Current Authority Mapping (Wave-2)',
                '04-enterprise-agentic-full-picture-blueprint.md',
                '07-enterprise-agentic-master-execution-plan.md',
                '10-authority-lock-gitlab-single-master-plan.md',
                '13-information-architecture-canonicalization-plan.md',
            ]
        ),
    )
    for row in module.TOPIC_FILES:
        _write(
            tmp_path / str(row['path']),
            '\n'.join(
                [
                    '# topic',
                    '- **Current Authority**: x',
                    '- **Archive Candidate**: {0}'.format(row['archive_expected']),
                    '## Archive Candidate Exit Conditions',
                ]
            ),
        )


# ============================================================================
# Tests
# ============================================================================


def test_check_file_tokens_reports_missing_file(tmp_path):
    target = tmp_path / 'missing.md'
    result = module._check_file_tokens(  # noqa: SLF001
        label='missing',
        path=target,
        required_tokens=['a', 'b'],
    )
    assert result['ok'] is False
    assert result['error'] == 'file_missing'
    assert result['missing_tokens'] == ['a', 'b']


def test_run_writes_pass_report_without_gates(tmp_path, monkeypatch):
    _seed_required_files(tmp_path)
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    args = SimpleNamespace(
        run_gates=False,
        continue_on_failure=True,
        report_json='var/artifacts/docs/planning_archive_candidate_queue_dry_run.test.json',
    )

    exit_code = module._run(args)  # noqa: SLF001
    report_path = tmp_path / Path(args.report_json)
    payload = load_json_mapping_file(report_path)

    assert exit_code == 0
    assert payload['summary']['status'] == 'pass'
    assert payload['summary']['failures'] == 0


def test_run_blocks_when_topic_metadata_missing(tmp_path, monkeypatch):
    _seed_required_files(tmp_path)
    broken_file = tmp_path / str(module.TOPIC_FILES[0]['path'])
    broken_file.write_text('# broken\n', encoding='utf-8')
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    args = SimpleNamespace(
        run_gates=False,
        continue_on_failure=True,
        report_json='var/artifacts/docs/planning_archive_candidate_queue_dry_run.blocked.json',
    )

    exit_code = module._run(args)  # noqa: SLF001
    report_path = tmp_path / Path(args.report_json)
    payload = load_json_mapping_file(report_path)

    assert exit_code == 1
    assert payload['summary']['status'] == 'blocked'
    assert payload['summary']['failures'] >= 1
