"""Export policy registry TOML to JSON for external tooling."""

# ============================================================================
# Imports
# ============================================================================

import sys
from pathlib import Path
from typing import Mapping

from di_effect_stdlib.config.loaders.files import dump_json_document
from di_effect_stdlib.config.loaders.files import write_json_document
from di_effect_stdlib.io.text import read_text
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.layout import DATA_PACKAGE
from di_effect_tooling.repo.packages import package_module_path
from di_effect_tooling.repo.pythonpath import apply_sys_path
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

# ============================================================================
# Helpers
# ============================================================================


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
    """CLI entrypoint."""
    apply_sys_path(SCRIPT_ROOT)
    try:
        from di_effect_data.metadata_registry.loader import load_policy_registry
    except ImportError as exc:
        emit_line(f'ERROR: unable to import policy registry loader: {exc}', file=sys.stderr)
        return 1

    root = repo_root()
    output_path = package_module_path(DATA_PACKAGE, root) / 'pkgdata' / 'policy' / 'registry.json'

    try:
        registry = load_policy_registry()
    except (OSError, TypeError, ValueError) as exc:
        emit_line(f'ERROR: failed to load policy registry: {exc}', file=sys.stderr)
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

    rendered = dump_json_document(payload, indent=2, sort_keys=True) + '\n'
    if output_path.exists():
        try:
            existing = read_text(output_path, encoding='utf-8')
        except OSError:
            existing = None
        if existing == rendered:
            emit_line(f'Policy registry JSON already up to date in {output_path}')
            return 0

    write_json_document(output_path, payload, indent=2, sort_keys=True, encoding='utf-8')
    emit_line(f'Wrote {output_path}')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
