"""Stdlib CLI wrapper for the canonical host development environment manager.

Responsibility: expose one stable entrypoint over package-owned host-env logic.
Usage: run before IDE/MCP/bootstrap commands so every worktree shares one host baseline.
Boundary: redirects to package-owned implementation.
"""

from di_effect_tooling.repo.env_management import main

if __name__ == '__main__':
    raise SystemExit(main())
