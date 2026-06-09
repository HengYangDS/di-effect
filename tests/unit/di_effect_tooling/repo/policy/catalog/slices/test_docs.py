"""Tests for `di_effect_tooling.repo.policy.catalog.slices.docs`."""

# ============================================================================
# Imports
# ============================================================================

import di_effect_tooling.repo.policy.catalog.slices.docs as module
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_command,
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
from di_effect_tooling.repo.runtime.commands.checks.docs.commands import build_docs_tool_command
from di_effect_tooling.workflow.execution.primitives.policy_runtime import should_run_step

# ============================================================================
# Private Helpers
# ============================================================================


def _docs_tool(*args: str) -> list[str]:
    tool_id = '.'.join(('docs', *args[:3]))
    return build_docs_tool_command(tool_id, *args[3:])


# ============================================================================
# Tests
# ============================================================================


def test_build_ssot_metadata_command_keeps_changed_scope_targets() -> None:
    command = module._build_ssot_metadata_command(  # noqa: SLF001
        ['docs/guides/reference/spec-workflow.md'],
    )

    assert command == build_docs_quality_check_command(
        'ssot-metadata',
        'docs/guides/reference/spec-workflow.md',
    )


def test_build_ssot_metadata_command_degrades_root_fallback_to_warn_only_full_scan() -> None:
    command = module._build_ssot_metadata_command(  # noqa: SLF001
        [
            'docs/architecture',
            'docs/guides',
            'docs/decisions/adr',
            'docs/decisions/dec',
            'docs/planning',
        ],
    )

    assert command == build_docs_quality_check_command('ssot-metadata', '--all', '--warn-only')


def test_build_markdown_lint_command_uses_scoped_runner() -> None:
    command = module._build_markdown_lint_command(  # noqa: SLF001
        ['docs/guides/reference/spec-workflow.md'],
    )

    assert command == build_docs_quality_check_command(
        'markdown-lint',
        '--cache',
        'docs/guides/reference/spec-workflow.md',
    )


def test_build_docs_and_reporting_steps_use_module_entrypoints() -> None:
    target = 'docs/guides/reference/spec-workflow.md'
    adr_target = 'docs/decisions/adr/accepted/adr-001.md'
    dec_target = 'docs/decisions/dec/accepted/dec-001.md'
    mermaid_command = build_docs_quality_check_command('mermaid-render', '--root', 'docs', target)
    steps = module.build_docs_and_reporting_steps(
        docs_root_value='docs',
        ssot_scan_targets=[target],
        ssot_scan_targets_file=None,
        adr_targets=[adr_target],
        adr_targets_file=None,
        dec_targets=[dec_target],
        dec_targets_file=None,
        markdown_targets_for_checks=[target],
        markdown_targets_file=None,
        mermaid_command=mermaid_command,
    )
    by_label = {step['label']: step for step in steps}

    expected_exact = {
        'Generate compliance report': [
            *build_command_plane_tool_command('repo.governance.report.compliance'),
        ],
        'Check compliance diff': [
            *build_command_plane_tool_command('repo.governance.report.compliance-diff'),
            '--reference',
            'resources/locks/format-compliance.lock.json',
            '--fail-on-new',
        ],
        'Generate format migration audit': [
            *build_command_plane_tool_command('repo.governance.report.format-migration'),
        ],
        'Check Mermaid label length': build_docs_content_check_command(
            'mermaid-label-length',
            '--root',
            'docs',
            target,
        ),
        'Check doc anchors': build_docs_content_check_command('doc-anchors', target),
        'Check doc registry': build_docs_governance_check_command('registry-validation', target),
        'Check docs structure boundaries': build_docs_governance_check_command(
            'structure-boundaries'
        ),
        'Check doc relation integrity': build_docs_governance_check_command('relation-integrity'),
        'Check ADR metadata': build_docs_quality_check_command('adr-metadata', adr_target),
        'Check ADR code links': build_docs_quality_check_command('adr-code-links'),
        'Check DEC metadata': build_docs_quality_check_command('dec-metadata', dec_target),
        'Check DEC implementation links': build_docs_quality_check_command('dec-code-links'),
        'Check decision integrity': build_docs_quality_check_command('decision-integrity'),
        'Check decision artifacts': build_docs_quality_check_command('decision-artifacts'),
        'Check decision family symmetry': build_docs_quality_check_command(
            'decision-family-symmetry'
        ),
        'Check decision version guard': build_docs_quality_check_command('decision-version-guard'),
        'Check decision boundary': build_docs_quality_check_command('decision-boundary'),
        'Report decision staleness': build_docs_tool_command(
            'decision',
            'staleness',
            '--review-window-days',
            '90',
            '--report-json',
            'var/reports/governance/decision-staleness-report.json',
        ),
        'Report decision drift radar': build_docs_tool_command(
            'decision',
            'drift',
            '--base-ref',
            'origin/dev',
            '--head-ref',
            'HEAD',
            '--report-json',
            'var/reports/governance/decision-drift-radar.json',
        ),
        'Report decision spot check': build_docs_tool_command(
            'decision',
            'spot-check',
            '--report-json',
            'var/reports/governance/decision-spot-check-report.json',
        ),
        'Check superseded ADR references': build_docs_quality_check_command(
            'superseded-adr-refs', target
        ),
        'Check markdown line breaks': build_docs_content_check_command(
            'markdown-line-breaks', target
        ),
        'Check compact metric lines': _docs_tool(
            'normalize',
            'markdown',
            'compact-metrics',
            '--check',
            target,
        ),
        'Check markdown math formulas': build_docs_content_check_command(
            'markdown-math-formulas', target
        ),
        'Check markdown reference labels': build_docs_content_check_command(
            'reference-labels', target
        ),
        'Check markdown format': build_docs_quality_check_command('markdown-format', target),
        'Check markdown structure': build_docs_content_check_command('markdown-structure', target),
        'Check version history': build_docs_quality_check_command('version-history', target),
        'Check Sphinx Mermaid artifacts': build_docs_quality_check_command(
            'sphinx-mermaid-artifacts'
        ),
        'Check language boundaries in repository docs': build_docs_quality_check_command('no-cjk'),
        'Check design doc counts': [
            *build_command_plane_tool_command(
                'docs.sync.design-doc-counts',
            ),
            '--check',
        ],
    }

    for label, command in expected_exact.items():
        assert by_label[label]['command'] == command

    structure_step = by_label['Check docs structure boundaries']
    assert structure_step['requires'] == ['docs']
    assert structure_step['modes'] == []
    for policy_mode in (
        module.policy_constants.POLICY_MODE_FAST,
        module.policy_constants.POLICY_MODE_LOCAL,
        module.policy_constants.POLICY_MODE_FULL,
        module.policy_constants.POLICY_MODE_SCHEDULED,
    ):
        assert should_run_step(
            structure_step,
            changed_only=True,
            flags={'docs': True},
            changed_files=['docs/README.md'],
            policy_mode=policy_mode,
        )
    assert not should_run_step(
        structure_step,
        changed_only=True,
        flags={'docs': False},
        changed_files=['packages/demo.py'],
        policy_mode=module.policy_constants.POLICY_MODE_FAST,
    )

    assert by_label['Check markdown lint']['command'] == build_docs_quality_check_command(
        'markdown-lint',
        '--cache',
        target,
    )
    assert (
        by_label['Check markdown reference labels']['step_id']
        == module.policy_step_identity_docs.STEP_ID_DOCS_MARKDOWN_REFERENCE_LABELS
    )
    assert by_label['Check Mermaid render']['command'] == mermaid_command
    assert by_label['Check Sphinx Mermaid artifacts']['modes'] == [
        module.policy_constants.POLICY_MODE_FULL,
        module.policy_constants.POLICY_MODE_SCHEDULED,
    ]
    assert (
        by_label['Check Sphinx Mermaid artifacts']['step_id']
        == module.policy_step_identity_docs.STEP_ID_DOCS_SPHINX_MERMAID_ARTIFACTS
    )


