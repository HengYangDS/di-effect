"""Tests for strict Ruff audit command and cache behavior."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.docs.quality.strict.cache as strict_audit_cache
import di_effect_tooling.docs.quality.strict.cli.audits as strict_audits
import di_effect_tooling.docs.quality.strict.modes.ruff as strict_ruff
from di_effect_stdlib.config.loaders.formats.json.write import write_json_document
from tests._json import load_json_mapping_file
from tests._namespace import TestNamespace
from tests._toml import write_toml_mapping_text_file

# ============================================================================
# Tests
# ============================================================================


def test_strict_ruff_command_allows_report_path_override(tmp_path: Path) -> None:
    command = strict_audits._build_mode_command_for_files(  # noqa: SLF001
        'ruff',
        args=TestNamespace(
            ruff_config='ruff.toml',
            ruff_output_file='var/reports/quality/custom-ruff.json',
        ),
        root=tmp_path,
        files=('packages/demo.py',),
    )

    assert command == [
        'di-effect',
        'repo',
        'check',
        'quality',
        'ruff',
        'check',
        '--ruff-config',
        'ruff.toml',
        '--force-exclude',
        '--output-format',
        'json',
        '--output-file',
        'var/reports/quality/custom-ruff.json',
        'packages/demo.py',
    ]


def test_ruff_advisory_command_uses_rule_selectors_and_report_path(tmp_path: Path) -> None:
    command = strict_audits._build_mode_command_for_files(  # noqa: SLF001
        'ruff-advisory',
        args=TestNamespace(
            ruff_config='ruff.toml',
            ruff_advisory_rules='FBT001,slf001, PERF401',
            ruff_advisory_output_file='var/reports/quality/custom-advisory.json',
        ),
        root=tmp_path,
        files=('packages/demo.py',),
    )

    assert command == [
        'di-effect',
        'repo',
        'check',
        'quality',
        'ruff',
        'check',
        '--ruff-config',
        'ruff.toml',
        '--force-exclude',
        '--extend-select',
        'FBT001,SLF001,PERF401',
        '--exit-zero',
        '--output-format',
        'json',
        '--output-file',
        'var/reports/quality/custom-advisory.json',
        'packages/demo.py',
    ]


def test_ruff_ignored_advisory_command_clears_ignored_selectors(tmp_path: Path) -> None:
    command = strict_audits._build_mode_command_for_files(  # noqa: SLF001
        'ruff-ignored-advisory',
        args=TestNamespace(
            ruff_config='ruff.toml',
            ruff_ignored_advisory_rules='E501,try003, EM101',
            ruff_ignored_advisory_output_file='var/reports/quality/custom-ignored.json',
        ),
        root=tmp_path,
        files=('packages/demo.py',),
    )

    assert command == [
        'di-effect',
        'repo',
        'check',
        'quality',
        'ruff',
        'check',
        '--ruff-config',
        'ruff.toml',
        '--force-exclude',
        '--ruff-config-override',
        'lint.ignore = []',
        '--select',
        'E501,TRY003,EM101',
        '--exit-zero',
        '--output-format',
        'json',
        '--output-file',
        'var/reports/quality/custom-ignored.json',
        'packages/demo.py',
    ]


def test_strict_audit_fingerprint_changes_when_ruff_report_path_changes(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    (tmp_path / 'packages').mkdir()
    write_toml_mapping_text_file(tmp_path / 'pyproject.toml', '[project]\nname = "demo"\n')
    write_toml_mapping_text_file(tmp_path / 'ruff.toml', 'target-version = "py312"\n')
    (tmp_path / 'packages' / 'demo.py').write_text('VALUE = 1\n', encoding='utf-8')
    monkeypatch.setattr(strict_audit_cache, '_ENV_FINGERPRINT_SOURCES', ('pyproject.toml',))
    monkeypatch.setattr(strict_audit_cache, 'QUALITY_STRICT_RUFF_SCOPE', ('packages',))
    monkeypatch.setattr(strict_audit_cache, '_tool_tokens', lambda _modes: ('tool:ruff:fixed',))

    first = strict_audit_cache.compute_fingerprint(
        tmp_path,
        modes=['ruff'],
        ruff_config='ruff.toml',
        ruff_output_file='var/reports/quality/strict-ruff.json',
    )
    second = strict_audit_cache.compute_fingerprint(
        tmp_path,
        modes=['ruff'],
        ruff_config='ruff.toml',
        ruff_output_file='var/reports/quality/custom-ruff.json',
    )

    assert first != second


def test_strict_audit_fingerprint_changes_when_ruff_advisory_rules_change(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    _write_ruff_fingerprint_fixture(tmp_path, monkeypatch)

    first = strict_audit_cache.compute_fingerprint(
        tmp_path,
        modes=['ruff-advisory'],
        ruff_config='ruff.toml',
        ruff_advisory=_ruff_advisory_cache_inputs(rules=('FBT001', 'SLF001')),
    )
    second = strict_audit_cache.compute_fingerprint(
        tmp_path,
        modes=['ruff-advisory'],
        ruff_config='ruff.toml',
        ruff_advisory=_ruff_advisory_cache_inputs(rules=('FBT001', 'PERF401')),
    )

    assert first != second


def test_strict_audit_fingerprint_changes_when_ruff_advisory_report_path_changes(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    _write_ruff_fingerprint_fixture(tmp_path, monkeypatch)

    first = strict_audit_cache.compute_fingerprint(
        tmp_path,
        modes=['ruff-advisory'],
        ruff_config='ruff.toml',
        ruff_advisory=_ruff_advisory_cache_inputs(rules=('FBT001', 'SLF001')),
    )
    second = strict_audit_cache.compute_fingerprint(
        tmp_path,
        modes=['ruff-advisory'],
        ruff_config='ruff.toml',
        ruff_advisory=_ruff_advisory_cache_inputs(
            rules=('FBT001', 'SLF001'),
            output_file='var/reports/quality/custom-advisory.json',
        ),
    )

    assert first != second


def test_strict_audit_fingerprint_changes_when_ruff_advisory_summary_report_path_changes(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    _write_ruff_fingerprint_fixture(tmp_path, monkeypatch)

    first = strict_audit_cache.compute_fingerprint(
        tmp_path,
        modes=['ruff-advisory'],
        ruff_config='ruff.toml',
        ruff_advisory=_ruff_advisory_cache_inputs(rules=('FBT001', 'SLF001')),
    )
    second = strict_audit_cache.compute_fingerprint(
        tmp_path,
        modes=['ruff-advisory'],
        ruff_config='ruff.toml',
        ruff_advisory=_ruff_advisory_cache_inputs(
            rules=('FBT001', 'SLF001'),
            summary_output_file='var/reports/quality/custom-advisory-summary.json',
        ),
    )

    assert first != second


def test_strict_audit_fingerprint_changes_when_ruff_advisory_budget_changes(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    _write_ruff_fingerprint_fixture(tmp_path, monkeypatch)
    monkeypatch.setattr(strict_audit_cache, 'QUALITY_STRICT_RUFF_ADVISORY_BUDGET_TOTAL', 3)
    monkeypatch.setattr(
        strict_audit_cache,
        'QUALITY_STRICT_RUFF_ADVISORY_BUDGET_BY_RULE',
        (('FBT001', 1), ('SLF001', 2)),
    )
    monkeypatch.setattr(
        strict_audit_cache,
        'QUALITY_STRICT_RUFF_ADVISORY_BUDGET_BY_PATH_ROOT',
        (('packages/demo', 3),),
    )

    first = strict_audit_cache.compute_fingerprint(
        tmp_path,
        modes=['ruff-advisory'],
        ruff_config='ruff.toml',
        ruff_advisory=_ruff_advisory_cache_inputs(rules=('FBT001', 'SLF001')),
    )
    monkeypatch.setattr(strict_audit_cache, 'QUALITY_STRICT_RUFF_ADVISORY_BUDGET_TOTAL', 2)
    monkeypatch.setattr(
        strict_audit_cache,
        'QUALITY_STRICT_RUFF_ADVISORY_BUDGET_BY_RULE',
        (('FBT001', 1), ('SLF001', 1)),
    )
    monkeypatch.setattr(
        strict_audit_cache,
        'QUALITY_STRICT_RUFF_ADVISORY_BUDGET_BY_PATH_ROOT',
        (('packages/demo', 2),),
    )
    second = strict_audit_cache.compute_fingerprint(
        tmp_path,
        modes=['ruff-advisory'],
        ruff_config='ruff.toml',
        ruff_advisory=_ruff_advisory_cache_inputs(rules=('FBT001', 'SLF001')),
    )

    assert first != second


def test_strict_audit_fingerprint_changes_when_ruff_ignored_advisory_rules_change(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    _write_ruff_fingerprint_fixture(tmp_path, monkeypatch)

    first = strict_audit_cache.compute_fingerprint(
        tmp_path,
        modes=['ruff-ignored-advisory'],
        ruff_config='ruff.toml',
        ruff_ignored_advisory=_ruff_ignored_advisory_cache_inputs(
            rules=('E501', 'TRY003'),
        ),
    )
    second = strict_audit_cache.compute_fingerprint(
        tmp_path,
        modes=['ruff-ignored-advisory'],
        ruff_config='ruff.toml',
        ruff_ignored_advisory=_ruff_ignored_advisory_cache_inputs(rules=('E501', 'EM101')),
    )

    assert first != second


def test_strict_audit_fingerprint_changes_when_ruff_ignored_advisory_budget_changes(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    _write_ruff_fingerprint_fixture(tmp_path, monkeypatch)
    monkeypatch.setattr(
        strict_audit_cache,
        'QUALITY_STRICT_RUFF_IGNORED_ADVISORY_BUDGET_TOTAL',
        3,
    )
    monkeypatch.setattr(
        strict_audit_cache,
        'QUALITY_STRICT_RUFF_IGNORED_ADVISORY_BUDGET_BY_RULE',
        (('E501', 1), ('TRY003', 2)),
    )
    monkeypatch.setattr(
        strict_audit_cache,
        'QUALITY_STRICT_RUFF_IGNORED_ADVISORY_BUDGET_BY_PATH_ROOT',
        (('packages/demo', 3),),
    )

    first = strict_audit_cache.compute_fingerprint(
        tmp_path,
        modes=['ruff-ignored-advisory'],
        ruff_config='ruff.toml',
        ruff_ignored_advisory=_ruff_ignored_advisory_cache_inputs(
            rules=('E501', 'TRY003'),
        ),
    )
    monkeypatch.setattr(
        strict_audit_cache,
        'QUALITY_STRICT_RUFF_IGNORED_ADVISORY_BUDGET_TOTAL',
        2,
    )
    monkeypatch.setattr(
        strict_audit_cache,
        'QUALITY_STRICT_RUFF_IGNORED_ADVISORY_BUDGET_BY_RULE',
        (('E501', 1), ('TRY003', 1)),
    )
    monkeypatch.setattr(
        strict_audit_cache,
        'QUALITY_STRICT_RUFF_IGNORED_ADVISORY_BUDGET_BY_PATH_ROOT',
        (('packages/demo', 2),),
    )
    second = strict_audit_cache.compute_fingerprint(
        tmp_path,
        modes=['ruff-ignored-advisory'],
        ruff_config='ruff.toml',
        ruff_ignored_advisory=_ruff_ignored_advisory_cache_inputs(
            rules=('E501', 'TRY003'),
        ),
    )

    assert first != second


def test_run_strict_audits_reruns_ruff_when_cached_report_is_missing(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    cache_path = tmp_path / 'strict_audits.json'
    cache_key = strict_audit_cache.cache_key(['ruff'])
    write_json_document(
        cache_path,
        {
            'version': strict_audit_cache.CACHE_VERSION,
            'entries': {cache_key: {'fingerprint': 'fresh'}},
        },
        indent=2,
        sort_keys=True,
        encoding='utf-8',
        ensure_parent=True,
    )
    monkeypatch.setattr(
        strict_audit_cache, 'compute_fingerprint', lambda *_args, **_kwargs: 'fresh'
    )
    calls = []

    def _run_mode(mode: str, *, args: object, root: Path) -> object:
        calls.append((mode, root, args))
        return 0, [mode]

    monkeypatch.setattr(strict_audits, '_run_mode', _run_mode)

    result = strict_audits.run_strict_audits(
        TestNamespace(
            mode=['ruff'],
            refresh_baselines=False,
            continue_on_failure=False,
            ruff_config='ruff.toml',
            ruff_output_file='var/reports/quality/missing-ruff.json',
            markdownlint_config='markdownlint.yaml',
            mdformat_config='mdformat.toml',
            vale_config='vale.ini',
            cache=True,
            cache_path=str(cache_path),
        ),
        root=tmp_path,
    )

    assert result == 0
    assert [mode for mode, _root, _args in calls] == ['ruff']


def test_run_strict_audits_reruns_ruff_advisory_when_cached_report_is_missing(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    cache_path = tmp_path / 'strict_audits.json'
    cache_key = strict_audit_cache.cache_key(['ruff-advisory'])
    write_json_document(
        cache_path,
        {
            'version': strict_audit_cache.CACHE_VERSION,
            'entries': {cache_key: {'fingerprint': 'fresh'}},
        },
        indent=2,
        sort_keys=True,
        encoding='utf-8',
        ensure_parent=True,
    )
    monkeypatch.setattr(
        strict_audit_cache, 'compute_fingerprint', lambda *_args, **_kwargs: 'fresh'
    )
    calls = []

    def _run_mode(mode: str, *, args: object, root: Path) -> object:
        calls.append((mode, root, args))
        return 0, [mode]

    monkeypatch.setattr(strict_audits, '_run_mode', _run_mode)

    result = strict_audits.run_strict_audits(
        TestNamespace(
            mode=['ruff-advisory'],
            refresh_baselines=False,
            continue_on_failure=False,
            ruff_config='ruff.toml',
            ruff_advisory_rules='FBT001',
            ruff_advisory_output_file='var/reports/quality/missing-advisory.json',
            markdownlint_config='markdownlint.yaml',
            mdformat_config='mdformat.toml',
            vale_config='vale.ini',
            cache=True,
            cache_path=str(cache_path),
        ),
        root=tmp_path,
    )

    assert result == 0
    assert [mode for mode, _root, _args in calls] == ['ruff-advisory']


def test_run_strict_audits_reruns_ruff_ignored_advisory_when_cached_report_is_missing(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    cache_path = tmp_path / 'strict_audits.json'
    cache_key = strict_audit_cache.cache_key(['ruff-ignored-advisory'])
    write_json_document(
        cache_path,
        {
            'version': strict_audit_cache.CACHE_VERSION,
            'entries': {cache_key: {'fingerprint': 'fresh'}},
        },
        indent=2,
        sort_keys=True,
        encoding='utf-8',
        ensure_parent=True,
    )
    monkeypatch.setattr(
        strict_audit_cache, 'compute_fingerprint', lambda *_args, **_kwargs: 'fresh'
    )
    calls = []

    def _run_mode(mode: str, *, args: object, root: Path) -> object:
        calls.append((mode, root, args))
        return 0, [mode]

    monkeypatch.setattr(strict_audits, '_run_mode', _run_mode)

    result = strict_audits.run_strict_audits(
        TestNamespace(
            mode=['ruff-ignored-advisory'],
            refresh_baselines=False,
            continue_on_failure=False,
            ruff_config='ruff.toml',
            ruff_ignored_advisory_rules='E501',
            ruff_ignored_advisory_output_file='var/reports/quality/missing-ignored.json',
            markdownlint_config='markdownlint.yaml',
            mdformat_config='mdformat.toml',
            vale_config='vale.ini',
            cache=True,
            cache_path=str(cache_path),
        ),
        root=tmp_path,
    )

    assert result == 0
    assert [mode for mode, _root, _args in calls] == ['ruff-ignored-advisory']


def test_run_strict_audits_accepts_ruff_advisory_findings(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    report_path = tmp_path / 'var/reports/quality/ruff-advisory.json'
    report_path.parent.mkdir(parents=True)
    write_json_document(
        report_path,
        [{'code': 'FBT001'}, {'code': 'SLF001'}],
        indent=2,
        sort_keys=True,
        encoding='utf-8',
    )
    monkeypatch.setattr(
        strict_audits,
        '_run_mode',
        lambda mode, *, args, root: (1, ['ruff-advisory']),
    )

    row = strict_audits._run_mode_row(  # noqa: SLF001
        'ruff-advisory',
        args=TestNamespace(
            ruff_advisory_output_file='var/reports/quality/ruff-advisory.json',
            ruff_advisory_summary_output_file=('var/reports/quality/ruff-advisory-summary.json'),
            ruff_advisory_budget_total=2,
            ruff_advisory_budget_by_rule=(('FBT001', 1), ('SLF001', 1)),
            ruff_advisory_budget_by_path_root=(('<unknown>', 2),),
        ),
        root=tmp_path,
    )

    assert row['exit_code'] == 0
    assert row['reason'] == 'advisory findings: 2'
    summary = load_json_mapping_file(tmp_path / 'var/reports/quality/ruff-advisory-summary.json')
    assert summary['total'] == 2
    assert summary['by_rule'] == [
        {'count': 1, 'rule': 'FBT001'},
        {'count': 1, 'rule': 'SLF001'},
    ]
    assert summary['budget']['status'] == 'ok'


def test_run_strict_audits_accepts_ruff_ignored_advisory_findings(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    report_path = tmp_path / 'var/reports/quality/ruff-ignored-advisory.json'
    write_json_document(
        report_path,
        [{'code': 'E501'}, {'code': 'TRY003'}],
        indent=2,
        sort_keys=True,
        encoding='utf-8',
        ensure_parent=True,
    )
    monkeypatch.setattr(
        strict_audits,
        '_run_mode',
        lambda mode, *, args, root: (1, ['ruff-ignored-advisory']),
    )

    row = strict_audits._run_mode_row(  # noqa: SLF001
        'ruff-ignored-advisory',
        args=TestNamespace(
            ruff_ignored_advisory_output_file='var/reports/quality/ruff-ignored-advisory.json',
            ruff_ignored_advisory_summary_output_file=(
                'var/reports/quality/ruff-ignored-advisory-summary.json'
            ),
            ruff_ignored_advisory_budget_total=2,
            ruff_ignored_advisory_budget_by_rule=(('E501', 1), ('TRY003', 1)),
            ruff_ignored_advisory_budget_by_path_root=(('<unknown>', 2),),
        ),
        root=tmp_path,
    )

    assert row['exit_code'] == 0
    assert row['reason'] == 'advisory findings: 2'
    summary = load_json_mapping_file(
        tmp_path / 'var/reports/quality/ruff-ignored-advisory-summary.json'
    )
    assert summary['rules'] == [
        'E203',
        'E501',
        'D200',
        'TRY003',
        'TRY300',
        'TRY301',
        'EM101',
        'EM102',
        'ERA001',
        'PGH003',
        'RUF022',
        'PLC0415',
        'PLR0402',
    ]
    assert summary['budget']['status'] == 'ok'


def test_run_strict_audits_fails_when_ruff_advisory_budget_is_exceeded(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    report_path = tmp_path / 'var/reports/quality/ruff-advisory.json'
    write_json_document(
        report_path,
        [{'code': 'FBT001'}, {'code': 'FBT001'}],
        indent=2,
        sort_keys=True,
        encoding='utf-8',
        ensure_parent=True,
    )
    monkeypatch.setattr(
        strict_audits,
        '_run_mode',
        lambda mode, *, args, root: (1, ['ruff-advisory']),
    )

    row = strict_audits._run_mode_row(  # noqa: SLF001
        'ruff-advisory',
        args=TestNamespace(
            ruff_advisory_output_file='var/reports/quality/ruff-advisory.json',
            ruff_advisory_summary_output_file='var/reports/quality/ruff-advisory-summary.json',
            ruff_advisory_budget_total=1,
            ruff_advisory_budget_by_rule=(),
            ruff_advisory_budget_by_path_root=(),
        ),
        root=tmp_path,
    )

    assert row['exit_code'] == 1
    assert row['reason'] == 'advisory findings: 2; budget exceeded: 1'
    summary = load_json_mapping_file(tmp_path / 'var/reports/quality/ruff-advisory-summary.json')
    assert summary['budget']['status'] == 'exceeded'
    assert summary['budget']['violations'] == [
        {
            'dimension': 'total',
            'actual': 2,
            'max': 1,
            'remaining': -1,
            'status': 'exceeded',
        }
    ]


def test_ruff_advisory_summary_groups_findings_stably(tmp_path: Path) -> None:
    report_path = tmp_path / 'var/reports/quality/ruff-advisory.json'
    write_json_document(
        report_path,
        [
            {
                'code': 'SLF001',
                'filename': 'packages/di-effect-tooling/src/demo.py',
                'location': {'row': 8, 'column': 3},
                'message': 'Private member accessed.',
            },
            {
                'code': 'FBT001',
                'filename': 'tests/unit/test_demo.py',
                'location': {'row': 4, 'column': 9},
                'message': 'Boolean positional arg in function definition.',
            },
            {
                'code': 'SLF001',
                'filename': 'packages/di-effect-tooling/src/demo.py',
                'location': {'row': 12, 'column': 5},
                'message': 'Private member accessed.',
            },
        ],
        indent=2,
        sort_keys=True,
        encoding='utf-8',
        ensure_parent=True,
    )

    summary = strict_ruff._build_ruff_advisory_summary(  # noqa: SLF001
        root=tmp_path,
        output_file='var/reports/quality/ruff-advisory.json',
        rules=('FBT001', 'SLF001'),
        budget_total=3,
        budget_by_rule=(('FBT001', 1), ('SLF001', 2)),
        budget_by_path_root=(('packages/di-effect-tooling', 2), ('tests', 1)),
    )

    assert summary == {
        'schema': 'di-effect.ruff-advisory-summary.v1',
        'source': {
            'artifact': 'var/reports/quality/ruff-advisory.json',
            'status': 'ok',
            'diagnostic_items': 3,
            'ignored_items': 0,
        },
        'rules': ['FBT001', 'SLF001'],
        'total': 3,
        'by_rule': [
            {'rule': 'SLF001', 'count': 2},
            {'rule': 'FBT001', 'count': 1},
        ],
        'by_path_root': [
            {'path_root': 'packages/di-effect-tooling', 'count': 2},
            {'path_root': 'tests', 'count': 1},
        ],
        'budget': {
            'status': 'ok',
            'total': {'actual': 3, 'max': 3, 'remaining': 0, 'status': 'ok'},
            'by_rule': [
                {'rule': 'FBT001', 'actual': 1, 'max': 1, 'remaining': 0, 'status': 'ok'},
                {'rule': 'SLF001', 'actual': 2, 'max': 2, 'remaining': 0, 'status': 'ok'},
            ],
            'by_path_root': [
                {
                    'path_root': 'packages/di-effect-tooling',
                    'actual': 2,
                    'max': 2,
                    'remaining': 0,
                    'status': 'ok',
                },
                {'path_root': 'tests', 'actual': 1, 'max': 1, 'remaining': 0, 'status': 'ok'},
            ],
            'violations': [],
        },
        'top_files': [
            {'path': 'packages/di-effect-tooling/src/demo.py', 'count': 2},
            {'path': 'tests/unit/test_demo.py', 'count': 1},
        ],
        'samples': [
            {
                'rule': 'FBT001',
                'path': 'tests/unit/test_demo.py',
                'line': 4,
                'column': 9,
                'message': 'Boolean positional arg in function definition.',
            },
            {
                'rule': 'SLF001',
                'path': 'packages/di-effect-tooling/src/demo.py',
                'line': 8,
                'column': 3,
                'message': 'Private member accessed.',
            },
            {
                'rule': 'SLF001',
                'path': 'packages/di-effect-tooling/src/demo.py',
                'line': 12,
                'column': 5,
                'message': 'Private member accessed.',
            },
        ],
    }


def test_ruff_advisory_summary_records_missing_source(tmp_path: Path) -> None:
    summary = strict_ruff._build_ruff_advisory_summary(  # noqa: SLF001
        root=tmp_path,
        output_file='var/reports/quality/missing.json',
        rules=('FBT001',),
        budget_total=None,
        budget_by_rule=(),
        budget_by_path_root=(),
    )

    assert summary['total'] == 0
    assert summary['source'] == {
        'artifact': 'var/reports/quality/missing.json',
        'status': 'missing',
        'diagnostic_items': 0,
        'ignored_items': 0,
    }


def _ruff_advisory_cache_inputs(
    *,
    rules: tuple[str, ...],
    output_file: str | None = 'var/reports/quality/ruff-advisory.json',
    summary_output_file: str | None = 'var/reports/quality/ruff-advisory-summary.json',
) -> strict_audit_cache.RuffAdvisoryCacheInputs:
    return strict_audit_cache.RuffAdvisoryCacheInputs(
        rules=rules,
        output_file=output_file,
        summary_output_file=summary_output_file,
    )


def _ruff_ignored_advisory_cache_inputs(
    *,
    rules: tuple[str, ...],
    output_file: str | None = 'var/reports/quality/ruff-ignored-advisory.json',
    summary_output_file: str | None = 'var/reports/quality/ruff-ignored-advisory-summary.json',
) -> strict_audit_cache.RuffAdvisoryCacheInputs:
    return strict_audit_cache.RuffAdvisoryCacheInputs(
        rules=rules,
        output_file=output_file,
        summary_output_file=summary_output_file,
    )


def _write_ruff_fingerprint_fixture(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    (tmp_path / 'packages').mkdir()
    write_toml_mapping_text_file(tmp_path / 'pyproject.toml', '[project]\nname = "demo"\n')
    write_toml_mapping_text_file(tmp_path / 'ruff.toml', 'target-version = "py312"\n')
    (tmp_path / 'packages' / 'demo.py').write_text('VALUE = 1\n', encoding='utf-8')
    monkeypatch.setattr(strict_audit_cache, '_ENV_FINGERPRINT_SOURCES', ('pyproject.toml',))
    monkeypatch.setattr(strict_audit_cache, 'QUALITY_STRICT_RUFF_SCOPE', ('packages',))
    monkeypatch.setattr(strict_audit_cache, '_tool_tokens', lambda _modes: ('tool:ruff:fixed',))
