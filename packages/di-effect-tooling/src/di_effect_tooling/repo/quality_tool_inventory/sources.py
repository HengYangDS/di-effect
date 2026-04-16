"""Inventory-source helpers for the quality tooling generator.

Responsibility: Collect policy, pre-commit, justfile, and external-tool inventory surfaces.
Usage: Import from the inventory generator script.
Boundary: Read repository config and command-plan payloads only; no artifact writes.
"""

# ============================================================================
# Imports
# ============================================================================

import importlib
import json
import re
import shlex
import subprocess
import sys
from collections.abc import Iterable
from collections.abc import Mapping
from pathlib import Path
from typing import Any
from typing import Dict
from typing import List
from typing import Optional
from typing import Sequence
from typing import Set
from typing import cast

from di_effect_stdlib.io.text import read_text
from di_effect_tooling.repo.external_quality_tool_catalog import external_quality_tool_catalog

from .common import normalize_command_tokens
from .common import normalize_script_token
from .common import safe_string
from .common import string_list

_yaml_module: object = None
try:
    _yaml_module = importlib.import_module('yaml')
except (
    ImportError
):  # pragma: no cover - optional typing/runtime dependency is validated by callers.
    _yaml_module = None

# ============================================================================
# Types and Constants
# ============================================================================

_POLICY_MODES = ('local', 'full', 'scheduled')
_PRE_COMMIT_PATH = Path('.pre-commit-config.yaml')
_JUSTFILE_PATH = Path('justfile')
_PYTHON_SCRIPT_TOKEN_INDEX = 1
_PYTHON_MODULE_TOKEN_INDEX = 2
_SCRIPT_COMMAND_MIN_LEN = _PYTHON_SCRIPT_TOKEN_INDEX + 1
_MODULE_COMMAND_MIN_LEN = _PYTHON_MODULE_TOKEN_INDEX + 1
_REPO_SCRIPT_PREFIX = 'scripts/'
_REPO_SCRIPT_SUFFIX = '.py'

_RECIPE_LINE_RE = re.compile(r'^([A-Za-z0-9][A-Za-z0-9_-]*)(?:\s+[^:]+)?:(?:\s+.*)?$')
_QUALITY_RECIPE_TOKENS = (
    'check',
    'lint',
    'format',
    'policy',
    'quality',
    'governance',
    'precommit',
    'doc',
    'type',
    'compliance',
    'security',
)
_QUALITY_COMMAND_TOKENS = (
    'scripts/checks/',
    'scripts.checks.',
    'scripts/run/run_',
    'scripts.run.run_',
    'ruff',
    'mypy',
    'ty',
    'pre_commit',
    'bandit',
    'pip_audit',
    'import_linter',
    'markdownlint',
    'mdformat',
    'docformatter',
    'pydoclint',
    'docstr_coverage',
    'vale',
    'codespell',
    'yamllint',
    'actionlint',
    'hadolint',
    'shfmt',
    'taplo',
    'spectral',
    'gitleaks',
    'glab ci lint',
)


def _sorted_strings(values: object) -> List[str]:
    """Return one sorted unique string list from an arbitrary iterable-like value.

    Args:
        values (object): Candidate iterable payload.

    Returns:
        List[str]: Sorted unique non-empty string values.
    """
    if not isinstance(values, Iterable) or isinstance(values, (str, bytes)):
        return []
    return sorted({safe_string(value) for value in values if safe_string(value)})


def _mapping_command_items(item: object) -> List[object]:
    """Return normalized command item payloads from one recipe entry.

    Args:
        item (object): Recipe payload candidate.

    Returns:
        List[object]: Command item payload list.
    """
    if not isinstance(item, Mapping):
        return []
    mapping = cast(Mapping[str, object], item)
    commands = mapping.get('commands')
    return list(commands) if isinstance(commands, list) else []


def _object_to_int(value: object) -> int:
    """Coerce one arbitrary scalar to int with safe fallback.

    Args:
        value (object): Candidate scalar value.

    Returns:
        int: Parsed integer, or `0` when coercion fails.
    """
    try:
        scalar: object = 0 if value in (None, '') else value
        if isinstance(scalar, bool):
            return int(scalar)
        if isinstance(scalar, int):
            return scalar
        if isinstance(scalar, float):
            return int(scalar)
        if isinstance(scalar, (str, bytes, bytearray)):
            return int(scalar)
        return int(str(scalar))
    except (TypeError, ValueError):
        return 0


# ============================================================================
# Private Helpers
# ============================================================================


