"""Fail if repo config layout deviates from policy."""

# ============================================================================
# Imports
# ============================================================================

import csv
from pathlib import Path

from di_effect_compat.toml import tomllib
from di_effect_stdlib.io.path_scan import iter_paths_by_glob
from di_effect_stdlib.io.text import read_text
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.lint.paths import BANDIT_CONFIG
from di_effect_tooling.lint.paths import CODESPELL_CONFIG
from di_effect_tooling.lint.paths import DOCSTR_COVERAGE_CONFIG
from di_effect_tooling.lint.paths import DOCSTR_COVERAGE_STRICT_CONFIG
from di_effect_tooling.lint.paths import IMPORT_LINTER_CONFIG
from di_effect_tooling.lint.paths import LINT_DIR
from di_effect_tooling.lint.paths import MARKDOWNLINT_CONFIG
from di_effect_tooling.lint.paths import MDFORMAT_CONFIG
from di_effect_tooling.lint.paths import MERMAID_CONFIG
from di_effect_tooling.lint.paths import VALE_CONFIG
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

ROOT_PRE_COMMIT = Path('.pre-commit-config.yaml')
DEPRECATED_PRE_COMMIT = Path('.config/lint/pre-commit-config.yaml')
CONFIG_ROOT = Path('.config')
TOOLING_CONDA_ENV = Path('.config/tooling/conda/environment.yml')
RUNTIME_ENV_DIR = Path('.config/env')
RUNTIME_CONDA_DIR = RUNTIME_ENV_DIR / 'conda'
RUNTIME_ENV_FILENAME = 'environment.yml'
LINT_BASELINE_PATTERN = '*-baseline.json'
IDE_PYCHARM_DIR = Path('.config/ide/pycharm')
DEPRECATED_IDE_MODULE = IDE_PYCHARM_DIR / 'di-effect.iml'
LINT_ALLOWED_FILES = {
    'README.md',
}
LINT_ALLOWED_DIRS = {
    'markdown',
    'prose',
    'python',
    'yaml',
    'toml',
}
LINT_ALLOWED_SUBDIR_FILES = {
    'python': {
        'README.md',
        'bandit.toml',
        'import-linter.ini',
        'docstr-coverage.yaml',
        'docstr-coverage-strict.yaml',
    },
    'markdown': {
        'README.md',
        '.markdownlint-cli2.yaml',
        'mdformat.toml',
        'mermaid.json',
    },
    'prose': {
        'README.md',
        'codespell.ini',
        'vale.ini',
    },
    'yaml': {
        'README.md',
        'yamllint.yaml',
        'spectral.yaml',
    },
    'toml': {
        'README.md',
        'taplo.toml',
        'format-style.toml',
    },
}
LINT_REQUIRED_FILES = [
    BANDIT_CONFIG,
    IMPORT_LINTER_CONFIG,
    DOCSTR_COVERAGE_CONFIG,
    DOCSTR_COVERAGE_STRICT_CONFIG,
    VALE_CONFIG,
    CODESPELL_CONFIG,
    MARKDOWNLINT_CONFIG,
    MERMAID_CONFIG,
    MDFORMAT_CONFIG,
    LINT_DIR / 'toml' / 'format-style.toml',
]
LINT_FORBIDDEN_PATHS = [
    LINT_DIR / 'markdown.markdownlint-cli2.yaml',
    LINT_DIR / 'markdownlint-cli2.yaml',
    LINT_DIR / 'md.markdownlint-cli2.yaml',
    LINT_DIR / '.markdownlint-cli2.yaml',
    LINT_DIR / '.markdownlint-cli2.jsonc',
    LINT_DIR / 'markdownlint-cli2.jsonc',
    LINT_DIR / 'md.markdownlint-cli2.jsonc',
    LINT_DIR / 'markdown.markdownlint-cli2.jsonc',
    LINT_DIR / '.mdformat.toml',
    LINT_DIR / 'mdformat.toml',
    LINT_DIR / 'mermaid.json',
    LINT_DIR / 'markdown.md',
    LINT_DIR / 'prose.md',
    LINT_DIR / 'python.md',
    LINT_DIR / 'prose-codespell.ini',
    LINT_DIR / 'prose-vale.ini',
    LINT_DIR / 'python-bandit.toml',
    LINT_DIR / 'python-import-linter.ini',
    LINT_DIR / 'python-docstr-coverage.yaml',
    LINT_DIR / 'python-docstr-coverage-strict.yaml',
]
CONFIG_ALLOWED_DIRS = {
    'ci',
    'env',
    'ide',
    'lint',
    'requirements',
    'tooling',
}
CONFIG_ALLOWED_FILES = {'README.md'}

