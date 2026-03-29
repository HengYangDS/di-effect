"""Tests for scripts.checks.check_bom."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import di_effect_tooling.cli.check_reporting as reporting_module
import di_effect_tooling.cli.output as output_module
from di_effect_tooling.cli.presentation import render_report
from di_effect_tooling.cli.presentation import render_section
from scripts.checks import check_bom as module

# ============================================================================
# Tests
# ============================================================================


def test_defaults_come_from_policy():
    assert module.CACHE_ENV == module.BOM_CACHE_ENABLE_ENV
    assert module.CACHE_PATH_ENV == module.BOM_CACHE_PATH_ENV
    assert module.DEFAULT_CACHE_PATH.as_posix() == module.BOM_DEFAULT_CACHE_PATH
    assert module.CACHE_VERSION == module.BOM_CACHE_VERSION


def test_resolve_cache_path_uses_policy_default(tmp_path: Path, monkeypatch):
    monkeypatch.delenv(module.CACHE_PATH_ENV, raising=False)
    cache_path = module._resolve_cache_path(tmp_path)  # noqa: SLF001
    assert cache_path == (tmp_path / module.BOM_DEFAULT_CACHE_PATH).resolve()


def test_compute_fingerprint_is_deterministic(tmp_path: Path):
    file_a = tmp_path / 'a.py'
    file_b = tmp_path / 'b.py'
    file_a.write_text('print(1)\n', encoding='utf-8')
    file_b.write_text('print(2)\n', encoding='utf-8')

    first = module._compute_fingerprint([file_a, file_b])  # noqa: SLF001
    second = module._compute_fingerprint([file_b, file_a])  # noqa: SLF001

    assert first == second


def test_main_emits_cache_skip(monkeypatch, tmp_path: Path):
    messages = []
    monkeypatch.delenv(output_module.LOG_JSON_ENV, raising=False)
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)
    monkeypatch.setattr(module, '_prepare_scan', lambda root, raw_paths: ([], True))
    monkeypatch.setattr(
        module,
        '_resolve_cache_state',
        lambda root, cache_enabled: (tmp_path / 'cache.json', {'bom': {'fingerprint': 'abc'}}),
    )
    monkeypatch.setattr(module, '_compute_fingerprint', lambda paths: 'abc')
    monkeypatch.setattr(module.sys, 'argv', ['check_bom.py'])

    exit_code = module.main()

    assert exit_code == 0
    assert messages == ['BOM/line ending skipped: cache hit.']


def test_main_emits_failure_report_for_bom_and_crlf(monkeypatch, tmp_path: Path):
    reports = []
    monkeypatch.delenv(output_module.LOG_JSON_ENV, raising=False)
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, '_prepare_scan', lambda root, raw_paths: ([], False))
    monkeypatch.setattr(module, '_resolve_cache_state', lambda root, cache_enabled: (None, None))
    monkeypatch.setattr(
        module,
        '_scan_paths',
        lambda root, paths: ([Path('src/a.py')], [Path('docs/guide.md')]),
    )
    monkeypatch.setattr(
        module,
        'emit_report',
        lambda report, **kwargs: reports.append((report, kwargs)),
    )
    monkeypatch.setattr(module.sys, 'argv', ['check_bom.py'])

    exit_code = module.main()

    assert exit_code == 1
    assert reports == [
        (
            render_report(
                'BOM/line ending',
                [
                    render_section(
                        'Summary',
                        rows=[
                            ('Status', 'failed'),
                            ('UTF-8 BOM files', 1),
                            ('CRLF/CR files', 1),
                        ],
                    ),
                    render_section('UTF-8 BOM files', bullets=['src/a.py']),
                    render_section('CRLF/CR files', bullets=['docs/guide.md']),
                    render_section(
                        'Hint',
                        bullets=['normalize text files to UTF-8 without BOM and LF line endings'],
                    ),
                ],
            ),
            {'level': 'error'},
        )
    ]


def test_main_emits_success_when_bom_scan_is_clean(monkeypatch, tmp_path: Path):
    messages = []
    saved = []
    monkeypatch.delenv(output_module.LOG_JSON_ENV, raising=False)
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, '_prepare_scan', lambda root, raw_paths: ([], True))
    monkeypatch.setattr(
        module, '_resolve_cache_state', lambda root, cache_enabled: (tmp_path / 'cache.json', {})
    )
    monkeypatch.setattr(module, '_compute_fingerprint', lambda paths: 'fresh')
    monkeypatch.setattr(module, '_scan_paths', lambda root, paths: ([], []))
    monkeypatch.setattr(
        module, '_save_cache', lambda path, entries: saved.append((path, entries.copy()))
    )
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)
    monkeypatch.setattr(module.sys, 'argv', ['check_bom.py'])

    exit_code = module.main()

    assert exit_code == 0
    assert messages == ['BOM/line ending passed.']
    assert saved == [(tmp_path / 'cache.json', {'bom': {'fingerprint': 'fresh'}})]
