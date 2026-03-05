"""Fail if repo config layout deviates from policy."""

# ============================================================================
# Imports
# ============================================================================

import csv
import re
from pathlib import Path
from typing import List
from typing import Optional
from urllib.parse import urlparse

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
TOOLING_AUTOMATION_DIR = Path('.config/tooling/automation')
AGENT_AUTOMATION_DIR = Path('.config/tooling/agents/automation')
TOOLING_REPO_DIR = Path('.config/tooling/repo')
SECTION_GOVERNANCE_POLICY_PATH = TOOLING_REPO_DIR / 'section_governance.toml'
FORMAT_EXCEPTION_REGISTRY_PATH = TOOLING_REPO_DIR / 'format_exceptions.toml'
SECTION_GOVERNANCE_EXCEPTION_REGISTRY_PATH = TOOLING_REPO_DIR / 'section_governance_exceptions.toml'
OWNERS_REGISTRY_PATH = TOOLING_REPO_DIR / 'owners.toml'
LEARNING_CONFIG_PATH = TOOLING_AUTOMATION_DIR / 'learning.toml'
LEGACY_LEARNING_SOURCES_PATH = TOOLING_AUTOMATION_DIR / 'learning_sources.txt'
LEGACY_LEARNING_ALLOWLIST_PATH = TOOLING_AUTOMATION_DIR / 'learning_allowlist.txt'
AGENT_AUTOMATION_ALLOWED_SUFFIXES = {'.toml', '.yaml', '.yml', '.json', '.md'}
_ALLOWLIST_DOMAIN_RE = re.compile(
    r'^[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?(?:\.[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?)+$'
)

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


def _check_learning_automation_config(root: Path) -> list:
    """Validate unattended learning source/allowlist config under .config/tooling/automation."""
    issues = []
    config_path = root / LEARNING_CONFIG_PATH
    legacy_paths = [
        root / LEGACY_LEARNING_ALLOWLIST_PATH,
        root / LEGACY_LEARNING_SOURCES_PATH,
    ]
    for legacy_path in legacy_paths:
        if legacy_path.exists():
            issues.append(
                'Deprecated learning config path still exists: {0}'.format(
                    legacy_path.relative_to(root).as_posix()
                )
            )

    payload: dict = {}
    if not config_path.is_file():
        issues.append(f'Missing learning automation config: {LEARNING_CONFIG_PATH.as_posix()}')
        return issues
    try:
        payload = tomllib.loads(read_text(config_path, encoding='utf-8', errors='replace'))
    except Exception as exc:
        issues.append(
            f'Failed to parse learning automation TOML {LEARNING_CONFIG_PATH.as_posix()}: {exc}'
        )
        return issues
    learning = payload.get('learning') if isinstance(payload, dict) else None
    if not isinstance(learning, dict):
        issues.append(
            'Learning automation config must define table [learning]: {0}'.format(
                LEARNING_CONFIG_PATH.as_posix()
            )
        )
        return issues

    raw_allowlist = learning.get('allowlist')
    if not isinstance(raw_allowlist, list):
        issues.append('learning.allowlist must be an array of domain strings')
        raw_allowlist = []

    allowlist: List[str] = []
    seen_allowlist = set()
    for item in raw_allowlist:
        if not isinstance(item, str):
            issues.append('learning.allowlist entries must be strings')
            continue
        token = item.strip().lstrip('\ufeff').lower()
        if not token:
            continue
        if token in seen_allowlist:
            issues.append(f'Duplicate learning allowlist entry: {token}')
            continue
        seen_allowlist.add(token)
        if '://' in token or '/' in token:
            issues.append(f'Invalid learning allowlist entry (must be bare domain): {token}')
            continue
        if _ALLOWLIST_DOMAIN_RE.match(token) is None:
            issues.append(f'Invalid learning allowlist domain token: {token}')
            continue
        allowlist.append(token)
    if not allowlist:
        issues.append(
            'Learning allowlist must contain at least one domain: {0}'.format(
                LEARNING_CONFIG_PATH.as_posix()
            )
        )

    raw_sources = learning.get('sources')
    if not isinstance(raw_sources, list):
        issues.append('learning.sources must be an array of URLs')
        return issues
    sources: List[str] = []
    seen_sources = set()
    for item in raw_sources:
        if not isinstance(item, str):
            issues.append('learning.sources entries must be strings')
            continue
        url = item.strip().lstrip('\ufeff')
        if not url:
            continue
        if url in seen_sources:
            issues.append(f'Duplicate learning source URL: {url}')
            continue
        seen_sources.add(url)
        sources.append(url)

    if not sources:
        issues.append(
            'Learning sources config must include at least one URL: {0}'.format(
                LEARNING_CONFIG_PATH.as_posix()
            )
        )
        return issues

    for url in sources:
        parsed = urlparse(url)
        if parsed.scheme not in {'http', 'https'}:
            issues.append(f'Learning source URL must use http/https: {url}')
            continue
        host = (parsed.netloc or '').lower().split(':', 1)[0]
        if not host:
            issues.append(f'Learning source URL missing host: {url}')
            continue
        if host in {'localhost', '127.0.0.1', '::1'}:
            issues.append(f'Learning source URL host must not be local-only: {url}')
            continue
        if _ALLOWLIST_DOMAIN_RE.match(host) is None:
            issues.append(f'Learning source host is not a valid domain: {url}')
            continue
        if allowlist and not _host_allowlisted(host, allowlist):
            issues.append(
                'Learning source host is not allowlisted in {0}: {1}'.format(
                    LEARNING_CONFIG_PATH.as_posix(),
                    url,
                )
            )
    return issues