# ============================================================================
# Helpers
# ============================================================================


def _check_root_files(root: Path) -> list:
    """Check required root-level config files."""
    issues = []
    if not (root / ROOT_PRE_COMMIT).is_file():
        issues.append('Missing root pre-commit config: .pre-commit-config.yaml')
    if (root / DEPRECATED_PRE_COMMIT).exists():
        issues.append(
            'Deprecated pre-commit config still exists: .config/lint/pre-commit-config.yaml'
        )
    if not (root / TOOLING_CONDA_ENV).is_file():
        issues.append('Missing tooling conda env file: .config/tooling/conda/environment.yml')
    return issues


def _check_config_root_entries(root: Path) -> list:
    """Check entries under the .config root."""
    issues = []
    config_root = root / CONFIG_ROOT
    if not config_root.is_dir():
        issues.append('Missing config root directory: .config')
        return issues
    for entry in config_root.iterdir():
        rel = entry.relative_to(root).as_posix()
        if entry.is_dir():
            if entry.name not in CONFIG_ALLOWED_DIRS:
                issues.append(f'Unexpected config directory: {rel}')
            continue
        if entry.is_file() and entry.name not in CONFIG_ALLOWED_FILES:
            issues.append(f'Unexpected config file: {rel}')
    return issues


def _check_runtime_env(root: Path) -> list:
    """Check runtime env template layout."""
    issues = []
    if (root / RUNTIME_CONDA_DIR).exists():
        issues.append('Runtime env templates must not include conda: .config/env/conda')

    env_dir = root / RUNTIME_ENV_DIR
    if env_dir.is_dir():
        for path in iter_paths_by_glob(env_dir, [RUNTIME_ENV_FILENAME]):
            rel_path = path.relative_to(root)
            issues.append(
                f'Runtime env templates must not include {RUNTIME_ENV_FILENAME}: {rel_path}'
            )
    return issues


def _check_deprecated_ide_module(root: Path) -> list:
    """Check for deprecated IDE module templates."""
    if (root / DEPRECATED_IDE_MODULE).exists():
        return [
            'Deprecated PyCharm module template still exists: .config/ide/pycharm/di-effect.iml'
        ]
    return []


def _check_lint_baselines(root: Path) -> list:
    """Check that lint baselines live under rules/lint/baselines."""
    issues = []
    lint_dir = root / LINT_DIR
    if lint_dir.is_dir():
        for path in iter_paths_by_glob(lint_dir, [LINT_BASELINE_PATTERN]):
            rel_path = path.relative_to(root)
            issues.append(f'Lint baselines must live in rules/lint/baselines: {rel_path}')
    return issues


def _check_lint_layout(root: Path) -> list:
    """Check lint directory layout and required files."""
    issues = []
    lint_root = root / LINT_DIR
    if not lint_root.exists():
        issues.append('Missing lint config root: .config/lint')
        return issues

    issues.extend(_check_lint_root_entries(root, lint_root))
    issues.extend(_check_lint_required_files(root))
    issues.extend(_check_lint_forbidden_paths(root))
    issues.extend(_check_format_style_consistency(root))
    return issues