def _extract_tool_token(command: Sequence[str]) -> str:
    """Extract a tool token from a command sequence.

    Args:
        command (Sequence[str]): Tokenized command line.

    Returns:
        str: Representative tool token.
    """
    if not command:
        return ''
    if _is_python_module_command(command):
        return safe_string(command[_PYTHON_MODULE_TOKEN_INDEX])
    if _is_python_script_command(command):
        return normalize_script_token(command[_PYTHON_SCRIPT_TOKEN_INDEX])
    return Path(safe_string(command[0])).name


def _command_to_script_paths(command: Sequence[str]) -> List[str]:
    """Extract referenced repository script paths from a command.

    Args:
        command (Sequence[str]): Tokenized command line.

    Returns:
        List[str]: Sorted unique repo script paths referenced by the command.
    """
    paths: List[str] = []
    for token in command:
        normalized = normalize_script_token(token)
        if _is_repo_script_path(normalized):
            paths.append(normalized)
    if _is_python_module_command(command):
        module_path = normalize_script_token(command[_PYTHON_MODULE_TOKEN_INDEX])
        if _is_repo_script_path(module_path):
            paths.append(module_path)
    return sorted(set(paths))


def _is_python_module_command(command: Sequence[str]) -> bool:
    """Return whether one command uses `python -m` semantics.

    Args:
        command (Sequence[str]): Tokenized command line.

    Returns:
        bool: True when the command uses module execution semantics.
    """
    return len(command) >= _MODULE_COMMAND_MIN_LEN and command[_PYTHON_SCRIPT_TOKEN_INDEX] == '-m'


def _is_python_script_command(command: Sequence[str]) -> bool:
    """Return whether one command invokes a Python script path directly.

    Args:
        command (Sequence[str]): Tokenized command line.

    Returns:
        bool: True when the command directly invokes one repo Python script.
    """
    return len(command) >= _SCRIPT_COMMAND_MIN_LEN and command[_PYTHON_SCRIPT_TOKEN_INDEX].endswith(
        _REPO_SCRIPT_SUFFIX
    )


def _is_repo_script_path(path: str) -> bool:
    """Return whether one normalized path points at a repo script.

    Args:
        path (str): Normalized path candidate.

    Returns:
        bool: True when the path points at one repo script.
    """
    return path.startswith(_REPO_SCRIPT_PREFIX) and path.endswith(_REPO_SCRIPT_SUFFIX)


def _split_shell_like_command(command: str) -> List[str]:
    """Split one shell-like command string from config surfaces.

    Args:
        command (str): Raw shell-like command text.

    Returns:
        List[str]: Tokenized command line.
    """
    text = safe_string(command)
    if not text:
        return []
    try:
        return shlex.split(text)
    except ValueError:
        return text.split()


def _run_policy_list(root: Path, mode: str) -> dict:
    """Run `run_policy --list --json` for one policy mode.

    Args:
        root (Path): Repository root.
        mode (str): Policy mode to inspect.

    Returns:
        dict: Parsed policy-list JSON payload.

    Raises:
        RuntimeError: If the subprocess exits unsuccessfully.
        TypeError: If the subprocess output is not one JSON object.
    """
    command = [
        sys.executable,
        '-m',
        'scripts.run.run_policy',
        '--list',
        '--json',
        '--mode',
        mode,
        '--base',
        'HEAD',
        '--head',
        'HEAD',
    ]
    completed = subprocess.run(  # noqa: S603 - trusted repo-local policy listing command
        command,
        cwd=str(root),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        universal_newlines=True,
        check=False,
    )
    if completed.returncode != 0:
        error = completed.stderr.strip() or completed.stdout.strip() or 'unknown error'
        raise RuntimeError(f'run_policy --list failed for mode {mode}: {error}')
    payload = _parse_json_payload(completed.stdout)
    if not isinstance(payload, dict):
        raise TypeError(f'run_policy --list produced invalid JSON payload for mode {mode}')
    return payload


def _parse_json_payload(raw: str) -> object:
    """Parse one JSON payload while tolerating surrounding log lines.

    Args:
        raw (str): Raw command output.

    Returns:
        object: Parsed JSON value.

    Raises:
        ValueError: If the payload is empty.
        json.JSONDecodeError: If no recoverable JSON object can be parsed.
    """
    text = raw.strip()
    if not text:
        raise ValueError('empty JSON payload')
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        start = text.find('{')
        end = text.rfind('}')
        if start == -1 or end < start:
            raise
        return json.loads(text[start : end + 1])


