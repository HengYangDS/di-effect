#!/usr/bin/env python
"""Validate agentic workflow summary contract for control-plane lock evidence.

Exit codes:
  0: summary contract is valid (or no summary artifact exists yet)
  1: contract violations detected
"""

# ============================================================================
# Imports
# ============================================================================

import json
from pathlib import Path
from typing import Dict
from typing import List
from typing import Tuple

from di_effect_tooling.cli.check_reporting import emit_check_failure_report
from di_effect_tooling.cli.check_reporting import emit_check_skip
from di_effect_tooling.cli.check_reporting import emit_check_success
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
SUMMARY_FILENAME = 'agentic-workflow-summary.json'
SUMMARY_EVIDENCE_DIR = Path('var') / 'evidence'

# ============================================================================
# Helpers
# ============================================================================


def _summary_paths(root: Path, evidence_dir: Path) -> List[Path]:
    """Return discovered summary paths under one evidence directory."""
    evidence_root = evidence_dir if evidence_dir.is_absolute() else (root / evidence_dir)
    if not evidence_root.exists():
        return []
    return sorted(path for path in evidence_root.rglob(SUMMARY_FILENAME) if path.is_file())


def _expect_bool(payload: Dict[str, object], key: str, issues: List[str]) -> None:
    """Append issue when a payload field is missing or not boolean."""
    if not isinstance(payload.get(key), bool):
        issues.append(f'field "{key}" must be boolean.')


def _expect_nonempty_string(payload: Dict[str, object], key: str, issues: List[str]) -> None:
    """Append issue when a payload field is missing or empty string."""
    value = payload.get(key)
    if not isinstance(value, str) or not value.strip():
        issues.append(f'field "{key}" must be a non-empty string.')


def _validate_summary_payload(payload: object) -> List[str]:
    """Validate one workflow summary payload."""
    issues: List[str] = []
    if not isinstance(payload, dict):
        return ['summary payload must be a JSON object.']

    _expect_nonempty_string(payload, 'work_provider', issues)
    _expect_bool(payload, 'work_provider_ready', issues)
    _expect_bool(payload, 'enforce_single_master_lock', issues)
    _expect_bool(payload, 'allow_adapter_work_provider', issues)

    steps = payload.get('steps')
    if not isinstance(steps, list):
        issues.append('field "steps" must be an array.')

    control_plane = payload.get('work_provider_control_plane')
    if not isinstance(control_plane, dict):
        issues.append('field "work_provider_control_plane" must be an object.')
        return issues

    _expect_nonempty_string(control_plane, 'single_master_provider', issues)
    _expect_bool(control_plane, 'adapter_only', issues)
    _expect_bool(control_plane, 'authoritative_provider', issues)
    _expect_bool(control_plane, 'allowed_in_current_mode', issues)
    _expect_bool(control_plane, 'control_plane_locked', issues)

    violations = control_plane.get('violations')
    if not isinstance(violations, list) or any(not isinstance(item, str) for item in violations):
        issues.append('field "work_provider_control_plane.violations" must be an array of strings.')

    locked = bool(control_plane.get('control_plane_locked'))
    authoritative = bool(control_plane.get('authoritative_provider'))
    allowed = bool(control_plane.get('allowed_in_current_mode'))
    if locked and not authoritative:
        issues.append('control-plane locked summary must be authoritative.')
    if locked and not allowed:
        issues.append('control-plane locked summary must be allowed in current mode.')
    return issues


def _collect_issues(
    root: Path, *, evidence_dir: Path = SUMMARY_EVIDENCE_DIR
) -> Tuple[List[str], List[Path]]:
    """Collect summary contract violations."""
    issues: List[str] = []
    paths = _summary_paths(root, evidence_dir)
    for path in paths:
        rel = _relative_path(path=path, root=root)
        try:
            payload = json.loads(path.read_text(encoding='utf-8'))
        except (OSError, json.JSONDecodeError) as exc:
            issues.append(f'{rel}: failed to parse JSON: {exc}')
            continue
        for issue in _validate_summary_payload(payload):
            issues.append(f'{rel}: {issue}')
    return issues, paths


def _relative_path(*, path: Path, root: Path) -> str:
    """Return path relative to root when possible (py38-compatible)."""
    try:
        return path.relative_to(root).as_posix()
    except ValueError:
        return str(path)


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    root = repo_root()
    issues, paths = _collect_issues(root)
    if not paths:
        emit_check_skip(
            'Agentic workflow summary contract',
            reason='no artifacts found under var/evidence',
        )
        return 0
    if issues:
        emit_check_failure_report(
            'Agentic Workflow Summary Contract',
            rows=[
                ('Evidence root', SUMMARY_EVIDENCE_DIR.as_posix()),
                ('Artifacts', len(paths)),
            ],
            issues=issues,
        )
        return 1
    emit_check_success('Agentic workflow summary contract')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
