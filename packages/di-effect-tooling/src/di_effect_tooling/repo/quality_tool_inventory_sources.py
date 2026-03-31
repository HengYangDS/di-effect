"""Inventory-source helpers for the quality tooling generator.

Responsibility: Collect policy, pre-commit, justfile, and external-tool inventory surfaces.
Usage: Import from the inventory generator script.
Boundary: Read repository config and command-plan payloads only; no artifact writes.
"""

# ============================================================================
# Imports
# ============================================================================

import json
import re
import shlex
import subprocess
import sys
from pathlib import Path
from typing import Dict
from typing import List
from typing import Optional
from typing import Sequence

from di_effect_stdlib.io.text import read_text

from .external_quality_tool_catalog import external_quality_tool_catalog
from .quality_tool_inventory_common import normalize_command_tokens as _normalize_command_tokens
from .quality_tool_inventory_common import normalize_script_token as _normalize_script_token
from .quality_tool_inventory_common import safe_string as _safe_string
from .quality_tool_inventory_common import string_list as _string_list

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

# ============================================================================
# Private Helpers
# ============================================================================


def _extract_tool_token(command: Sequence[str]) -> str:
    """Extract a tool token from a command sequence."""
    if not command:
        return ''
    if _is_python_module_command(command):
        return _safe_string(command[_PYTHON_MODULE_TOKEN_INDEX])
    if _is_python_script_command(command):
        return _normalize_script_token(command[_PYTHON_SCRIPT_TOKEN_INDEX])
    return Path(_safe_string(command[0])).name


def _command_to_script_paths(command: Sequence[str]) -> List[str]:
    """Extract referenced repository script paths from a command."""
    paths: List[str] = []
    for token in command:
        normalized = _normalize_script_token(token)
        if _is_repo_script_path(normalized):
            paths.append(normalized)
    if _is_python_module_command(command):
        module_path = _normalize_script_token(command[_PYTHON_MODULE_TOKEN_INDEX])
        if _is_repo_script_path(module_path):
            paths.append(module_path)
    return sorted(set(paths))


def _is_python_module_command(command: Sequence[str]) -> bool:
    """Return whether one command uses python -m semantics."""
    return len(command) >= _MODULE_COMMAND_MIN_LEN and command[_PYTHON_SCRIPT_TOKEN_INDEX] == '-m'


def _is_python_script_command(command: Sequence[str]) -> bool:
    """Return whether one command invokes a Python script path directly."""
    return len(command) >= _SCRIPT_COMMAND_MIN_LEN and command[_PYTHON_SCRIPT_TOKEN_INDEX].endswith(
        _REPO_SCRIPT_SUFFIX
    )


def _is_repo_script_path(path: str) -> bool:
    """Return whether one normalized path points at a repo script."""
    return path.startswith(_REPO_SCRIPT_PREFIX) and path.endswith(_REPO_SCRIPT_SUFFIX)


def _split_shell_like_command(command: str) -> List[str]:
    """Split one shell-like command string from config surfaces."""
    text = _safe_string(command)
    if not text:
        return []
    try:
        return shlex.split(text)
    except ValueError:
        return text.split()


