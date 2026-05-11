"""Tests for the archive-candidate queue governance runtime."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.repo.docs.governance.archive_candidate_queue as module
from di_effect_tooling.repo.artifact_defaults import DOCS_ARTIFACTS
from tests._factories import capture_run_local_prepared_command
from tests._factories import write_text_fixture
from tests._json import load_json_mapping_file
from tests._namespace import TestNamespace
from tests._namespace import command_result
from tests.unit.di_effect_tooling.support.command_kernel import assert_main_delegates_to_run_app

# ============================================================================
# Private Helpers
# ============================================================================


def _args(**overrides: object) -> object:
    payload = {
        'run_gates': module.DEFAULTS.run_gates,
        'continue_on_failure': module.DEFAULTS.continue_on_failure,
        'report_json': module.DEFAULTS.report_json,
    }
    payload.update(overrides)
    return TestNamespace(**payload)


def _seed_required_files(tmp_path: Path) -> None:
    write_text_fixture(
        tmp_path / module.QUEUE_DOC,
        '\n'.join(
            [
                '# queue',
                '## 2. Queue Scope',
                '## 3. Execution Batch Template',
                '## 5. Evidence and Rollback',
            ]
        ),
    )
    write_text_fixture(
        tmp_path / module.PLANNING_INDEX_PATH,
        '\n'.join(
            [
                '# planning index',
                '## Current Authority Mapping (Wave-2)',
                *(Path(path).name for path, _archive_expected in module.TOPIC_FILES),
            ]
        ),
    )
    for path, archive_expected in module.TOPIC_FILES:
        write_text_fixture(
            tmp_path / path,
            '\n'.join(
                [
                    '# topic',
                    '- **Current Authority**: x',
                    f'- **Archive Candidate**: {archive_expected}',
                    '## Archive Candidate Exit Conditions',
                ]
            ),
        )


# ============================================================================
# Tests
# ============================================================================


def test_check_file_tokens_reports_missing_file(tmp_path: Path) -> None:
    target = tmp_path / 'missing.md'

    result = module._check_file_tokens(  # noqa: SLF001
        label='missing',
        path=target,
        required_tokens=['a', 'b'],
    )

    assert result['ok'] is False
    assert result['error'] == 'file_missing'
    assert result['missing_tokens'] == ['a', 'b']


def test_default_report_json_uses_governed_docs_artifact_path() -> None:
    assert (
        DOCS_ARTIFACTS.planning_archive_candidate_queue_dry_run_json == module.DEFAULT_REPORT_JSON
    )
    assert (
        module.DEFAULTS.report_json == DOCS_ARTIFACTS.planning_archive_candidate_queue_dry_run_json
    )


def test_run_writes_pass_report_without_gates(tmp_path: Path) -> None:
    _seed_required_files(tmp_path)
    emitted = []

    exit_code = module.run(
        _args(
            run_gates=False,
            report_json='var/artifacts/docs/planning_archive_candidate_queue_dry_run.test.json',
        ),
        root=tmp_path,
        emit=emitted.append,
    )
    report_path = tmp_path / 'var/artifacts/docs/planning_archive_candidate_queue_dry_run.test.json'
    payload = load_json_mapping_file(report_path)

    assert exit_code == 0
    assert isinstance(payload['generated_at'], str)
    assert payload['summary']['status'] == 'pass'
    assert payload['summary']['checks'] == 6
    assert payload['summary']['failures'] == 0
    assert payload['checks'][0]['label'] == 'queue playbook'
    assert emitted == [
        f'planning archive-candidate queue dry-run: status=pass failures=0 report={report_path}'
    ]


def test_run_blocks_when_topic_metadata_missing(tmp_path: Path) -> None:
    _seed_required_files(tmp_path)
    broken_file = tmp_path / module.TOPIC_FILES[0][0]
    broken_file.write_text('# broken\n', encoding='utf-8')

    exit_code = module.run(
        _args(
            run_gates=False,
            report_json='var/artifacts/docs/planning_archive_candidate_queue_dry_run.blocked.json',
        ),
        root=tmp_path,
        emit=lambda *_args, **_kwargs: None,
    )
    report_path = (
        tmp_path / 'var/artifacts/docs/planning_archive_candidate_queue_dry_run.blocked.json'
    )
    payload = load_json_mapping_file(report_path)

    assert exit_code == 1
    assert payload['summary']['status'] == 'blocked'
    assert payload['summary']['failures'] >= 1
    assert any(not bool(row.get('ok')) for row in payload['checks'])


def test_run_executes_shared_gate_commands(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    _seed_required_files(tmp_path)
    captured = []
    monkeypatch.setattr(
        module,
        'apply_pythonpath',
        lambda *, root: {'PYTHONPATH': 'repo-src', 'ROOT': root.as_posix()},
    )

    def _fake_run_command_check(
        *, label: object, command: object, cwd: object, env: object
    ) -> object:  # noqa: ANN001
        _ = cwd
        captured.append((label, list(command), dict(env)))
        return {'label': label, 'ok': True}

    monkeypatch.setattr(module, '_run_command_check', _fake_run_command_check)

    exit_code = module.run(
        _args(
            run_gates=True,
            report_json='var/artifacts/docs/planning_archive_candidate_queue_dry_run.gates.json',
        ),
        root=tmp_path,
        emit=lambda *_args, **_kwargs: None,
    )

    assert exit_code == 0
    assert captured == [
        (
            'doc checks fast',
            ['di-effect', 'docs', 'check', 'fast'],
            {'PYTHONPATH': 'repo-src', 'ROOT': tmp_path.as_posix()},
        ),
        (
            'policy fast changed-only',
            [
                'di-effect',
                'policy',
                'run',
                '--mode',
                'fast',
                '--working-tree-scope',
            ],
            {'PYTHONPATH': 'repo-src', 'ROOT': tmp_path.as_posix()},
        ),
    ]


def test_run_stops_after_first_failed_gate_when_fail_fast(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _seed_required_files(tmp_path)
    captured = []

    def _fake_run_command_check(
        *, label: object, command: object, cwd: object, env: object
    ) -> object:  # noqa: ANN001
        _ = (command, cwd, env)
        captured.append(label)
        return {'label': label, 'ok': False}

    monkeypatch.setattr(module, '_run_command_check', _fake_run_command_check)

    exit_code = module.run(
        _args(
            run_gates=True,
            continue_on_failure=False,
            report_json='var/artifacts/docs/planning_archive_candidate_queue_dry_run.fail-fast.json',
        ),
        root=tmp_path,
        emit=lambda *_args, **_kwargs: None,
    )

    assert exit_code == 1
    assert captured == ['doc checks fast']


def test_run_command_check_uses_canonical_command_runner(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    captured = {}

    def _fake_run_command(
        command: object,
        *,
        cwd: object,
        env: object,
        check: object,
        capture_output: object,
        encoding: object,
    ) -> object:  # noqa: ANN001
        captured['command'] = list(command)
        captured['cwd'] = cwd
        captured['env'] = dict(env)
        captured['check'] = check
        captured['capture_output'] = capture_output
        captured['encoding'] = encoding
        return command_result(returncode=3, stdout='stdout', stderr='stderr')

    monkeypatch.setattr(module, 'run_command', _fake_run_command)

    row = module._run_command_check(  # noqa: SLF001
        label='demo gate',
        command=['demo', '--flag'],
        cwd=tmp_path,
        env={'A': '1'},
    )

    assert row['label'] == 'demo gate'
    assert row['exit_code'] == 3
    assert row['command'] == ['demo', '--flag']
    assert row['stderr_tail'] == 'stderr'
    assert captured == {
        'command': ['demo', '--flag'],
        'cwd': tmp_path,
        'env': {'A': '1'},
        'check': False,
        'capture_output': True,
        'encoding': 'utf-8',
    }


def test_command_dispatches_to_runtime(monkeypatch: pytest.MonkeyPatch) -> None:
    captured = {}

    monkeypatch.setattr(
        module,
        'run_local_prepared_command',
        capture_run_local_prepared_command(captured),
    )

    code = module.command(
        ctx=TestNamespace(args=[]),
        run_gates=True,
        continue_on_failure=True,
        report_json='var/artifacts/planning/archive_queue.json',
        config_path='config.toml',
        config_section='tools.run',
        log_json=True,
    )

    assert code == 17
    assert captured['command_locals']['run_gates'] is True
    assert captured['command_locals']['continue_on_failure'] is True
    assert captured['command_locals']['report_json'] == 'var/artifacts/planning/archive_queue.json'
    assert captured['kwargs']['runner'] is module.run
    assert captured['kwargs']['script_path'] == Path(module.__file__).resolve()


def test_main_delegates_to_run_app(monkeypatch: pytest.MonkeyPatch) -> None:
    assert_main_delegates_to_run_app(monkeypatch, module)