def _check_agent_automation_config(root: Path) -> list:
    """Validate .config/tooling/agents/automation file formats."""
    issues = []
    config_dir = root / AGENT_AUTOMATION_DIR
    if not config_dir.exists():
        return issues

    for path in sorted(config_dir.rglob('*')):
        if not path.is_file():
            continue
        rel = path.relative_to(root).as_posix()
        suffix = path.suffix.lower()
        if suffix == '.txt':
            issues.append(f'Deprecated text automation config path still exists: {rel}')
            continue
        if suffix and suffix in AGENT_AUTOMATION_ALLOWED_SUFFIXES:
            continue
        issues.append(
            'Unsupported automation config format under .config/tooling/agents/automation: {0}'.format(
                rel
            )
        )
    return issues


def _check_tooling_repo_registries(root: Path) -> list:
    """Validate tooling repo registries used by governance checks."""
    issues = []
    for rel_path, label in (
        (SECTION_GOVERNANCE_POLICY_PATH, 'section governance policy'),
        (FORMAT_EXCEPTION_REGISTRY_PATH, 'format exception registry'),
        (
            SECTION_GOVERNANCE_EXCEPTION_REGISTRY_PATH,
            'section governance exception registry',
        ),
        (OWNERS_REGISTRY_PATH, 'owner mapping registry'),
    ):
        path = root / rel_path
        if not path.is_file():
            issues.append(f'Missing {label}: {rel_path.as_posix()}')
            continue
        try:
            payload = tomllib.loads(read_text(path, encoding='utf-8', errors='replace'))
        except Exception as exc:
            issues.append(f'Failed to parse {label} {rel_path.as_posix()}: {exc}')
            continue
        if not isinstance(payload, dict):
            issues.append(f'Invalid {label} structure (expected TOML table): {rel_path.as_posix()}')
    return issues