def _collect_policy_inventory(root: Path) -> Dict[str, object]:
    """Collect policy gate inventory across canonical modes.

    Args:
        root (Path): Repository root.

    Returns:
        Dict[str, object]: Inventory summary for canonical policy gate modes.
    """
    entries_by_key: Dict[str, Dict[str, object]] = {}
    mode_summaries: List[Dict[str, object]] = []
    for mode in _POLICY_MODES:
        payload = _run_policy_list(root, mode)
        steps = payload.get('steps')
        if not isinstance(steps, list):
            continue
        mode_summaries.append(
            {
                'mode': mode,
                'step_count': len(steps),
                'will_run_count': sum(1 for step in steps if bool(step.get('will_run'))),
            }
        )
        for step in steps:
            if not isinstance(step, dict):
                continue
            label = safe_string(step.get('label'))
            command = normalize_command_tokens(string_list(step.get('command')), root=root)
            if not label or not command:
                continue
            key = json.dumps({'label': label, 'command': command}, sort_keys=True)
            item = entries_by_key.get(key)
            if item is None:
                item = cast(
                    Dict[str, object],
                    {
                        'label': label,
                        'command': command,
                        'requires': _sorted_strings(string_list(step.get('requires'))),
                        'modes_defined': _sorted_strings(string_list(step.get('modes'))),
                        'modes_listed': set(),
                        'modes_will_run': set(),
                        'tool': _extract_tool_token(command),
                        'script_paths': _command_to_script_paths(command),
                    },
                )
                entries_by_key[key] = item
            cast(Set[str], item['modes_listed']).add(mode)
            if bool(step.get('will_run')):
                cast(Set[str], item['modes_will_run']).add(mode)
    entries: List[Dict[str, object]] = []
    for item in entries_by_key.values():
        entries.append(
            {
                'label': item['label'],
                'command': item['command'],
                'requires': item['requires'],
                'modes_defined': item['modes_defined'],
                'modes_listed': _sorted_strings(item.get('modes_listed')),
                'modes_will_run': _sorted_strings(item.get('modes_will_run')),
                'tool': item['tool'],
                'script_paths': item['script_paths'],
            }
        )
    entries.sort(
        key=lambda row: (
            str(row.get('label', '')),
            ' '.join(string_list(row.get('command'))),
        )
    )
    tools = sorted({str(item['tool']) for item in entries if str(item['tool'])})
    return {
        'modes': list(_POLICY_MODES),
        'mode_summaries': mode_summaries,
        'step_count': len(entries),
        'tool_count': len(tools),
        'tools': tools,
        'steps': entries,
    }


def _load_pre_commit_payload(root: Path) -> dict:
    """Load pre-commit YAML payload.

    Args:
        root (Path): Repository root.

    Returns:
        dict: Parsed pre-commit YAML mapping.

    Raises:
        RuntimeError: If PyYAML is unavailable or the pre-commit config cannot be parsed.
    """
    path = root / _PRE_COMMIT_PATH
    if not path.exists():
        return {}
    if _yaml_module is None:
        raise RuntimeError(
            'PyYAML is required to parse .pre-commit-config.yaml: module not installed'
        )
    try:
        payload = cast(Any, _yaml_module).safe_load(read_text(path, encoding='utf-8'))
    except Exception as exc:
        raise RuntimeError(f'PyYAML is required to parse .pre-commit-config.yaml: {exc}') from exc
    return payload if isinstance(payload, dict) else {}


def _hook_tool_token(hook: Dict[str, object]) -> str:
    """Return a representative tool token for a pre-commit hook.

    Args:
        hook (Dict[str, object]): Pre-commit hook mapping.

    Returns:
        str: Representative tool token for the hook.
    """
    hook_id = safe_string(hook.get('id'))
    entry = safe_string(hook.get('entry'))
    if entry:
        module_match = re.search(r'python\s+-m\s+([A-Za-z0-9_\.]+)', entry)
        if module_match:
            return module_match.group(1)
        if 'scripts/' in entry:
            script_match = re.search(r'(scripts/[A-Za-z0-9_\-\/]+\.py)', entry)
            if script_match:
                return script_match.group(1)
        words = entry.split()
        if words:
            return words[0]
    return hook_id


def _collect_pre_commit_inventory(root: Path) -> Dict[str, object]:
    """Collect pre-commit hook inventory.

    Args:
        root (Path): Repository root.

    Returns:
        Dict[str, object]: Inventory summary for configured pre-commit hooks.
    """
    payload = _load_pre_commit_payload(root)
    hooks_payload: List[Dict[str, object]] = []
    repos = payload.get('repos')
    if isinstance(repos, list):
        for repo_item in repos:
            if not isinstance(repo_item, dict):
                continue
            repo = safe_string(repo_item.get('repo'))
            rev = safe_string(repo_item.get('rev'))
            hooks = repo_item.get('hooks')
            if not isinstance(hooks, list):
                continue
            for hook_item in hooks:
                if not isinstance(hook_item, dict):
                    continue
                hook_id = safe_string(hook_item.get('id'))
                if not hook_id:
                    continue
                hooks_payload.append(
                    {
                        'repo': repo,
                        'rev': rev,
                        'id': hook_id,
                        'name': safe_string(hook_item.get('name')),
                        'alias': safe_string(hook_item.get('alias')),
                        'entry': safe_string(hook_item.get('entry')),
                        'language': safe_string(hook_item.get('language')),
                        'files': safe_string(hook_item.get('files')),
                        'stages': string_list(hook_item.get('stages')),
                        'tool': _hook_tool_token(hook_item),
                    }
                )
    hooks_payload.sort(
        key=lambda item: (
            str(item.get('repo', '')),
            str(item.get('id', '')),
            str(item.get('entry', '')),
        )
    )
    tools = sorted(
        {str(item.get('tool', '')) for item in hooks_payload if str(item.get('tool', '')).strip()}
    )
    return {
        'hook_count': len(hooks_payload),
        'tool_count': len(tools),
        'tools': tools,
        'hooks': hooks_payload,
    }


