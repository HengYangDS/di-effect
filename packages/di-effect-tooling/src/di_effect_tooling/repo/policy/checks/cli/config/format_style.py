"""Format-style policy CLI.

Responsibility: validate concrete formatter configs against the format-style SSOT.
Usage: invoke via ``di-effect repo check config format-style`` before formatting changes land.
Boundary: configuration consistency only; formatters own rewriting.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import List

from di_effect_stdlib.io.text import read_text
from di_effect_tooling.cli.reporting.checks.issue_check_apps import root_issue_check_app
from di_effect_tooling.cli.reporting.checks.root_issue_check import RootIssueCheck
from di_effect_tooling.cli.reporting.checks.root_issue_check import issue_check_main
from di_effect_tooling.repo.config.format_style.engines.loading import int_value
from di_effect_tooling.repo.config.format_style.engines.loading import load_toml_payload
from di_effect_tooling.repo.config.format_style.engines.loading import load_yaml_payload
from di_effect_tooling.repo.config.format_style.engines.loading import table
from di_effect_tooling.repo.config.format_style.engines.markdown import (
    check_markdownlint_style_consistency,
)
from di_effect_tooling.repo.config.format_style.engines.markdown import (
    check_mdformat_style_consistency,
)
from di_effect_tooling.repo.config.format_style.engines.markdown import (
    check_yamllint_style_consistency,
)
from di_effect_tooling.repo.config.format_style.engines.pre_commit import check_final_newline
from di_effect_tooling.repo.config.format_style.engines.pre_commit import check_json_style
from di_effect_tooling.repo.config.format_style.engines.pre_commit import check_line_endings
from di_effect_tooling.repo.config.format_style.engines.pre_commit import check_yaml_style
from di_effect_tooling.repo.config.format_style.engines.pre_commit import collect_hooks
from di_effect_tooling.repo.config.format_style.engines.toml import check_taplo_style_consistency
from di_effect_tooling.repo.config.format_style.model.principles import check_principle_consistency
from di_effect_tooling.repo.config.format_style.model.toml_arrays import (
    check_lint_toml_inline_arrays,
)
from di_effect_tooling.repo.policy.checks.quality.ruff import get_ruff_line_length
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Types and Constants
# ============================================================================

FORMAT_STYLE_CONFIG = Path('.config/lint/toml/format-style.toml')
TAPLO_CONFIG = Path('.config/lint/toml/taplo.toml')
MDFORMAT_CONFIGS = (
    Path('.config/lint/markdown/mdformat.toml'),
    Path('.config/lint/markdown/mdformat-strict.toml'),
)
MARKDOWNLINT_CONFIGS = (
    Path('.config/lint/markdown/.markdownlint-cli2.yaml'),
    Path('.config/lint/markdown/strict.markdownlint-cli2.yaml'),
)
YAMLLINT_CONFIG = Path('.config/lint/yaml/yamllint.yaml')
PRE_COMMIT_CONFIG = Path('.pre-commit-config.yaml')

# ============================================================================
# Public API
# ============================================================================


def collect_format_style_issues(root: Path) -> List[str]:
    """Return format-style consistency issues for one repository root."""
    issues: List[str] = []
    style_payload = load_toml_payload(
        root / FORMAT_STYLE_CONFIG,
        issues,
        label='format-style policy',
    )
    if not isinstance(style_payload, dict):
        return issues

    style_global = table(style_payload, 'global')
    style_principles = table(style_payload, 'principles')
    style_toml = table(style_payload, 'toml')
    style_json = table(style_payload, 'json')
    style_python = table(style_payload, 'python')
    style_yaml = table(style_payload, 'yaml')
    style_markdown = table(style_payload, 'markdown')

    check_principle_consistency(
        issues,
        style_principles=style_principles,
        style_global=style_global,
        style_toml=style_toml,
        style_json=style_json,
        style_yaml=style_yaml,
        style_markdown=style_markdown,
    )
    _check_taplo_config(issues, root, style_global, style_toml)
    _check_mdformat_configs(issues, root, style_global, style_markdown)
    _check_markdownlint_configs(issues, root, style_markdown)
    _check_yamllint_config(issues, root, style_yaml)
    _check_pre_commit_config(issues, root, style_global, style_json, style_yaml)
    _check_ruff_config(issues, root, style_python)
    check_lint_toml_inline_arrays(issues, root, style_toml)
    return issues


# ============================================================================
# Private Helpers
# ============================================================================


def _check_taplo_config(
    issues: List[str],
    root: Path,
    style_global: dict,
    style_toml: dict,
) -> None:
    payload = load_toml_payload(root / TAPLO_CONFIG, issues, label=TAPLO_CONFIG.as_posix())
    check_taplo_style_consistency(issues, style_global, style_toml, payload)


def _check_mdformat_configs(
    issues: List[str],
    root: Path,
    style_global: dict,
    style_markdown: dict,
) -> None:
    for rel_path in MDFORMAT_CONFIGS:
        payload = load_toml_payload(root / rel_path, issues, label=rel_path.as_posix())
        check_mdformat_style_consistency(issues, style_global, style_markdown, payload)


def _check_markdownlint_configs(issues: List[str], root: Path, style_markdown: dict) -> None:
    for rel_path in MARKDOWNLINT_CONFIGS:
        payload = load_yaml_payload(root / rel_path, issues, label=rel_path.as_posix())
        check_markdownlint_style_consistency(issues, style_markdown, payload)


def _check_yamllint_config(issues: List[str], root: Path, style_yaml: dict) -> None:
    payload = load_yaml_payload(root / YAMLLINT_CONFIG, issues, label=YAMLLINT_CONFIG.as_posix())
    check_yamllint_style_consistency(issues, style_yaml, payload)


def _check_pre_commit_config(
    issues: List[str],
    root: Path,
    style_global: dict,
    style_json: dict,
    style_yaml: dict,
) -> None:
    path = root / PRE_COMMIT_CONFIG
    try:
        hooks = collect_hooks(read_text(path, encoding='utf-8'))
    except OSError as exc:
        issues.append(f'{PRE_COMMIT_CONFIG.as_posix()}: {exc}')
        return
    if hooks is None:
        issues.append(f'{PRE_COMMIT_CONFIG.as_posix()}: invalid pre-commit YAML payload')
        return
    check_json_style(issues, style_json, hooks)
    check_yaml_style(issues, style_yaml, hooks)
    check_line_endings(issues, style_global, hooks)
    check_final_newline(issues, style_global, hooks)


def _check_ruff_config(issues: List[str], root: Path, style_python: dict) -> None:
    python_line = int_value(style_python, 'line_length')
    if python_line is None:
        issues.append('format-style.toml [python].line_length is required')
        return
    ruff_line = get_ruff_line_length(root)
    if ruff_line != python_line:
        issues.append('ruff line-length must match format-style.toml [python.line_length]')


# ============================================================================
# Module State
# ============================================================================

CLI_CHECK: RootIssueCheck
app = root_issue_check_app(
    lambda: CLI_CHECK,
    help_text='Check format-style SSOT consistency.',
)
CLI_CHECK = RootIssueCheck(
    'Format-style consistency',
    collect_issues=collect_format_style_issues,
    hint='align concrete formatter configs with .config/lint/toml/format-style.toml',
    usage=build_command_plane_tool_text('repo.check.config.format-style'),
    description='validate formatter configs against the format-style SSOT',
    success_detail='formatter configs match the format-style SSOT',
    resolve_root=repo_root,
)

# ============================================================================
# Main
# ============================================================================

main = issue_check_main(lambda: CLI_CHECK)
