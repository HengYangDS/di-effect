"""Resolve and install repo requirements groups with lock-first policy.

Responsibility: provide one stable entrypoint for requirements resolution.
Usage: call from justfile, CI, Docker bootstrap, or local shell.
Boundary: redirects to package-owned implementation.
"""

from di_effect_tooling.repo.requirements_management import main

if __name__ == '__main__':
    raise SystemExit(main())
