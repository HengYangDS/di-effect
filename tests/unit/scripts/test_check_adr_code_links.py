"""Tests for ADR/code bidirectional link checks."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from unittest.mock import ANY

import di_effect_tooling.cli.check_rendering as rendering_module
import di_effect_tooling.cli.check_reporting as reporting_module
from scripts.checks import check_adr_code_links as links_check

# ============================================================================
# Helpers
# ============================================================================


def _write(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding='utf-8')


# ============================================================================
# Tests
# ============================================================================


def test_validate_registry_passes_for_symmetric_mapping(tmp_path):
    adr_root = tmp_path / 'docs' / 'ssot' / 'adr'
    registry = adr_root / 'adr-code-links.md'
    code_path = tmp_path / 'packages' / 'di-effect-core' / 'src' / 'di_effect_core'
    code_path.mkdir(parents=True)
    _write(adr_root / 'adr-002-effect-five-layer.md', '# ADR-002\n')
    _write(
        registry,
        '\n'.join(
            [
                '## ADR to Code Mapping',
                '',
                '| ADR | Code Paths |',
                '| --- | ---------- |',
                '| ADR-002 | `packages/di-effect-core/src/di_effect_core` |',
                '',
                '## Code to ADR Mapping',
                '',
                '| Code Path | ADRs |',
                '| --------- | ---- |',
                '| `packages/di-effect-core/src/di_effect_core` | ADR-002 |',
            ]
        ),
    )

    errors = links_check._validate_registry(tmp_path, registry, adr_root)
    assert errors == []


def test_validate_registry_reports_missing_reverse_mapping(tmp_path):
    adr_root = tmp_path / 'docs' / 'ssot' / 'adr'
    registry = adr_root / 'adr-code-links.md'
    code_path = tmp_path / 'packages' / 'di-effect-core' / 'src' / 'di_effect_core' / 'injector'
    code_path.mkdir(parents=True)
    _write(adr_root / 'adr-010-async-processing.md', '# ADR-010\n')
    _write(
        registry,
        '\n'.join(
            [
                '## ADR to Code Mapping',
                '',
                '| ADR | Code Paths |',
                '| --- | ---------- |',
                '| ADR-010 | `packages/di-effect-core/src/di_effect_core/injector` |',
                '',
                '## Code to ADR Mapping',
                '',
                '| Code Path | ADRs |',
                '| --------- | ---- |',
                '| `packages/di-effect-core/src/di_effect_core/injector` | ADR-014 |',
            ]
        ),
    )

    errors = links_check._validate_registry(tmp_path, registry, adr_root)
    assert any('missing reverse mapping' in err for err in errors)
    assert any('missing forward mapping' in err for err in errors)


def test_validate_registry_accepts_markdown_links_with_relative_targets(tmp_path):
    adr_root = tmp_path / 'docs' / 'adr'
    registry = adr_root / 'adr-code-links.md'
    code_path = tmp_path / 'packages' / 'di-effect-core' / 'src' / 'di_effect_core'
    code_path.mkdir(parents=True)
    _write(adr_root / 'adr-002-effect-five-layer.md', '# ADR-002\n')
    _write(
        registry,
        '\n'.join(
            [
                '## ADR to Code Mapping',
                '',
                '| ADR | Code Paths |',
                '| --- | ---------- |',
                '| ADR-002 | [`packages/di-effect-core/src/di_effect_core`](../../packages/di-effect-core/src/di_effect_core) |',
                '',
                '## Code to ADR Mapping',
                '',
                '| Code Path | ADRs |',
                '| --------- | ---- |',
                '| [`packages/di-effect-core/src/di_effect_core`](../../packages/di-effect-core/src/di_effect_core) | ADR-002 |',
            ]
        ),
    )

    errors = links_check._validate_registry(tmp_path, registry, adr_root)
    assert errors == []


def test_scope_relevant_matches_registry_adr_and_mapped_code():
    changed = [
        'docs/adr/DEC-0001-open-spec-governance.md',
        'packages/di-effect-core/src/di_effect_core/injector/service.py',
    ]
    assert (
        links_check._scope_relevant(  # noqa: SLF001
            changed,
            registry_rel=links_check.REGISTRY_REL,
            adr_root_rel=links_check.ADR_ROOT_REL,
            mapped_code_paths={'packages/di-effect-core/src/di_effect_core/injector'},
        )
        is True
    )
    assert (
        links_check._scope_relevant(  # noqa: SLF001
            ['scripts/run/run_policy.py'],
            registry_rel=links_check.REGISTRY_REL,
            adr_root_rel=links_check.ADR_ROOT_REL,
            mapped_code_paths={'packages/di-effect-core/src/di_effect_core/injector'},
        )
        is False
    )


def test_main_skips_when_changed_scope_is_irrelevant(monkeypatch, tmp_path):
    emitted = []
    monkeypatch.setattr(links_check, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        links_check,
        '_changed_paths',  # noqa: SLF001
        lambda _root: ['scripts/run/run_policy.py'],
    )
    monkeypatch.setattr(
        links_check,
        '_mapped_code_paths',  # noqa: SLF001
        lambda _root, _registry: {'packages/di-effect-core/src/di_effect_core/injector'},
    )
    monkeypatch.setattr(reporting_module, 'emit_line', emitted.append)

    validate_called = {'value': False}

    def _fake_validate_registry(_root, _registry, _adr_root):  # noqa: ANN001
        validate_called['value'] = True
        return []

    monkeypatch.setattr(links_check, '_validate_registry', _fake_validate_registry)  # noqa: SLF001
    exit_code = links_check.main()
    assert exit_code == 0
    assert validate_called['value'] is False
    assert emitted == ['ADR code links skipped: unaffected by current change scope.']


def test_main_emits_failure_report_when_registry_validation_fails(monkeypatch, tmp_path):
    reports = []

    monkeypatch.setattr(links_check, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(links_check, '_changed_paths', lambda _root: [])  # noqa: SLF001
    monkeypatch.setattr(links_check, '_mapped_code_paths', lambda _root, _registry: set())  # noqa: SLF001
    monkeypatch.setattr(
        links_check,
        '_validate_registry',
        lambda _root, _registry, _adr_root: ['missing reverse mapping: packages/demo -> ADR-002'],
    )  # noqa: SLF001
    monkeypatch.setattr(
        reporting_module,
        'emit_report',
        lambda report, **kwargs: reports.append((report, kwargs)),
    )

    exit_code = links_check.main()

    assert exit_code == 1
    assert reports == [
        (
            rendering_module.render_check_failure_report(
                'ADR code links',
                rows=[('Registry', links_check.REGISTRY_REL.as_posix())],
                issues=['missing reverse mapping: packages/demo -> ADR-002'],
                hint='keep docs/adr/adr-code-links.md symmetric with ADR files and governed code paths',
            ),
            {
                'level': 'error',
                'report_type': 'check_failure',
                'report_title': ANY,
                'report_sections': ANY,
            },
        )
    ]


def test_main_emits_success_when_registry_is_clean(monkeypatch, tmp_path):
    emitted = []

    monkeypatch.setattr(links_check, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(links_check, '_changed_paths', lambda _root: [])  # noqa: SLF001
    monkeypatch.setattr(links_check, '_mapped_code_paths', lambda _root, _registry: set())  # noqa: SLF001
    monkeypatch.setattr(links_check, '_validate_registry', lambda _root, _registry, _adr_root: [])  # noqa: SLF001
    monkeypatch.setattr(reporting_module, 'emit_line', emitted.append)

    exit_code = links_check.main()

    assert exit_code == 0
    assert emitted == ['ADR code links passed.']
