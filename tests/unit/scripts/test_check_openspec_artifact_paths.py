"""Tests for scripts.checks.check_openspec_artifact_paths."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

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


def test_scan_paths_includes_scripts_markdown(tmp_path: Path):
    readme_path = tmp_path / 'scripts' / 'README.md'
    readme_path.parent.mkdir(parents=True, exist_ok=True)
    readme_path.write_text('canonical path\n', encoding='utf-8')

    paths = module._scan_paths(tmp_path)  # noqa: SLF001
    assert readme_path in paths
