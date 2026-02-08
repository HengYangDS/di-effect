"""Validate the policy registry TOML."""

import sys
from pathlib import Path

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


def _bootstrap_paths() -> None:
    root = repo_root()
    sys.path.insert(0, str(root))
    for src_path in package_src_paths(root):
        sys.path.insert(0, str(src_path))


def main() -> int:
    _bootstrap_paths()
    try:
        from di_effect_data.metadata import load_policy_registry
    except Exception as exc:
        print(f'ERROR: unable to import policy registry loader: {exc}', file=sys.stderr)
        return 1

    path = sys.argv[1] if len(sys.argv) > 1 else None
    try:
        registry = load_policy_registry(path)
    except Exception as exc:
        location = path or 'default registry'
        print(f'ERROR: failed to load {location}: {exc}', file=sys.stderr)
        return 1

    print(f'OK: policy registry version {registry.version}')
    print(f'Keys: {len(registry.keys)}')
    print(f'Profiles: {len(registry.profiles)}')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
