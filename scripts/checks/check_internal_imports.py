"""Compatibility entrypoint aliases over package, module, and boundary contracts."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from di_effect_tooling.repo.bootstrap import bootstrap_script

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """Run the canonical package-import, module, and import-boundary checks."""
    from scripts.checks.check_import_boundary_contracts import main as _import_boundary_main
    from scripts.checks.check_module_dependency_contracts import main as _module_dependency_main
    from scripts.checks.check_package_import_contracts import main as _package_import_main

    package_status = _package_import_main()
    module_status = _module_dependency_main()
    boundary_status = _import_boundary_main()
    return 1 if package_status or module_status or boundary_status else 0


if __name__ == '__main__':
    raise SystemExit(main())