def _host_allowlisted(host: str, allowlist: List[str]) -> bool:
    """Return True when host matches one allowlist domain or subdomain."""
    return any(host == entry or host.endswith('.' + entry) for entry in allowlist)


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
    style_principles = _table(style_payload, 'principles')
    style_toml = _table(style_payload, 'toml')
    style_json = _table(style_payload, 'json')
    style_yaml = _table(style_payload, 'yaml')
    style_markdown = _table(style_payload, 'markdown')
    taplo_formatting = _table(taplo_payload, 'formatting')

    mdformat_path = root / MDFORMAT_CONFIG
    mdformat_payload = _load_toml_payload(mdformat_path, issues, label='mdformat config')

    markdownlint_path = root / MARKDOWNLINT_CONFIG
    markdownlint_payload = _load_yaml_payload(
        markdownlint_path,
        issues,
        label='markdownlint config',
    )

    yamllint_path = root / LINT_DIR / 'yaml' / 'yamllint.yaml'
    yamllint_payload = _load_yaml_payload(
        yamllint_path,
        issues,
        label='yamllint config',
    )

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
    _check_bool_match(
        issues,
        style_toml,
        'array_trailing_comma',
        taplo_formatting,
        'array_trailing_comma',
        'taplo array_trailing_comma',
    )
    _check_bool_match(
        issues,
        style_toml,
        'array_auto_expand',
        taplo_formatting,
        'array_auto_expand',
        'taplo array_auto_expand',
    )
    _check_bool_match(
        issues,
        style_toml,
        'array_auto_collapse',
        taplo_formatting,
        'array_auto_collapse',
        'taplo array_auto_collapse',
    )
    _check_bool_match(
        issues,
        style_toml,
        'compact_arrays',
        taplo_formatting,
        'compact_arrays',
        'taplo compact_arrays',
    )
    _check_bool_match(
        issues,
        style_toml,
        'compact_inline_tables',
        taplo_formatting,
        'compact_inline_tables',
        'taplo compact_inline_tables',
    )
    _check_bool_match(
        issues,
        style_toml,
        'inline_table_expand',
        taplo_formatting,
        'inline_table_expand',
        'taplo inline_table_expand',
    )
    _check_int_match(
        issues,
        style_toml,
        'allowed_blank_lines',
        taplo_formatting,
        'allowed_blank_lines',
        'taplo allowed_blank_lines',
    )
    _check_bool_match(
        issues,
        style_global,
        'final_newline',
        taplo_formatting,
        'trailing_newline',
        'taplo trailing_newline',
    )
    _check_taplo_newline_mode(issues, style_global, taplo_formatting)
    _check_principle_consistency(
        issues,
        style_principles=style_principles,
        style_global=style_global,
        style_toml=style_toml,
        style_json=style_json,
        style_yaml=style_yaml,
        style_markdown=style_markdown,
    )
    _check_lint_toml_inline_arrays(issues, root, style_toml)
    _check_markdown_style_consistency(issues, style_global, style_markdown, mdformat_payload)
    _check_markdownlint_style_consistency(issues, style_markdown, markdownlint_payload)
    _check_yamllint_style_consistency(issues, style_yaml, yamllint_payload)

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


def _load_yaml_payload(path: Path, issues: list, *, label: str):
    """Load YAML payload and collect parse issues."""
    if not path.exists():
        issues.append(f'Missing {label}: {path.as_posix()}')
        return None
    try:
        import yaml  # type: ignore[import-untyped]

        payload = yaml.safe_load(read_text(path, encoding='utf-8'))
    except Exception:  # noqa: BLE001 - validation path
        issues.append(f'Failed to parse {label}: {path.as_posix()}')
        return None
    if payload is None:
        return {}
    if isinstance(payload, dict):
        return payload
    issues.append(f'Invalid {label}: {path.as_posix()}')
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


def _check_int_match(
    issues: list,
    left: dict,
    left_key: str,
    right: dict,
    right_key: str,
    label: str,
) -> None:
    """Check integer value equality between style and target tables."""
    left_value = _int_value(left, left_key)
    right_value = _int_value(right, right_key)
    if left_value is None or right_value is None:
        return
    if left_value != right_value:
        issues.append(f'{label} must match .config/lint/toml/format-style.toml [{left_key}]')


def _check_str_match(
    issues: list,
    left: dict,
    left_key: str,
    right: dict,
    right_key: str,
    label: str,
    *,
    section: str = 'toml',
) -> None:
    """Check string value equality between style and target tables."""
    left_value = _str_value(left, left_key)
    right_value = _str_value(right, right_key)
    if left_value is None or right_value is None:
        return
    if left_value != right_value:
        issues.append(
            f'{label} must match .config/lint/toml/format-style.toml [{section}.{left_key}]'
        )


def _check_taplo_newline_mode(issues: list, style_global: dict, taplo_formatting: dict) -> None:
    """Check taplo newline mode against format-style newline policy."""
    newline = _str_value(style_global, 'newline')
    taplo_crlf = _bool_value(taplo_formatting, 'crlf')
    if newline is None or taplo_crlf is None:
        return
    expected_crlf = newline.lower() == 'crlf'
    if taplo_crlf != expected_crlf:
        issues.append('taplo crlf must match .config/lint/toml/format-style.toml [global.newline]')


