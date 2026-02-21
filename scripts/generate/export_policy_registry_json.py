"""Export policy registry TOML to JSON for external tooling."""

# ============================================================================
# Imports
# ============================================================================

import json
import sys
from pathlib import Path
from typing import Mapping

from scripts._shared._bootstrap import configure_pycache_prefix
from scripts._shared._script_utils import DATA_PACKAGE
from scripts._shared._script_utils import package_module_path
from scripts._shared._script_utils import package_src_paths
from scripts._shared._script_utils import repo_root
from scripts._shared._text_io import read_text

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = Path(__file__).resolve().parents[2]
if str(SCRIPT_ROOT) not in sys.path:
    sys.path.insert(0, str(SCRIPT_ROOT))

# ============================================================================
# Helpers
# ============================================================================


def _bootstrap_paths() -> None:
    """Bootstrap paths."""
    root = repo_root()
    sys.path.insert(0, str(root))
    for src_path in package_src_paths(root):
        sys.path.insert(0, str(src_path))


def _json_value(value):
    """Return JSON value."""
    if isinstance(value, Mapping):
        return {key: _json_value(value[key]) for key in sorted(value)}
    if isinstance(value, tuple):
        return [_json_value(item) for item in value]
    if isinstance(value, list):
        return [_json_value(item) for item in value]
    return value


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    configure_pycache_prefix(SCRIPT_ROOT)
    _bootstrap_paths()
    try:
        from di_effect_data.metadata_registry.loader import load_policy_registry
    except ImportError as exc:
        print(f'ERROR: unable to import policy registry loader: {exc}', file=sys.stderr)
        return 1

    repo_root = Path(__file__).resolve().parents[2]
    output_path = package_module_path(DATA_PACKAGE, repo_root) / 'policy' / 'registry.json'

    try:
        registry = load_policy_registry()
    except (OSError, TypeError, ValueError) as exc:
        print(f'ERROR: failed to load policy registry: {exc}', file=sys.stderr)
        return 1

    payload = {
        'version': registry.version,
        'profiles': {
            name: {'required': list(profile.required)}
            for name, profile in sorted(registry.profiles.items())
        },
        'keys': [
            {
                'key': entry.key,
                'scope': entry.scope,
                'type': entry.type,
                'purpose': entry.purpose,
                'example': _json_value(entry.example),
                'enum': list(entry.enum) if entry.enum else [],
            }
            for entry in sorted(registry.keys.values(), key=lambda item: item.key)
        ],
    }

    rendered = json.dumps(payload, indent=2, sort_keys=True) + '\n'
    if output_path.exists():
        try:
            existing = read_text(output_path, encoding='utf-8-sig')
        except OSError:
            existing = None
        if existing == rendered:
            print(f'Policy registry JSON already up to date in {output_path}')
            return 0

    with output_path.open('w', encoding='utf-8', newline='\n') as handle:
        handle.write(rendered)
    print(f'Wrote {output_path}')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
