"""Pre-commit hook checks for config format-style policy.

Responsibility: extract hook arguments and validate them against style policy.
Usage: import pre-commit checks from the format-style runtime and focused tests.
Boundary: pure YAML parsing and payload validation only; no filesystem reads.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import List
from typing import Optional
from typing import cast

from .loading import bool_value
from .loading import int_value
from .loading import str_value

# ============================================================================
# Public API
# ============================================================================


def collect_hooks(content: str) -> Optional[dict]:
    """Return pre-commit hook payloads keyed by hook id.

    Returns ``None`` when the YAML content cannot be parsed into a mapping.
    """
    payload = _load_hook_payload(content)
    if payload is None:
        return None
    hooks = {}
    for hook in _iter_hook_entries(payload):
        hook_id = _hook_id(hook)
        if not hook_id:
            continue
        args = _args_list(hook.get('args'))
        hook_payload = hooks.setdefault(hook_id, {})
        if args is not None:
            hook_payload['args'] = args
    return hooks


def check_json_style(issues: list, style_json: dict, hooks: dict) -> None:
    """Check JSON formatter args in pre-commit config."""
    hook_id = 'pretty-format-json'
    args = _required_hook_args(issues, hooks, hook_id)
    if args is None:
        return
    _check_indent_flag(issues, style_json, args, hook_id)
    sort_keys = bool_value(style_json, 'sort_keys')
    if sort_keys is False and '--no-sort-keys' not in args:
        issues.append('pretty-format-json must disable key sorting per format-style.toml')


def check_yaml_style(issues: list, style_yaml: dict, hooks: dict) -> None:
    """Check YAML formatter args in pre-commit config."""
    hook_id = 'pretty-format-yaml'
    args = _required_hook_args(issues, hooks, hook_id)
    if args is None:
        return
    _check_indent_flag(issues, style_yaml, args, hook_id)
    preserve_quotes = bool_value(style_yaml, 'preserve_quotes')
    if preserve_quotes and '--preserve-quotes' not in args:
        issues.append('pretty-format-yaml must preserve quotes per format-style.toml')


def check_line_endings(issues: list, style_global: dict, hooks: dict) -> None:
    """Check line-ending fixer args in pre-commit config."""
    args = _required_hook_args(issues, hooks, 'mixed-line-ending')
    if args is None:
        return
    newline = str_value(style_global, 'newline')
    if newline == 'lf' and not _arg_has_value(args, '--fix', 'lf'):
        issues.append('mixed-line-ending hook must enforce LF per format-style.toml')


def check_final_newline(issues: list, style_global: dict, hooks: dict) -> None:
    """Check final-newline policy in pre-commit config."""
    if bool_value(style_global, 'final_newline') and 'end-of-file-fixer' not in hooks:
        issues.append('end-of-file-fixer hook must enforce final_newline per format-style.toml')


# ============================================================================
# Private Helpers
# ============================================================================


def _args_list(value: object) -> Optional[List[str]]:
    if value is None:
        return None
    if isinstance(value, list):
        return [str(item).strip() for item in value if str(item).strip()]
    token = str(value).strip()
    if token:
        return [token]
    return None


def _load_hook_payload(content: str) -> Optional[dict]:
    try:
        import yaml

        payload = cast(object, yaml.safe_load(content))
    except Exception:  # noqa: BLE001
        return None
    if payload is None:
        return {}
    if isinstance(payload, dict):
        return payload
    return None


def _iter_hook_entries(payload: dict) -> List[dict]:
    repos = payload.get('repos')
    if not isinstance(repos, list):
        return []

    hooks: List[dict] = []
    for repo in repos:
        if not isinstance(repo, dict):
            continue
        repo_hooks = repo.get('hooks')
        if not isinstance(repo_hooks, list):
            continue
        hooks.extend(hook for hook in repo_hooks if isinstance(hook, dict))
    return hooks


def _hook_id(payload: dict) -> str:
    hook_id = payload.get('id')
    if not isinstance(hook_id, str):
        return ''
    return hook_id.strip()


def _required_hook_args(issues: list, hooks: dict, hook_id: str) -> Optional[List[str]]:
    args = _hook_args(hooks, hook_id)
    if args is not None:
        return args
    issues.append(f'Missing pre-commit hook: {hook_id}')
    return None


def _hook_args(hooks: dict, hook_id: str) -> Optional[List[str]]:
    payload = hooks.get(hook_id)
    if not isinstance(payload, dict):
        return None
    args = payload.get('args')
    if not isinstance(args, list):
        return None
    return [str(item) for item in args]


def _arg_has_value(args: list, flag: str, expected: str) -> bool:
    pair = f'{flag}={expected}'
    for idx, arg in enumerate(args):
        if arg == pair:
            return True
        if arg == flag and idx + 1 < len(args) and args[idx + 1] == expected:
            return True
    return False


def _check_indent_flag(issues: list, style_payload: dict, args: list, hook_id: str) -> None:
    indent = int_value(style_payload, 'indent')
    if indent is None or _arg_has_value(args, '--indent', str(indent)):
        return
    issues.append(f'{hook_id} indent must match .config/lint/toml/format-style.toml')
