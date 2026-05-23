"""Tests for cli.inventory - pure helper functions."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.cli.command_plane_projection as projection_mod
import di_effect_tooling.cli.metadata.inventory.build as build_mod
import di_effect_tooling.cli.metadata.inventory.cache as cache_mod
import di_effect_tooling.cli.metadata.inventory.discovery as discovery_mod
import di_effect_tooling.cli.metadata.inventory.docstrings as doc_mod
from di_effect_core.runtime.fingerprints.filesystem_stats import path_stat_token
from di_effect_tooling.cli.metadata.inventory.entry import CliEntry
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Test Data
# ============================================================================

COMMAND_CHECKS_ROOT = Path(
    'packages/di-effect-tooling/src/di_effect_tooling/repo/commands/docs/checks'
)

# ============================================================================
# Tests
# ============================================================================


def test_first_sentence_basic() -> None:
    assert doc_mod._first_sentence('Hello world. More text.') == 'Hello world.'  # noqa: SLF001


def test_first_sentence_empty() -> None:
    assert doc_mod._first_sentence('') == ''  # noqa: SLF001


def test_first_sentence_no_period() -> None:
    assert doc_mod._first_sentence('No period here') == 'No period here'  # noqa: SLF001


def test_first_sentence_decimal_number() -> None:
    result = doc_mod._first_sentence('Version 3.12 is great. Next.')  # noqa: SLF001
    assert result == 'Version 3.12 is great.'


def test_first_sentence_exclamation() -> None:
    assert doc_mod._first_sentence('Hello! World.') == 'Hello!'  # noqa: SLF001


def test_first_sentence_question() -> None:
    assert doc_mod._first_sentence('Why? Because.') == 'Why?'  # noqa: SLF001


def test_first_sentence_quote_after_period() -> None:
    result = doc_mod._first_sentence('Said "hello." Then left.')  # noqa: SLF001
    assert 'hello.' in result


def test_is_sentence_boundary_end_of_text() -> None:
    assert doc_mod._is_sentence_boundary('end.', 3, 4) is True  # noqa: SLF001


def test_is_sentence_boundary_space_after() -> None:
    assert doc_mod._is_sentence_boundary('A. B', 1, 4) is True  # noqa: SLF001


def test_is_sentence_boundary_no_space() -> None:
    assert doc_mod._is_sentence_boundary('A.B', 1, 3) is False  # noqa: SLF001


def test_is_sentence_boundary_closing_quote() -> None:
    assert doc_mod._is_sentence_boundary('A." B', 1, 5) is True  # noqa: SLF001


def test_read_module_docstring(tmp_path: Path) -> None:
    script = tmp_path / 'test_script.py'
    script.write_text('"""This is a docstring."""\n\nprint("hello")\n', encoding='utf-8')
    result = doc_mod._read_module_docstring(script)  # noqa: SLF001
    assert 'This is a docstring.' in result


def test_read_module_docstring_no_docstring(tmp_path: Path) -> None:
    script = tmp_path / 'no_doc.py'
    script.write_text('# no docstring\nprint("hi")\n', encoding='utf-8')
    result = doc_mod._read_module_docstring(script)  # noqa: SLF001
    assert result == ''


def test_read_module_docstring_nonexistent(tmp_path: Path) -> None:
    result = doc_mod._read_module_docstring(tmp_path / 'nope.py')  # noqa: SLF001
    assert result == ''


def test_read_module_docstring_rejects_utf8_bom(tmp_path: Path) -> None:
    script = tmp_path / 'bom.py'
    script.write_bytes(b'\xef\xbb\xbf"""BOM docstring."""\n')

    with pytest.raises(UnicodeDecodeError, match='UTF-8 BOM'):
        doc_mod._read_module_docstring(script)  # noqa: SLF001


def test_stat_token_existing(tmp_path: Path) -> None:
    f = tmp_path / 'test.py'
    f.write_text('x = 1', encoding='utf-8')
    token = path_stat_token(f)
    assert isinstance(token, str)
    assert len(token) > 0


def test_stat_token_missing(tmp_path: Path) -> None:
    token = path_stat_token(tmp_path / 'nope.py')
    assert token == '' or token is None


def test_cli_entry_init() -> None:
    entry = CliEntry(
        command='di-effect demo run',
        purpose='Do stuff.',
        source='packages/di-effect-tooling/src/di_effect_tooling/repo/commands/run/my_module.py',
    )
    assert entry.command == 'di-effect demo run'
    assert entry.purpose == 'Do stuff.'
    assert entry.example == 'di-effect demo run'
    assert (
        entry.source
        == 'packages/di-effect-tooling/src/di_effect_tooling/repo/commands/run/my_module.py'
    )


def test_cli_entry_init_preserves_explicit_example() -> None:
    entry = CliEntry(
        command='di-effect test changed',
        purpose='Run changed tests.',
        source='packages/di-effect-tooling/src/di_effect_tooling/tests/changed/cli/run.py',
        example='di-effect test changed --working-tree-scope',
    )

    assert entry.example == 'di-effect test changed --working-tree-scope'


def test_is_cli_command_source_true(tmp_path: Path) -> None:
    script = tmp_path / 'cli.py'
    script.write_text(
        '"""CLI."""\nimport typer\napp = typer.Typer()\n',
        encoding='utf-8',
    )
    assert discovery_mod.is_cli_command_source(script) is True


def test_is_cli_command_source_false(tmp_path: Path) -> None:
    script = tmp_path / 'lib.py'
    script.write_text('"""Library."""\ndef foo(): pass\n', encoding='utf-8')
    assert discovery_mod.is_cli_command_source(script) is False


def test_is_cli_command_source_true_for_direct_main_entrypoint(tmp_path: Path) -> None:
    script = tmp_path / 'check.py'
    script.write_text(
        '\n'.join(
            (
                '"""Check."""',
                '',
                'def main():',
                '    return 0',
                '',
                "if __name__ == '__main__':",
                '    raise SystemExit(main())',
                '',
            )
        ),
        encoding='utf-8',
    )
    assert discovery_mod.is_cli_command_source(script) is True


def test_is_completion_cli_command_source_true_for_top_level_app_binding(tmp_path: Path) -> None:
    script = tmp_path / 'completion.py'
    script.write_text(
        '\n'.join(
            (
                'from factory import build_app',
                '',
                'app = build_app()',
                '',
            )
        ),
        encoding='utf-8',
    )
    assert discovery_mod.is_completion_cli_command_source(script) is True


def test_is_completion_cli_command_source_false_for_direct_main_entrypoint(tmp_path: Path) -> None:
    script = tmp_path / 'check.py'
    script.write_text(
        '\n'.join(
            (
                '"""Check."""',
                '',
                'def main():',
                '    return 0',
                '',
                "if __name__ == '__main__':",
                '    raise SystemExit(main())',
                '',
            )
        ),
        encoding='utf-8',
    )
    assert discovery_mod.is_completion_cli_command_source(script) is False


def test_is_cli_command_source_false_for_main_without_entrypoint_guard(tmp_path: Path) -> None:
    script = tmp_path / 'helper.py'
    script.write_text(
        '\n'.join(
            (
                '"""Helper."""',
                '',
                'def main():',
                '    return 0',
                '',
            )
        ),
        encoding='utf-8',
    )
    assert discovery_mod.is_cli_command_source(script) is False


def test_is_noncanonical_cli_surface_for_package_main_with___main__(tmp_path: Path) -> None:
    package_root = tmp_path / COMMAND_CHECKS_ROOT
    package_root.mkdir(parents=True, exist_ok=True)
    main_path = package_root / 'main.py'
    (package_root / '__main__.py').write_text('"""Entry."""\n', encoding='utf-8')
    main_path.write_text('"""Implementation."""\n', encoding='utf-8')

    assert discovery_mod.is_noncanonical_cli_surface(main_path) is True


def test_is_noncanonical_cli_surface_for_package_init_with___main__(tmp_path: Path) -> None:
    package_root = (
        tmp_path
        / 'packages'
        / 'di-effect-tooling'
        / 'src'
        / 'di_effect_tooling'
        / 'python'
        / 'cli'
        / 'mypy'
    )
    package_root.mkdir(parents=True, exist_ok=True)
    init_path = package_root / '__init__.py'
    (package_root / '__main__.py').write_text('"""Entry."""\n', encoding='utf-8')
    init_path.write_text('"""Implementation."""\napp = typer.Typer()\n', encoding='utf-8')

    assert discovery_mod.is_noncanonical_cli_surface(init_path) is True


def test_is_noncanonical_cli_surface_for_package_private_cli_peer_with___main__(
    tmp_path: Path,
) -> None:
    package_root = tmp_path / COMMAND_CHECKS_ROOT
    package_root.mkdir(parents=True, exist_ok=True)
    cli_path = package_root / '_cli.py'
    (package_root / '__main__.py').write_text('"""Entry."""\n', encoding='utf-8')
    cli_path.write_text('"""Implementation."""\n', encoding='utf-8')

    assert discovery_mod.is_noncanonical_cli_surface(cli_path) is True


def test_canonical_cli_command_module_strips_package_src_prefix(tmp_path: Path) -> None:
    path = (
        tmp_path
        / 'packages'
        / 'di-effect-tooling'
        / 'src'
        / 'di_effect_tooling'
        / 'repo'
        / 'quality_tool_inventory'
        / 'cli'
        / 'coverage.py'
    )
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text('"""Coverage."""\n', encoding='utf-8')

    module = discovery_mod.canonical_cli_command_module(tmp_path, path)

    assert module == 'di_effect_tooling.repo.quality_tool_inventory.cli.coverage'


def test_canonical_cli_docstring_source_prefers_package_main_peer(tmp_path: Path) -> None:
    package_root = tmp_path / COMMAND_CHECKS_ROOT
    package_root.mkdir(parents=True, exist_ok=True)
    entrypoint = package_root / '__main__.py'
    main_path = package_root / 'main.py'
    entrypoint.write_text('"""Entry."""\n', encoding='utf-8')
    main_path.write_text('"""Implementation."""\n', encoding='utf-8')

    assert discovery_mod.canonical_cli_inventory_source(entrypoint) == entrypoint
    assert discovery_mod.canonical_cli_docstring_source(entrypoint) == main_path


def test_canonical_cli_docstring_source_prefers_package_private_cli_peer(tmp_path: Path) -> None:
    package_root = tmp_path / COMMAND_CHECKS_ROOT
    package_root.mkdir(parents=True, exist_ok=True)
    entrypoint = package_root / '__main__.py'
    cli_path = package_root / '_cli.py'
    entrypoint.write_text('"""Entry."""\n', encoding='utf-8')
    cli_path.write_text('"""Run documentation checks."""\n', encoding='utf-8')

    assert discovery_mod.canonical_cli_inventory_source(entrypoint) == entrypoint
    assert discovery_mod.canonical_cli_docstring_source(entrypoint) == cli_path


def test_entry_from_module_builds_absorbed_package_surface(tmp_path: Path) -> None:
    module_path = (
        tmp_path
        / 'packages'
        / 'di-effect-tooling'
        / 'src'
        / 'di_effect_tooling'
        / 'docs'
        / 'quality'
        / 'markdown'
        / 'formatting.py'
    )
    module_path.parent.mkdir(parents=True, exist_ok=True)
    module_path.write_text('"""Run documentation checks."""\n', encoding='utf-8')

    entry = build_mod._entry_from_module(  # noqa: SLF001
        tmp_path,
        {
            'module': 'di_effect_tooling.docs.quality.markdown.formatting',
            'doc_module': 'di_effect_tooling.docs.quality.markdown.formatting',
        },
        None,
    )

    assert entry is not None
    assert entry.command == 'di-effect docs format markdown'
    assert (
        entry.source
        == 'packages/di-effect-tooling/src/di_effect_tooling/docs/quality/markdown/formatting.py'
    )
    assert entry.purpose == 'Run documentation checks.'


def test_entry_from_module_honors_explicit_command_override(tmp_path: Path) -> None:
    module_path = (
        tmp_path
        / 'packages'
        / 'di-effect-tooling'
        / 'src'
        / 'di_effect_tooling'
        / 'workflow'
        / 'execution'
        / 'delivery'
        / 'control.py'
    )
    module_path.parent.mkdir(parents=True, exist_ok=True)
    module_path.write_text('"""Run data-platform delivery workflows."""\n', encoding='utf-8')

    entry = build_mod._entry_from_module(  # noqa: SLF001
        tmp_path,
        {
            'module': 'di_effect_tooling.workflow.execution.delivery.control',
            'doc_module': 'di_effect_tooling.workflow.execution.delivery.control',
            'command': 'di-effect repo workflow data-platform examples',
        },
        None,
    )

    assert entry is not None
    assert entry.command == 'di-effect repo workflow data-platform examples'
    assert (
        entry.source
        == 'packages/di-effect-tooling/src/di_effect_tooling/workflow/execution/delivery/control.py'
    )
    assert entry.purpose == 'Run data-platform delivery workflows.'


def test_prune_cli_docstring_cache() -> None:
    entries = {'a': {'doc': 'A'}, 'b': {'doc': 'B'}, 'c': {'doc': 'C'}}
    removed = cache_mod._prune_cli_docstring_cache(entries, keep_keys={'a', 'c'})  # noqa: SLF001
    assert removed is True
    assert 'b' not in entries
    assert 'a' in entries


def test_prune_cli_docstring_cache_nothing_to_remove() -> None:
    entries = {'a': {'doc': 'A'}}
    removed = cache_mod._prune_cli_docstring_cache(entries, keep_keys={'a'})  # noqa: SLF001
    assert removed is False


def test_prune_cli_command_cache() -> None:
    entries = {'x': {}, 'y': {}, 'z': {}}
    removed = cache_mod._prune_cli_command_cache(entries, keep_keys={'x'})
    assert removed is True
    assert set(entries.keys()) == {'x'}


def test_docstring_cache_roundtrip(tmp_path: Path) -> None:
    script = tmp_path / 'test.py'
    script.write_text('x', encoding='utf-8')
    cache_ctx = {
        'root': tmp_path,
        'entries': {},
        'keys': set(),
        'state': {'dirty': False},
        'path': tmp_path / 'cache.json',
    }
    assert cache_mod._docstring_cache_get(script, cache_ctx) is None
    cache_mod._docstring_cache_set(script, 'My docstring.', cache_ctx)
    assert cache_ctx['state']['dirty'] is True


def test_docstring_cache_get_none_ctx(tmp_path: Path) -> None:
    assert cache_mod._docstring_cache_get(tmp_path / 'x.py', None) is None


def test_resolve_cli_docstring_cache_enabled() -> None:
    result = cache_mod._resolve_cli_docstring_cache_enabled()  # noqa: SLF001
    assert isinstance(result, bool)


def test_resolve_cli_command_cache_enabled() -> None:
    result = cache_mod._resolve_cli_command_cache_enabled()
    assert isinstance(result, bool)


def test_build_cli_inventory() -> None:
    root = repo_root()
    entries = build_mod.build_cli_inventory(root)
    assert isinstance(entries, list)
    assert len(entries) > 0
    assert all(isinstance(e, CliEntry) for e in entries)
    commands = {entry.command for entry in entries}
    assert 'di-effect repo task-branch closeout' in commands
    assert 'di-effect repo branch fast-forward' in commands
    assert 'di-effect repo changed-scope materialize-governance-facts' in commands
    assert 'di-effect docs inventory check' in commands
    assert 'di-effect docs inventory sync' in commands
    assert 'di-effect docs release bump' in commands
    assert 'di-effect docs release prepare' in commands
    assert 'di-effect docs release scaffold' in commands
    assert 'di-effect repo quality-inventory generate' in commands
    assert 'di-effect repo quality-inventory check' in commands
    assert 'di-effect repo autonomy single-agent' in commands
    assert 'di-effect repo autonomy longrun' in commands
    assert 'di-effect repo autonomy execution-capsule' in commands
    assert 'di-effect repo opportunity refactor-sync' in commands
    assert 'di-effect repo opportunity skill-proof' in commands
    assert 'di-effect repo opportunity skill-proof-sync' in commands
    assert 'di-effect repo opportunity skill-sync' in commands
    assert 'di-effect repo temporal runtime' in commands
    assert 'di-effect repo temporal admin' in commands
    assert 'di-effect repo temporal cycle' in commands
    assert 'di-effect repo temporal schedules' in commands
    assert 'di-effect repo temporal worker' in commands
    assert 'di-effect test matrix' in commands
    assert 'di-effect test mutation' in commands
    assert 'di-effect test benchmarks' in commands
    assert 'di-effect test benchmark baseline' in commands
    assert 'di-effect test benchmark compare' in commands
    assert 'di-effect control-plane check backend' in commands
    assert 'di-effect control-plane check guide' in commands
    assert 'di-effect control-plane check skill-activation' in commands
    assert 'di-effect control-plane check workflow-summary' in commands
    assert 'di-effect control-plane check handoff-recovery' in commands
    assert 'di-effect repo workflow agentic' in commands
    assert 'di-effect repo workflow examples' in commands
    assert 'di-effect repo workflow data-platform' in commands
    assert 'di-effect repo workflow data-platform examples' in commands
    assert 'di-effect repo workflow data-platform golden-path' in commands
    assert 'di-effect repo workflow daily-snapshot' in commands
    assert 'di-effect control-plane' in commands
    assert 'di-effect doctor' in commands
    assert 'python -m di_effect_tooling.repo.autonomy.runtime.single_agent' not in commands
    assert 'python -m di_effect_cli.doctor control-plane' not in commands
    assert 'python -m di_effect_cli.doctor' not in commands
    assert 'python -m di_effect_tooling.repo.temporal_runtime' not in commands
    assert 'python -m di_effect_tooling.repo.temporal_runtime.admin' not in commands
    assert 'python -m di_effect_tooling.repo.temporal_runtime.governance_cycle' not in commands
    assert 'python -m di_effect_tooling.repo.temporal_runtime.schedules' not in commands
    assert 'python -m di_effect_tooling.repo.temporal_runtime.worker' not in commands
    assert 'di-effect repo package layout pkgdata' in commands
    assert 'di-effect repo package layout root' in commands
    assert 'di-effect repo package build' in commands
    assert 'di-effect repo package requirements' in commands
    assert 'di-effect repo package build-targets' in commands
    assert 'di-effect repo package metadata access' in commands
    assert 'di-effect repo package metadata build' in commands
    assert 'di-effect repo package metadata consistency' in commands
    assert 'di-effect repo package metadata sync' in commands
    assert 'di-effect repo package metadata policy' in commands
    assert 'di-effect repo requirements dev' in commands
    assert 'di-effect repo requirements optional-groups' in commands
    assert 'di-effect repo tool-stack sync-lists' in commands
    assert 'di-effect repo package deployment-contract' in commands
    assert 'di-effect repo check governance allowlist-runtime-adoption' in commands
    assert 'di-effect repo check governance tooling-core-authority' in commands
    assert 'di-effect repo check cli config' in commands
    assert 'di-effect repo check cli framework' in commands
    assert 'di-effect repo check boundaries generic-private-slabs' in commands
    assert 'di-effect repo check boundaries execution' in commands
    assert 'di-effect repo check boundaries execution-surface-private-access' in commands
    assert 'di-effect repo check boundaries text' in commands
    assert 'di-effect repo check quality format-selection' in commands
    assert 'di-effect repo check quality format-template-schema' in commands
    assert 'di-effect repo check governance changed-scope-guidance' in commands
    assert 'di-effect repo check governance control-plane-transport-access' in commands
    assert 'di-effect repo check portability imports' in commands
    assert 'di-effect repo check imports public' in commands
    assert 'di-effect repo check imports style' in commands
    assert 'di-effect repo check boundaries package-init' in commands
    assert 'di-effect repo check boundaries package-imports' in commands
    assert 'di-effect repo check quality advisory' in commands
    assert 'di-effect repo check quality bandit' in commands
    assert 'di-effect repo check quality deptry' in commands
    assert 'di-effect repo check quality docformatter' in commands
    assert 'di-effect repo check quality docstr-coverage' in commands
    assert 'di-effect repo check quality import-linter' in commands
    assert 'di-effect repo check quality json-rendering' in commands
    assert 'di-effect repo check quality pip-audit' in commands
    assert 'di-effect repo check quality pydoclint' in commands
    assert 'di-effect repo check quality strict-audits' in commands
    assert 'di-effect repo check quality taplo' in commands
    assert 'di-effect repo check paths glob-selectors' in commands
    assert 'di-effect repo check paths resolution-wrappers' in commands
    assert 'di-effect repo check policy entrypoint-bootstrap' in commands
    assert 'di-effect repo check policy command-literals' in commands
    assert 'di-effect repo check governance semantic-naming' in commands
    assert 'di-effect repo check governance surface-migration-closure' in commands
    assert 'di-effect repo check governance changed-scope-access' in commands
    assert 'di-effect repo architecture graphs' in commands
    assert 'di-effect repo architecture grimp' in commands
    assert 'di-effect repo architecture pyan' in commands
    assert 'di-effect repo architecture pydeps' in commands
    assert 'di-effect repo architecture pyreverse' in commands
    assert 'di-effect repo integration stack' in commands
    assert 'di-effect repo integration suite' in commands
    assert 'di-effect repo pre-commit scoped' in commands
    assert 'python -m di_effect_tooling.python.cli.mypy.__init__' not in commands
    assert 'di-effect repo check quality mypy' in commands
    assert 'python -m di_effect_tooling.python.cli.mypy' not in commands
    assert 'di-effect repo check quality ruff' in commands
    assert 'di-effect repo check quality ty' in commands
    assert 'di-effect docs check quality' in commands
    assert 'python -m di_effect_tooling.docs.quality.markdown.lint_runtime' not in commands
    assert 'di-effect docs check prose' in commands
    assert 'di-effect docs mermaid render' in commands
    assert 'di-effect docs mermaid layout-compare' in commands
    assert 'di-effect docs mermaid gate' in commands
    assert 'di-effect docs mermaid pipeline' in commands
    assert 'di-effect docs mermaid workflow' in commands
    assert 'di-effect docs artifacts control' in commands
    assert 'di-effect docs artifacts toctree' in commands
    assert 'di-effect docs release rollout' in commands
    assert 'di-effect docs sync registry' in commands
    assert 'di-effect docs sync archive-candidate-queue' in commands
    assert 'di-effect docs sync design-doc-counts' in commands
    assert 'di-effect docs sync format-selection-guide' in commands
    assert 'python -m di_effect_tooling.mcp' not in commands
    assert 'di-effect workspace mcp construct-profile' in commands
    assert 'di-effect workspace mcp explain-profile' in commands
    assert 'di-effect workspace mcp smoke' in commands
    assert 'di-effect workspace mcp sync-local-clients' in commands
    assert 'di-effect workspace mcp sync-pkgdata' in commands
    assert 'di-effect workspace mcp sync-examples' in commands
    assert 'di-effect workspace mcp server control-plane' in commands
    assert 'di-effect workspace mcp server runbook' in commands
    assert 'di-effect workspace mcp server spec-native' in commands
    assert 'di-effect workspace mcp server ssot' in commands
    assert 'di-effect repo check resources registry' in commands
    assert 'di-effect repo check runtime work-tracking provider-status' in commands
    assert 'di-effect repo workflow wsgi-service' in commands
    assert 'di-effect repo workflow projection' in commands
    assert 'di-effect repo workflow reconcile' in commands
    assert 'di-effect repo governance report handoff-recovery' in commands
    assert 'di-effect repo governance report compliance-diff' in commands
    assert 'di-effect repo governance report format-migration' in commands
    assert 'di-effect repo openspec official' in commands
    assert 'di-effect repo openspec check container-mcp-smoke' in commands
    assert 'di-effect repo openspec check toolchain-probe' in commands
    assert 'di-effect tools likec4' in commands
    assert 'di-effect ci pipeline' in commands
    assert 'di-effect ci emulation' in commands
    assert 'di-effect ci act' in commands
    assert 'di-effect ci gitlab-local' in commands
    assert 'di-effect repo check quality gitleaks' in commands
    assert 'di-effect workspace ide sync' in commands
    assert 'di-effect repo openspec full-chain-drill' in commands
    assert 'di-effect test tox-matrix' in commands
    assert 'python -m di_effect_tooling.repo.commands.checks.cli.config' not in commands
    assert 'python -m di_effect_tooling.repo.commands.checks.cli.inventory' not in commands
    assert 'python -m di_effect_tooling.repo.commands.checks.cli.framework' not in commands
    assert 'python -m di_effect_tooling.repo.commands.checks.cli.json_rendering' not in commands
    assert 'python -m di_effect_tooling.repo.commands.checks.compat.imports' not in commands
    assert (
        'python -m di_effect_tooling.repo.commands.checks.config.format.selection' not in commands
    )
    assert (
        'python -m di_effect_tooling.repo.commands.checks.config.format.template_schema'
        not in commands
    )
    assert (
        'python -m di_effect_tooling.repo.commands.checks.governance.language.naming'
        not in commands
    )
    assert (
        'python -m di_effect_tooling.repo.commands.checks.governance.policy.surfaces.governance_fact_access'
        not in commands
    )
    assert (
        'python -m di_effect_tooling.repo.commands.checks.governance.policy.surfaces.command_kernel_boundaries'
        not in commands
    )
    assert (
        'python -m di_effect_tooling.repo.commands.checks.governance.policy.surfaces.execution_surface_private_access'
        not in commands
    )
    assert (
        'python -m di_effect_tooling.repo.commands.checks.governance.policy.surfaces.text_boundary_usage'
        not in commands
    )
    assert (
        'python -m di_effect_tooling.repo.commands.checks.governance.policy.surfaces.command_literals'
        not in commands
    )
    assert 'python -m di_effect_tooling.repo.commands.checks.paths.resolution' not in commands
    assert (
        'python -m di_effect_tooling.repo.commands.checks.runtime.execution_boundary'
        not in commands
    )
    assert (
        'python -m di_effect_tooling.repo.commands.run.analysis.architecture_graphs' not in commands
    )
    assert 'python -m di_effect_tooling.repo.commands.run.analysis.grimp' not in commands
    assert 'python -m di_effect_tooling.repo.commands.run.analysis.pyan' not in commands
    assert 'python -m di_effect_tooling.repo.commands.run.analysis.pyreverse' not in commands
    assert 'python -m di_effect_tooling.repo.commands.run.python.style.ruff' not in commands
    assert 'python -m di_effect_tooling.repo.commands.run.docs.mermaid.render' not in commands
    assert (
        'python -m di_effect_tooling.repo.commands.run.docs.mermaid.layout_compare' not in commands
    )
    assert 'python -m di_effect_tooling.repo.commands.run.quality.audits.strict' not in commands
    assert 'python -m di_effect_tooling.repo.commands.run.quality.audits.advisory' not in commands
    assert 'python -m di_effect_tooling.repo.commands.run.quality.scoped_pre_commit' not in commands
    assert 'python -m di_effect_tooling.repo.commands.run.runtime.integration.stack' not in commands
    assert 'python -m di_effect_tooling.repo.commands.run.runtime.integration.suite' not in commands
    assert 'python -m di_effect_tooling.repo.commands.run.runtime.wsgi_service' not in commands
    assert (
        'python -m di_effect_tooling.repo.commands.run.work_tracking.runtime.provider'
        not in commands
    )
    assert (
        'python -m di_effect_tooling.repo.commands.checks.config.automation.quality_tooling_inventory'
        not in commands
    )
    assert not any(command.startswith('python -m di_effect_tooling.') for command in commands)
    assert not any(command.startswith('python -m di_effect_cli.') for command in commands)


def test_build_cli_inventory_prefers_public_command_plane_entry(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    canonical_apply_path = (
        tmp_path
        / 'packages'
        / 'di-effect-tooling'
        / 'src'
        / 'di_effect_tooling'
        / 'repo'
        / 'workspace'
        / 'ide'
        / 'cli'
        / 'apply.py'
    )
    canonical_apply_path.parent.mkdir(parents=True, exist_ok=True)
    canonical_apply_path.write_text(
        '"""Apply the tracked PyCharm template to a local IDE settings directory."""\n',
        encoding='utf-8',
    )

    monkeypatch.setattr(build_mod, 'iter_cli_module_specs', lambda: ())

    entries = build_mod.build_cli_inventory(tmp_path)
    entry_by_command = {entry.command: entry for entry in entries}

    assert (
        'python -m di_effect_tooling.repo.commands.run.workspace.ide.apply' not in entry_by_command
    )
    assert 'di-effect workspace ide apply' in entry_by_command
    assert (
        entry_by_command['di-effect workspace ide apply'].source
        == 'packages/di-effect-tooling/src/di_effect_tooling/repo/workspace/ide/control.py'
    )
    assert (
        entry_by_command['di-effect workspace ide apply'].purpose
        == 'Apply the tracked PyCharm template to a local IDE settings directory.'
    )


def test_filter_cli_inventory_entries_treats_registry_targets_as_global() -> None:
    entries = [
        CliEntry('di-effect repo demo', 'Demo command.', 'packages/demo/cli.py'),
        CliEntry('di-effect docs demo', 'Docs command.', 'packages/docs/cli.py'),
    ]

    filtered = build_mod.filter_cli_inventory_entries(
        entries,
        repo_root(),
        [
            Path(
                'packages/di-effect-cli/src/di_effect_cli/pkgdata/command_plane/registry/catalog.json'
            )
        ],
    )

    assert filtered == entries


def test_filter_cli_inventory_entries_matches_deleted_file_targets() -> None:
    entries = [
        CliEntry('di-effect repo demo', 'Demo command.', 'packages/demo/deleted.py'),
        CliEntry('di-effect docs demo', 'Docs command.', 'packages/docs/live.py'),
    ]

    filtered = build_mod.filter_cli_inventory_entries(
        entries,
        repo_root(),
        [Path('packages/demo/deleted.py')],
    )

    assert filtered == [entries[0]]


def test_resolve_command_plane_source_path_prefers_canonical_source_for_command_module() -> None:
    root = repo_root()

    resolved = projection_mod.resolve_command_plane_source_path(
        root,
        'di_effect_tooling.repo.workspace.ide.control',
    )

    assert resolved == (
        root / 'packages/di-effect-tooling/src/di_effect_tooling/repo/workspace/ide/control.py'
    )


def test_resolve_command_plane_source_path_returns_none_for_unknown_module() -> None:
    root = repo_root()

    resolved = projection_mod.resolve_command_plane_source_path(
        root,
        'di_effect_tooling.repo.workspace.ide.nonexistent',
    )

    assert resolved is None


def test_collect_cli_docstring_fingerprints() -> None:
    root = repo_root()
    fingerprints = doc_mod.collect_cli_docstring_fingerprints(root)
    assert fingerprints is None or isinstance(fingerprints, list)
