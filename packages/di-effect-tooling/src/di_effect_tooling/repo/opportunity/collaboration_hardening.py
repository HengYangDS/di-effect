"""Collaboration-hardening command runtime.

Responsibility: validate the command-plane and pre-push collaboration-hardening bindings.
Usage: invoked by ``di-effect repo opportunity collaboration-hardening``.
Boundary: command-surface and hook-binding checks only; opportunity report generation lives elsewhere.
"""

# ============================================================================
# Imports
# ============================================================================

from datetime import datetime
from datetime import timezone
from pathlib import Path
from typing import Dict
from typing import List
from typing import Mapping
from typing import Optional
from typing import Sequence
from typing import cast

from di_effect_stdlib.io.text import read_text_lines
from di_effect_tooling.cli.reporting.output import emit_line
from di_effect_tooling.repo.runtime.arguments.access import namespace_bool
from di_effect_tooling.repo.runtime.arguments.namespace import RuntimeNamespace
from di_effect_tooling.repo.runtime.changed_scope.scope_materialization import (
    load_bound_changed_scope_paths,
)
from di_effect_tooling.repo.runtime.command_plane_registry.resolution.lookup import (
    resolve_command_plane_command_spec_for_tool,
)
from di_effect_tooling.repo.runtime.paths.root import repo_root
from di_effect_tooling.runtime.shape import mapping_or_empty

# ============================================================================
# Types and Constants
# ============================================================================

_TOOL_ID = 'repo.opportunity.collaboration-hardening'
_SCOPE_PREFIXES = (
    '.githooks/',
    '.config/tooling/control_plane/',
    '.config/tooling/repo/',
    'packages/di-effect-cli/src/di_effect_cli/pkgdata/command_plane/registry/',
    'packages/di-effect-tooling/src/di_effect_tooling/repo/opportunity/',
    'packages/di-effect-tooling/src/di_effect_tooling/repo/runtime/command_plane_registry/',
)
_PRE_PUSH_PATH = Path('.githooks/_pre_push/planning/step_builders/semantic.py')

# ============================================================================
# Public API
# ============================================================================


def run_collaboration_hardening(args: RuntimeNamespace) -> int:
    """Run the collaboration-hardening command."""
    root = repo_root()
    try:
        changed_paths = load_bound_changed_scope_paths(root)
        scope_error = ''
    except RuntimeError as exc:
        changed_paths = None
        scope_error = str(exc)
    payload = build_collaboration_hardening_report(
        root=root,
        changed_paths=changed_paths,
        apply=namespace_bool(args, 'apply'),
        refresh_cli_metadata=namespace_bool(args, 'refresh_cli_metadata', True),
    )
    if scope_error:
        findings = _payload_findings(payload)
        findings.append(_finding('changed_scope_resolution', 'error', scope_error))
        payload = dict(payload, summary=_summary(findings), findings=findings)
    summary = mapping_or_empty(payload.get('summary'))
    pass_count = _summary_count(summary.get('pass'))
    fixed_count = _summary_count(summary.get('fixed'))
    open_count = _summary_count(summary.get('open'))
    error_count = _summary_count(summary.get('error'))
    emit_line(
        'Collaboration hardening summary: pass={pass_count} fixed={fixed_count} '
        'open={open_count} error={error_count}'.format(
            pass_count=pass_count,
            fixed_count=fixed_count,
            open_count=open_count,
            error_count=error_count,
        )
    )
    if namespace_bool(args, 'fail_on_open') and (open_count > 0 or error_count > 0):
        return 1
    return 0


def build_collaboration_hardening_report(
    *,
    root: Path,
    changed_paths: Optional[Sequence[str]],
    apply: bool = False,
    refresh_cli_metadata: bool = True,
) -> Dict[str, object]:
    """Build a deterministic collaboration-hardening report."""
    if changed_paths is not None and not _scope_touches(changed_paths):
        findings = [
            _finding(
                'changed_scope_skip',
                'pass',
                'scope skip: changed files do not touch collaboration hardening surfaces '
                f'(count={len(changed_paths)})',
            )
        ]
    else:
        findings = [_registry_finding(), _pre_push_finding(root)]
    return {
        'version': 1,
        'generated_at': datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'),
        'root': str(root),
        'apply': bool(apply),
        'refresh_cli_metadata': bool(refresh_cli_metadata),
        'changed_scope_known': changed_paths is not None,
        'summary': _summary(findings),
        'findings': findings,
    }


# ============================================================================
# Private Helpers
# ============================================================================


def _payload_findings(payload: Mapping[str, object]) -> List[Mapping[str, object]]:
    raw_findings = payload.get('findings')
    if not isinstance(raw_findings, list):
        return []
    findings: List[Mapping[str, object]] = []
    for item in raw_findings:
        if isinstance(item, dict):
            findings.append(cast(Mapping[str, object], item))
    return findings


def _summary_count(value: object) -> int:
    if isinstance(value, int):
        return value
    if isinstance(value, str) and value.strip():
        return int(value)
    return 0


def _registry_finding() -> Dict[str, object]:
    spec = resolve_command_plane_command_spec_for_tool(_TOOL_ID)
    if spec is None:
        return _finding('command_plane_registration', 'open', f'missing tool id: {_TOOL_ID}')
    if spec.module != 'di_effect_tooling.repo.opportunity.cli.command':
        return _finding(
            'command_plane_registration',
            'open',
            f'unexpected module: {spec.module}',
        )
    return _finding(
        'command_plane_registration',
        'pass',
        'registered on canonical aggregate opportunity command module',
    )


def _pre_push_finding(root: Path) -> Dict[str, object]:
    path = root / _PRE_PUSH_PATH
    if not path.is_file():
        return _finding('pre_push_binding', 'open', f'missing path: {_PRE_PUSH_PATH.as_posix()}')
    text, _ = read_text_lines(path, encoding='utf-8')
    missing = [
        item
        for item in (_TOOL_ID, '--no-refresh-cli-metadata', '--fail-on-open')
        if item not in text
    ]
    if missing:
        return _finding(
            'pre_push_binding',
            'open',
            'missing pre-push binding token(s): {}'.format(', '.join(missing)),
        )
    if 'scripts.maintenance.harden_collaboration' in text:
        return _finding(
            'pre_push_binding',
            'open',
            'pre-push still references retired scripts.maintenance.harden_collaboration',
        )
    return _finding('pre_push_binding', 'pass', 'pre-push builds the registered tool command')


def _scope_touches(changed_paths: Sequence[str]) -> bool:
    return any(
        str(path or '').strip().replace('\\', '/').startswith(prefix)
        for path in changed_paths
        for prefix in _SCOPE_PREFIXES
    )


def _summary(findings: Sequence[Mapping[str, object]]) -> Dict[str, int]:
    summary = {'pass': 0, 'fixed': 0, 'open': 0, 'error': 0}
    for item in findings:
        status = str(item.get('status', 'error'))
        summary[status if status in summary else 'error'] += 1
    return summary


def _finding(rule_id: str, status: str, details: str) -> Dict[str, object]:
    return {'id': rule_id, 'status': status, 'details': details}
