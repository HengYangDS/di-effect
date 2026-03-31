"""Recover one local YouTrack Hub admin login into a canonical single-login state.

Responsibility: Orchestrate local YouTrack admin recovery state, verification, and reporting.
Usage: Import `run` from CLI or runtime-manager wrappers.
Boundary: Calls local Hub APIs, resolves env overlays, and writes one JSON report.
"""

# ============================================================================
# Imports
# ============================================================================

import builtins
import json
from pathlib import Path
from types import SimpleNamespace
from typing import Dict
from typing import List
from typing import Mapping
from typing import Tuple

import di_effect_tooling.work_tracking.youtrack_admin_recovery_state as state_helpers
from di_effect_tooling.repo.env import TOOLS_ENV_LOCAL_REL
from di_effect_tooling.repo.root import repo_root
from di_effect_tooling.repo.work_tracking_defaults import WORK_TRACKING_ARTIFACTS_ROOT
from di_effect_tooling.work_tracking import (
    youtrack_admin_recovery_verification as verification_helpers,
)
from di_effect_tooling.work_tracking.env_contract import YOUTRACK_TOKEN_ENV
from di_effect_tooling.work_tracking.env_contract import YOUTRACK_URL_ENV
from di_effect_tooling.work_tracking.env_contract import is_generic_placeholder_value
from di_effect_tooling.work_tracking.env_contract import is_placeholder_value
from di_effect_tooling.work_tracking.runtime_env import WORK_TRACKING_MCP_FALLBACK_OPTION_HELP
from di_effect_tooling.work_tracking.runtime_env import load_work_tracking_env
from di_effect_tooling.work_tracking.youtrack_hub_api import HubApi
from di_effect_tooling.work_tracking.youtrack_hub_api import HubRequestError
from di_effect_tooling.work_tracking.youtrack_hub_api import (
    detail_identifier as _detail_identifier_source,
)
from di_effect_tooling.work_tracking.youtrack_hub_api import (
    extract_profile_email as _extract_profile_email_source,
)

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'DEFAULT_DISPLAY_NAME',
    'DEFAULT_ENV_FILE',
    'DEFAULT_OUTPUT',
    'DEFAULT_PASSWORD_ENV',
    'DEFAULT_TARGET_LOGIN',
    'DEFAULT_TIMEOUT_SECONDS',
    'emit_line',
    'HubApi',
    'HubRequestError',
    'ParameterError',
    'WORK_TRACKING_MCP_FALLBACK_OPTION_HELP',
    'run',
]

# ============================================================================
# Types and Constants
# ============================================================================

DEFAULT_TARGET_LOGIN = 'admin'
DEFAULT_DISPLAY_NAME = ''
DEFAULT_PASSWORD_ENV = 'DI_EFFECT_YOUTRACK_ADMIN_PASSWORD'  # noqa: S105
DEFAULT_ENV_FILE = TOOLS_ENV_LOCAL_REL
DEFAULT_TIMEOUT_SECONDS = 8
DEFAULT_OUTPUT = WORK_TRACKING_ARTIFACTS_ROOT + '/youtrack_admin_recovery.json'
REPORT_SCHEMA_VERSION = 1
_SOURCE_NONE = 'none'
_detail_identifier = _detail_identifier_source
_extract_profile_email = _extract_profile_email_source


class ParameterError(ValueError):
    """Raised when recovery runtime arguments are invalid."""


# ============================================================================
# Public API
# ============================================================================


def emit_line(message: str) -> None:
    """Emit one human-facing line without importing the CLI module layer.

    Args:
        message (str): Human-facing message text.
    """
    printer = getattr(builtins, 'emit_line', print)
    printer(str(message))


