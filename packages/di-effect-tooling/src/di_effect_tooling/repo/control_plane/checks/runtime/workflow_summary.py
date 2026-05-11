"""Validate agentic workflow summary contract for control-plane lock evidence.

Exit codes:
  0: summary contract is valid (or no summary artifact exists yet)
  1: contract violations detected
"""

# ============================================================================
# Imports
# ============================================================================

import posixpath
from collections.abc import Mapping as MappingABC
from pathlib import Path
from typing import Dict
from typing import List
from typing import Optional
from typing import Sequence
from typing import Tuple

from di_effect_stdlib.config.loaders.formats.json.load import load_json_mapping
from di_effect_stdlib.io.paths import format_path
from di_effect_tooling.cli.reporting.checks.command_lifecycle import run_no_arg_check_cli
from di_effect_tooling.cli.reporting.checks.report import emit_check_skip
from di_effect_tooling.cli.reporting.checks.result.issues import emit_issue_check_outcome
from di_effect_tooling.repo.policy.checks.governance.agent_guide import (
    load_agent_guide_contract_policy,
)
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)
from di_effect_tooling.repo.runtime.paths.root import repo_root
from di_effect_tooling.repo.runtime.policy.paths import normalize_rel_path
from di_effect_tooling.runtime.shape import mapping_or_empty

# ============================================================================
# Types and Constants
# ============================================================================

_AGENT_GUIDE_REQUIRED_READING = load_agent_guide_contract_policy().AGENT_GUIDE_REQUIRED_READING
SUMMARY_FILENAME = 'agentic-workflow-summary.json'
SUMMARY_EVIDENCE_DIR = Path('var') / 'evidence'

# ============================================================================
# Private Helpers
# ============================================================================


def _summary_paths(root: Path, evidence_dir: Path) -> List[Path]:
    evidence_root = evidence_dir if evidence_dir.is_absolute() else (root / evidence_dir)
    if not evidence_root.exists():
        return []
    return sorted(path for path in evidence_root.rglob(SUMMARY_FILENAME) if path.is_file())


def _expect_bool(payload: Dict[str, object], key: str, issues: List[str]) -> None:
    if not isinstance(payload.get(key), bool):
        issues.append(f'field "{key}" must be boolean.')


def _expect_nonempty_string(payload: Dict[str, object], key: str, issues: List[str]) -> None:
    value = payload.get(key)
    if not isinstance(value, str) or not value.strip():
        issues.append(f'field "{key}" must be a non-empty string.')


def _expect_string_list(
    payload: Dict[str, object],
    key: str,
    issues: List[str],
    *,
    allow_empty: bool,
) -> List[str]:
    value = payload.get(key)
    if not isinstance(value, list):
        issues.append(f'field "{key}" must be an array of non-empty strings.')
        return []
    items: List[str] = []
    for item in value:
        if not isinstance(item, str) or not item.strip():
            issues.append(f'field "{key}" must be an array of non-empty strings.')
            return []
        items.append(item.strip())
    if not allow_empty and not items:
        issues.append(f'field "{key}" must not be empty.')
    return items


def _normalize_evidence_ref(ref: str) -> str:
    normalized_ref = normalize_rel_path(ref)
    if not normalized_ref:
        return ''
    normalized_ref = posixpath.normpath(normalized_ref)
    if normalized_ref in {'.', SUMMARY_FILENAME} or normalized_ref.startswith('../'):
        return ''
    return normalized_ref


def _validate_evidence_refs(
    refs: List[str],
    *,
    summary_path: Optional[Path],
    issues: List[str],
) -> List[str]:
    normalized_refs: List[str] = []
    seen = set()
    for ref in refs:
        token = _normalize_evidence_ref(ref)
        if not token:
            issues.append('field "evidence_refs" must contain evidence-dir relative file paths.')
            continue
        if token in seen:
            issues.append(f'field "evidence_refs" must not contain duplicates: {token}')
            continue
        seen.add(token)
        normalized_refs.append(token)
        if summary_path is None:
            continue
        candidate = summary_path.parent / token
        if not candidate.is_file():
            issues.append(f'field "evidence_refs" references missing file: {token}')
    return normalized_refs


