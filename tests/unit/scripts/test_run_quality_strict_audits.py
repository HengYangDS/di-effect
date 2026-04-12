"""Tests for scripts.run.run_quality_strict_audits."""

# ============================================================================
# Imports
# ============================================================================

import json
from pathlib import Path
from types import SimpleNamespace

from di_effect_tooling.lint.ruff_strict_baseline import ruff_baseline_items
from di_effect_tooling.lint.ruff_strict_baseline import ruff_new_findings
from scripts.run import run_quality_strict_audits as module

# ============================================================================
# Tests
# ============================================================================


def test_module_exposes_canonical_ruff_baseline_helpers():
    assert module.ruff_new_findings is ruff_new_findings
    assert module.ruff_baseline_items is ruff_baseline_items


def test_parse_ruff_diagnostics_relativizes_absolute_paths(tmp_path: Path):
    payload = [
        {
            'filename': str(tmp_path / 'docs' / 'conf.py'),
            'location': {'row': 12, 'column': 3},
            'code': 'ANN201',
            'message': 'missing return type',
        }
    ]

    diagnostics = module._parse_ruff_diagnostics(json.dumps(payload), tmp_path)  # noqa: SLF001

    assert diagnostics == [
        {
            'path': 'docs/conf.py',
            'line': 12,
            'column': 3,
            'code': 'ANN201',
            'message': 'missing return type',
        }
    ]


def test_resolve_baseline_keys_treats_missing_default_baseline_as_zero_debt(tmp_path: Path):
    baseline = module._resolve_baseline_keys(  # noqa: SLF001
        path=tmp_path / 'rules' / 'lint' / 'baselines' / 'ruff-strict-baseline.json',
        default_path=Path('rules/lint/baselines/ruff-strict-baseline.json'),
        root=tmp_path,
        label='Strict Ruff',
    )

    assert baseline == set()


def test_run_ruff_audit_passes_when_findings_match_baseline(monkeypatch, tmp_path: Path):
    diagnostics = [
        {
            'path': 'docs/conf.py',
            'line': 12,
            'column': 3,
            'code': 'ANN201',
            'message': 'missing return type',
        }
    ]
    baseline_path = tmp_path / 'rules' / 'lint' / 'baselines' / 'ruff-strict-baseline.json'
    module._write_baseline(  # noqa: SLF001
        baseline_path,
        tool='ruff-strict',
        items={'docs/conf.py:12:3:ANN201:missing return type'},
    )
    monkeypatch.setattr(
        module,
        'run_command',
        lambda *_args, **_kwargs: SimpleNamespace(
            returncode=1,
            stdout=json.dumps(
                [
                    {
                        'filename': str(tmp_path / 'docs' / 'conf.py'),
                        'location': {'row': 12, 'column': 3},
                        'code': 'ANN201',
                        'message': 'missing return type',
                    }
                ]
            ),
            stderr='',
        ),
    )

    exit_code = module._run_ruff_audit(  # noqa: SLF001
        SimpleNamespace(
            ruff_config='.config/lint/python/ruff-strict.toml',
            ruff_baseline=baseline_path.as_posix(),
            refresh_baselines=False,
        ),
        tmp_path,
    )

    assert exit_code == 0


def test_ruff_new_findings_ignore_line_drift_when_path_and_code_counts_match():
    diagnostics = [
        {
            'path': 'docs/conf.py',
            'line': 22,
            'column': 8,
            'code': 'ANN201',
            'message': 'missing return type',
        },
        {
            'path': 'docs/conf.py',
            'line': 31,
            'column': 4,
            'code': 'ANN201',
            'message': 'missing return type',
        },
    ]
    baseline = {
        'docs/conf.py:12:3:ANN201:missing return type',
        'docs/conf.py:18:9:ANN201:missing return type',
    }

    regressions = module.ruff_new_findings(diagnostics, baseline)  # noqa: SLF001

    assert regressions == []