def run(args: SimpleNamespace) -> int:
    """Execute recovery analysis and optional mutation flow.

    Args:
        args (SimpleNamespace): Parsed CLI arguments for recovery analysis or apply mode.

    Returns:
        int: Exit code derived from the recovery status.

    Raises:
        ParameterError: If one required runtime argument is invalid.
    """
    timeout_seconds = int(getattr(args, 'timeout_seconds', DEFAULT_TIMEOUT_SECONDS))
    if timeout_seconds < 1:
        raise ParameterError('timeout-seconds must be >= 1')

    target_login = str(getattr(args, 'target_login', DEFAULT_TARGET_LOGIN) or '').strip()
    display_name = str(getattr(args, 'display_name', '') or '').strip() or target_login
    if not target_login:
        raise ParameterError('target-login must not be empty')

    root = repo_root()
    env, env_overlay = _resolve_env_overlay(root=root, args=args)
    password_value, password_source = _resolve_target_password(args=args, env=env)
    password_env_name = str(getattr(args, 'password_env', DEFAULT_PASSWORD_ENV) or '').strip()
    client = _build_client(env=env, timeout_seconds=timeout_seconds)

    pre_state = state_helpers._resolve_runtime_state(
        client=client,
        target_login=target_login,
        user_id=str(getattr(args, 'user_id', '') or '').strip(),
    )
    pre_user = _coerce_mapping(pre_state.get('user'))
    pre_auth_module = _coerce_mapping(pre_state.get('auth_module'))
    pre_password_check = verification_helpers._verify_identifier(
        client=client,
        auth_module=pre_auth_module,
        identifier=target_login,
        password=password_value,
    )
    plan, blockers, analysis = state_helpers._build_plan(
        state=pre_state,
        target_login=target_login,
        display_name=display_name,
        clear_profile_email=bool(getattr(args, 'clear_profile_email', True)),
        prune_extra_details=bool(getattr(args, 'prune_extra_details', True)),
        password_source=password_source,
        password_env_name=password_env_name,
        password_check=pre_password_check,
        default_password_env=DEFAULT_PASSWORD_ENV,
        source_none=_SOURCE_NONE,
    )

    if bool(getattr(args, 'apply', False)) and not blockers:
        actions = state_helpers._apply_plan(
            client=client,
            state=pre_state,
            plan=plan,
            password=password_value,
        )
    else:
        preview_status = (
            'blocked' if blockers and bool(getattr(args, 'apply', False)) else 'planned'
        )
        preview_message = (
            'blocked by unmet prerequisites'
            if blockers and bool(getattr(args, 'apply', False))
            else 'dry-run only'
        )
        actions = state_helpers._preview_plan(
            plan=plan,
            status=preview_status,
            message=preview_message,
        )

    action_failures = [item for item in actions if str(item.get('status')) == 'failed']
    post_state = pre_state
    post_state_error = ''
    if bool(getattr(args, 'apply', False)) and not blockers:
        try:
            post_state = state_helpers._resolve_runtime_state(
                client=client,
                target_login=target_login,
                user_id=str(pre_user.get('id', '') or '').strip(),
            )
        except (HubRequestError, RuntimeError, TypeError, ValueError) as exc:  # pragma: no cover
            post_state_error = str(exc)
    post_auth_module = _coerce_mapping(post_state.get('auth_module'))

    if bool(getattr(args, 'apply', False)) and not post_state_error:
        post_password_check = verification_helpers._verify_identifier(
            client=client,
            auth_module=post_auth_module,
            identifier=target_login,
            password=password_value,
        )
    else:
        post_password_check = dict(pre_password_check)
    retired_identifiers_to_verify = _coerce_string_items(
        analysis.get('retired_identifiers_to_verify')
    )

    retired_identifier_checks = verification_helpers._verify_retired_identifiers(
        client=client,
        auth_module=post_auth_module,
        identifiers=retired_identifiers_to_verify,
        password=password_value,
        enabled=bool(getattr(args, 'apply', False)) and not blockers and not post_state_error,
    )
    structural_checks = verification_helpers._build_structural_checks(
        state=post_state,
        target_login=target_login,
        display_name=display_name,
        clear_profile_email=bool(getattr(args, 'clear_profile_email', True)),
        prune_extra_details=bool(getattr(args, 'prune_extra_details', True)),
    )

    verification_failures = verification_helpers._collect_verification_failures(
        post_password_check=post_password_check,
        retired_identifier_checks=retired_identifier_checks,
        structural_checks=structural_checks,
        require_password_check=bool(password_value),
    )
    if post_state_error:
        verification_failures.append(
            'failed to reload runtime state after apply: {0}'.format(post_state_error)
        )

    status = verification_helpers._resolve_status(
        apply=bool(getattr(args, 'apply', False)),
        blockers=blockers,
        plan=plan,
        action_failures=action_failures,
        verification_failures=verification_failures,
    )
    payload = {
        'schema_version': REPORT_SCHEMA_VERSION,
        'generated_at': verification_helpers._utc_now(),
        'status': status,
        'target': {
            'login': target_login,
            'display_name': display_name,
            'user_id_override': str(getattr(args, 'user_id', '') or ''),
        },
        'inputs': {
            'apply': bool(getattr(args, 'apply', False)),
            'env_file': str(getattr(args, 'env_file', DEFAULT_ENV_FILE) or DEFAULT_ENV_FILE),
            'no_env_file': bool(getattr(args, 'no_env_file', False)),
            'use_mcp_auth_token_fallback': bool(getattr(args, 'use_mcp_auth_token_fallback', True)),
            'timeout_seconds': timeout_seconds,
            'output_json': str(getattr(args, 'output_json', DEFAULT_OUTPUT) or DEFAULT_OUTPUT),
            'clear_profile_email': bool(getattr(args, 'clear_profile_email', True)),
            'prune_extra_details': bool(getattr(args, 'prune_extra_details', True)),
            'password_provided': bool(password_value),
            'password_source': password_source,
            'password_env': password_env_name,
        },
        'env_overlay': env_overlay,
        'analysis': analysis,
        'pre_state': verification_helpers._summarize_state(pre_state),
        'post_state': verification_helpers._summarize_state(post_state),
        'verification': {
            'pre_target_login': pre_password_check,
            'post_target_login': post_password_check,
            'retired_identifiers': retired_identifier_checks,
            'structural': structural_checks,
        },
        'blockers': blockers,
        'verification_failures': verification_failures,
        'plan': plan,
        'actions': actions,
        'metrics': {
            'planned_actions': len(plan),
            'action_failures': len(action_failures),
            'blocker_count': len(blockers),
            'verification_failure_count': len(verification_failures),
        },
    }

    output_path = root / str(getattr(args, 'output_json', DEFAULT_OUTPUT) or DEFAULT_OUTPUT)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(
        json.dumps(payload, indent=2, ensure_ascii=True) + '\n',
        encoding='utf-8',
    )

    emit_line(
        'YouTrack admin recovery: status={0} planned={1} failed={2} output={3}'.format(
            status,
            len(plan),
            len(action_failures),
            output_path,
        )
    )
    return 0 if status in {'ready', 'applied', 'noop'} else 1


