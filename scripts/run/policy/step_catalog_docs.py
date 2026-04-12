"""Doc and reporting step slices for the policy step catalog."""

# ============================================================================
# Imports
# ============================================================================

import sys
from typing import TYPE_CHECKING
from typing import List

from scripts.run import doc_checks_markdown_lint
from scripts.run.policy import constants as policy_constants
from scripts.run.policy import shared as policy_shared

# ============================================================================
# Type Checking
# ============================================================================

if TYPE_CHECKING:
    from typing import Any

    docs_and_reporting_steps: Any

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'docs_and_reporting_steps',
]

# ============================================================================
# Helpers
# ============================================================================

_SSOT_METADATA_ROOT_FALLBACK_TARGETS = (
    'docs/architecture',
    'docs/guides',
    'docs/adr',
    'docs/dec',
    'docs/planning',
)


def _build_ssot_metadata_command(ssot_scan_targets: List[str]) -> List[str]:
    """Build the SSOT metadata command for targeted or full-tree scans."""
    command = [sys.executable, 'scripts/checks/check_ssot_metadata.py']
    normalized_targets = tuple(str(path).strip().rstrip('/') for path in ssot_scan_targets)
    if normalized_targets and set(normalized_targets) == set(_SSOT_METADATA_ROOT_FALLBACK_TARGETS):
        return [*command, '--all', '--warn-only']
    return [*command, *ssot_scan_targets]