def _check_principle_consistency(
    issues: list,
    *,
    style_principles: dict,
    style_global: dict,
    style_toml: dict,
    style_json: dict,
    style_yaml: dict,
    style_markdown: dict,
) -> None:
    """Validate abstract style principles against concrete style settings."""
    if _bool_value(style_principles, 'tiered_line_width'):
        markdown_width = _int_value(style_markdown, 'line_length')
        global_width = _int_value(style_global, 'column_width')
        yaml_width = _int_value(style_yaml, 'line_length')
        if (
            markdown_width is not None
            and global_width is not None
            and yaml_width is not None
            and not (markdown_width <= global_width <= yaml_width)
        ):
            issues.append(
                'principles.tiered_line_width requires markdown.line_length <= global.column_width <= yaml.line_length'
            )

    if _bool_value(style_principles, 'stable_order'):
        if _bool_value(style_toml, 'reorder_keys') is True:
            issues.append('principles.stable_order requires toml.reorder_keys = false')
        if _bool_value(style_json, 'sort_keys') is True:
            issues.append('principles.stable_order requires json.sort_keys = false')

    if _bool_value(style_principles, 'multiline_structures'):
        if _bool_value(style_toml, 'array_auto_collapse') is not False:
            issues.append(
                'principles.multiline_structures requires toml.array_auto_collapse = false'
            )
        min_items = _int_value(style_toml, 'multiline_arrays_min_items')
        if min_items is not None and min_items < 2:
            issues.append(
                'principles.multiline_structures requires toml.multiline_arrays_min_items >= 2'
            )

    if _bool_value(style_principles, 'deterministic_lists'):
        if _str_value(style_markdown, 'ordered_list_style') != 'one':
            issues.append(
                'principles.deterministic_lists requires markdown.ordered_list_style = "one"'
            )
        if _str_value(style_markdown, 'unordered_list_style') != 'dash':
            issues.append(
                'principles.deterministic_lists requires markdown.unordered_list_style = "dash"'
            )

    if _bool_value(style_principles, 'low_noise_whitespace'):
        blank_lines = _int_value(style_toml, 'allowed_blank_lines')
        if blank_lines is not None and blank_lines > 1:
            issues.append('principles.low_noise_whitespace requires toml.allowed_blank_lines <= 1')
        if _bool_value(style_global, 'final_newline') is not True:
            issues.append('principles.low_noise_whitespace requires global.final_newline = true')


def _check_lint_toml_inline_arrays(issues: list, root: Path, style_toml: dict) -> None:
    """Require multi-item inline arrays to use multiline form in lint TOML configs."""
    min_items = _int_value(style_toml, 'multiline_arrays_min_items')
    if min_items is None or min_items < 2:
        return

    lint_root = root / LINT_DIR
    if not lint_root.exists():
        return

    for path in sorted(lint_root.rglob('*.toml')):
        rel = path.relative_to(root)
        text = read_text(path, encoding='utf-8-sig', errors='replace')
        for line_no, line in enumerate(text.splitlines(), 1):
            if _line_has_multi_item_inline_array(line, min_items):
                issues.append(
                    f'{rel.as_posix()}:{line_no} inline arrays with >= {min_items} items must be multiline'
                )


def _line_has_multi_item_inline_array(line: str, min_items: int) -> bool:
    """Return whether a TOML assignment line has an inline array with >= min_items."""
    content = _extract_inline_array_content(line)
    if content is None:
        return False
    return len(_split_toml_array_items(content)) >= min_items


def _extract_inline_array_content(line: str) -> Optional[str]:
    """Return inline array content for assignment lines, otherwise None."""
    source = _strip_toml_comment(line)
    assign_index = _find_unquoted_char(source, '=')
    if assign_index < 0:
        return None
    rhs = source[assign_index + 1 :].strip()
    if not rhs.startswith('['):
        return None

    end_index = _find_matching_bracket(rhs, 0)
    if end_index <= 0:
        return None

    trailing = rhs[end_index + 1 :].strip()
    if trailing:
        return None
    return rhs[1:end_index]