def test_ruff_new_findings_fail_when_path_and_code_count_exceeds_baseline():
    diagnostics = [
        {
            'path': 'docs/conf.py',
            'line': 22,
            'column': 8,
            'code': 'ANN201',
            'message': 'missing return type',
        },
        {
            'path': 'docs/conf.py',
            'line': 31,
            'column': 4,
            'code': 'ANN201',
            'message': 'missing return type',
        },
    ]
    baseline = {'docs/conf.py:12:3:ANN201:missing return type'}

    regressions = module.ruff_new_findings(diagnostics, baseline)  # noqa: SLF001

    assert regressions == ['docs/conf.py ANN201: count 2 > baseline 1']


def test_ruff_baseline_items_write_canonical_count_entries():
    diagnostics = [
        {
            'path': 'docs/conf.py',
            'line': 12,
            'column': 3,
            'code': 'ANN201',
            'message': 'missing return type',
        },
        {
            'path': 'docs/conf.py',
            'line': 18,
            'column': 9,
            'code': 'ANN201',
            'message': 'another location',
        },
    ]

    items = module.ruff_baseline_items(diagnostics)  # noqa: SLF001

    assert items == {'COUNT\tdocs/conf.py\tANN201\t2'}


def test_collect_markdownlint_scope_groups_returns_markdown_only_paths(monkeypatch, tmp_path: Path):
    (tmp_path / 'docs').mkdir(parents=True, exist_ok=True)
    (tmp_path / 'docs' / 'guide.md').write_text('# Guide\n', encoding='utf-8')
    (tmp_path / 'docs' / '__pycache__').mkdir(parents=True, exist_ok=True)
    (tmp_path / 'docs' / '__pycache__' / 'conf.cpython-312.pyc').write_bytes(b'not markdown')
    (tmp_path / 'examples').mkdir(parents=True, exist_ok=True)
    (tmp_path / 'examples' / 'README.md').write_text('# Example\n', encoding='utf-8')
    (tmp_path / 'README.md').write_text('# Root\n', encoding='utf-8')
    monkeypatch.setattr(module, 'QUALITY_STRICT_MARKDOWN_SCOPE', ('docs', 'examples', 'README.md'))

    groups = module._collect_markdownlint_scope_groups(tmp_path)  # noqa: SLF001

    assert groups == [
        ('docs', [tmp_path / 'docs' / 'guide.md']),
        ('examples', [tmp_path / 'examples' / 'README.md']),
        ('README.md', [tmp_path / 'README.md']),
    ]


def test_run_markdownlint_audit_retries_crashing_batch_with_explicit_globs(
    monkeypatch,
    tmp_path: Path,
):
    config_path = tmp_path / '.config' / 'lint' / 'markdown' / '.markdownlint-cli2-strict.yaml'
    config_path.parent.mkdir(parents=True, exist_ok=True)
    config_path.write_text('config: {}\nglobs:\n- "**/*.md"\n', encoding='utf-8')
    baseline_path = tmp_path / 'rules' / 'lint' / 'baselines' / 'markdownlint-strict-baseline.json'
    (tmp_path / 'examples').mkdir(parents=True, exist_ok=True)
    first = tmp_path / 'examples' / 'a.md'
    second = tmp_path / 'examples' / 'b.md'
    first.write_text('# First\n', encoding='utf-8')
    second.write_text('# Second\n', encoding='utf-8')
    module._write_baseline(  # noqa: SLF001
        baseline_path,
        tool='markdownlint-strict',
        items={
            'examples/a.md:10 MD013 line too long',
            'examples/b.md:12 MD013 line too long',
        },
    )

    def _fake_run(command, **_kwargs):
        config_index = command.index('--config') + 1
        temp_config = Path(command[config_index])
        assert temp_config.name == module._MARKDOWNLINT_CONFIG_NAME  # noqa: SLF001
        config_text = temp_config.read_text(encoding='utf-8')
        assert '**/*.md' not in config_text
        assert 'examples/a.md' in config_text or 'examples/b.md' in config_text
        first_path = first.as_posix()
        second_path = second.as_posix()
        if 'examples/a.md' in config_text and 'examples/b.md' in config_text:
            return SimpleNamespace(
                returncode=1,
                stdout='markdownlint-cli2 v0.16.0\n',
                stderr='TypeError: e[n].slice is not a function\n',
            )
        if 'examples/a.md' in config_text:
            return SimpleNamespace(
                returncode=1,
                stdout=f'markdownlint-cli2 v0.16.0\n{first_path}:10 MD013 line too long\n',
                stderr='',
            )
        return SimpleNamespace(
            returncode=1,
            stdout=f'markdownlint-cli2 v0.16.0\n{second_path}:12 MD013 line too long\n',
            stderr='',
        )

    monkeypatch.setattr(module, '_resolve_markdownlint_command', lambda: ['markdownlint-cli2'])
    monkeypatch.setattr(module, 'run_command', _fake_run)
    monkeypatch.setattr(module, 'QUALITY_STRICT_MARKDOWN_SCOPE', ('examples',))

    exit_code = module._run_markdownlint_audit(  # noqa: SLF001
        SimpleNamespace(
            markdownlint_config=config_path.as_posix(),
            markdownlint_baseline=baseline_path.as_posix(),
            refresh_baselines=False,
        ),
        tmp_path,
    )

    assert exit_code == 0


