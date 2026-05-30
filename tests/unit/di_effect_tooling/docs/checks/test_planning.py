"""Tests for ``di_effect_tooling.docs.checks.planning``."""

# ============================================================================
# Imports
# ============================================================================

import pytest

from di_effect_tooling.docs.checks.planning import DocCheckPlanRequest
from di_effect_tooling.docs.checks.planning import build_doc_check_steps
from di_effect_tooling.repo.runtime.commands.checks.control_plane.public import (
    build_control_plane_check_command,
)
from di_effect_tooling.repo.runtime.commands.checks.docs.commands import (
    build_docs_content_check_command,
)
from di_effect_tooling.repo.runtime.commands.checks.docs.commands import (
    build_docs_governance_check_command,
)
from di_effect_tooling.repo.runtime.commands.checks.docs.commands import (
    build_docs_quality_check_command,
)

# ============================================================================
# Private Helpers
# ============================================================================


def _steps(
    *,
    rel_all: list[str],
    rel_docs: list[str] | None = None,
    rel_ssot: list[str] | None = None,
    doc_jobs: int | None = None,
    mermaid_jobs: int | None = None,
    mermaid_cache: bool | None = None,
    mermaid_config: str | None = None,
    markdown_root: str | None = '.',
    docs_linkcheck_output: str | None = None,
    include_ssot: bool = False,
    include_linkcheck: bool = False,
    path_limited: bool = True,
    ssot_mode: str = 'fast',
) -> list[dict]:
    return build_doc_check_steps(
        rel_all=rel_all,
        rel_docs=rel_docs or [],
        rel_ssot=rel_ssot or [],
        doc_jobs=doc_jobs,
        mermaid_jobs=mermaid_jobs,
        mermaid_cache=mermaid_cache,
        mermaid_config=mermaid_config,
        markdown_root=markdown_root,
        docs_linkcheck_output=docs_linkcheck_output,
        include_ssot=include_ssot,
        include_linkcheck=include_linkcheck,
        path_limited=path_limited,
        ssot_mode=ssot_mode,
    )


def _steps_by_label(**kwargs: object) -> dict:
    return {step['label']: step for step in _steps(**kwargs)}


# ============================================================================
# Tests
# ============================================================================


def test_doc_check_plan_request_normalizes_scope_and_validates_modes() -> None:
    request = DocCheckPlanRequest(
        rel_all=[' docs/README.md '],
        rel_docs=[],
        rel_ssot=[],
        include_ssot=False,
        include_linkcheck=False,
        path_limited=True,
        ssot_mode='fast',
    )

    assert request.rel_all == ('docs/README.md',)
    assert request.rel_docs == ()
    assert request.ssot_mode == 'fast'

    with pytest.raises(ValueError, match='ssot_mode'):
        DocCheckPlanRequest(
            rel_all=[],
            rel_docs=[],
            rel_ssot=[],
            include_ssot=False,
            include_linkcheck=False,
            path_limited=True,
            ssot_mode='drift',
        )


def test_build_doc_check_steps_rejects_mixed_request_and_keyword_fields() -> None:
    request = DocCheckPlanRequest(
        rel_all=['docs/README.md'],
        rel_docs=['docs/README.md'],
        rel_ssot=[],
        include_ssot=False,
        include_linkcheck=False,
        path_limited=True,
        ssot_mode='fast',
    )

    with pytest.raises(TypeError, match='either request or keyword fields'):
        build_doc_check_steps(request, rel_all=['docs/README.md'])


def test_build_doc_check_steps_includes_doc_import_gate() -> None:
    by_label = _steps_by_label(
        rel_all=['docs/README.md'],
        rel_docs=['docs/README.md'],
    )

    assert by_label['Check doc imports']['command'] == build_docs_content_check_command(
        'doc-imports',
        'docs/README.md',
    )


def test_build_doc_check_steps_includes_integrity_gates_for_full_docs_scope() -> None:
    doc_path = 'docs/guides/reference/spec-workflow.md'

    by_label = _steps_by_label(
        rel_all=[doc_path],
        rel_docs=[doc_path],
        path_limited=False,
    )

    assert by_label['Check doc depth']['command'] == build_docs_quality_check_command(
        'doc-depth',
        '--root',
        'docs',
    )
    assert by_label['Check doc orphans']['command'] == build_docs_governance_check_command(
        'registry-orphans',
        '--registry',
        'docs/_meta/registry.toml',
        '--zones',
        'docs',
    )
    assert by_label['Check active doc/spec links'][
        'command'
    ] == build_docs_governance_check_command(
        'active-doc-links',
        doc_path,
    )


def test_build_doc_check_steps_omits_repo_wide_integrity_gates_for_path_limited_scope() -> None:
    doc_path = 'docs/guides/reference/spec-workflow.md'

    by_label = _steps_by_label(
        rel_all=[doc_path],
        rel_docs=[doc_path],
    )

    assert 'Check doc depth' not in by_label
    assert 'Check doc orphans' not in by_label
    assert by_label['Check active doc/spec links'][
        'command'
    ] == build_docs_governance_check_command(
        'active-doc-links',
        doc_path,
    )


def test_build_doc_check_steps_includes_repo_guidance_gates_for_guidance_scope() -> None:
    doc_path = 'docs/guides/reference/spec-workflow.md'

    by_label = _steps_by_label(
        rel_all=[doc_path],
        rel_docs=[doc_path],
    )

    assert by_label['Check doc path guidance']['command'] == build_docs_governance_check_command(
        'path-guidance',
        doc_path,
    )
    assert by_label['Check agent backend contract']['command'] == build_control_plane_check_command(
        'backend'
    )