def _docs_and_reporting_steps(
    *,
    docs_root_value: str,
    ssot_scan_targets: List[str],
    adr_targets: List[str],
    markdown_targets_for_checks: List[str],
    mermaid_command: List[str],
) -> List[dict]:
    """Build doc and reporting policy steps from prepared local context."""
    return [
        policy_shared.make_step(
            'Generate compliance report',
            [sys.executable, 'scripts/run/run_compliance_report.py'],
            requires=['text'],
            modes=[policy_constants.POLICY_MODE_FULL, policy_constants.POLICY_MODE_SCHEDULED],
        ),
        policy_shared.make_step(
            'Check compliance diff',
            [
                sys.executable,
                'scripts/maintenance/diff_compliance_report.py',
                '--baseline',
                'resources/locks/format-compliance.baseline.json',
                '--fail-on-new',
            ],
            requires=['text'],
            modes=[policy_constants.POLICY_MODE_SCHEDULED],
        ),
        policy_shared.make_step(
            'Generate format migration audit',
            [sys.executable, 'scripts/maintenance/format_migration_audit.py'],
            requires=['text'],
            modes=[policy_constants.POLICY_MODE_FULL, policy_constants.POLICY_MODE_SCHEDULED],
        ),
        policy_shared.make_step(
            'Check Mermaid label length',
            [
                sys.executable,
                'scripts/checks/check_mermaid_label_len.py',
                '--root',
                docs_root_value,
                *ssot_scan_targets,
            ],
            requires=['docs_ssot_md'],
        ),
        policy_shared.make_step(
            'Check doc anchors',
            [sys.executable, 'scripts/checks/check_doc_anchors.py', *ssot_scan_targets],
            requires=['docs_ssot_md'],
        ),
        policy_shared.make_step(
            'Check doc registry',
            [sys.executable, 'scripts/checks/check_doc_registry.py', *ssot_scan_targets],
            requires=['docs_ssot_md'],
        ),
        policy_shared.make_step(
            'Check docs toctree',
            [sys.executable, 'scripts/maintenance/generate_docs_toctree.py', '--check'],
            requires=['docs'],
        ),
        policy_shared.make_step(
            'Check ADR metadata',
            [sys.executable, 'scripts/checks/check_adr_metadata.py', *adr_targets]
            if adr_targets
            else [sys.executable, 'scripts/checks/check_adr_metadata.py'],
            requires=['docs_ssot_adr'],
        ),
        policy_shared.make_step(
            'Check ADR code links',
            [sys.executable, 'scripts/checks/check_adr_code_links.py'],
            requires=['docs_ssot_adr', 'packages'],
        ),
        policy_shared.make_step(
            'Check superseded ADR references',
            [sys.executable, 'scripts/checks/check_superseded_adr_refs.py', *ssot_scan_targets],
            requires=['docs_ssot_md'],
        ),
        policy_shared.make_step(
            'Check markdown line breaks',
            [
                sys.executable,
                'scripts/checks/check_markdown_line_breaks.py',
                *markdown_targets_for_checks,
            ]
            if markdown_targets_for_checks
            else [sys.executable, 'scripts/checks/check_markdown_line_breaks.py'],
            requires=['markdown', 'lint_config'],
        ),
        policy_shared.make_step(
            'Check compact metric lines',
            [
                sys.executable,
                'scripts/maintenance/normalize_markdown_compact_metrics.py',
                '--check',
                *markdown_targets_for_checks,
            ]
            if markdown_targets_for_checks
            else [
                sys.executable,
                'scripts/maintenance/normalize_markdown_compact_metrics.py',
                '--check',
            ],
            requires=['markdown'],
        ),
        policy_shared.make_step(
            'Check markdown format (mdformat)',
            [
                sys.executable,
                '-m',
                'scripts.run.run_markdown_format',
                '--check',
                '--include-ssot',
                *markdown_targets_for_checks,
            ]
            if markdown_targets_for_checks
            else [
                sys.executable,
                '-m',
                'scripts.run.run_markdown_format',
                '--check',
                '--include-ssot',
            ],
            requires=['markdown', 'lint_config'],
        ),
        policy_shared.make_step(
            'Check markdown math formulas',
            [
                sys.executable,
                'scripts/checks/check_markdown_math_formulas.py',
                *markdown_targets_for_checks,
            ]
            if markdown_targets_for_checks
            else [sys.executable, 'scripts/checks/check_markdown_math_formulas.py'],
            requires=['markdown', 'lint_config'],
        ),
        policy_shared.make_step(
            'Check markdown format',
            [
                sys.executable,
                'scripts/checks/check_markdown_format.py',
                *markdown_targets_for_checks,
            ]
            if markdown_targets_for_checks
            else [sys.executable, 'scripts/checks/check_markdown_format.py'],
            requires=['markdown', 'lint_config'],
        ),
        policy_shared.make_step(
            'Check markdown structure',
            [
                sys.executable,
                'scripts/checks/check_markdown_structure.py',
                *markdown_targets_for_checks,
            ]
            if markdown_targets_for_checks
            else [sys.executable, 'scripts/checks/check_markdown_structure.py'],
            requires=['markdown', 'lint_config'],
        ),
        policy_shared.make_step(
            'Check markdown lint',
            doc_checks_markdown_lint.build_markdownlint_command(markdown_targets_for_checks),
            requires=['markdown', 'lint_config'],
        ),
        policy_shared.make_step(
            'Check Mermaid render',
            mermaid_command,
            requires=['docs', 'lint_config'],
        ),
        policy_shared.make_step(
            'Run full doc checks',
            [sys.executable, 'scripts/run/run_doc_checks.py'],
            requires=['docs'],
            modes=[policy_constants.POLICY_MODE_SCHEDULED],
        ),
        policy_shared.make_step(
            'Check SSOT metadata',
            _build_ssot_metadata_command(ssot_scan_targets),
            requires=['docs_ssot_md'],
        ),
        policy_shared.make_step(
            'Check pipeline specs',
            [sys.executable, 'scripts/checks/check_pipeline_specs.py'],
            requires=['packages', 'examples'],
        ),
        policy_shared.make_step(
            'Check version history',
            [sys.executable, 'scripts/checks/check_version_history.py', *ssot_scan_targets],
            requires=['docs_ssot_md'],
        ),
        policy_shared.make_step(
            'Check CJK in SSOT docs',
            [sys.executable, 'scripts/checks/check_no_cjk.py', *ssot_scan_targets],
            requires=['docs_ssot_md'],
        ),
        policy_shared.make_step(
            'Check design doc counts',
            [sys.executable, 'scripts/sync/update_design_doc_counts.py', '--check'],
            requires=['docs_ssot_md'],
            modes=[policy_constants.POLICY_MODE_FULL, policy_constants.POLICY_MODE_SCHEDULED],
        ),
    ]


def __getattr__(name: str):
    """Expose stable doc-step helpers without public alias shims."""
    if name == 'docs_and_reporting_steps':
        return _docs_and_reporting_steps
    raise AttributeError(name)


# ============================================================================
# Module State
# ============================================================================

globals()['docs_and_reporting_steps'] = _docs_and_reporting_steps