def _find_unquoted_char(text: str, token: str) -> int:
    """Return first unquoted token index in text, or -1 when missing."""
    quote: Optional[str] = None
    escape = False
    for idx, ch in enumerate(text):
        if quote is None:
            if ch in {'"', "'"}:
                quote = ch
                continue
            if ch == token:
                return idx
            continue

        if quote == '"' and ch == '\\' and not escape:
            escape = True
            continue
        if ch == quote and (quote != '"' or not escape):
            quote = None
        escape = False
    return -1


def _find_matching_bracket(text: str, start: int) -> int:
    """Return index of matching bracket for text[start] == '['; else -1."""
    quote: Optional[str] = None
    escape = False
    depth = 0
    for idx in range(start, len(text)):
        ch = text[idx]
        if quote is not None:
            if quote == '"' and ch == '\\' and not escape:
                escape = True
                continue
            if ch == quote and (quote != '"' or not escape):
                quote = None
            escape = False
            continue

        if ch in {'"', "'"}:
            quote = ch
            continue
        if ch == '[':
            depth += 1
            continue
        if ch == ']':
            depth -= 1
            if depth == 0:
                return idx
            continue
    return -1


def _strip_toml_comment(line: str) -> str:
    """Strip TOML comment marker (#) unless inside a quoted string."""
    quote: Optional[str] = None
    escape = False
    for idx, ch in enumerate(line):
        if quote is not None:
            if quote == '"' and ch == '\\' and not escape:
                escape = True
                continue
            if ch == quote and (quote != '"' or not escape):
                quote = None
            escape = False
            continue

        if ch in {'"', "'"}:
            quote = ch
            continue
        if ch == '#':
            return line[:idx]
    return line


def _split_toml_array_items(content: str) -> List[str]:
    """Split a TOML array content string into top-level items."""
    items: List[str] = []
    chunk: List[str] = []
    quote: Optional[str] = None
    escape = False
    square_depth = 0
    curly_depth = 0
    paren_depth = 0

    for ch in content:
        if quote is not None:
            chunk.append(ch)
            if quote == '"' and ch == '\\' and not escape:
                escape = True
                continue
            if ch == quote and (quote != '"' or not escape):
                quote = None
            escape = False
            continue

        if ch in {'"', "'"}:
            quote = ch
            chunk.append(ch)
            continue
        if ch == '[':
            square_depth += 1
            chunk.append(ch)
            continue
        if ch == ']':
            square_depth = max(0, square_depth - 1)
            chunk.append(ch)
            continue
        if ch == '{':
            curly_depth += 1
            chunk.append(ch)
            continue
        if ch == '}':
            curly_depth = max(0, curly_depth - 1)
            chunk.append(ch)
            continue
        if ch == '(':
            paren_depth += 1
            chunk.append(ch)
            continue
        if ch == ')':
            paren_depth = max(0, paren_depth - 1)
            chunk.append(ch)
            continue
        if ch == ',' and square_depth == 0 and curly_depth == 0 and paren_depth == 0:
            value = ''.join(chunk).strip()
            if value:
                items.append(value)
            chunk = []
            continue
        chunk.append(ch)

    value = ''.join(chunk).strip()
    if value:
        items.append(value)
    return items


def _rule_table(payload: object, rule_key: str) -> dict:
    """Return markdownlint rule table from config payload."""
    config = _table(payload, 'config')
    return _table(config, rule_key)


def _check_markdown_style_consistency(
    issues: list,
    style_global: dict,
    style_markdown: dict,
    mdformat_payload: object,
) -> None:
    """Check mdformat config against markdown and global style profile."""
    if not isinstance(mdformat_payload, dict):
        return

    style_line = _int_value(style_markdown, 'line_length')
    md_wrap = _int_value(mdformat_payload, 'wrap')
    if style_line is not None and md_wrap is not None and style_line != md_wrap:
        issues.append(
            'mdformat wrap must match .config/lint/toml/format-style.toml [markdown.line_length]'
        )

    style_newline = _str_value(style_global, 'newline')
    md_newline = _str_value(mdformat_payload, 'end_of_line')
    if style_newline is not None and md_newline is not None and style_newline != md_newline:
        issues.append(
            'mdformat end_of_line must match .config/lint/toml/format-style.toml [global.newline]'
        )

    ordered_style = _str_value(style_markdown, 'ordered_list_style')
    md_number = _bool_value(mdformat_payload, 'number')
    if ordered_style == 'one' and md_number is not None and not md_number:
        issues.append('mdformat number must be true when markdown.ordered_list_style is "one"')


