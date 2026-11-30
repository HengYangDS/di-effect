"""Doctor plugin scaffolding.

Responsibility: Generate plugin scaffold layout and metadata.
Usage: Use to create new doctor plugin skeletons.
Boundary: Does not install or publish packages.
"""

# ============================================================================
# Imports
# ============================================================================

import re
import tomllib
from importlib import metadata
from pathlib import Path

from di_effect_cli.doctor.runtime.constants import PLUGIN_GROUP
from di_effect_cli.doctor.runtime.constants import PLUGIN_NAME_RE
from di_effect_cli.doctor.runtime.constants import RESERVED_COMMANDS
from di_effect_stdlib.config.loaders.formats.toml import write_toml_mapping
from di_effect_stdlib.io.text import write_text

# ============================================================================
# Public API
# ============================================================================


def scaffold_plugin(
    plugin_dir: Path,
    plugin_name: str,
    *,
    force: bool = False,
    dry_run: bool = False,
) -> list[Path]:
    """Create a doctor plugin scaffold."""

    def _dist_slug(value: str) -> str:
        slug = re.sub(r"[^a-z0-9]+", "-", value.strip().lower()).strip("-")
        if not slug:
            raise ValueError(f"Invalid plugin name: {value}")
        return slug

    def _package_slug(value: str) -> str:
        slug = re.sub(r"[^A-Za-z0-9]+", "_", value.strip().lower()).strip("_")
        if not slug:
            raise ValueError(f"Invalid plugin name: {value}")
        if slug[0].isdigit():
            slug = "plugin_" + slug
        return slug

    if not PLUGIN_NAME_RE.match(plugin_name):
        raise ValueError('Plugin name must be alphanumeric with optional "_" or "-".')
    if plugin_name in RESERVED_COMMANDS:
        raise ValueError(f"Plugin name is reserved: {plugin_name}")
    if plugin_dir.exists():
        if plugin_dir.is_file():
            raise ValueError(f"Plugin path is a file: {plugin_dir}")
        if not force:
            raise ValueError(f"Plugin directory already exists: {plugin_dir}")
    dist_slug = _dist_slug(plugin_name)
    package_slug = _package_slug(plugin_name)
    src_dir = plugin_dir / "src" / package_slug
    if not dry_run:
        plugin_dir.mkdir(parents=True, exist_ok=force)
        src_dir.mkdir(parents=True, exist_ok=True)
    created: list[Path] = []

    pyproject = plugin_dir / "pyproject.toml"
    if not dry_run:
        write_toml_mapping(
            pyproject,
            {
                "build-system": {
                    "requires": ["hatchling"],
                    "build-backend": "hatchling.build",
                },
                "project": {
                    "name": f"di-effect-cli-plugin-{dist_slug}",
                    "version": "0.1.0",
                    "description": "di-effect CLI plugin scaffold",
                    "readme": {
                        "file": "README.md",
                        "content-type": "text/markdown",
                    },
                    "requires-python": ">=3.12,<3.15",
                    "dependencies": [
                        f"di-effect-core>={metadata.version('di-effect-core')}",
                        "cyclopts>=5.5.0",
                    ],
                    "entry-points": {
                        "di_effect_cli.plugins": {
                            plugin_name: f"{package_slug}.cli:app",
                        }
                    },
                },
                "tool": {
                    "hatch": {
                        "build": {
                            "targets": {
                                "wheel": {
                                    "include": [f"/src/{package_slug}"],
                                    "sources": ["src"],
                                }
                            }
                        }
                    }
                },
            },
        )
    created.append(pyproject)

    readme = plugin_dir / "README.md"
    if not dry_run:
        write_text(
            readme.resolve(),
            "\n".join(
                [
                    "# di-effect CLI Plugin Scaffold",
                    "",
                    "This scaffold registers a Cyclopts CLI app via entry points.",
                    "",
                    "Quick start:",
                    "1. Install in editable mode:",
                    f"   - python -m pip install -e {plugin_dir}",
                    "2. Verify discovery:",
                    "   - di-effect doctor plugins --check",
                    "3. Run the plugin:",
                    f"   - di-effect {plugin_name} hello --name codex",
                    "",
                ]
            ),
            encoding="utf-8",
        )
    created.append(readme)

    init_file = src_dir / "__init__.py"
    if not dry_run:
        write_text(init_file.resolve(), "", encoding="utf-8")
    created.append(init_file)

    cli_file = src_dir / "cli.py"
    if not dry_run:
        write_text(
            cli_file.resolve(),
            "\n".join(
                [
                    '"""Cyclopts app scaffold for di-effect plugin discovery."""',
                    "",
                    "from cyclopts import App",
                    "",
                    "from di_effect_core.hooks.plugins import Manifest",
                    "",
                    f'cli = App(help="di-effect plugin: {plugin_name}.")',
                    "",
                    "",
                    "def manifest() -> Manifest:",
                    '    """Return plugin manifest metadata."""',
                    "    return Manifest(",
                    f'        name="{plugin_name}",',
                    '        plugin_type="cli",',
                    f'        capabilities=("{plugin_name}.hello",),',
                    f'        entry_point_group="{PLUGIN_GROUP}",',
                    f'        extension_point="{plugin_name}",',
                    '        version="0.1.0",',
                    "    )",
                    "",
                    "",
                    "def app() -> App:",
                    (
                        '    """Return the plugin app; discovery reads the manifest '
                        'from this entry."""'
                    ),
                    "    return cli",
                    "",
                    "",
                    "app.manifest = manifest",
                    "",
                    "",
                    "@cli.command",
                    'def hello(*, name: str = "world") -> None:',
                    '    """Emit a greeting."""',
                    '    print("hello {0}".format(name))',
                    "",
                ]
            ),
            encoding="utf-8",
        )
    created.append(cli_file)

    return created


def find_repo_root(start: Path | None = None) -> Path | None:
    """Find the repo root that holds the default plugin directory."""
    current = start or Path.cwd()
    if start is not None and not current.exists():
        return None
    current = current.resolve()
    for candidate in [current, *list(current.parents)]:
        if _declares_workspace(candidate / "pyproject.toml"):
            return candidate
    return None


def _declares_workspace(manifest: Path) -> bool:
    """Return whether a manifest is the repository root's: it holds the uv workspace table."""
    try:
        declared = tomllib.loads(manifest.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, tomllib.TOMLDecodeError):
        return False
    uv = declared.get("tool", {}).get("uv", {})
    return isinstance(uv, dict) and isinstance(uv.get("workspace"), dict)
