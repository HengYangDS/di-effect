"""Tests for active-doc OpenSpec link governance runtime."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.docs.governance.navigation.active_doc_links as module
from tests._docs_reporting_checks_support import assert_check_success
from tests._docs_reporting_checks_support import assert_failure_metadata
from tests._docs_reporting_checks_support import capture_lines
from tests._docs_reporting_checks_support import capture_reports
from tests._factories import write_text_fixture
from tests._namespace import TestNamespace

# ============================================================================
# Tests
# ============================================================================


def test_extract_spec_links_reads_list_form() -> None:
    links = module._extract_spec_links(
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


def test_extract_spec_links_ignores_retired_spec_key() -> None:
    text = '\n'.join(
        [
            '---',
            'links:',
            '  spec: openspec/specs/architecture-modeling/spec.md',
            '---',
            '',
        ]
    )

    links = module._extract_spec_links(text)

    assert links == []
    assert module._retired_spec_key_findings('docs/dec/accepted/demo.md', text) == [
        'docs/dec/accepted/demo.md:3: frontmatter links.spec is retired; '
        'use links list entries or links.specs',
    ]


def test_extract_body_spec_paths_skips_frontmatter_and_reads_body_paths() -> None:
    links = module._extract_body_spec_paths(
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


def test_extract_body_spec_paths_reads_dot_slash_prefixed_body_paths() -> None:
    links = module._extract_body_spec_paths(
        'Canonical pattern: `./openspec/specs/<capability>/spec.md`\n'
    )

    assert links == [(1, './openspec/specs/<capability>/spec.md')]


def test_validate_spec_link_rejects_path_without_capability_toml(tmp_path: Path) -> None:
    spec = write_text_fixture(tmp_path / 'openspec' / 'specs' / 'demo' / 'spec.md', '# Demo\n')

    issue = module._validate_spec_link(
        tmp_path,
        'docs/dec/accepted/demo.md',
        3,
        spec.relative_to(tmp_path).as_posix(),
    )

    assert issue is not None
    assert 'is not a live capability surface' in issue


def test_validate_spec_link_accepts_dot_slash_prefixed_live_capability_path(
    tmp_path: Path,
) -> None:
    write_text_fixture(tmp_path / 'openspec' / 'specs' / 'demo' / 'spec.md', '# Demo\n')
    write_text_fixture(
        tmp_path / 'openspec' / 'specs' / 'demo' / 'capability.toml',
        'name = "demo"\n',
    )

    issue = module._validate_spec_link(
        tmp_path,
        'docs/guides/reference/demo.md',
        3,
        './openspec/specs/demo/spec.md',
    )

    assert issue is None


def test_validate_body_spec_reference_allows_capability_placeholder(tmp_path: Path) -> None:
    issue = module._validate_body_spec_reference(
        tmp_path,
        'docs/guides/reference/spec-workflow.md',
        10,
        'openspec/specs/<capability>/spec.md',
    )

    assert issue is None


def test_validate_body_spec_reference_accepts_dot_slash_live_capability_path(
    tmp_path: Path,
) -> None:
    write_text_fixture(tmp_path / 'openspec' / 'specs' / 'demo' / 'spec.md', '# Demo\n')
    write_text_fixture(
        tmp_path / 'openspec' / 'specs' / 'demo' / 'capability.toml',
        'name = "demo"\n',
    )

    issue = module._validate_body_spec_reference(
        tmp_path,
        'docs/guides/reference/demo.md',
        10,
        './openspec/specs/demo/spec.md',
    )

    assert issue is None


def test_validate_body_spec_reference_rejects_domain_placeholder(tmp_path: Path) -> None:
    issue = module._validate_body_spec_reference(
        tmp_path,
        'docs/planning/cutover/demo.md',
        10,
        'openspec/specs/<domain>/spec.md',
    )

    assert issue is not None
    assert 'placeholder `<domain>` is retired' in issue


def test_run_active_doc_links_ignores_archive_and_flags_active_docs(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    write_text_fixture(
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
    write_text_fixture(
        tmp_path / 'docs' / 'dec' / 'archive' / 'demo.md',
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
    reports = capture_reports(monkeypatch)

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)

    exit_code = module.run(TestNamespace(paths=[Path('docs')]))

    assert exit_code == 1
    rendered = assert_failure_metadata(reports, 'Active doc OpenSpec spec-link')
    assert 'docs/dec/accepted/demo.md:3:' in rendered
    assert 'docs/dec/archive/demo.md:3:' not in rendered
    assert 'point active docs to live capability-local spec.md surfaces only' in rendered.lower()


def test_run_active_doc_links_rejects_retired_spec_key(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    write_text_fixture(
        tmp_path / 'openspec' / 'specs' / 'change-lifecycle' / 'spec.md',
        '# Change lifecycle\n',
    )
    write_text_fixture(
        tmp_path / 'openspec' / 'specs' / 'change-lifecycle' / 'capability.toml',
        'name = "change-lifecycle"\n',
    )
    write_text_fixture(
        tmp_path / 'docs' / 'dec' / 'accepted' / 'demo.md',
        '\n'.join(
            [
                '---',
                'links:',
                '  spec: openspec/specs/change-lifecycle/spec.md',
                '---',
                '',
            ]
        ),
    )
    reports = capture_reports(monkeypatch)

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)

    exit_code = module.run(TestNamespace(paths=[Path('docs/dec/accepted')]))

    assert exit_code == 1
    rendered = assert_failure_metadata(reports, 'Active doc OpenSpec spec-link')
    assert 'docs/dec/accepted/demo.md:3: frontmatter links.spec is retired' in rendered


def test_run_active_doc_links_accepts_live_capability_spec_path(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    write_text_fixture(
        tmp_path / 'openspec' / 'specs' / 'change-lifecycle' / 'spec.md', '# Change lifecycle\n'
    )
    write_text_fixture(
        tmp_path / 'openspec' / 'specs' / 'change-lifecycle' / 'capability.toml',
        'name = "change-lifecycle"\n',
    )
    write_text_fixture(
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
    messages = capture_lines(monkeypatch)

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)

    exit_code = module.run(TestNamespace(paths=[Path('docs/dec/accepted')]))

    assert exit_code == 0
    assert_check_success(messages, 'Active doc OpenSpec spec-link')