def _check_markdownlint_style_consistency(
    issues: list,
    style_markdown: dict,
    markdownlint_payload: object,
) -> None:
    """Check markdownlint rules against markdown style profile."""
    if not isinstance(markdownlint_payload, dict):
        return

    line_rule = _rule_table(markdownlint_payload, 'MD013')
    list_indent_rule = _rule_table(markdownlint_payload, 'MD007')
    ordered_rule = _rule_table(markdownlint_payload, 'MD029')
    unordered_rule = _rule_table(markdownlint_payload, 'MD004')
    heading_rule = _rule_table(markdownlint_payload, 'MD003')
    thematic_rule = _rule_table(markdownlint_payload, 'MD035')
    em_open_rule = _rule_table(markdownlint_payload, 'MD049')
    em_close_rule = _rule_table(markdownlint_payload, 'MD050')

    style_line = _int_value(style_markdown, 'line_length')
    rule_line = _int_value(line_rule, 'line_length')
    if style_line is not None and rule_line is not None and style_line != rule_line:
        issues.append(
            'markdownlint MD013.line_length must match .config/lint/toml/format-style.toml [markdown.line_length]'
        )

    style_indent = _int_value(style_markdown, 'list_indent')
    rule_indent = _int_value(list_indent_rule, 'indent')
    if style_indent is not None and rule_indent is not None and style_indent != rule_indent:
        issues.append(
            'markdownlint MD007.indent must match .config/lint/toml/format-style.toml [markdown.list_indent]'
        )

    _check_str_match(
        issues,
        style_markdown,
        'ordered_list_style',
        ordered_rule,
        'style',
        'markdownlint MD029.style',
        section='markdown',
    )
    _check_str_match(
        issues,
        style_markdown,
        'unordered_list_style',
        unordered_rule,
        'style',
        'markdownlint MD004.style',
        section='markdown',
    )
    _check_str_match(
        issues,
        style_markdown,
        'heading_style',
        heading_rule,
        'style',
        'markdownlint MD003.style',
        section='markdown',
    )
    _check_str_match(
        issues,
        style_markdown,
        'thematic_break',
        thematic_rule,
        'style',
        'markdownlint MD035.style',
        section='markdown',
    )
    _check_str_match(
        issues,
        style_markdown,
        'emphasis_marker',
        em_open_rule,
        'style',
        'markdownlint MD049.style',
        section='markdown',
    )
    _check_str_match(
        issues,
        style_markdown,
        'emphasis_marker',
        em_close_rule,
        'style',
        'markdownlint MD050.style',
        section='markdown',
    )


def _check_yamllint_style_consistency(
    issues: list,
    style_yaml: dict,
    yamllint_payload: object,
) -> None:
    """Check yamllint rules against yaml style profile."""
    if not isinstance(yamllint_payload, dict):
        return

    rules = _table(yamllint_payload, 'rules')
    line_length = _table(rules, 'line-length')
    indentation = _table(rules, 'indentation')

    _check_int_match(
        issues,
        style_yaml,
        'line_length',
        line_length,
        'max',
        'yamllint line-length.max',
    )
    _check_str_match(
        issues,
        style_yaml,
        'indent_sequences',
        indentation,
        'indent-sequences',
        'yamllint indentation.indent-sequences',
        section='yaml',
    )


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
    issues.extend(_check_learning_automation_config(root))
    issues.extend(_check_agent_automation_config(root))
    issues.extend(_check_tooling_repo_registries(root))
    issues.extend(_check_deprecated_ide_module(root))
    issues.extend(_check_lint_baselines(root))
    issues.extend(_check_lint_layout(root))

    if issues:
        emit_line('Config layout violations detected:')
        for issue in issues:
            emit_line(f'- {issue}')
        emit_line(
            'Keep runtime templates in .config/env, tooling envs in .config/tooling, and lint configs under'
            ' .config/lint/{python,markdown,prose} with the approved filenames; learning automation config'
            ' must stay in .config/tooling/automation, and agent automation config must avoid .txt.'
        )
        return 1

    emit_line('Config layout check passed.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
