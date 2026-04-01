"""Tests for scripts.checks.check_openspec_artifact_paths."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import di_effect_tooling.cli.check_rendering as rendering_module
import di_effect_tooling.cli.check_reporting as reporting_module
from scripts.checks import check_openspec_artifact_paths as module

# ============================================================================
# Tests
# ============================================================================


def test_collect_issues_reports_legacy_markers(tmp_path: Path):
    doc_path = tmp_path / 'docs' / 'contract.md'
    doc_path.parent.mkdir(parents=True, exist_ok=True)
    doc_path.write_text(
        '\n'.join(
            [
                'legacy-one artifacts/spec_toolchain_probe.live.json',
                'legacy-two var/artifacts/specs/spec_toolchain_probe.live.json',
            ]
        )
        + '\n',
        encoding='utf-8',
    )

    issues = module._collect_issues(tmp_path, [doc_path])  # noqa: SLF001
    assert len(issues) == 2
    assert 'artifacts/spec_toolchain_probe.live.json' in issues[0]
    assert 'var/artifacts/specs/spec_toolchain_probe' in issues[1]


def test_main_passes_for_canonical_paths(monkeypatch, tmp_path: Path):
    doc_path = tmp_path / 'docs' / 'contract.md'
    doc_path.parent.mkdir(parents=True, exist_ok=True)
    doc_path.write_text(
        'python -m scripts.run.run_spec_toolchain_probe --report-json '
        'var/artifacts/openspec/spec_toolchain_probe.live.json\n',
        encoding='utf-8',
    )

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    assert module.main() == 0


def test_main_fails_for_legacy_marker_in_ci_surface(monkeypatch, tmp_path: Path):
    ci_doc = tmp_path / '.config' / 'ci' / 'README.md'
    ci_doc.parent.mkdir(parents=True, exist_ok=True)
    ci_doc.write_text(
        'evidence: artifacts/spec_toolchain_probe.live.json\n',
        encoding='utf-8',
    )

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    assert module.main() == 1


def test_collect_issues_reports_legacy_active_path_outside_archive(tmp_path: Path):
    doc_path = tmp_path / 'docs' / 'contract.md'
    doc_path.parent.mkdir(parents=True, exist_ok=True)
    doc_path.write_text(
        'legacy path openspec/changes/active/demo/proposal.md\n',
        encoding='utf-8',
    )

    issues = module._collect_issues(tmp_path, [doc_path])  # noqa: SLF001
    assert len(issues) == 1
    assert 'openspec/changes/active/' in issues[0]


def test_collect_issues_reports_legacy_active_path_without_trailing_slash(tmp_path: Path):
    doc_path = tmp_path / 'docs' / 'contract.md'
    doc_path.parent.mkdir(parents=True, exist_ok=True)
    doc_path.write_text(
        'legacy path `openspec/changes/active` should not appear in active docs\n',
        encoding='utf-8',
    )

    issues = module._collect_issues(tmp_path, [doc_path])  # noqa: SLF001
    assert len(issues) == 1
    assert 'openspec/changes/active/' in issues[0]


def test_collect_issues_reports_legacy_active_path_inside_archive(tmp_path: Path):
    doc_path = tmp_path / 'docs' / 'planning' / 'archive' / 'history.md'
    doc_path.parent.mkdir(parents=True, exist_ok=True)
    doc_path.write_text(
        'historical path openspec/specs/active/0001-open-spec-process.md\n',
        encoding='utf-8',
    )

    issues = module._collect_issues(tmp_path, [doc_path])  # noqa: SLF001
    assert len(issues) == 1
    assert 'openspec/specs/active/' in issues[0]


def test_collect_issues_reports_monthly_archive_bucket_outside_archive(tmp_path: Path):
    doc_path = tmp_path / 'docs' / 'contract.md'
    doc_path.parent.mkdir(parents=True, exist_ok=True)
    doc_path.write_text(
        'legacy path `openspec/changes/archive/2026-03/` should be canonicalized\n',
        encoding='utf-8',
    )

    issues = module._collect_issues(tmp_path, [doc_path])  # noqa: SLF001
    assert len(issues) == 1
    assert 'openspec/changes/archive/YYYY-MM/' in issues[0]


def test_collect_issues_reports_monthly_archive_bucket_inside_archive(tmp_path: Path):
    doc_path = tmp_path / 'docs' / 'planning' / 'archive' / 'history.md'
    doc_path.parent.mkdir(parents=True, exist_ok=True)
    doc_path.write_text(
        'historical path openspec/changes/archive/2026-03/\n',
        encoding='utf-8',
    )

    issues = module._collect_issues(tmp_path, [doc_path])  # noqa: SLF001
    assert len(issues) == 1
    assert 'openspec/changes/archive/YYYY-MM/' in issues[0]


def test_collect_issues_reports_legacy_decision_path(tmp_path: Path):
    doc_path = tmp_path / 'docs' / 'contract.md'
    doc_path.parent.mkdir(parents=True, exist_ok=True)
    doc_path.write_text(
        'legacy path openspec/decisions/active/0001-open-spec-governance.md\n',
        encoding='utf-8',
    )

    issues = module._collect_issues(tmp_path, [doc_path])  # noqa: SLF001
    assert len(issues) == 1
    assert 'openspec/decisions/active/' in issues[0]


def test_collect_issues_reports_spec_archive_path(tmp_path: Path):
    doc_path = tmp_path / 'docs' / 'contract.md'
    doc_path.parent.mkdir(parents=True, exist_ok=True)
    doc_path.write_text(
        'legacy path openspec/specs/archive/demo/spec.md\n',
        encoding='utf-8',
    )

    issues = module._collect_issues(tmp_path, [doc_path])  # noqa: SLF001
    assert len(issues) == 1
    assert 'openspec/specs/archive/' in issues[0]


def test_scan_paths_includes_scripts_markdown(tmp_path: Path):
    readme_path = tmp_path / 'scripts' / 'README.md'
    readme_path.parent.mkdir(parents=True, exist_ok=True)
    readme_path.write_text('canonical path\n', encoding='utf-8')

    paths = module._scan_paths(tmp_path)  # noqa: SLF001
    assert readme_path in paths


def test_main_fails_for_bucketed_archive_subdirectory(monkeypatch, tmp_path: Path):
    proposal_path = (
        tmp_path / 'openspec' / 'changes' / 'archive' / '2026-03' / 'demo' / 'proposal.md'
    )
    proposal_path.parent.mkdir(parents=True, exist_ok=True)
    proposal_path.write_text('# Demo\n', encoding='utf-8')

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    assert module.main() == 1


def test_main_fails_for_flat_bucket_redirect_files(monkeypatch, tmp_path: Path):
    redirect_path = tmp_path / 'openspec' / 'changes' / 'archive' / '2026-03' / '2026-03-20-demo.md'
    redirect_path.parent.mkdir(parents=True, exist_ok=True)
    redirect_path.write_text('# Legacy Archive Redirect\n', encoding='utf-8')

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    assert module.main() == 1


def test_main_emits_failure_report_for_legacy_artifact_markers(monkeypatch, tmp_path: Path):
    reports = []

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, '_scan_paths', lambda _root: [])  # noqa: SLF001
    monkeypatch.setattr(
        module,
        '_collect_issues',
        lambda _root, _paths: [
            "docs/contract.md:3 contains legacy marker 'artifacts/spec_toolchain_probe.live.json'"
        ],
    )  # noqa: SLF001
    monkeypatch.setattr(
        reporting_module,
        'emit_report',
        lambda report, **kwargs: reports.append((report, kwargs)),
    )

    exit_code = module.main()

    assert exit_code == 1
    assert len(reports) == 1
    report, kwargs = reports[0]
    assert report == rendering_module.render_check_failure_report(
        'OpenSpec artifact path contract',
        issues=[
            "docs/contract.md:3 contains legacy marker 'artifacts/spec_toolchain_probe.live.json'"
        ],
        hint='use {0}.<name>.json and canonical openspec change/spec/decision paths'.format(
            module.OPENSPEC_TOOLCHAIN_PROBE_REPORT_PREFIX
        ),
    )
    assert kwargs['level'] == 'error'
    assert kwargs['report_type'] == 'check_failure'
    assert kwargs['report_title'] == 'OpenSpec artifact path contract'
    assert kwargs['report_sections'][0]['title'] == 'Summary'
    assert kwargs['report_sections'][1]['title'] == 'Issues'


def test_main_emits_success_for_canonical_artifact_paths(monkeypatch, tmp_path: Path):
    messages = []

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, '_scan_paths', lambda _root: [])  # noqa: SLF001
    monkeypatch.setattr(module, '_collect_issues', lambda _root, _paths: [])  # noqa: SLF001
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)

    exit_code = module.main()

    assert exit_code == 0
    assert messages == ['OpenSpec artifact path contract passed.']


def test_main_skips_on_cache_hit(monkeypatch, tmp_path: Path):
    messages = []

    monkeypatch.setenv(module.CACHE_ENV, '1')
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        module,
        'load_cache_entries',
        lambda *args, **kwargs: {module._CACHE_KEY: {'fingerprint': 'abc'}},  # noqa: SLF001
    )
    monkeypatch.setattr(module, '_compute_fingerprint', lambda *_args, **_kwargs: 'abc')  # noqa: SLF001
    monkeypatch.setattr(
        module,
        'emit_check_skip',
        lambda label, *, reason: messages.append('{0} skipped: {1}.'.format(label, reason)),
    )
    monkeypatch.setattr(
        module,
        '_collect_issues',
        lambda *_args, **_kwargs: (_ for _ in ()).throw(
            AssertionError('_collect_issues should not run on cache hit')
        ),
    )  # noqa: SLF001

    assert module.main() == 0
    assert messages == ['OpenSpec artifact path contract skipped: cache hit.']


def test_main_only_caches_success(monkeypatch, tmp_path: Path):
    saved = []

    monkeypatch.setenv(module.CACHE_ENV, '1')
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, 'load_cache_entries', lambda *args, **kwargs: {})  # noqa: SLF001
    monkeypatch.setattr(module, '_compute_fingerprint', lambda *_args, **_kwargs: 'abc')  # noqa: SLF001
    monkeypatch.setattr(module, 'save_cache_entries', lambda **kwargs: saved.append(kwargs))  # noqa: SLF001
    monkeypatch.setattr(module, 'emit_check_failure_report', lambda *args, **kwargs: None)  # noqa: SLF001
    monkeypatch.setattr(module, 'emit_check_success', lambda *args, **kwargs: None)  # noqa: SLF001
    monkeypatch.setattr(module, '_scan_paths', lambda _root: [])  # noqa: SLF001
    monkeypatch.setattr(module, '_collect_issues', lambda _root, _paths: ['issue'])  # noqa: SLF001

    assert module.main() == 1
    assert saved == []

    monkeypatch.setattr(module, '_collect_issues', lambda _root, _paths: [])  # noqa: SLF001

    assert module.main() == 0
    assert len(saved) == 1
    assert saved[0]['entries'][module._CACHE_KEY] == {'fingerprint': 'abc'}  # noqa: SLF001