def _validate_summary_payload(payload: object, *, summary_path: Optional[Path] = None) -> List[str]:
    issues: List[str] = []
    if not isinstance(payload, MappingABC):
        return ['summary payload must be a JSON object.']
    payload_mapping = mapping_or_empty(payload)

    _expect_nonempty_string(payload_mapping, 'work_provider', issues)
    _expect_bool(payload_mapping, 'work_provider_ready', issues)
    _expect_bool(payload_mapping, 'enforce_single_master_lock', issues)
    _expect_bool(payload_mapping, 'allow_adapter_work_provider', issues)
    required_reading = _expect_string_list(
        payload_mapping,
        'required_reading',
        issues,
        allow_empty=False,
    )
    if required_reading and tuple(required_reading) != _AGENT_GUIDE_REQUIRED_READING:
        issues.append('field "required_reading" must match the tracked agent guide contract.')
    evidence_refs = _expect_string_list(
        payload_mapping,
        'evidence_refs',
        issues,
        allow_empty=False,
    )
    normalized_evidence_refs = _validate_evidence_refs(
        evidence_refs,
        summary_path=summary_path,
        issues=issues,
    )
    _expect_string_list(payload_mapping, 'next_steps', issues, allow_empty=False)
    _validate_weekly_metrics(
        payload_mapping,
        normalized_evidence_refs=normalized_evidence_refs,
        issues=issues,
    )

    steps = payload_mapping.get('steps')
    if not isinstance(steps, list):
        issues.append('field "steps" must be an array.')
    _validate_control_plane_section(payload_mapping, issues)
    return issues


def _validate_weekly_metrics(
    payload: Dict[str, object],
    *,
    normalized_evidence_refs: Sequence[str],
    issues: List[str],
) -> None:
    weekly_metrics = payload.get('weekly_metrics')
    if weekly_metrics is None:
        return
    if not isinstance(weekly_metrics, str) or not weekly_metrics.strip():
        issues.append('field "weekly_metrics" must be null or a non-empty string.')
        return
    weekly_metrics_ref = _normalize_evidence_ref(weekly_metrics)
    if not weekly_metrics_ref:
        issues.append('field "weekly_metrics" must be an evidence-dir relative file path.')
    elif weekly_metrics_ref not in normalized_evidence_refs:
        issues.append('field "weekly_metrics" must be listed in "evidence_refs".')


def _validate_control_plane_section(payload: Dict[str, object], issues: List[str]) -> None:
    control_plane = payload.get('work_provider_control_plane')
    if not isinstance(control_plane, MappingABC):
        issues.append('field "work_provider_control_plane" must be an object.')
        return
    control_plane_payload = mapping_or_empty(control_plane)

    _expect_nonempty_string(control_plane_payload, 'single_master_provider', issues)
    _expect_bool(control_plane_payload, 'adapter_only', issues)
    _expect_bool(control_plane_payload, 'authoritative_provider', issues)
    _expect_bool(control_plane_payload, 'allowed_in_current_mode', issues)
    _expect_bool(control_plane_payload, 'control_plane_locked', issues)

    violations = control_plane_payload.get('violations')
    if not isinstance(violations, list) or any(not isinstance(item, str) for item in violations):
        issues.append('field "work_provider_control_plane.violations" must be an array of strings.')

    locked = bool(control_plane_payload.get('control_plane_locked'))
    authoritative = bool(control_plane_payload.get('authoritative_provider'))
    allowed = bool(control_plane_payload.get('allowed_in_current_mode'))
    if locked and not authoritative:
        issues.append('control-plane locked summary must be authoritative.')
    if locked and not allowed:
        issues.append('control-plane locked summary must be allowed in current mode.')


def _collect_issues(
    root: Path, *, evidence_dir: Path = SUMMARY_EVIDENCE_DIR
) -> Tuple[List[str], List[Path]]:
    issues: List[str] = []
    paths = _summary_paths(root, evidence_dir)
    for path in paths:
        rel = format_path(path, root)
        try:
            payload = mapping_or_empty(load_json_mapping(path))
        except (OSError, TypeError, UnicodeDecodeError, ValueError) as exc:
            issues.append(f'{rel}: failed to parse JSON: {exc}')
            continue
        for issue in _validate_summary_payload(payload, summary_path=path):
            issues.append(f'{rel}: {issue}')
    return issues, paths


def _run_contract_check() -> int:
    root = repo_root()
    issues, paths = _collect_issues(root)
    if not paths:
        emit_check_skip(
            'Agentic workflow summary contract',
            reason='no artifacts found under var/evidence',
        )
        return 0
    return emit_issue_check_outcome(
        'Agentic Workflow Summary Contract',
        rows=[
            ('Evidence root', SUMMARY_EVIDENCE_DIR.as_posix()),
            ('Artifacts', len(paths)),
        ],
        issues=issues,
        success_title='Agentic workflow summary contract',
    )


# ============================================================================
# Main
# ============================================================================


def main(
    argv: Optional[Sequence[str]] = None,
    *,
    command_name: str = build_command_plane_tool_text('control-plane.check.workflow-summary'),
) -> int:
    """CLI entrypoint."""
    return run_no_arg_check_cli(
        'Agentic workflow summary contract',
        argv,
        usage=command_name,
        description='Validate workflow summary contract evidence for the control plane.',
        run_check=_run_contract_check,
    )