def _run_policy_list(root: Path, mode: str) -> dict:
    """Run run_policy --list --json for a specific mode."""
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
    completed = subprocess.run(  # noqa: S603 - repo-controlled argv, no shell expansion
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
    """Parse JSON payload, tolerating surrounding log lines."""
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
    """Collect policy gate inventory across canonical modes."""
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
            label = _safe_string(step.get('label'))
            command = _normalize_command_tokens(_string_list(step.get('command')), root=root)
            if not label or not command:
                continue
            key = json.dumps({'label': label, 'command': command}, sort_keys=True)
            item = entries_by_key.get(key)
            if item is None:
                item = {
                    'label': label,
                    'command': command,
                    'requires': sorted(set(_string_list(step.get('requires')))),
                    'modes_defined': sorted(set(_string_list(step.get('modes')))),
                    'modes_listed': set(),
                    'modes_will_run': set(),
                    'tool': _extract_tool_token(command),
                    'script_paths': _command_to_script_paths(command),
                }
                entries_by_key[key] = item
            item['modes_listed'].add(mode)
            if bool(step.get('will_run')):
                item['modes_will_run'].add(mode)
    entries: List[Dict[str, object]] = []
    for item in entries_by_key.values():
        entries.append(
            {
                'label': item['label'],
                'command': item['command'],
                'requires': item['requires'],
                'modes_defined': item['modes_defined'],
                'modes_listed': sorted(item['modes_listed']),
                'modes_will_run': sorted(item['modes_will_run']),
                'tool': item['tool'],
                'script_paths': item['script_paths'],
            }
        )
    entries.sort(key=lambda row: (str(row['label']), ' '.join(row['command'])))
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
    """Load pre-commit YAML payload."""
    path = root / _PRE_COMMIT_PATH
    if not path.exists():
        return {}
    try:
        import yaml  # type: ignore[import-untyped]
    except Exception as exc:
        raise RuntimeError(f'PyYAML is required to parse .pre-commit-config.yaml: {exc}') from exc
    payload = yaml.safe_load(read_text(path, encoding='utf-8', errors='replace'))
    return payload if isinstance(payload, dict) else {}


def _hook_tool_token(hook: Dict[str, object]) -> str:
    """Return a representative tool token for a pre-commit hook."""
    hook_id = _safe_string(hook.get('id'))
    entry = _safe_string(hook.get('entry'))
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
    """Collect pre-commit hook inventory."""
    payload = _load_pre_commit_payload(root)
    hooks_payload: List[Dict[str, object]] = []
    repos = payload.get('repos')
    if isinstance(repos, list):
        for repo_item in repos:
            if not isinstance(repo_item, dict):
                continue
            repo = _safe_string(repo_item.get('repo'))
            rev = _safe_string(repo_item.get('rev'))
            hooks = repo_item.get('hooks')
            if not isinstance(hooks, list):
                continue
            for hook_item in hooks:
                if not isinstance(hook_item, dict):
                    continue
                hook_id = _safe_string(hook_item.get('id'))
                if not hook_id:
                    continue
                hooks_payload.append(
                    {
                        'repo': repo,
                        'rev': rev,
                        'id': hook_id,
                        'name': _safe_string(hook_item.get('name')),
                        'alias': _safe_string(hook_item.get('alias')),
                        'entry': _safe_string(hook_item.get('entry')),
                        'language': _safe_string(hook_item.get('language')),
                        'files': _safe_string(hook_item.get('files')),
                        'stages': _string_list(hook_item.get('stages')),
                        'tool': _hook_tool_token(hook_item),
                    }
                )
    hooks_payload.sort(key=lambda item: (item['repo'], item['id'], item['entry']))
    tools = sorted({item['tool'] for item in hooks_payload if item.get('tool')})
    return {
        'hook_count': len(hooks_payload),
        'tool_count': len(tools),
        'tools': tools,
        'hooks': hooks_payload,
    }


def _parse_justfile_recipes(content: str) -> Dict[str, List[str]]:
    """Parse recipe->command mapping from justfile content."""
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
    """Return True when a just recipe is quality-oriented."""
    lowered_name = name.lower()
    if any(token in lowered_name for token in _QUALITY_RECIPE_TOKENS):
        return True
    body = '\n'.join(commands).lower()
    return any(token in body for token in _QUALITY_COMMAND_TOKENS)


def _command_tool_token(command: str) -> str:
    """Extract a representative tool token from a shell command line."""
    module_match = re.search(r'python\s+-m\s+([A-Za-z0-9_\.]+)', command)
    if module_match:
        return module_match.group(1)
    script_match = re.search(r'(scripts/[A-Za-z0-9_\-\/]+\.py)', command)
    if script_match:
        return script_match.group(1)
    words = command.split()
    return words[0] if words else ''


def _collect_justfile_inventory(root: Path) -> Dict[str, object]:
    """Collect quality-relevant justfile recipes and commands."""
    path = root / _JUSTFILE_PATH
    if not path.exists():
        return {'recipe_count': 0, 'command_count': 0, 'tools': [], 'recipes': []}
    recipe_map = _parse_justfile_recipes(read_text(path, encoding='utf-8', errors='replace'))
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
        'command_count': sum(len(item['commands']) for item in recipes),
        'tools': sorted(tools),
        'recipes': recipes,
    }


def _collect_external_quality_tool_inventory(root: Path) -> Dict[str, object]:
    """Collect external quality tool catalog coverage for inventory artifacts."""
    tools = external_quality_tool_catalog(root)
    return {
        'tool_count': len(tools),
        'targeted_tool_count': sum(1 for item in tools if int(item.get('target_count', 0)) > 0),
        'target_count': sum(int(item.get('target_count', 0)) for item in tools),
        'runtime_probe_count': sum(1 for item in tools if bool(item.get('runtime_probe'))),
        'auto_fix_count': sum(1 for item in tools if bool(item.get('auto_fix'))),
        'tools': tools,
    }
