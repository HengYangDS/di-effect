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
    text = "from pathlib import Path\nfrom repo_path_bootstrap import run_module_main\n_SCRIPT_PATH = Path(__file__).resolve()\n\ndef main() -> int:\n    return run_module_main(_SCRIPT_PATH, 'di_effect_tooling.demo.cli')"

    assert (
        module.extract_delegated_main_module(text, filename='demo.py')
        == 'di_effect_tooling.demo.cli'
    )


def test_extract_delegated_main_module_supports_run_app_entrypoint() -> None:
    text = "from di_effect_tooling.cli.runtime_support.entrypoint import run_app\nfrom di_effect_tooling.demo.__main__ import app\n\nif __name__ == '__main__':\n    raise SystemExit(run_app(app))"

    assert (
        module.extract_delegated_main_module(text, filename='demo.py')
        == 'di_effect_tooling.demo.__main__'
    )


def test_extract_delegated_main_module_tree_supports_module_alias_entrypoint() -> None:
    tree = ast.parse(
        "from pathlib import Path\nimport repo_path_bootstrap as bootstrap\n_SCRIPT_PATH = Path(__file__).resolve()\n\ndef main() -> int:\n    return bootstrap.run_module_main(_SCRIPT_PATH, 'di_effect_tooling.demo.cli')"
    )

    assert module.extract_delegated_main_module_tree(tree) == 'di_effect_tooling.demo.cli'


def test_extract_delegated_main_module_tree_supports_run_app_module_alias_entrypoint() -> None:
    tree = ast.parse(
        'import di_effect_tooling.cli.runtime_support.entrypoint as entrypoint\nfrom di_effect_tooling.demo.cli import app as demo_app\n\ndef main() -> int:\n    return entrypoint.run_app(demo_app)'
    )

    assert module.extract_delegated_main_module_tree(tree) == 'di_effect_tooling.demo.cli'