def test_markdownlint_new_findings_ignore_line_drift_when_rule_counts_match():
    findings = {
        'docs/guide.md:20 MD013/line-length Line too long',
        'docs/guide.md:40 MD013/line-length Line too long',
    }
    baseline = {
        'docs/guide.md:10 MD013/line-length Line too long',
        'docs/guide.md:12 MD013/line-length Line too long',
    }

    regressions = module._markdownlint_new_findings(  # noqa: SLF001
        findings=findings,
        crash_keys=set(),
        baseline_items=baseline,
    )

    assert regressions == []


def test_markdownlint_new_findings_fail_when_rule_count_exceeds_baseline():
    findings = {
        'docs/guide.md:20 MD013/line-length Line too long',
        'docs/guide.md:40 MD013/line-length Line too long',
    }
    baseline = {
        'docs/guide.md:10 MD013/line-length Line too long',
    }

    regressions = module._markdownlint_new_findings(  # noqa: SLF001
        findings=findings,
        crash_keys=set(),
        baseline_items=baseline,
    )

    assert regressions == ['docs/guide.md MD013/line-length: count 2 > baseline 1']


def test_parse_mdformat_findings_returns_repo_relative_paths(tmp_path: Path):
    output = '\n'.join(
        [
            'File "{0}" is not formatted.'.format((tmp_path / 'docs' / 'a.md').as_posix()),
            'File "{0}" is not formatted.'.format((tmp_path / 'rules' / 'b.md').as_posix()),
        ]
    )

    findings = module._parse_mdformat_findings(output, tmp_path)  # noqa: SLF001

    assert findings == ['docs/a.md', 'rules/b.md']


def test_run_vale_audit_inserts_refresh_flag_before_baseline_value(monkeypatch, tmp_path: Path):
    captured = {}

    def _fake_run(command, **_kwargs):
        captured['command'] = command
        return SimpleNamespace(returncode=0, stdout='', stderr='')

    monkeypatch.setattr(module, 'run_command', _fake_run)

    exit_code = module._run_vale_audit(  # noqa: SLF001
        SimpleNamespace(
            vale_config='.config/lint/prose/vale-strict.ini',
            vale_baseline='rules/lint/baselines/vale-strict-baseline.json',
            refresh_baselines=True,
        ),
        tmp_path,
    )

    assert exit_code == 0
    baseline_index = captured['command'].index('--baseline')
    refresh_index = captured['command'].index('--refresh-baseline')
    assert captured['command'][baseline_index + 1].endswith('vale-strict-baseline.json')
    assert refresh_index > baseline_index + 1
