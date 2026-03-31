"""Tests for doc integrity gate wiring in scripts.run.doc_checks_plan."""

# ============================================================================
# Imports
# ============================================================================

from scripts.run import doc_checks_plan

# ============================================================================
# Tests
# ============================================================================


def test_build_doc_check_steps_includes_integrity_gates_for_full_docs_scope():
    doc_path = 'docs/guides/reference/spec-workflow.md'

    steps = doc_checks_plan.build_doc_check_steps(
        rel_all=[doc_path],
        rel_docs=[doc_path],
        rel_ssot=[],
        doc_jobs=None,
        mermaid_jobs=None,
        mermaid_cache=None,
        mermaid_config=None,
        markdown_root='.',
        docs_linkcheck_output=None,
        include_ssot=False,
        include_linkcheck=False,
        path_limited=False,
        ssot_mode='fast',
    )
    by_label = {step['label']: step for step in steps}

    assert by_label['Check doc depth']['command'] == [
        doc_checks_plan.sys.executable,
        '-m',
        'scripts.checks.check_doc_depth',
        '--root',
        'docs',
    ]
    assert by_label['Check doc orphans']['command'] == [
        doc_checks_plan.sys.executable,
        '-m',
        'scripts.checks.check_doc_orphan',
        '--registry',
        'docs/_meta/registry.toml',
        '--zones',
        'docs',
    ]
    assert by_label['Check active doc/spec links']['command'] == [
        doc_checks_plan.sys.executable,
        '-m',
        'scripts.checks.check_active_doc_spec_links',
        doc_path,
    ]
    assert by_label['Check doc auto blocks']['command'] == [
        doc_checks_plan.sys.executable,
        '-m',
        'scripts.maintenance.update_doc_auto_blocks',
        '--check',
    ]
    assert by_label['Check reference breaks']['command'] == [
        doc_checks_plan.sys.executable,
        '-m',
        'scripts.maintenance.normalize_markdown_reference_breaks',
        '--check',
    ]
    assert by_label['Check opaque stage markers']['command'] == [
        doc_checks_plan.sys.executable,
        '-m',
        'scripts.checks.check_opaque_stage_markers',
    ]


def test_build_doc_check_steps_omits_repo_wide_integrity_gates_for_path_limited_scope():
    doc_path = 'docs/guides/reference/spec-workflow.md'

    steps = doc_checks_plan.build_doc_check_steps(
        rel_all=[doc_path],
        rel_docs=[doc_path],
        rel_ssot=[],
        doc_jobs=None,
        mermaid_jobs=None,
        mermaid_cache=None,
        mermaid_config=None,
        markdown_root='.',
        docs_linkcheck_output=None,
        include_ssot=False,
        include_linkcheck=False,
        path_limited=True,
        ssot_mode='fast',
    )
    by_label = {step['label']: step for step in steps}

    assert 'Check doc depth' not in by_label
    assert 'Check doc orphans' not in by_label
    assert 'Check doc auto blocks' not in by_label
    assert 'Check reference breaks' not in by_label
    assert 'Check opaque stage markers' not in by_label
    assert by_label['Check active doc/spec links']['command'] == [
        doc_checks_plan.sys.executable,
        '-m',
        'scripts.checks.check_active_doc_spec_links',
        doc_path,
    ]


def test_build_doc_check_steps_includes_fast_ssot_metadata_gate_for_changed_ssot_scope():
    doc_path = 'docs/guides/reference/spec-workflow.md'

    steps = doc_checks_plan.build_doc_check_steps(
        rel_all=[doc_path],
        rel_docs=[doc_path],
        rel_ssot=[doc_path],
        doc_jobs=None,
        mermaid_jobs=None,
        mermaid_cache=None,
        mermaid_config=None,
        markdown_root='.',
        docs_linkcheck_output=None,
        include_ssot=True,
        include_linkcheck=False,
        path_limited=True,
        ssot_mode='fast',
    )
    by_label = {step['label']: step for step in steps}

    assert by_label['Check SSOT metadata']['command'] == [
        doc_checks_plan.sys.executable,
        '-m',
        'scripts.checks.check_ssot_metadata',
        doc_path,
    ]


def test_build_doc_check_steps_uses_warn_only_ssot_metadata_for_repo_wide_full_scan():
    steps = doc_checks_plan.build_doc_check_steps(
        rel_all=[],
        rel_docs=[],
        rel_ssot=[],
        doc_jobs=None,
        mermaid_jobs=None,
        mermaid_cache=None,
        mermaid_config=None,
        markdown_root='.',
        docs_linkcheck_output=None,
        include_ssot=True,
        include_linkcheck=False,
        path_limited=False,
        ssot_mode='full',
    )
    by_label = {step['label']: step for step in steps}

    assert by_label['Check SSOT metadata (warn-only)']['command'] == [
        doc_checks_plan.sys.executable,
        '-m',
        'scripts.checks.check_ssot_metadata',
        '--all',
        '--warn-only',
    ]
