"""Tests for docs auto-block rendering runtime."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.docs.automation.auto_blocks.render as auto_blocks_render
from di_effect_stdlib.config.loaders.formats.toml import write_toml_mapping
from tests._json import write_json_mapping_file
from tests._namespace import TestNamespace
from tests._toml import write_toml_mapping_text_file
from tests._toml import write_toml_text_file

# ============================================================================
# Tests
# ============================================================================


def test_render_examples_public_catalog_uses_catalog_projection(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    monkeypatch.setattr(
        auto_blocks_render,
        'render_public_catalog_projection',
        lambda: '| Subject |\n| ------- |',
    )

    rendered = auto_blocks_render.render_block(
        'examples_public_catalog',
        tmp_path,
        {},
        doc_path=Path('examples/index.md'),
    )

    assert rendered == '| Subject |\n| ------- |\n'


def test_render_examples_proof_matrix_uses_catalog_projection(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    monkeypatch.setattr(
        auto_blocks_render,
        'render_catalog_proof_matrix_projection',
        lambda: '| Subject | Count |\n| ------- | ----: |',
    )

    rendered = auto_blocks_render.render_block(
        'examples_proof_matrix',
        tmp_path,
        {},
        doc_path=Path('examples/README.md'),
    )

    assert rendered == '| Subject | Count |\n| ------- | ----: |\n'


def test_render_examples_notebook_catalog_uses_catalog_projection(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    monkeypatch.setattr(
        auto_blocks_render,
        'render_notebook_catalog_projection',
        lambda: '| Notebook | Authority |\n| -------- | --------- |',
    )

    rendered = auto_blocks_render.render_block(
        'examples_notebook_catalog',
        tmp_path,
        {},
        doc_path=Path('examples/index.md'),
    )

    assert rendered == '| Notebook | Authority |\n| -------- | --------- |\n'


def test_render_guideline_activation_route_uses_policy_route_steps(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    monkeypatch.setattr(
        auto_blocks_render,
        'load_agent_guide_contract_policy',
        lambda: TestNamespace(
            GUIDELINE_ROUTE_STEPS=(
                TestNamespace(
                    step='Place',
                    paths=('rules/guidelines/decision/scope-boundary.md',),
                    use_when='Before editing.',
                ),
                TestNamespace(
                    step='Decide',
                    paths=(
                        'rules/guidelines/decision/quick-reference.md',
                        'rules/guidelines/decision/decision-lookup.md',
                    ),
                    use_when='Choose the narrowest path.',
                ),
            ),
        ),
    )
    for path, title in (
        ('rules/guidelines/decision/scope-boundary.md', 'Scope and Boundary'),
        ('rules/guidelines/decision/quick-reference.md', 'Quick Reference'),
        ('rules/guidelines/decision/decision-lookup.md', 'Decision Lookup'),
    ):
        target = tmp_path / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(f'# {title}\n', encoding='utf-8')

    rendered = auto_blocks_render._render_guideline_activation_route(  # noqa: SLF001
        tmp_path,
        doc_path=Path('rules/guidelines.md'),
    )

    assert '| Step' in rendered
    assert '| **Place**' in rendered
    assert '[Scope and Boundary](guidelines/decision/scope-boundary.md)' in rendered
    assert 'Before editing.' in rendered
    assert '| **Decide**' in rendered
    assert '[Quick Reference](guidelines/decision/quick-reference.md)' in rendered
    assert '[Decision Lookup](guidelines/decision/decision-lookup.md)' in rendered
    assert 'Choose the narrowest path.' in rendered


def test_render_rules_authority_order_uses_policy_rows(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    monkeypatch.setattr(
        auto_blocks_render,
        'load_agent_guide_contract_policy',
        lambda: TestNamespace(
            RULES_ROOT_AUTHORITY_ROWS=(
                TestNamespace(
                    label='Tao source',
                    paths=('system/tao.md',),
                    path_labels=('Tao',),
                    detail='',
                ),
                TestNamespace(
                    label='Machine policy',
                    paths=('docs/_meta/', '.config/tooling/repo/'),
                    path_labels=('Doc metadata', 'Repo policy'),
                    detail='tracked schemas',
                ),
            ),
        ),
    )
    (tmp_path / 'system').mkdir(parents=True)
    (tmp_path / 'system' / 'tao.md').write_text('# Tao\n', encoding='utf-8')
    (tmp_path / 'docs' / '_meta').mkdir(parents=True)
    (tmp_path / '.config' / 'tooling' / 'repo').mkdir(parents=True)
    (tmp_path / '.config' / 'tooling' / 'repo' / 'README.md').write_text(
        '# Repo Policy\n',
        encoding='utf-8',
    )

    rendered = auto_blocks_render._render_rules_authority_order(  # noqa: SLF001
        tmp_path,
        doc_path=Path('rules/README.md'),
    )

    assert '| Order' in rendered
    assert '| 1' in rendered
    assert '[Tao](../system/tao.md)' in rendered
    assert '| 2' in rendered
    assert '[Doc metadata](../docs/_meta/)' in rendered
    assert '[Repo policy](../.config/tooling/repo/)' in rendered
    assert 'tracked schemas' in rendered


def test_render_agent_guide_authority_order_uses_policy_rows(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    monkeypatch.setattr(
        auto_blocks_render,
        'load_agent_guide_contract_policy',
        lambda: TestNamespace(
            AGENT_GUIDE_AUTHORITY_ROWS=(
                TestNamespace(
                    label='Tao',
                    paths=('system/tao.md',),
                    path_labels=('Tao source',),
                    detail='',
                ),
                TestNamespace(
                    label='Local conventions',
                    paths=(),
                    path_labels=(),
                    detail='package-local notes',
                ),
            ),
        ),
    )
    (tmp_path / 'system').mkdir(parents=True)
    (tmp_path / 'system' / 'tao.md').write_text('# Tao\n', encoding='utf-8')

    rendered = auto_blocks_render._render_agent_guide_authority_order(  # noqa: SLF001
        tmp_path,
        doc_path=Path('rules/agents/agents.md'),
    )

    assert rendered == (
        '1. Tao: [Tao source](../../system/tao.md)\n1. Local conventions: package-local notes\n'
    )


def test_render_agent_guide_required_reading_uses_policy_rows(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    monkeypatch.setattr(
        auto_blocks_render,
        'load_agent_guide_contract_policy',
        lambda: TestNamespace(
            AGENT_GUIDE_REQUIRED_READING_ROWS=(
                TestNamespace(path='system/tao.md', label='Tao', detail=''),
                TestNamespace(
                    path='rules/agents/agents.md',
                    label='Agent Guide',
                    detail='this file',
                ),
            ),
        ),
    )
    for path, title in (
        ('system/tao.md', 'Tao'),
        ('rules/agents/agents.md', 'Agent Guide'),
    ):
        target = tmp_path / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(f'# {title}\n', encoding='utf-8')

    rendered = auto_blocks_render._render_agent_guide_required_reading(  # noqa: SLF001
        tmp_path,
        doc_path=Path('rules/agents/agents.md'),
    )

    assert rendered == ('1. [Tao](../../system/tao.md)\n1. [Agent Guide](agents.md) (this file)\n')


def test_render_rules_taxonomy_tables_use_policy_rows(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    monkeypatch.setattr(
        auto_blocks_render,
        'load_agent_guide_contract_policy',
        lambda: TestNamespace(
            RULES_ROOT_RULE_KERNEL_ROWS=(
                TestNamespace(field='Authority', requirement='Link owner truth.'),
            ),
            RULES_ROOT_COVERAGE_AXIS_ROWS=(
                TestNamespace(axis='Subject', required_resolution='Resolve the owner.'),
            ),
            RULES_ROOT_HEADER_GRAMMAR_ROWS=(
                TestNamespace(level='H2', meaning='Governed surface', stop='Mixed concerns'),
            ),
            RULES_ROOT_PLACEMENT_ROWS=(
                TestNamespace(
                    surface_label='rules/guidelines.md',
                    surface_path='rules/guidelines.md',
                    owns='engineering decisions',
                    must_not_own='machine policy',
                ),
            ),
            RULES_ROOT_ENTRY_POINT_ROWS=(
                TestNamespace(audience='Humans', surface_path='rules/guidelines.md'),
            ),
        ),
    )
    (tmp_path / 'rules').mkdir(parents=True)
    (tmp_path / 'rules' / 'guidelines.md').write_text(
        '# Development Guidelines\n',
        encoding='utf-8',
    )

    assert '| Authority | Link owner truth.' in auto_blocks_render._render_rules_rule_kernel()  # noqa: SLF001
    assert (
        '| Subject | Resolve the owner.' in auto_blocks_render._render_rules_coverage_contract()  # noqa: SLF001
    )
    assert (
        '| H2    | Governed surface | Mixed concerns |'
        in auto_blocks_render._render_rules_header_grammar()  # noqa: SLF001
    )

    placement = auto_blocks_render._render_rules_placement_taxonomy(  # noqa: SLF001
        tmp_path,
        doc_path=Path('rules/README.md'),
    )
    assert '[rules/guidelines.md](guidelines.md)' in placement
    assert 'engineering decisions' in placement
    assert 'machine policy' in placement

    entry_points = auto_blocks_render._render_rules_entry_points(  # noqa: SLF001
        tmp_path,
        doc_path=Path('rules/README.md'),
    )
    assert '| Humans' in entry_points
    assert '[Development Guidelines](guidelines.md)' in entry_points


def test_render_guideline_taxonomy_uses_policy_roles(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    monkeypatch.setattr(
        auto_blocks_render,
        'load_agent_guide_contract_policy',
        lambda: TestNamespace(
            GUIDELINE_ROLE_ROWS=(
                TestNamespace(
                    name='Entry',
                    owns='decision route',
                    surface_label='Development Guidelines',
                    surface_path='rules/guidelines.md',
                    must_not_own='copied payloads',
                ),
                TestNamespace(
                    name='Reference',
                    owns='lookup maps',
                    surface_label='reference pages',
                    surface_path='rules/guidelines/reference/',
                    must_not_own='policy authority',
                ),
            ),
        ),
    )
    (tmp_path / 'rules' / 'guidelines' / 'reference').mkdir(parents=True, exist_ok=True)
    (tmp_path / 'rules' / 'guidelines.md').write_text(
        '# Development Guidelines\n', encoding='utf-8'
    )

    rendered = auto_blocks_render._render_guideline_taxonomy(  # noqa: SLF001
        tmp_path,
        doc_path=Path('rules/guidelines.md'),
    )

    assert '| Role' in rendered
    assert '| Entry' in rendered
    assert 'decision route' in rendered
    assert '[Development Guidelines](guidelines.md)' in rendered
    assert 'copied payloads' in rendered
    assert '| Reference' in rendered
    assert 'lookup maps' in rendered
    assert '[reference pages](guidelines/reference/)' in rendered
    assert 'policy authority' in rendered


def test_render_agent_rules_taxonomy_uses_policy_roles(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    monkeypatch.setattr(
        auto_blocks_render,
        'load_agent_guide_contract_policy',
        lambda: TestNamespace(
            AGENT_RULES_ROLE_ROWS=(
                TestNamespace(
                    name='Entry',
                    owns='agent loading order',
                    surface_label='Agent Guide',
                    surface_path='rules/agents/agents.md',
                    must_not_own='directive payload truth',
                ),
                TestNamespace(
                    name='Protocol',
                    owns='coordination behavior',
                    surface_label='agent protocol rules',
                    surface_path='rules/agents/protocol/',
                    must_not_own='active directive payloads',
                ),
            ),
        ),
    )
    (tmp_path / 'rules' / 'agents' / 'protocol').mkdir(parents=True, exist_ok=True)
    (tmp_path / 'rules' / 'agents' / 'agents.md').write_text('# Agent Guide\n', encoding='utf-8')

    rendered = auto_blocks_render._render_agent_rules_taxonomy(  # noqa: SLF001
        tmp_path,
        doc_path=Path('rules/agents/agents.md'),
    )

    assert '| Role' in rendered
    assert '| Entry' in rendered
    assert 'agent loading order' in rendered
    assert '[Agent Guide](agents.md)' in rendered
    assert 'directive payload truth' in rendered
    assert '| Protocol' in rendered
    assert 'coordination behavior' in rendered
    assert '[agent protocol rules](protocol/)' in rendered
    assert 'active directive payloads' in rendered


def test_render_aiassistant_rules_taxonomy_uses_policy_roles(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    monkeypatch.setattr(
        auto_blocks_render,
        'load_agent_guide_contract_policy',
        lambda: TestNamespace(
            AIASSISTANT_RULES_ROLE_ROWS=(
                TestNamespace(
                    name='Index',
                    owns='host setup projection',
                    surface_label='AI Assistant Rules',
                    surface_path='.aiassistant/rules/README.md',
                    must_not_own='canonical repo instructions',
                ),
                TestNamespace(
                    name='Scoped',
                    owns='path-pattern host adapters',
                    surface_label='scoped AI Assistant rules',
                    surface_path='.aiassistant/rules/',
                    must_not_own='source-of-truth policy',
                ),
            ),
        ),
    )
    (tmp_path / '.aiassistant' / 'rules').mkdir(parents=True, exist_ok=True)
    (tmp_path / '.aiassistant' / 'rules' / 'README.md').write_text(
        '# AI Assistant Project Rules\n',
        encoding='utf-8',
    )

    rendered = auto_blocks_render._render_aiassistant_rules_taxonomy(  # noqa: SLF001
        tmp_path,
        doc_path=Path('.aiassistant/rules/README.md'),
    )

    assert '| Role' in rendered
    assert '| Index' in rendered
    assert 'host setup projection' in rendered
    assert '[AI Assistant Rules](README.md)' in rendered
    assert 'canonical repo instructions' in rendered
    assert '| Scoped' in rendered
    assert 'path-pattern host adapters' in rendered
    assert '[scoped AI Assistant rules](./)' in rendered
    assert 'source-of-truth policy' in rendered


def test_render_guideline_index_uses_policy_taxonomy(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    monkeypatch.setattr(
        auto_blocks_render,
        'load_agent_guide_contract_policy',
        lambda: TestNamespace(
            GUIDELINE_DECISION_PATHS=('rules/guidelines/decision/quick-reference.md',),
            GUIDELINE_METADATA_PATHS=('rules/guidelines/metadata/document-metadata.md',),
            GUIDELINE_REFERENCE_PATHS=('rules/guidelines/reference/glossary.md',),
        ),
    )
    for path, title in (
        ('rules/guidelines/decision/quick-reference.md', 'Quick Reference'),
        ('rules/guidelines/metadata/document-metadata.md', 'Document Metadata'),
        ('rules/guidelines/reference/glossary.md', 'Glossary'),
    ):
        target = tmp_path / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(f'# {title}\n', encoding='utf-8')

    rendered = auto_blocks_render._render_guideline_index(  # noqa: SLF001
        tmp_path,
        doc_path=Path('rules/guidelines/README.md'),
    )

    assert rendered == (
        '- **Decision**\n'
        '\n'
        '  - [Quick Reference](decision/quick-reference.md)\n'
        '\n'
        '- **Metadata**\n'
        '\n'
        '  - [Document Metadata](metadata/document-metadata.md)\n'
        '\n'
        '- **Reference**\n'
        '\n'
        '  - [Glossary](reference/glossary.md)\n'
    )


def test_render_guideline_reference_index_uses_policy_reference_paths(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    monkeypatch.setattr(
        auto_blocks_render,
        'load_agent_guide_contract_policy',
        lambda: TestNamespace(
            GUIDELINE_REFERENCE_PATHS=(
                'rules/guidelines/reference/glossary.md',
                'rules/guidelines/reference/artifact-paths.md',
            ),
        ),
    )
    for path, title in (
        ('rules/guidelines/reference/glossary.md', 'Glossary'),
        ('rules/guidelines/reference/artifact-paths.md', 'Artifact Paths'),
    ):
        target = tmp_path / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(f'# {title}\n', encoding='utf-8')

    rendered = auto_blocks_render._render_guideline_reference_index(  # noqa: SLF001
        tmp_path,
        doc_path=Path('rules/guidelines/reference/README.md'),
    )

    assert rendered == ('- [Glossary](glossary.md)\n- [Artifact Paths](artifact-paths.md)\n')


def test_render_package_inventory_links_to_package_readmes(tmp_path: Path) -> None:
    package_dir = tmp_path / 'packages' / 'di-effect-demo'
    package_dir.mkdir(parents=True)
    (package_dir / 'README.md').write_text('# Demo\n', encoding='utf-8')

    rendered = auto_blocks_render._render_package_inventory(  # noqa: SLF001
        tmp_path,
        doc_path=Path('docs/architecture/framework-overview.md'),
    )

    assert (
        '| `di-effect-demo` | [`packages/di-effect-demo`](../../packages/di-effect-demo/README.md) |'
        in rendered
    )


def test_render_package_inventory_links_to_directory_when_readme_missing(tmp_path: Path) -> None:
    package_dir = tmp_path / 'packages' / 'di-effect-demo'
    package_dir.mkdir(parents=True)
    write_toml_mapping(package_dir / 'pyproject.toml', {'project': {'name': 'di-effect-demo'}})

    rendered = auto_blocks_render._render_package_inventory(  # noqa: SLF001
        tmp_path,
        doc_path=Path('docs/architecture/framework-overview.md'),
    )

    assert (
        '| `di-effect-demo` | [`packages/di-effect-demo`](../../packages/di-effect-demo/) |'
        in rendered
    )


def test_render_package_inventory_filters_folded_packages_from_topology(tmp_path: Path) -> None:
    package_dir = tmp_path / 'packages' / 'di-effect-demo'
    package_dir.mkdir(parents=True)
    (package_dir / 'README.md').write_text('# Demo\n', encoding='utf-8')
    retired_dir = tmp_path / 'packages' / 'di-effect-retired'
    retired_dir.mkdir(parents=True)
    (retired_dir / 'README.md').write_text('# Retired\n', encoding='utf-8')
    write_toml_text_file(
        tmp_path / '.config' / 'tooling' / 'repo' / 'package_metadata.toml',
        """