def _check_lint_root_entries(root: Path, lint_root: Path) -> list:
    """Check lint root entries against allowed lists."""
    issues = []
    for entry in lint_root.iterdir():
        rel = entry.relative_to(root).as_posix()
        if entry.is_dir():
            if entry.name not in LINT_ALLOWED_DIRS:
                issues.append(f'Unexpected lint subdirectory: {rel}')
                continue
            issues.extend(_check_lint_subdir(root, entry))
            continue
        if entry.is_file() and entry.name not in LINT_ALLOWED_FILES:
            issues.append(f'Unexpected lint file: {rel}')
    return issues


def _check_lint_subdir(root: Path, lint_dir: Path) -> list:
    """Check lint subdirectory contents against allowed lists."""
    issues = []
    allowed = LINT_ALLOWED_SUBDIR_FILES.get(lint_dir.name, set())
    for entry in lint_dir.iterdir():
        rel = entry.relative_to(root).as_posix()
        if entry.is_dir():
            issues.append(f'Unexpected lint nested directory: {rel}')
            continue
        if entry.is_file() and entry.name not in allowed:
            issues.append(f'Unexpected lint file: {rel}')
    missing = sorted(name for name in allowed if not (lint_dir / name).exists())
    for name in missing:
        rel = (lint_dir / name).relative_to(root).as_posix()
        issues.append(f'Missing lint config: {rel}')
    return issues


def _check_lint_required_files(root: Path) -> list:
    """Check that required lint config files exist."""
    issues = []
    for rel_path in LINT_REQUIRED_FILES:
        if not (root / rel_path).is_file():
            issues.append(f'Missing lint config: {rel_path.as_posix()}')
    return issues


def _check_lint_forbidden_paths(root: Path) -> list:
    """Check for deprecated lint config paths."""
    issues = []
    for rel_path in LINT_FORBIDDEN_PATHS:
        if (root / rel_path).exists():
            issues.append(f'Deprecated lint path still exists: {rel_path.as_posix()}')
    return issues


def _check_format_style_consistency(root: Path) -> list:
    """Check style profile consistency across formatter configs."""
    issues = []
    style_path = root / LINT_DIR / 'toml' / 'format-style.toml'
    taplo_path = root / LINT_DIR / 'toml' / 'taplo.toml'
    pre_commit_path = root / ROOT_PRE_COMMIT

    style_payload = _load_toml_payload(style_path, issues, label='format style profile')
    taplo_payload = _load_toml_payload(taplo_path, issues, label='taplo config')
    if style_payload is None or taplo_payload is None:
        return issues

    style_global = _table(style_payload, 'global')
    style_toml = _table(style_payload, 'toml')
    style_json = _table(style_payload, 'json')
    style_yaml = _table(style_payload, 'yaml')
    taplo_formatting = _table(taplo_payload, 'formatting')

    style_column = _int_value(style_global, 'column_width')
    taplo_column = _int_value(taplo_formatting, 'column_width')
    if style_column is not None and taplo_column is not None and style_column != taplo_column:
        issues.append(
            'taplo column_width must match .config/lint/toml/format-style.toml [global.column_width]'
        )

    style_indent = _int_value(style_global, 'indent')
    taplo_indent = _indent_size(_str_value(taplo_formatting, 'indent_string'))
    if style_indent is not None and taplo_indent is not None and style_indent != taplo_indent:
        issues.append(
            'taplo indent_string width must match .config/lint/toml/format-style.toml [global.indent]'
        )

    _check_bool_match(
        issues,
        style_toml,
        'reorder_keys',
        taplo_formatting,
        'reorder_keys',
        'taplo reorder_keys',
    )
    _check_bool_match(
        issues,
        style_toml,
        'align_entries',
        taplo_formatting,
        'align_entries',
        'taplo align_entries',
    )
    _check_bool_match(
        issues,
        style_toml,
        'trailing_comma',
        taplo_formatting,
        'trailing_comma',
        'taplo trailing_comma',
    )

    if not pre_commit_path.exists():
        return issues
    pre_commit_text = read_text(pre_commit_path, encoding='utf-8')
    pre_commit_hooks = _collect_pre_commit_hooks(pre_commit_text)
    _check_pre_commit_json_style(issues, style_json, pre_commit_hooks)
    _check_pre_commit_yaml_style(issues, style_yaml, pre_commit_hooks)
    _check_pre_commit_line_endings(issues, style_global, pre_commit_hooks)
    _check_pre_commit_final_newline(issues, style_global, pre_commit_hooks)
    return issues


