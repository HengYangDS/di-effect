"""Doc and reporting step slices for the policy step catalog.

Responsibility: Build the documentation-oriented policy step rows.
Usage: Imported by policy catalog composition helpers.
Boundary: Pure catalog assembly; no direct process execution.
"""

# ============================================================================
# Imports
# ============================================================================

import di_effect_tooling.repo.policy.model.constants as policy_constants
import di_effect_tooling.repo.policy.model.step_identity.repo.governance as policy_step_identity_governance
import di_effect_tooling.repo.policy.model.step_identity.workflow.docs as policy_step_identity_docs
from di_effect_tooling.repo.policy.catalog.model.context import PolicyStep
from di_effect_tooling.repo.policy.catalog.registry.steps import build_policy_step
from di_effect_tooling.repo.policy.catalog.registry.steps import build_policy_tool_command
from di_effect_tooling.repo.policy.catalog.registry.steps import build_policy_tool_step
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

# ============================================================================
# Types and Constants
# ============================================================================

_SSOT_METADATA_ROOT_FALLBACK_TARGETS = (
    'docs/architecture',
    'docs/guides',
    'docs/decisions/adr',
    'docs/decisions/dec',
    'docs/planning',
)
_DECISION_DRIFT_RADAR_REPORT_JSON = 'var/reports/governance/decision-drift-radar.json'
_DECISION_STALENESS_REPORT_JSON = 'var/reports/governance/decision-staleness-report.json'
_DECISION_SPOT_CHECK_REPORT_JSON = 'var/reports/governance/decision-spot-check-report.json'

# ============================================================================
# Public API
# ============================================================================