def test_build_docs_and_reporting_steps_pass_target_files() -> None:
    mermaid_command = build_docs_quality_check_command(
        'mermaid-render',
        '--root',
        'docs',
        '--targets-file',
        'var/cache/policy/scoped_targets/docs.txt',
    )
    steps = module.build_docs_and_reporting_steps(
        docs_root_value='docs',
        ssot_scan_targets=[],
        ssot_scan_targets_file='var/cache/policy/scoped_targets/ssot.txt',
        adr_targets=[],
        adr_targets_file='var/cache/policy/scoped_targets/adr.txt',
        dec_targets=[],
        dec_targets_file='var/cache/policy/scoped_targets/dec.txt',
        markdown_targets_for_checks=[],
        markdown_targets_file='var/cache/policy/scoped_targets/markdown.txt',
        mermaid_command=mermaid_command,
    )
    by_label = {step['label']: step for step in steps}

    assert by_label['Check doc anchors']['command'] == [
        *build_docs_content_check_command('doc-anchors'),
        '--targets-file',
        'var/cache/policy/scoped_targets/ssot.txt',
    ]
    assert by_label['Check ADR metadata']['command'] == [
        *build_docs_quality_check_command('adr-metadata'),
        '--targets-file',
        'var/cache/policy/scoped_targets/adr.txt',
    ]
    assert by_label['Check DEC metadata']['command'] == [
        *build_docs_quality_check_command('dec-metadata'),
        '--targets-file',
        'var/cache/policy/scoped_targets/dec.txt',
    ]
    assert by_label['Check markdown lint']['command'] == [
        *build_docs_quality_check_command('markdown-lint'),
        '--targets-file',
        'var/cache/policy/scoped_targets/markdown.txt',
    ]
    assert by_label['Check markdown reference labels']['command'] == [
        *build_docs_content_check_command('reference-labels'),
        '--targets-file',
        'var/cache/policy/scoped_targets/markdown.txt',
    ]
    assert by_label['Check doc relation integrity']['command'] == (
        build_docs_governance_check_command('relation-integrity')
    )
    assert by_label['Check docs structure boundaries']['command'] == (
        build_docs_governance_check_command('structure-boundaries')
    )
    assert by_label['Check Mermaid render']['command'] == mermaid_command
    assert by_label['Check Sphinx Mermaid artifacts']['command'] == (
        build_docs_quality_check_command('sphinx-mermaid-artifacts')
    )