def test_build_doc_check_steps_includes_doc_path_guidance_for_root_package_readme() -> None:
    doc_path = 'packages/README.md'

    by_label = _steps_by_label(
        rel_all=[doc_path],
    )

    assert by_label['Check doc path guidance']['command'] == build_docs_governance_check_command(
        'path-guidance',
        doc_path,
    )
    assert 'Check agent backend contract' not in by_label
    assert 'Check agent guide contract' not in by_label


def test_build_doc_check_steps_includes_doc_path_guidance_for_githooks_root_readme() -> None:
    doc_path = '.githooks/README.md'

    by_label = _steps_by_label(
        rel_all=[doc_path],
    )

    assert by_label['Check doc path guidance']['command'] == build_docs_governance_check_command(
        'path-guidance',
        doc_path,
    )
    assert 'Check agent backend contract' not in by_label
    assert 'Check agent guide contract' not in by_label


def test_build_doc_check_steps_includes_doc_path_guidance_for_root_system_readme() -> None:
    doc_path = 'system/README.md'

    by_label = _steps_by_label(
        rel_all=[doc_path],
    )

    assert by_label['Check doc path guidance']['command'] == build_docs_governance_check_command(
        'path-guidance',
        doc_path,
    )
    assert 'Check agent backend contract' not in by_label
    assert 'Check agent guide contract' not in by_label


def test_build_doc_check_steps_includes_agent_guide_contract_for_agent_entrypoint_scope() -> None:
    doc_path = 'AGENTS.md'

    by_label = _steps_by_label(
        rel_all=[doc_path],
    )

    assert by_label['Check agent backend contract']['command'] == build_control_plane_check_command(
        'backend'
    )
    assert by_label['Check agent guide contract']['command'] == build_control_plane_check_command(
        'guide'
    )


def test_build_doc_check_steps_omits_repo_guidance_gates_for_package_markdown_scope() -> None:
    package_doc = 'packages/di-effect-core/README.md'

    by_label = _steps_by_label(
        rel_all=[package_doc],
    )

    assert 'Check doc path guidance' not in by_label
    assert 'Check agent backend contract' not in by_label
    assert 'Check agent guide contract' not in by_label


def test_build_doc_check_steps_includes_filename_casing_for_repo_markdown_scope() -> None:
    by_label = _steps_by_label(
        rel_all=['AGENTS.md'],
    )

    assert by_label['Check doc filename casing']['command'] == build_docs_governance_check_command(
        'filename-casing',
        'AGENTS.md',
    )
    assert 'Check doc naming' not in by_label


def test_build_doc_check_steps_includes_doc_naming_for_docs_scope() -> None:
    path = 'docs/operations/release/release-notes-v0.4.0.md'
    by_label = _steps_by_label(
        rel_all=[path],
        rel_docs=[path],
    )

    assert by_label['Check doc naming']['command'] == build_docs_governance_check_command(
        'naming',
        '--root',
        'docs',
        path,
    )
    assert by_label['Check agent backend contract']['command'] == build_control_plane_check_command(
        'backend'
    )


def test_build_doc_check_steps_treats_root_changelog_as_repo_markdown_scope() -> None:
    path = 'CHANGELOG.md'
    by_label = _steps_by_label(
        rel_all=[path],
    )

    assert by_label['Check doc filename casing']['command'] == build_docs_governance_check_command(
        'filename-casing',
        path,
    )
    assert 'Check doc naming' not in by_label


def test_build_doc_check_steps_includes_agent_backend_contract_for_rules_scope() -> None:
    path = 'rules/guidelines/decision/quick-reference.md'
    by_label = _steps_by_label(
        rel_all=[path],
    )

    assert by_label['Check agent backend contract']['command'] == build_control_plane_check_command(
        'backend'
    )
    assert 'Check agent guide contract' not in by_label


def test_build_doc_check_steps_scopes_ssot_anchors_to_docs_root() -> None:
    path = 'docs/guides/reference/spec-workflow.md'
    by_label = _steps_by_label(
        rel_all=[path],
        rel_docs=[path],
        rel_ssot=[path],
        include_ssot=True,
        ssot_mode='full',
    )

    assert by_label['Check SSOT anchors']['command'] == build_docs_content_check_command(
        'doc-anchors',
        '--root',
        'docs',
        path,
    )


def test_build_doc_check_steps_includes_math_formula_gate() -> None:
    steps = _steps(
        rel_all=['docs/README.md'],
        rel_docs=['docs/README.md'],
    )
    by_label = {step['label']: step for step in steps}
    labels = [step['label'] for step in steps]

    assert 'Check markdown math formulas' in by_label
    assert 'Check markdown format idempotence' in by_label
    assert labels.index('Check markdown format (mdformat)') < labels.index(
        'Check markdown format idempotence'
    )
    assert labels.index('Check markdown format idempotence') < labels.index(
        'Check markdown math formulas'
    )
    assert labels.index('Check markdown math formulas') < labels.index('Check markdown format')
    assert by_label['Check markdown math formulas']['command'] == build_docs_content_check_command(
        'markdown-math-formulas',
        'docs/README.md',
    )


def test_build_doc_check_steps_includes_mermaid_for_path_limited_examples() -> None:
    steps = _steps(
        rel_all=['examples/README.md'],
        markdown_root=None,
    )
    mermaid_steps = [step for step in steps if step['label'] == 'Check Mermaid render']
    assert mermaid_steps
    command = mermaid_steps[0]['command']
    assert '--forbid-inline-neutral-theme' in command
    assert '--root' in command
    assert '.' in command
    assert 'examples/README.md' in command
