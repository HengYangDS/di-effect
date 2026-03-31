"""Tests for scripts.checks.check_active_doc_spec_links."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import di_effect_tooling.cli.check_reporting as reporting_module
from scripts.checks import check_active_doc_spec_links as module

# ============================================================================
# Helpers
# ============================================================================


def _write(path: Path, content: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding='utf-8')
    return path


# ============================================================================
# Tests
# ============================================================================


def test_extract_spec_links_reads_list_form() -> None:
    links = module._extract_spec_links(  # noqa: SLF001
        '\n'.join(
            [
                '---',
                'links:',
                '  - openspec/specs/change-lifecycle/spec.md',
                '  - openspec/specs/official-surface-reuse/spec.md',
                '---',
                '',
            ]
        )
    )

    assert links == [
        (3, 'openspec/specs/change-lifecycle/spec.md'),
        (4, 'openspec/specs/official-surface-reuse/spec.md'),
    ]


def test_extract_spec_links_reads_legacy_spec_key() -> None:
    links = module._extract_spec_links(  # noqa: SLF001
        '\n'.join(
            [
                '---',
                'links:',
                '  spec: openspec/specs/architecture-modeling/spec.md',
                '---',
                '',
            ]
        )
    )

    assert links == [(3, 'openspec/specs/architecture-modeling/spec.md')]


def test_extract_body_spec_paths_skips_frontmatter_and_reads_body_paths() -> None:
    links = module._extract_body_spec_paths(  # noqa: SLF001
        '\n'.join(
            [
                '---',
                'links:',
                '  - openspec/specs/change-lifecycle/spec.md',
                '---',
                '',
                'Canonical pattern: `openspec/specs/<capability>/spec.md`',
                '',
            ]
        )
    )

    assert links == [(6, 'openspec/specs/<capability>/spec.md')]


def test_validate_spec_link_rejects_path_without_capability_toml(tmp_path: Path) -> None:
    spec = _write(tmp_path / 'openspec' / 'specs' / 'demo' / 'spec.md', '# Demo\n')

    issue = module._validate_spec_link(  # noqa: SLF001
        tmp_path,
        'docs/dec/accepted/demo.md',
        3,
        spec.relative_to(tmp_path).as_posix(),
    )

    assert issue is not None
    assert 'is not a live capability surface' in issue


def test_validate_body_spec_reference_allows_capability_placeholder(tmp_path: Path) -> None:
    issue = module._validate_body_spec_reference(  # noqa: SLF001
        tmp_path,
        'docs/guides/reference/spec-workflow.md',
        10,
        'openspec/specs/<capability>/spec.md',
    )

    assert issue is None


def test_validate_body_spec_reference_rejects_domain_placeholder(tmp_path: Path) -> None:
    issue = module._validate_body_spec_reference(  # noqa: SLF001
        tmp_path,
        'docs/planning/cutover/demo.md',
        10,
        'openspec/specs/<domain>/spec.md',
    )

    assert issue is not None
    assert 'placeholder `<domain>` is retired' in issue


def test_main_ignores_archives_and_flags_active_docs(tmp_path: Path, monkeypatch) -> None:
    _write(
        tmp_path / 'docs' / 'dec' / 'accepted' / 'demo.md',
        '\n'.join(
            [
                '---',
                'links:',
                '  - openspec/specs/missing/spec.md',
                '---',
                '',
            ]
        ),
    )
    _write(
        tmp_path / 'docs' / 'dec' / 'archives' / 'demo.md',
        '\n'.join(
            [
                '---',
                'links:',
                '  - openspec/specs/missing/spec.md',
                '---',
                '',
            ]
        ),
    )
    reports = []

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)  # noqa: SLF001
    monkeypatch.setattr(
        reporting_module,
        'emit_report',
        lambda report, **kwargs: reports.append((report, kwargs)),
    )

    exit_code = module.main(['docs'])

    assert exit_code == 1
    assert len(reports) == 1
    rendered, kwargs = reports[0]
    assert kwargs['level'] == 'error'
    assert kwargs['report_type'] == 'check_failure'
    assert kwargs['report_title'] == 'Active doc OpenSpec spec-link'
    assert isinstance(kwargs['report_sections'], list)
    assert kwargs['report_sections']
    assert 'docs/dec/accepted/demo.md:3:' in rendered
    assert 'docs/dec/archives/demo.md:3:' not in rendered
    assert 'point active docs to live capability-local spec.md surfaces only' in rendered.lower()


def test_main_accepts_live_capability_spec_path(tmp_path: Path, monkeypatch) -> None:
    _write(tmp_path / 'openspec' / 'specs' / 'change-lifecycle' / 'spec.md', '# Change lifecycle\n')
    _write(
        tmp_path / 'openspec' / 'specs' / 'change-lifecycle' / 'capability.toml',
        'name = "change-lifecycle"\n',
    )
    _write(
        tmp_path / 'docs' / 'dec' / 'accepted' / 'demo.md',
        '\n'.join(
            [
                '---',
                'links:',
                '  - openspec/specs/change-lifecycle/spec.md',
                '---',
                '',
            ]
        ),
    )
    messages = []

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)  # noqa: SLF001
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)

    exit_code = module.main(['docs/dec/accepted'])

    assert exit_code == 0
    assert messages == ['Active doc OpenSpec spec-link passed.']


def test_main_flags_body_references_with_retired_placeholder(tmp_path: Path, monkeypatch) -> None:
    _write(
        tmp_path / 'docs' / 'planning' / 'demo.md',
        '\n'.join(
            [
                '# Demo',
                '',
                'Legacy owner pattern: `openspec/specs/<domain>/spec.md`',
                '',
            ]
        ),
    )
    reports = []

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)  # noqa: SLF001
    monkeypatch.setattr(
        reporting_module,
        'emit_report',
        lambda report, **kwargs: reports.append((report, kwargs)),
    )

    exit_code = module.main(['docs/planning'])

    assert exit_code == 1
    assert len(reports) == 1
    rendered = reports[0][0]
    assert 'docs/planning/demo.md:3:' in rendered
    assert 'placeholder `<domain>` is retired' in rendered