def _parse_justfile_recipes(content: str) -> Dict[str, List[str]]:
    """Parse recipe->command mapping from justfile content.

    Args:
        content (str): Raw justfile text.

    Returns:
        Dict[str, List[str]]: Recipe names mapped to command lines.
    """
    recipes: Dict[str, List[str]] = {}
    current: Optional[str] = None
    for raw in content.splitlines():
        line = raw.rstrip()
        stripped = line.strip()
        if not stripped or stripped.startswith('#'):
            continue
        if line.startswith((' ', '\t')):
            if current is None:
                continue
            command = stripped[1:].strip() if stripped.startswith('@') else stripped
            if command:
                recipes[current].append(command)
            continue
        current = None
        if ':=' in line:
            continue
        match = _RECIPE_LINE_RE.match(line)
        if not match:
            continue
        recipes.setdefault(match.group(1), [])
        current = match.group(1)
    return recipes


def _is_quality_recipe(name: str, commands: Sequence[str]) -> bool:
    """Return True when a just recipe is quality-oriented.

    Args:
        name (str): Just recipe name.
        commands (Sequence[str]): Command lines bound to the recipe.

    Returns:
        bool: Whether the recipe targets quality tooling.
    """
    lowered_name = name.lower()
    if any(token in lowered_name for token in _QUALITY_RECIPE_TOKENS):
        return True
    body = '\n'.join(commands).lower()
    return any(token in body for token in _QUALITY_COMMAND_TOKENS)


def _command_tool_token(command: str) -> str:
    """Extract a representative tool token from a shell command line.

    Args:
        command (str): Shell command line.

    Returns:
        str: Representative tool token extracted from the command.
    """
    module_match = re.search(r'python\s+-m\s+([A-Za-z0-9_\.]+)', command)
    if module_match:
        return module_match.group(1)
    script_match = re.search(r'(scripts/[A-Za-z0-9_\-\/]+\.py)', command)
    if script_match:
        return script_match.group(1)
    words = command.split()
    return words[0] if words else ''


def _collect_justfile_inventory(root: Path) -> Dict[str, object]:
    """Collect quality-relevant justfile recipes and commands.

    Args:
        root (Path): Repository root.

    Returns:
        Dict[str, object]: Inventory summary for quality-oriented just recipes.
    """
    path = root / _JUSTFILE_PATH
    if not path.exists():
        return {'recipe_count': 0, 'command_count': 0, 'tools': [], 'recipes': []}
    recipe_map = _parse_justfile_recipes(read_text(path, encoding='utf-8'))
    recipes: List[Dict[str, object]] = []
    tools = set()
    for name in sorted(recipe_map):
        commands = recipe_map[name]
        if not _is_quality_recipe(name, commands):
            continue
        command_items = []
        for command in commands:
            tool = _command_tool_token(command)
            if tool:
                tools.add(tool)
            command_items.append({'command': command, 'tool': tool})
        recipes.append({'name': name, 'commands': command_items})
    return {
        'recipe_count': len(recipes),
        'command_count': sum(len(_mapping_command_items(item)) for item in recipes),
        'tools': sorted(tools),
        'recipes': recipes,
    }


def _collect_external_quality_tool_inventory(root: Path) -> Dict[str, object]:
    """Collect external quality tool catalog coverage for inventory artifacts.

    Args:
        root (Path): Repository root.

    Returns:
        Dict[str, object]: Coverage summary for external quality tools.
    """
    tools = external_quality_tool_catalog(root)
    return {
        'tool_count': len(tools),
        'targeted_tool_count': sum(
            bool(_object_to_int(item.get('target_count', 0)) > 0) for item in tools
        ),
        'target_count': sum(_object_to_int(item.get('target_count', 0)) for item in tools),
        'runtime_probe_count': sum(1 for item in tools if bool(item.get('runtime_probe'))),
        'auto_fix_count': sum(1 for item in tools if bool(item.get('auto_fix'))),
        'tools': tools,
    }
