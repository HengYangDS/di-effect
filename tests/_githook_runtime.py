"""Shared runtime helpers for tracked `.githooks` surfaces."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import ModuleType

from tests._githooks import GITHOOKS_DIR_PATH
from tests._githooks import load_githook_module

# ============================================================================
# Public API
# ============================================================================


def repo_root() -> Path:
    """Return the current repository root."""
    return Path(__file__).resolve().parents[1]


def load_runtime_module(rel_path: Path, *, label: str) -> ModuleType:
    """Load one tracked `.githooks` module with hook-local imports enabled."""
    return load_githook_module(
        '{}_{}'.format(label, rel_path.as_posix().replace('/', '_').replace('.', '_')),
        repo_root() / rel_path,
        prepend_sys_path=GITHOOKS_DIR_PATH,
    )


def assert_single_imported_callable_delegation(rel_path: Path, *, label: str) -> None:
    """Assert one wrapper surface exposes exactly one imported callable entrypoint."""
    module = load_runtime_module(rel_path, label=label)
    callables = [
        value
        for name, value in vars(module).items()
        if callable(value) and not name.startswith('__')
    ]

    assert len(callables) == 1
    assert getattr(callables[0], '__module__', module.__name__) != module.__name__