# ============================================================================
# Private Helpers
# ============================================================================


def _resolve_env_overlay(
    *, root: Path, args: SimpleNamespace
) -> Tuple[Dict[str, str], Dict[str, object]]:
    """Load merged env and fallback metadata for the recovery script.

    Args:
        root (Path): Repository root used to resolve the env file.
        args (SimpleNamespace): Parsed CLI arguments.

    Returns:
        Tuple[Dict[str, str], Dict[str, object]]: Resolved environment mapping and overlay metadata.
    """
    env_file = str(getattr(args, 'env_file', DEFAULT_ENV_FILE) or DEFAULT_ENV_FILE)
    no_env_file = bool(getattr(args, 'no_env_file', False))
    use_fallback = bool(getattr(args, 'use_mcp_auth_token_fallback', True))
    env, metadata = load_work_tracking_env(
        root=root,
        env_file=env_file,
        no_env_file=no_env_file,
        use_mcp_auth_token_fallback=use_fallback,
    )
    return env, {
        'env_file': env_file,
        'no_env_file': no_env_file,
        'use_mcp_auth_token_fallback': use_fallback,
        **metadata,
    }


def _build_client(*, env: Mapping[str, str], timeout_seconds: int) -> HubApi:
    """Construct one Hub REST client from normalized env values.

    Args:
        env (Mapping[str, str]): Normalized environment mapping with YouTrack connection fields.
        timeout_seconds (int): Request timeout in seconds.

    Returns:
        HubApi: Configured Hub API client.

    Raises:
        RuntimeError: If the configured URL or token is missing or still placeholder-shaped.
    """
    base_url = str(env.get(YOUTRACK_URL_ENV, '') or '').strip()
    if is_placeholder_value(base_url):
        message = '{0} is missing or still placeholder-shaped'.format(YOUTRACK_URL_ENV)
        raise RuntimeError(message)
    token = str(env.get(YOUTRACK_TOKEN_ENV, '') or '').strip()
    if is_placeholder_value(token):
        message = '{0} is missing or still placeholder-shaped'.format(YOUTRACK_TOKEN_ENV)
        raise RuntimeError(message)
    return HubApi(base_url=base_url, token=token, timeout_seconds=timeout_seconds)


def _resolve_target_password(*, args: SimpleNamespace, env: Mapping[str, str]) -> Tuple[str, str]:
    """Resolve one target password from CLI or env without leaking its value.

    Args:
        args (SimpleNamespace): Parsed CLI arguments.
        env (Mapping[str, str]): Normalized environment mapping.

    Returns:
        Tuple[str, str]: Password value and the source label describing where it came from.
    """
    cli_password = str(getattr(args, 'password', '') or '')
    if cli_password and not is_generic_placeholder_value(cli_password):
        return cli_password, 'cli'
    env_name = str(getattr(args, 'password_env', DEFAULT_PASSWORD_ENV) or '').strip()
    if env_name:
        env_password = str(env.get(env_name, '') or '')
        if env_password and not is_generic_placeholder_value(env_password):
            return env_password, 'env:{0}'.format(env_name)
    return '', _SOURCE_NONE


def _coerce_mapping(raw: object) -> Dict[str, object]:
    """Normalize one arbitrary value to a JSON object mapping.

    Args:
        raw (object): Candidate value that may already be a JSON object.

    Returns:
        Dict[str, object]: JSON object mapping or an empty mapping when the value is invalid.
    """
    if not isinstance(raw, dict):
        return {}
    result: Dict[str, object] = {}
    for key, value in raw.items():
        result[str(key)] = value
    return result


def _coerce_string_items(raw: object) -> List[str]:
    """Normalize one arbitrary collection payload to a list of non-empty strings.

    Args:
        raw (object): Candidate collection payload.

    Returns:
        List[str]: Ordered non-empty string items extracted from the input.
    """
    if not isinstance(raw, list):
        return []
    items: List[str] = []
    for item in raw:
        token = str(item or '').strip()
        if token:
            items.append(token)
    return items
