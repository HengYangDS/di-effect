"""Tests for terminal architecture contract governance check."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import di_effect_tooling.repo.policy.checks.cli.governance.terminal.contract as cli_module
import di_effect_tooling.repo.policy.checks.surfaces.governance.terminal.contract as module

# ============================================================================
# Tests
# ============================================================================


def test_collect_terminal_contract_issues_passes_for_repo_root() -> None:
    root = Path(__file__).resolve().parents[8]

    assert module.collect_terminal_contract_issues(root) == ()


def test_collect_terminal_contract_issues_flags_framework_overclaim(tmp_path: Path) -> None:
    docs_dir = tmp_path / 'docs' / 'operations' / 'blueprint'
    docs_dir.mkdir(parents=True)
    for rel_path in module._TERMINAL_DOC_REL_PATHS:  # noqa: SLF001
        path = tmp_path / rel_path
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text('target-design placeholder.\n', encoding='utf-8')
    overclaim = tmp_path / module._TERMINAL_DOC_REL_PATHS[0]  # noqa: SLF001
    overclaim.write_text('Pants is current support for proof selection.\n', encoding='utf-8')

    assert module.collect_terminal_contract_issues(tmp_path) == (
        'docs/operations/blueprint/bp-034-dual-rail-perfect-terminal-architecture.md:1: '
        'target framework `pants` is described with current-support language without a '
        'target-design qualifier',
    )


def test_cli_root_issue_check_uses_terminal_contract_collector() -> None:
    assert cli_module.main.title == module.CHECK_TITLE
    assert cli_module.main.collect_issues is module.collect_terminal_contract_issues
    assert cli_module.main.usage == 'di-effect repo check governance terminal-contract [--log-json]'