[defaults]
canonical_package = "di-effect-demo"

[[package]]
name = "di-effect-demo"
track = "shared"
role = "kernel"
disposition = "keep"
reason = "active package"

[[package]]
name = "di-effect-retired"
track = "shared"
role = "adapter"
disposition = "fold"
target = "di-effect-demo"
reason = "retired package"
""".strip()
        + '\n',
        ensure_parent=True,
    )

    rendered = auto_blocks_render._render_package_inventory(  # noqa: SLF001
        tmp_path,
        doc_path=Path('docs/architecture/framework-overview.md'),
    )

    assert '`di-effect-demo`' in rendered
    assert '`di-effect-retired`' not in rendered


def test_read_junit_includes_error_count(tmp_path: Path) -> None:
    report = tmp_path / 'junit.xml'
    report.write_text(
        (
            '<?xml version="1.0" encoding="utf-8"?>'
            '<testsuites><testsuite tests="4" failures="1" errors="2" skipped="3" '
            'timestamp="2026-03-25T00:00:00+00:00" /></testsuites>'
        ),
        encoding='utf-8',
    )

    assert auto_blocks_render._read_junit(report) == {  # noqa: SLF001
        'tests': '4',
        'failures': '1',
        'errors': '2',
        'skipped': '3',
        'timestamp': '2026-03-25T00:00:00+00:00',
    }


def test_read_coverage_fail_under_reads_percent_threshold(tmp_path: Path) -> None:
    pyproject = tmp_path / 'pyproject.toml'
    write_toml_mapping_text_file(
        pyproject,
        '[tool.coverage.report]\nfail_under = 95\n',
    )

    assert auto_blocks_render._read_coverage_fail_under(pyproject) == 0.95  # noqa: SLF001


def test_read_python_policy_reads_shared_python_policy(tmp_path: Path) -> None:
    pyproject = tmp_path / 'pyproject.toml'
    write_toml_mapping_text_file(
        pyproject,
        '[tool.di_effect.python]\nmin = "3.10"\nmax = "3.14"\ndefault = "3.12"\n',
    )

    assert auto_blocks_render._read_python_policy(pyproject) == {  # noqa: SLF001
        'min': '3.10',
        'max': '3.14',
        'default': '3.12',
    }


def test_read_summary_returns_status_commit_and_dirty(tmp_path: Path) -> None:
    summary = tmp_path / 'summary.json'
    write_json_mapping_file(
        summary,
        {
            'status': 'failed',
            'run': {
                'start': '2026-03-10T11:52:23Z',
                'end': '2026-03-10T11:53:46Z',
                'git': {'commit': 'd4c5e3ef', 'dirty': 'true'},
                'targets': ['tests/unit/test_demo.py', 'tests/integration/test_flow.py'],
            },
            'collection': {'selected': 12, 'deselected': 3, 'total': 15},
        },
        indent=None,
    )

    assert auto_blocks_render._read_summary(summary) == {  # noqa: SLF001
        'status': 'failed',
        'start': '2026-03-10T11:52:23Z',
        'end': '2026-03-10T11:53:46Z',
        'report_commit': 'd4c5e3ef',
        'report_dirty': 'true',
        'targets': 'tests/unit/test_demo.py, tests/integration/test_flow.py',
        'selected': '12',
        'deselected': '3',
        'total': '15',
    }


def test_format_test_collection_reports_scope_when_available() -> None:
    rendered = auto_blocks_render._format_test_collection(  # noqa: SLF001
        {'selected': '12', 'deselected': '3', 'total': '15'},
        {'tests': '12'},
    )

    assert rendered == 'selected 12, deselected 3, collection total 15'


def test_format_test_collection_reports_unavailable_when_inconsistent() -> None:
    rendered = auto_blocks_render._format_test_collection(  # noqa: SLF001
        {'selected': '0', 'deselected': '0', 'total': '0'},
        {'tests': '1'},
    )

    assert rendered == 'collection summary unavailable'


def test_format_test_scope_reports_explicit_targets() -> None:
    rendered = auto_blocks_render._format_test_scope(  # noqa: SLF001
        {'targets': 'tests/unit/test_demo.py, tests/integration/test_flow.py'}
    )

    assert rendered == 'explicit targets: tests/unit/test_demo.py, tests/integration/test_flow.py'


def test_format_test_scope_reports_unavailable_without_targets() -> None:
    rendered = auto_blocks_render._format_test_scope({})  # noqa: SLF001

    assert rendered == 'scope unavailable'


def test_format_test_evidence_omits_checkout_head() -> None:
    rendered = auto_blocks_render._format_test_evidence(  # noqa: SLF001
        {
            'status': 'failed',
            'end': '2026-03-10T11:53:46Z',
            'report_commit': 'd4c5e3ef',
            'report_dirty': 'true',
        },
        '2026-03-25T18:10:52.686825+00:00',
    )

    assert rendered == 'failed, end 2026-03-10T11:53:46Z, report commit d4c5e3ef, report dirty true'


def test_render_status_metrics_reports_threshold_and_report_identity(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setattr(
        auto_blocks_render,
        '_read_junit',
        lambda _path: {
            'tests': '1',
            'failures': '0',
            'errors': '1',
            'skipped': '0',
            'timestamp': '2026-03-25T18:10:52.686825+00:00',
        },
    )
    monkeypatch.setattr(auto_blocks_render, '_read_coverage', lambda _path: 0.8643)
    monkeypatch.setattr(auto_blocks_render, '_read_coverage_fail_under', lambda _path: 0.95)
    monkeypatch.setattr(
        auto_blocks_render,
        '_read_adr_counts',
        lambda _path: {'total': 36, 'Accepted': 36, 'Draft': 0, 'Superseded': 0},
    )
    monkeypatch.setattr(auto_blocks_render, '_count_packages', lambda _path: 31)
    monkeypatch.setattr(
        auto_blocks_render,
        '_read_python_policy',
        lambda _path: {'min': '3.12', 'max': '3.14', 'default': '3.12'},
    )
    monkeypatch.setattr(
        auto_blocks_render,
        '_read_summary',
        lambda _path: {
            'status': 'failed',
            'start': '2026-03-10T11:52:23Z',
            'end': '2026-03-10T11:53:46Z',
            'report_commit': 'd4c5e3ef',
            'report_dirty': 'true',
            'targets': 'tests/unit/test_demo.py',
            'selected': '0',
            'deselected': '0',
            'total': '0',
        },
    )

    rendered = auto_blocks_render._render_status_metrics(tmp_path)  # noqa: SLF001

    assert '- Tests (latest junit): 1 total, 0 failed, 1 errors, 0 skipped' in rendered
    assert '- Test collection: collection summary unavailable' in rendered
    assert '- Test scope: explicit targets: tests/unit/test_demo.py' in rendered
    assert '- Coverage (line-rate): 86.43% vs fail-under 95.00% (below threshold)' in rendered
    assert (
        '- Test evidence: failed, end 2026-03-10T11:53:46Z, report commit d4c5e3ef, '
        'report dirty true'
    ) in rendered


def test_count_packages_uses_topology_keep_entries(tmp_path: Path) -> None:
    (tmp_path / 'packages' / 'di-effect-demo').mkdir(parents=True)
    (tmp_path / 'packages' / 'di-effect-retired').mkdir(parents=True)
    write_toml_text_file(
        tmp_path / '.config' / 'tooling' / 'repo' / 'package_metadata.toml',
        """
[defaults]
canonical_package = "di-effect-demo"

[[package]]
name = "di-effect-demo"
track = "shared"
role = "kernel"
disposition = "keep"
reason = "active package"

[[package]]
name = "di-effect-retired"
track = "shared"
role = "adapter"
disposition = "fold"
target = "di-effect-demo"
reason = "retired package"
""".strip()
        + '\n',
        ensure_parent=True,
    )

    assert auto_blocks_render._count_packages(tmp_path / 'packages') == 1  # noqa: SLF001
