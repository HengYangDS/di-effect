"""Focused tests for quality tool inventory script coverage surfaces."""

# ============================================================================
# Imports
# ============================================================================

import ast
from pathlib import Path

import di_effect_tooling.repo.quality_tool_inventory.script_coverage as script_coverage
from scripts.generate import generate_quality_tool_inventory as module

# ============================================================================
# Tests
# ============================================================================


def test_collect_script_inventory_marks_ci_template_scripts_as_covered(tmp_path: Path):
    scripts_root = tmp_path / 'scripts'
    (scripts_root / 'run').mkdir(parents=True, exist_ok=True)

    (scripts_root / 'run' / 'run_mcp_smoke.py').write_text(
        '"""mcp smoke"""\n',
        encoding='utf-8',
    )
    (scripts_root / 'run' / 'run_lonely.py').write_text(
        '"""lonely wrapper"""\n',
        encoding='utf-8',
    )

    ci_root = tmp_path / '.config' / 'ci'
    ci_root.mkdir(parents=True, exist_ok=True)
    ci_command = (
        'python -m scripts.run.run_mcp_smoke --mcp-config .ai/mcp/mcp.json --servers openspec'
    )
    (ci_root / 'github-actions.yml.template').write_text(
        '\n'.join(['jobs:', '  proof:', '    steps:', f'      - run: {ci_command}']) + '\n',
        encoding='utf-8',
    )
    (ci_root / 'gitlab-ci.yml.template').write_text(
        '\n'.join(['proof:', '  script:', f'    - {ci_command}']) + '\n',
        encoding='utf-8',
    )

    inventory = module._collect_script_inventory(  # noqa: SLF001
        tmp_path,
        policy_inventory={'steps': []},
        pre_commit_inventory={'hooks': []},
        justfile_inventory={'recipes': []},
    )

    assert inventory['direct_referenced_script_count'] == 1
    assert inventory['covered_script_count'] == 1
    assert inventory['uncovered_run_scripts'] == ['scripts/run/run_lonely.py']


def test_collect_script_inventory_marks_runbook_cli_inventory_scripts_as_covered(tmp_path: Path):
    scripts_root = tmp_path / 'scripts'
    (scripts_root / 'run').mkdir(parents=True, exist_ok=True)

    (scripts_root / 'run' / 'run_youtrack_admin_recovery.py').write_text(
        '"""recovery wrapper"""\n',
        encoding='utf-8',
    )
    (scripts_root / 'run' / 'run_lonely.py').write_text(
        '"""lonely wrapper"""\n',
        encoding='utf-8',
    )

    runbook = tmp_path / 'docs' / 'guides' / 'reference' / 'runbook-registry.md'
    runbook.parent.mkdir(parents=True, exist_ok=True)
    runbook.write_text(
        '\n'.join(
            [
                '# Runbook Registry',
                '',
                '<!-- CLI-INVENTORY:START -->',
                '| Command | Purpose | Source |',
                '| --- | --- | --- |',
                '| `python -m scripts.run.run_youtrack_admin_recovery` | Recover admin | [`scripts/run/run_youtrack_admin_recovery.py`](../../../scripts/run/run_youtrack_admin_recovery.py) |',  # noqa: E501
                '<!-- CLI-INVENTORY:END -->',
                '',
            ]
        ),
        encoding='utf-8',
    )

    inventory = module._collect_script_inventory(  # noqa: SLF001
        tmp_path,
        policy_inventory={'steps': []},
        pre_commit_inventory={'hooks': []},
        justfile_inventory={'recipes': []},
    )

    assert inventory['direct_referenced_script_count'] == 1
    assert inventory['covered_script_count'] == 1
    assert inventory['uncovered_run_scripts'] == ['scripts/run/run_lonely.py']


def test_refs_from_ast_node_accepts_legacy_ast_string_nodes():
    class Str(ast.AST):
        _fields = ('s',)

        def __init__(self, s: str) -> None:
            self.s = s

    refs = script_coverage._refs_from_ast_node(
        Str('scripts.checks.check_leaf'),
        {'scripts/checks/check_leaf.py'},
    )

    assert refs == {'scripts/checks/check_leaf.py'}


def test_build_script_reference_graph_uses_graph_kernel_reachability(tmp_path: Path):
    scripts_root = tmp_path / 'scripts'
    (scripts_root / 'checks').mkdir(parents=True, exist_ok=True)
    (scripts_root / 'run').mkdir(parents=True, exist_ok=True)

    (scripts_root / 'checks' / 'check_leaf.py').write_text(
        '"""leaf"""\n',
        encoding='utf-8',
    )
    (scripts_root / 'run' / 'run_parent.py').write_text(
        'from scripts.run.helper_plan import build_plan\n',
        encoding='utf-8',
    )
    (scripts_root / 'run' / 'helper_plan.py').write_text(
        'LEAF = "scripts.checks.check_leaf"\n',
        encoding='utf-8',
    )

    graph = script_coverage._build_script_reference_graph(  # noqa: SLF001
        tmp_path,
        (
            'scripts/checks/check_leaf.py',
            'scripts/run/helper_plan.py',
            'scripts/run/run_parent.py',
        ),
    )

    assert graph.node_ids(kind='script') == (
        'scripts/checks/check_leaf.py',
        'scripts/run/helper_plan.py',
        'scripts/run/run_parent.py',
    )
    assert graph.neighbors(
        'scripts/run/run_parent.py',
        relation_types=('references',),
    ) == ('scripts/run/helper_plan.py',)
    assert graph.reachable(
        ('scripts/run/run_parent.py',),
        relation_types=('references',),
    ) == (
        'scripts/checks/check_leaf.py',
        'scripts/run/helper_plan.py',
    )