def build_docs_and_reporting_steps(
    *,
    docs_root_value: str,
    ssot_scan_targets: list[str],
    ssot_scan_targets_file: str | None,
    adr_targets: list[str],
    adr_targets_file: str | None,
    dec_targets: list[str],
    dec_targets_file: str | None,
    markdown_targets_for_checks: list[str],
    markdown_targets_file: str | None,
    mermaid_command: list[str],
) -> list[PolicyStep]:
    """Build doc and reporting policy steps from prepared local context."""
    return [
        build_policy_tool_step(
            'Generate compliance report',
            'repo.governance.report.compliance',
            requires=['text'],
            modes=[policy_constants.POLICY_MODE_FULL, policy_constants.POLICY_MODE_SCHEDULED],
            step_id=policy_step_identity_governance.STEP_ID_COMPLIANCE_REPORT,
        ),
        build_policy_tool_step(
            'Check compliance diff',
            'repo.governance.report.compliance-diff',
            '--reference',
            'resources/locks/format-compliance.lock.json',
            '--fail-on-new',
            requires=['text'],
            modes=[policy_constants.POLICY_MODE_SCHEDULED],
        ),
        build_policy_tool_step(
            'Generate format migration audit',
            'repo.governance.report.format-migration',
            requires=['text'],
            modes=[policy_constants.POLICY_MODE_FULL, policy_constants.POLICY_MODE_SCHEDULED],
            step_id=policy_step_identity_governance.STEP_ID_FORMAT_MIGRATION_REPORT,
        ),
        build_policy_step(
            'Check Mermaid label length',
            _with_targets_file(
                build_docs_content_check_command(
                    'mermaid-label-length',
                    '--root',
                    docs_root_value,
                    *ssot_scan_targets,
                ),
                ssot_scan_targets_file,
            ),
            requires=['docs_ssot_md'],
        ),
        build_policy_step(
            'Check doc anchors',
            _with_targets_file(
                build_docs_content_check_command('doc-anchors', *ssot_scan_targets),
                ssot_scan_targets_file,
            ),
            requires=['docs_ssot_md'],
        ),
        build_policy_step(
            'Check doc registry',
            _with_targets_file(
                build_docs_governance_check_command('registry-validation', *ssot_scan_targets),
                ssot_scan_targets_file,
            ),
            requires=['docs_ssot_md'],
        ),
        build_policy_step(
            'Check docs structure boundaries',
            build_docs_governance_check_command('structure-boundaries'),
            requires=['docs'],
        ),
        build_policy_step(
            'Check doc relation integrity',
            build_docs_governance_check_command('relation-integrity'),
            requires=['docs'],
        ),
        build_policy_step(
            'Check docs toctree',
            build_docs_tool_command('toctree', '--check'),
            requires=['docs'],
        ),
        build_policy_step(
            'Check ADR metadata',
            _with_targets_file(
                build_docs_quality_check_command('adr-metadata', *adr_targets)
                if adr_targets
                else build_docs_quality_check_command('adr-metadata'),
                adr_targets_file,
            ),
            requires=['docs_ssot_adr'],
        ),
        build_policy_step(
            'Check ADR code links',
            build_docs_quality_check_command('adr-code-links'),
            requires=['docs_ssot_adr', 'packages'],
        ),
        build_policy_step(
            'Check DEC metadata',
            _with_targets_file(
                build_docs_quality_check_command('dec-metadata', *dec_targets)
                if dec_targets
                else build_docs_quality_check_command('dec-metadata'),
                dec_targets_file,
            ),
            requires=['docs_ssot_dec'],
        ),
        build_policy_step(
            'Check DEC implementation links',
            build_docs_quality_check_command('dec-code-links'),
            requires=['docs_ssot_dec', 'packages'],
        ),
        build_policy_step(
            'Check decision integrity',
            build_docs_quality_check_command('decision-integrity'),
            requires=['docs_ssot_adr', 'docs_ssot_dec'],
        ),
        build_policy_step(
            'Check decision conflicts',
            build_docs_quality_check_command('decision-conflicts'),
            requires=['docs_ssot_adr', 'docs_ssot_dec'],
        ),
        build_policy_step(
            'Check decision version guard',
            build_docs_quality_check_command('decision-version-guard'),
            requires=['docs_ssot_adr', 'docs_ssot_dec'],
        ),
        build_policy_step(
            'Check decision artifacts',
            build_docs_quality_check_command('decision-artifacts'),
            requires=['docs_ssot_adr', 'docs_ssot_dec'],
        ),
        build_policy_step(
            'Check decision family symmetry',
            build_docs_quality_check_command('decision-family-symmetry'),
            requires=['docs_ssot_adr', 'docs_ssot_dec'],
        ),
        build_policy_step(
            'Check decision boundary',
            build_docs_quality_check_command('decision-boundary'),
            requires=['docs_ssot_adr', 'docs_ssot_dec'],
        ),
        build_policy_step(
            'Report decision staleness',
            build_docs_tool_command(
                'decision',
                'staleness',
                '--review-window-days',
                '90',
                '--report-json',
                _DECISION_STALENESS_REPORT_JSON,
            ),
            requires=['docs_ssot_adr', 'docs_ssot_dec'],
        ),
        build_policy_step(
            'Report decision drift radar',
            build_docs_tool_command(
                'decision',
                'drift',
                '--base-ref',
                'origin/dev',
                '--head-ref',
                'HEAD',
                '--report-json',
                _DECISION_DRIFT_RADAR_REPORT_JSON,
            ),
            requires=['docs_ssot_adr', 'docs_ssot_dec'],
        ),
        build_policy_step(
            'Report decision spot check',
            build_docs_tool_command(
                'decision',
                'spot-check',
                '--report-json',
                _DECISION_SPOT_CHECK_REPORT_JSON,
            ),
            requires=['docs_ssot_adr', 'docs_ssot_dec'],
        ),
        build_policy_step(
            'Check superseded ADR references',
            _with_targets_file(
                build_docs_quality_check_command('superseded-adr-refs', *ssot_scan_targets),
                ssot_scan_targets_file,
            ),
            requires=['docs_ssot_md'],
        ),
        build_policy_step(
            'Check markdown line breaks',
            _with_targets_file(
                build_docs_content_check_command(
                    'markdown-line-breaks',
                    *markdown_targets_for_checks,
                )
                if markdown_targets_for_checks
                else build_docs_content_check_command('markdown-line-breaks'),
                markdown_targets_file,
            ),
            requires=['markdown', 'lint_config'],
            step_id=policy_step_identity_docs.STEP_ID_DOCS_MARKDOWN_LINE_BREAKS,
        ),
        build_policy_step(
            'Check compact metric lines',
            _with_targets_file(
                build_docs_tool_command(
                    'normalize.markdown.compact-metrics',
                    '--check',
                    *markdown_targets_for_checks,
                )
                if markdown_targets_for_checks
                else build_docs_tool_command('normalize.markdown.compact-metrics', '--check'),
                markdown_targets_file,
            ),
            requires=['markdown'],
        ),
        build_policy_step(
            'Check markdown format (mdformat)',
            _with_targets_file(
                build_policy_tool_command(
                    'docs.format.markdown',
                    '--check',
                    '--include-ssot',
                    *markdown_targets_for_checks,
                )
                if markdown_targets_for_checks
                else build_policy_tool_command(
                    'docs.format.markdown',
                    '--check',
                    '--include-ssot',
                ),
                markdown_targets_file,
            ),
            requires=['markdown', 'lint_config'],
            step_id=policy_step_identity_docs.STEP_ID_DOCS_MARKDOWN_MDFORMAT,
        ),
        build_policy_step(
            'Check markdown math formulas',
            _with_targets_file(
                build_docs_content_check_command(
                    'markdown-math-formulas',
                    *markdown_targets_for_checks,
                )
                if markdown_targets_for_checks
                else build_docs_content_check_command('markdown-math-formulas'),
                markdown_targets_file,
            ),
            requires=['markdown', 'lint_config'],
            step_id=policy_step_identity_docs.STEP_ID_DOCS_MARKDOWN_MATH_FORMULAS,
        ),
        build_policy_step(
            'Check markdown reference labels',
            _with_targets_file(
                build_docs_content_check_command(
                    'reference-labels',
                    *markdown_targets_for_checks,
                )
                if markdown_targets_for_checks
                else build_docs_content_check_command('reference-labels'),
                markdown_targets_file,
            ),
            requires=['markdown', 'lint_config'],
            step_id=policy_step_identity_docs.STEP_ID_DOCS_MARKDOWN_REFERENCE_LABELS,
        ),
        build_policy_step(
            'Check markdown format',
            _with_targets_file(
                build_docs_quality_check_command('markdown-format', *markdown_targets_for_checks)
                if markdown_targets_for_checks
                else build_docs_quality_check_command('markdown-format'),
                markdown_targets_file,
            ),
            requires=['markdown', 'lint_config'],
            step_id=policy_step_identity_docs.STEP_ID_DOCS_MARKDOWN_FORMAT,
        ),
        build_policy_step(
            'Check markdown structure',
            _with_targets_file(
                build_docs_content_check_command(
                    'markdown-structure',
                    *markdown_targets_for_checks,
                )
                if markdown_targets_for_checks
                else build_docs_content_check_command('markdown-structure'),
                markdown_targets_file,
            ),
            requires=['markdown', 'lint_config'],
            step_id=policy_step_identity_docs.STEP_ID_DOCS_MARKDOWN_STRUCTURE,
        ),
        build_policy_step(
            'Check markdown lint',
            _with_targets_file(
                _build_markdown_lint_command(markdown_targets_for_checks),
                markdown_targets_file,
            ),
            requires=['markdown', 'lint_config'],
            step_id=policy_step_identity_docs.STEP_ID_DOCS_MARKDOWN_LINT,
        ),
        build_policy_step(
            'Check Mermaid render',
            mermaid_command,
            requires=['docs', 'lint_config'],
            step_id=policy_step_identity_docs.STEP_ID_DOCS_MERMAID_RENDER,
        ),
        build_policy_step(
            'Check Sphinx Mermaid artifacts',
            build_docs_quality_check_command('sphinx-mermaid-artifacts'),
            requires=['docs'],
            modes=[policy_constants.POLICY_MODE_FULL, policy_constants.POLICY_MODE_SCHEDULED],
            step_id=policy_step_identity_docs.STEP_ID_DOCS_SPHINX_MERMAID_ARTIFACTS,
        ),
        build_policy_tool_step(
            'Run full doc checks',
            'docs.check.run',
            requires=['docs'],
            modes=[policy_constants.POLICY_MODE_SCHEDULED],
        ),
        build_policy_step(
            'Check SSOT metadata',
            _with_targets_file(
                _build_ssot_metadata_command(ssot_scan_targets),
                ssot_scan_targets_file,
            ),
            requires=['docs_ssot_md'],
            step_id=policy_step_identity_docs.STEP_ID_DOCS_SSOT_METADATA,
        ),
        build_policy_step(
            'Check version history',
            _with_targets_file(
                build_docs_quality_check_command('version-history', *ssot_scan_targets),
                ssot_scan_targets_file,
            ),
            requires=['docs_ssot_md'],
            step_id=policy_step_identity_docs.STEP_ID_DOCS_VERSION_HISTORY,
        ),
        build_policy_step(
            'Check language boundaries in repository docs',
            build_docs_quality_check_command('no-cjk'),
            requires=['docs'],
        ),
        build_policy_tool_step(
            'Check design doc counts',
            'docs.sync.design-doc-counts',
            '--check',
            requires=['docs_ssot_md'],
            modes=[policy_constants.POLICY_MODE_FULL, policy_constants.POLICY_MODE_SCHEDULED],
        ),
    ]


# ============================================================================
# Private Helpers
# ============================================================================


def _build_ssot_metadata_command(ssot_scan_targets: list[str]) -> list[str]:
    command = build_docs_quality_check_command('ssot-metadata')
    normalized_targets = tuple(str(path).strip().rstrip('/') for path in ssot_scan_targets)
    if normalized_targets and set(normalized_targets) == set(_SSOT_METADATA_ROOT_FALLBACK_TARGETS):
        return [*command, '--all', '--warn-only']
    return [*command, *ssot_scan_targets]


def _build_markdown_lint_command(markdown_targets_for_checks: list[str]) -> list[str]:
    if markdown_targets_for_checks:
        return build_docs_quality_check_command(
            'markdown-lint',
            '--cache',
            *markdown_targets_for_checks,
        )
    return build_docs_quality_check_command('markdown-lint')


def _with_targets_file(command: list[str], targets_file: str | None) -> list[str]:
    if not targets_file:
        return command
    return [*command, '--targets-file', targets_file]