def _load_toml_payload(path: Path, issues: list, *, label: str):
    """Load TOML payload and collect parse issues."""
    if not path.exists():
        issues.append(f'Missing {label}: {path.as_posix()}')
        return None
    try:
        return tomllib.loads(read_text(path, encoding='utf-8'))
    except Exception:  # noqa: BLE001 - validation path
        issues.append(f'Failed to parse {label}: {path.as_posix()}')
        return None


def _table(payload: object, key: str) -> dict:
    """Return table payload when present."""
    if isinstance(payload, dict):
        table = payload.get(key)
        if isinstance(table, dict):
            return table
    return {}


def _int_value(payload: dict, key: str):
    """Return integer value when present and valid."""
    value = payload.get(key)
    if isinstance(value, int):
        return value
    return None


def _str_value(payload: dict, key: str):
    """Return string value when present and valid."""
    value = payload.get(key)
    if isinstance(value, str):
        return value
    return None


def _bool_value(payload: dict, key: str):
    """Return boolean value when present and valid."""
    value = payload.get(key)
    if isinstance(value, bool):
        return value
    return None


def _indent_size(value: object):
    """Return indent width from indent string."""
    if not isinstance(value, str):
        return None
    if value and all(ch == ' ' for ch in value):
        return len(value)
    return None


def _check_bool_match(
    issues: list,
    left: dict,
    left_key: str,
    right: dict,
    right_key: str,
    label: str,
) -> None:
    """Check boolean value equality between style and target tables."""
    left_value = _bool_value(left, left_key)
    right_value = _bool_value(right, right_key)
    if left_value is None or right_value is None:
        return
    if left_value != right_value:
        issues.append(f'{label} must match .config/lint/toml/format-style.toml [{left_key}]')


def _collect_pre_commit_hooks(content: str) -> dict:
    """Return pre-commit hook payloads keyed by hook id."""
    hooks = {}
    lines = content.splitlines()
    current_hook = None
    line_count = len(lines)
    index = 0
    while index < line_count:
        line = lines[index]
        stripped = line.strip()
        if stripped.startswith('- id: '):
            current_hook = stripped[6:].strip()
            hooks.setdefault(current_hook, {})
            index += 1
            continue
        if current_hook is None or not stripped.startswith('args:'):
            index += 1
            continue

        payload = hooks.setdefault(current_hook, {})
        args_text = stripped[5:].strip()
        if args_text:
            payload['args'] = _parse_inline_list(args_text)
            index += 1
            continue

        args = []
        args_indent = len(line) - len(line.lstrip(' '))
        index += 1
        while index < line_count:
            next_line = lines[index]
            next_stripped = next_line.strip()
            if not next_stripped:
                index += 1
                continue
            next_indent = len(next_line) - len(next_line.lstrip(' '))
            if next_indent <= args_indent:
                break
            if next_stripped.startswith('- '):
                token = next_stripped[2:].strip().strip('"').strip("'")
                args.append(token)
                index += 1
                continue
            break
        payload['args'] = args
    return hooks


def _parse_inline_list(value: str) -> list:
    """Parse an inline YAML list value into items."""
    text = value.strip()
    if not text.startswith('[') or not text.endswith(']'):
        return []
    inner = text[1:-1].strip()
    if not inner:
        return []
    try:
        row = next(csv.reader([inner], skipinitialspace=True))
    except Exception:  # noqa: BLE001 - validation helper
        return []
    return [item.strip() for item in row if item.strip()]


