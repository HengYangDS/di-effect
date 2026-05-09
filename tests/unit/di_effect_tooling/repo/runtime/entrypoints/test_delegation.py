"""Tests for thin entrypoint delegation parsing helpers."""

# ============================================================================
# Imports
# ============================================================================

import ast

import di_effect_tooling.repo.runtime.entrypoints.delegation as module

# ============================================================================
# Tests
# ============================================================================


def test_extract_delegated_main_module_supports_import_from_entrypoint() -> None:
    text = 'from di_effect_tooling.demo.cli import main\n'

    assert (
        module.extract_delegated_main_module(text, filename='demo.py')
        == 'di_effect_tooling.demo.cli'
    )


def test_extract_delegated_main_module_supports_run_module_main_entrypoint() -> None:
    text = '\n'.join(
        [
            'from pathlib import Path',
            'from repo_path_bootstrap import run_module_main',
            '_SCRIPT_PATH = Path(__file__).resolve()',
            '',
            'def main() -> int:',
            "    return run_module_main(_SCRIPT_PATH, 'di_effect_tooling.demo.cli')",
        ]
    )

    assert (
        module.extract_delegated_main_module(text, filename='demo.py')
        == 'di_effect_tooling.demo.cli'
    )


def test_extract_delegated_main_module_supports_run_app_entrypoint() -> None:
    text = '\n'.join(
        [
            'from di_effect_tooling.cli.runtime_support.entrypoint import run_app',
            'from di_effect_tooling.demo.__main__ import app',
            '',
            "if __name__ == '__main__':",
            '    raise SystemExit(run_app(app))',
        ]
    )

    assert (
        module.extract_delegated_main_module(text, filename='demo.py')
        == 'di_effect_tooling.demo.__main__'
    )


def test_extract_delegated_main_module_tree_supports_module_alias_entrypoint() -> None:
    tree = ast.parse(
        '\n'.join(
            [
                'from pathlib import Path',
                'import repo_path_bootstrap as bootstrap',
                '_SCRIPT_PATH = Path(__file__).resolve()',
                '',
                'def main() -> int:',
                "    return bootstrap.run_module_main(_SCRIPT_PATH, 'di_effect_tooling.demo.cli')",
            ]
        )
    )

    assert module.extract_delegated_main_module_tree(tree) == 'di_effect_tooling.demo.cli'


def test_extract_delegated_main_module_tree_supports_run_app_module_alias_entrypoint() -> None:
    tree = ast.parse(
        '\n'.join(
            [
                'import di_effect_tooling.cli.runtime_support.entrypoint as entrypoint',
                'from di_effect_tooling.demo.cli import app as demo_app',
                '',
                'def main() -> int:',
                '    return entrypoint.run_app(demo_app)',
            ]
        )
    )

    assert module.extract_delegated_main_module_tree(tree) == 'di_effect_tooling.demo.cli'
