#!/usr/bin/env python
"""Validate di-effect-core architecture metadata and module layout."""

import importlib
import sys
from pathlib import Path
from typing import Dict
from typing import List
from typing import Set
from typing import Tuple

SCRIPT_ROOT = Path(__file__).resolve().parents[2]
if str(SCRIPT_ROOT) not in sys.path:
    sys.path.insert(0, str(SCRIPT_ROOT))

sys.dont_write_bytecode = True
_PYCACHE_ROOT = SCRIPT_ROOT / 'var' / 'cache' / 'pycache'
if hasattr(sys, 'pycache_prefix') and sys.version_info < (3, 14):
    if sys.pycache_prefix:
        sys.dont_write_bytecode = False
    else:
        try:
            _PYCACHE_ROOT.mkdir(parents=True, exist_ok=True)
        except OSError:
            pass
        else:
            try:
                sys.pycache_prefix = str(_PYCACHE_ROOT)
            except Exception:
                pass
            else:
                sys.dont_write_bytecode = False


from scripts._shared._script_utils import package_src_paths  # noqa: E402
from scripts._shared._script_utils import repo_root  # noqa: E402


def bootstrap_paths(root: Path) -> None:
    for src_path in package_src_paths(root):
        if str(src_path) not in sys.path:
            sys.path.insert(0, str(src_path))


def load_meta(root: Path):
    bootstrap_paths(root)
    return importlib.import_module("di_effect_core.__meta__")


def module_exists(core_dir: Path, name: str) -> bool:
    parts = name.split(".")
    file_path = core_dir.joinpath(*parts).with_suffix(".py")
    pkg_path = core_dir.joinpath(*parts, "__init__.py")
    return file_path.exists() or pkg_path.exists()


def validate_meta(meta, core_dir: Path) -> Tuple[List[str], List[str]]:
    errors: List[str] = []
    warnings: List[str] = []

    foundation = list(getattr(meta, "CORE_FOUNDATION", ()))
    runtime = list(getattr(meta, "CORE_RUNTIME", ()))
    ordered = list(getattr(meta, "MODULE_IMPORT_ORDER", ()))
    all_modules = foundation + runtime

    if len(all_modules) != len(set(all_modules)):
        duplicates = {name for name in all_modules if all_modules.count(name) > 1}
        errors.append(f"Duplicate modules in CORE_FOUNDATION/CORE_RUNTIME: {sorted(duplicates)}")

    if ordered and ordered != all_modules:
        errors.append("MODULE_IMPORT_ORDER does not match CORE_FOUNDATION + CORE_RUNTIME")

    missing = [name for name in all_modules if not module_exists(core_dir, name)]
    if missing:
        errors.append(f"Missing module files: {missing}")

    public_apis: Dict[str, List[str]] = getattr(meta, "PUBLIC_APIS", {})
    if not isinstance(public_apis, dict):
        errors.append("PUBLIC_APIS is not a dict")
        return errors, warnings

    module_set = set(all_modules)
    for module_name, symbols in public_apis.items():
        base_module = module_name.split(".", 1)[0]
        if base_module not in module_set:
            warnings.append(f"PUBLIC_APIS module not in CORE lists: {module_name}")
        try:
            module = importlib.import_module(f"di_effect_core.{module_name}")
        except Exception as exc:
            errors.append(f"Failed to import di_effect_core.{module_name}: {exc}")
            continue
        for symbol in symbols:
            if not hasattr(module, symbol):
                errors.append(f"Missing public symbol {module_name}.{symbol}")

    return errors, warnings


def main() -> int:
    root = repo_root()
    core_src = root / "packages" / "di-effect-core" / "src"
    core_dir = core_src / "di_effect_core"

    if not core_dir.exists():
        print(f"Core package not found at {core_dir}")
        return 2

    meta = load_meta(root)
    errors, warnings = validate_meta(meta, core_dir)

    print("Architecture validation report")
    print("=" * 72)

    if errors:
        print(f"FAIL: {len(errors)} error(s) found")
        for idx, err in enumerate(errors, 1):
            print(f"{idx}. {err}")
    else:
        print("OK: no errors found")

    if warnings:
        print("")
        print(f"WARN: {len(warnings)} warning(s) found")
        for idx, warning in enumerate(warnings, 1):
            print(f"{idx}. {warning}")

    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