def _hook_args(hooks: dict, hook_id: str):
    """Return args list for hook id."""
    payload = hooks.get(hook_id)
    if not isinstance(payload, dict):
        return None
    args = payload.get('args')
    if not isinstance(args, list):
        return None
    return [str(item) for item in args]


def _arg_has_value(args: list, flag: str, expected: str) -> bool:
    """Return whether args contain flag with expected value."""
    pair = '{0}={1}'.format(flag, expected)
    for idx, arg in enumerate(args):
        if arg == pair:
            return True
        if arg == flag and idx + 1 < len(args) and args[idx + 1] == expected:
            return True
    return False


def _check_pre_commit_json_style(issues: list, style_json: dict, hooks: dict) -> None:
    """Check JSON formatter args in pre-commit config."""
    args = _hook_args(hooks, 'pretty-format-json')
    if args is None:
        issues.append('Missing pre-commit hook: pretty-format-json')
        return
    indent = _int_value(style_json, 'indent')
    if indent is not None and not _arg_has_value(args, '--indent', str(indent)):
        issues.append('pretty-format-json indent must match .config/lint/toml/format-style.toml')
    sort_keys = _bool_value(style_json, 'sort_keys')
    if sort_keys is False and '--no-sort-keys' not in args:
        issues.append('pretty-format-json must disable key sorting per format-style.toml')


def _check_pre_commit_yaml_style(issues: list, style_yaml: dict, hooks: dict) -> None:
    """Check YAML formatter args in pre-commit config."""
    args = _hook_args(hooks, 'pretty-format-yaml')
    if args is None:
        issues.append('Missing pre-commit hook: pretty-format-yaml')
        return
    indent = _int_value(style_yaml, 'indent')
    if indent is not None and not _arg_has_value(args, '--indent', str(indent)):
        issues.append('pretty-format-yaml indent must match .config/lint/toml/format-style.toml')
    preserve_quotes = _bool_value(style_yaml, 'preserve_quotes')
    if preserve_quotes and '--preserve-quotes' not in args:
        issues.append('pretty-format-yaml must preserve quotes per format-style.toml')


def _check_pre_commit_line_endings(issues: list, style_global: dict, hooks: dict) -> None:
    """Check line-ending fixer args in pre-commit config."""
    args = _hook_args(hooks, 'mixed-line-ending')
    if args is None:
        issues.append('Missing pre-commit hook: mixed-line-ending')
        return
    newline = _str_value(style_global, 'newline')
    if newline == 'lf' and not _arg_has_value(args, '--fix', 'lf'):
        issues.append('mixed-line-ending hook must enforce LF per format-style.toml')


def _check_pre_commit_final_newline(issues: list, style_global: dict, hooks: dict) -> None:
    """Check final newline policy in pre-commit config."""
    if _bool_value(style_global, 'final_newline') and 'end-of-file-fixer' not in hooks:
        issues.append('end-of-file-fixer hook must enforce final_newline per format-style.toml')


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """Run config layout checks and report violations.

    Returns:
        int: Exit code.
    """
    root = repo_root()
    issues = []
    issues.extend(_check_root_files(root))
    issues.extend(_check_config_root_entries(root))
    issues.extend(_check_runtime_env(root))
    issues.extend(_check_deprecated_ide_module(root))
    issues.extend(_check_lint_baselines(root))
    issues.extend(_check_lint_layout(root))

    if issues:
        emit_line('Config layout violations detected:')
        for issue in issues:
            emit_line(f'- {issue}')
        emit_line(
            'Keep runtime templates in .config/env, tooling envs in .config/tooling, and lint configs under'
            ' .config/lint/{python,markdown,prose} with the approved filenames.'
        )
        return 1

    emit_line('Config layout check passed.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
