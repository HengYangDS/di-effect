"""Role-matrix helpers for bootstrap_agentic_team_workspace."""

# ============================================================================
# Imports
# ============================================================================

import copy
import json
import os
from datetime import datetime
from datetime import timezone
from pathlib import Path
from typing import Dict
from typing import List

from di_effect_stdlib.io.text import read_text
from di_effect_stdlib.io.text import write_text
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.repo.root import repo_root
from scripts.ops.bootstrap_agentic_team_workspace_role_matrix_defaults import DEFAULT_HUMAN_LOGIN
from scripts.ops.bootstrap_agentic_team_workspace_role_matrix_defaults import DEFAULT_ROLE_MATRIX

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    '_apply_role_matrix_identity_overrides',
    '_apply_role_matrix_provider_overrides',
    '_build_role_matrix_metadata',
    '_load_role_matrix_template',
    '_resolve_role_matrix_human_login',
    '_rewrite_node',
    'write_role_matrix',
    '_write_role_matrix',
]

# ============================================================================
# Types and Constants
# ============================================================================

AGENTIC_HUMAN_LOGIN_ENV = 'DI_EFFECT_AGENTIC_HUMAN_LOGIN'
DEFAULT_ROLE_MATRIX_TEMPLATE = Path('.config/tooling/agents/team/role-matrix.template.json')
_WORK_TRACKING_TOKEN_SET = {'work-tracking', 'youtrack', 'gitlab'}

# ============================================================================
# Helpers
# ============================================================================


def _load_role_matrix_template(path: Path) -> Dict[str, object]:
    """Load a role-matrix template from JSON or fall back to defaults."""
    if not path.exists():
        fallback_template = repo_root() / DEFAULT_ROLE_MATRIX_TEMPLATE
        if fallback_template.exists():
            payload = json.loads(read_text(fallback_template, encoding='utf-8-sig'))
            if not isinstance(payload, dict):
                raise TypeError(f'Role matrix template must be a JSON object: {fallback_template}')
            return payload
        return copy.deepcopy(DEFAULT_ROLE_MATRIX)
    payload = json.loads(read_text(path, encoding='utf-8-sig'))
    if not isinstance(payload, dict):
        raise TypeError(f'Role matrix template must be a JSON object: {path}')
    return payload


def _resolve_role_matrix_human_login(payload: Dict[str, object]) -> str:
    """Resolve the human login for a generated role-matrix payload."""
    explicit = str(os.environ.get(AGENTIC_HUMAN_LOGIN_ENV, '') or '').strip()
    if explicit:
        return explicit

    template_login = ''
    meta = payload.get('_meta')
    if isinstance(meta, dict):
        seat_plan = meta.get('seat_plan')
        if isinstance(seat_plan, dict):
            template_login = str(seat_plan.get('human_login') or '').strip()
    if not template_login:
        control_plane = payload.get('control_plane')
        if isinstance(control_plane, dict):
            human_admin = control_plane.get('human_admin')
            if isinstance(human_admin, dict):
                template_login = str(human_admin.get('login') or '').strip()

    if template_login and template_login != DEFAULT_HUMAN_LOGIN:
        return template_login

    process_user = str(os.environ.get('USERNAME') or os.environ.get('USER') or '').strip()
    if process_user:
        return process_user
    if template_login:
        return template_login
    return DEFAULT_HUMAN_LOGIN


def _apply_role_matrix_identity_overrides(payload: Dict[str, object]) -> Dict[str, object]:
    """Inject portable human identity defaults into a role-matrix payload."""
    human_login = _resolve_role_matrix_human_login(payload)
    meta = payload.get('_meta')
    if isinstance(meta, dict):
        seat_plan = meta.get('seat_plan')
        if isinstance(seat_plan, dict):
            seat_plan['human_login'] = human_login
    control_plane = payload.get('control_plane')
    if isinstance(control_plane, dict):
        human_admin = control_plane.get('human_admin')
        if isinstance(human_admin, dict):
            human_admin['login'] = human_login
    return payload


def _write_role_matrix(  # noqa: PLR0913
    *,
    template_path: Path,
    output_path: Path,
    work_provider: str,
    work_server: str,
    dry_run: bool,
) -> bool:
    """Write the runtime role matrix with bootstrap metadata."""
    try:
        payload = _load_role_matrix_template(template_path)
    except Exception as exc:  # pragma: no cover - defensive
        emit_line(f'Failed to load role matrix template: {exc}')
        return False
    payload = _apply_role_matrix_provider_overrides(payload, work_server=work_server)
    payload = _apply_role_matrix_identity_overrides(payload)
    payload['_meta'] = _build_role_matrix_metadata(
        existing_meta=payload.get('_meta'),
        template_path=template_path,
        work_provider=work_provider,
        work_server=work_server,
    )
    rendered = '{0}\n'.format(json.dumps(payload, indent=2, ensure_ascii=True))
    emit_line(f'[role_matrix] write -> {output_path}')
    if dry_run:
        return True
    output_path.parent.mkdir(parents=True, exist_ok=True)
    write_text(output_path, rendered, encoding='utf-8', newline='\n')
    return True


def _apply_role_matrix_provider_overrides(
    payload: Dict[str, object],
    *,
    work_server: str,
) -> Dict[str, object]:
    """Rewrite work-tracking tokens in a role-matrix payload."""
    rendered = _rewrite_node(payload, work_server=work_server)
    if not isinstance(rendered, dict):
        raise TypeError('Role matrix payload must remain a mapping after provider rewrite')
    return rendered


def _rewrite_node(node: object, *, work_server: str) -> object:
    """Recursively rewrite work-tracking marker tokens in nested payloads."""
    if isinstance(node, dict):
        return {key: _rewrite_node(value, work_server=work_server) for key, value in node.items()}
    if isinstance(node, list):
        rewritten: List[object] = []
        seen_tokens = set()
        for item in node:
            value = _rewrite_node(item, work_server=work_server)
            if isinstance(value, str):
                token = value.strip()
                if token in _WORK_TRACKING_TOKEN_SET:
                    if not work_server:
                        continue
                    token = work_server
                    value = token
                if token and token not in seen_tokens:
                    rewritten.append(value)
                    seen_tokens.add(token)
                continue
            rewritten.append(value)
        return rewritten
    return node


def _build_role_matrix_metadata(
    *,
    existing_meta: object,
    template_path: Path,
    work_provider: str,
    work_server: str,
) -> Dict[str, object]:
    """Return generated metadata for the rendered role matrix."""
    meta_payload = dict(existing_meta) if isinstance(existing_meta, dict) else {}
    meta_payload.update(
        {
            'generated_by': 'scripts.ops.bootstrap_agentic_team_workspace',
            'generated_at_utc': datetime.now(timezone.utc).isoformat(),
            'template_path': str(template_path),
            'work_provider': work_provider,
            'work_tracking_server': work_server or 'none',
        }
    )
    return meta_payload


write_role_matrix = _write_role_matrix
