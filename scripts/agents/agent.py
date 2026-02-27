"""Agent coordination CLI (ACP-2)."""

# ============================================================================
# Imports
# ============================================================================

import sys
from pathlib import Path

# ============================================================================
# Helpers
# ============================================================================


def _bootstrap_paths() -> None:
    repo_root = Path(__file__).resolve().parents[2]
    repo_value = str(repo_root)
    if repo_value not in sys.path:
        sys.path.insert(0, repo_value)
    from scripts._shared._bootstrap import bootstrap_repo_paths

    bootstrap_repo_paths(Path(__file__), include_packages=True)


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    _bootstrap_paths()
    from scripts.agents.cli import main as cli_main

    return cli_main()


if __name__ == '__main__':
    raise SystemExit(main())
