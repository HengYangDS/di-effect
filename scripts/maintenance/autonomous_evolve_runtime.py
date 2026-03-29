"""Runtime helper functions for autonomous evolve workflow."""

# ============================================================================
# Imports
# ============================================================================

import sys
from typing import Dict
from typing import List
from typing import Optional
from typing import Set
from typing import Tuple

from di_effect_tooling.process.commands import run_command

# ============================================================================
# Helpers
# ============================================================================


def _safe_id(value: Optional[str]) -> str:
    """Return safe ID."""
    if not value:
        return 'autonomous'
    cleaned: List[str] = []
    for ch in value:
        if ch.isalnum() or ch in ('-', '_'):
            cleaned.append(ch)
        else:
            cleaned.append('_')
    candidate = ''.join(cleaned).strip('_')
    return candidate or 'autonomous'


def _git_status() -> List[str]:
    """Return git status."""
    try:
        result = run_command(['git', 'status', '--porcelain'], capture_output=True)
    except OSError:
        return []
    if result.returncode != 0:
        return []
    return [line for line in result.stdout.splitlines() if line.strip()]


def _should_step(skip: bool, default: bool) -> bool:
    """Return whether step."""
    return default and not skip


def _build_policy_command(mode: str) -> List[str]:
    """Build policy command."""
    command = [sys.executable, 'scripts/run/run_policy.py']
    if mode == 'fast':
        command.append('--fast')
    elif mode == 'changed':
        command.append('--changed-only')
    return command


def _build_test_command(mode: str) -> Optional[List[str]]:
    """Build test command."""
    if mode == 'none':
        return None
    command = [sys.executable, 'scripts/run/run_tests.py']
    if mode == 'fast':
        command.append('--fast')
    return command


def _sync_apply_mode(skill_tune_profile: str) -> Tuple[str, int]:
    """Map tune profile to unattended apply mode for task sync."""
    if skill_tune_profile == 'interactive':
        return ['full', 0]
    if skill_tune_profile == 'supervised':
        return ['canary', 2]
    return ['canary', 1]


def _sync_steps(
    *,
    include_docs: bool,
    skill_tune_profile: str,
    mcp_profile: str,
    sync_doc_step_names: Set[str],
    skills_policy_json: str,
    refactor_policy_json: str,
) -> List[Dict[str, object]]:
    """Return sync steps."""
    apply_mode, canary_create_limit = _sync_apply_mode(skill_tune_profile)
    destructive_create_limit = 1 if apply_mode == 'canary' else 0
    sync_skill_command: List[str] = [
        sys.executable,
        'scripts/maintenance/sync_skill_evolution_tasks.py',
        '--apply',
        '--policy-json',
        skills_policy_json,
        '--apply-mode',
        str(apply_mode),
    ]
    if apply_mode == 'canary':
        sync_skill_command.extend(['--canary-create-limit', str(canary_create_limit)])
    sync_refactor_command: List[str] = [
        sys.executable,
        'scripts/maintenance/sync_refactor_opportunity_tasks.py',
        '--apply',
        '--policy-json',
        refactor_policy_json,
        '--apply-mode',
        str(apply_mode),
    ]
    if apply_mode == 'canary':
        sync_refactor_command.extend(
            [
                '--canary-create-limit',
                str(canary_create_limit),
                '--destructive-create-limit',
                str(destructive_create_limit),
            ]
        )
    steps: List[Dict[str, object]] = [
        {
            'name': 'mcp_gate_validate',
            'command': [
                sys.executable,
                '-m',
                'di_effect_tooling.mcp',
                'gate',
                '--profile',
                mcp_profile,
                '--stage',
                'validate',
                '--strict',
                '--json',
            ],
        },
        {
            'name': 'harden_collaboration',
            'command': [
                sys.executable,
                'scripts/maintenance/harden_collaboration.py',
                '--apply',
                '--refresh-cli-metadata',
            ],
        },
        {
            'name': 'sync_tooling_lists',
            'command': [sys.executable, 'scripts/sync/sync_tooling_lists.py'],
        },
        {
            'name': 'sync_package_metadata',
            'command': [sys.executable, 'scripts/sync/sync_package_metadata.py'],
        },
        {
            'name': 'sync_package_metadata_policy',
            'command': [sys.executable, 'scripts/sync/sync_package_metadata_policy.py'],
        },
        {
            'name': 'sync_format_selection_guide',
            'command': [sys.executable, 'scripts/sync/sync_format_selection_guide.py'],
        },
        {
            'name': 'sync_package_build_targets',
            'command': [sys.executable, 'scripts/sync/sync_package_build_targets.py'],
        },
        {
            'name': 'generate_dev_requirements',
            'command': [sys.executable, 'scripts/generate/generate_dev_requirements.py'],
        },
        {
            'name': 'generate_optional_requirement_groups',
            'command': [sys.executable, 'scripts/generate/generate_optional_requirement_groups.py'],
        },
        {
            'name': 'generate_policy_appendix',
            'command': [sys.executable, 'scripts/generate/generate_policy_appendix.py'],
        },
        {
            'name': 'export_policy_registry_json',
            'command': [sys.executable, 'scripts/generate/export_policy_registry_json.py'],
        },
        {
            'name': 'run_compliance_report',
            'command': [sys.executable, 'scripts/run/run_compliance_report.py'],
        },
        {
            'name': 'format_migration_audit',
            'command': [sys.executable, 'scripts/maintenance/format_migration_audit.py'],
        },
        {
            'name': 'style_opportunity_autopilot',
            'command': [
                sys.executable,
                '-m',
                'scripts.maintenance.style_opportunity_autopilot',
                '--apply',
            ],
        },
        {
            'name': 'run_markdown_format',
            'command': [
                sys.executable,
                '-m',
                'scripts.run.run_markdown_format',
                '--include-ssot',
            ],
        },
        {
            'name': 'normalize_line_endings',
            'command': [sys.executable, 'scripts/maintenance/normalize_line_endings.py'],
        },
        {
            'name': 'update_design_doc_counts',
            'command': [sys.executable, 'scripts/sync/update_design_doc_counts.py'],
        },
        {
            'name': 'tune_skill_opportunity_weights',
            'command': [
                sys.executable,
                'scripts/maintenance/tune_skill_opportunity_weights.py',
                '--profile',
                skill_tune_profile,
            ],
        },
        {
            'name': 'discover_skill_opportunities',
            'command': [sys.executable, 'scripts/maintenance/discover_skill_opportunities.py'],
        },
        {
            'name': 'tune_skill_sync_policy',
            'command': [
                sys.executable,
                'scripts/maintenance/tune_skill_sync_policy.py',
                '--profile',
                skill_tune_profile,
            ],
        },
        {
            'name': 'discover_refactor_opportunities',
            'command': [sys.executable, 'scripts/maintenance/discover_refactor_opportunities.py'],
        },
        {
            'name': 'tune_refactor_opportunity_weights',
            'command': [
                sys.executable,
                'scripts/maintenance/tune_refactor_opportunity_weights.py',
                '--profile',
                skill_tune_profile,
            ],
        },
        {
            'name': 'tune_refactor_sync_policy',
            'command': [
                sys.executable,
                'scripts/maintenance/tune_refactor_sync_policy.py',
                '--profile',
                skill_tune_profile,
            ],
        },
        {
            'name': 'sync_skill_evolution_tasks',
            'command': sync_skill_command,
        },
        {
            'name': 'sync_refactor_opportunity_tasks',
            'command': sync_refactor_command,
        },
    ]
    if include_docs:
        return steps
    return [step for step in steps if str(step.get('name', '')) not in sync_doc_step_names]
