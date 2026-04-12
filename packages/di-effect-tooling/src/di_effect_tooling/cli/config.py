"""CLI config helpers for repo scripts.

Responsibility: Resolve config file and environment overrides for CLI options.
Usage: Call prepare_cli_args/apply_config in Typer entrypoints.
Boundary: No command execution; parses config and env only.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace
from typing import Any
from typing import Dict
from typing import Iterable
from typing import Optional
from typing import Set

from di_effect_core.exceptions.config import ConfigError
from di_effect_tooling.cli.output import configure_logging
from di_effect_tooling.cli.runtime import CLIError
from di_effect_tooling.cli.runtime import click
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.config.env import env_overrides
from di_effect_tooling.config.env import env_prefix_from_path
from di_effect_tooling.config.files import load_config_mapping
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Dependency Guard
# ============================================================================

click_core = getattr(click, 'core', None)
ParameterSource = getattr(click_core, 'ParameterSource', None)

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'CONFIG_OPTION',
    'CONFIG_SECTION_OPTION',
    'LOG_JSON_OPTION',
    'apply_config',
    'prepare_cli_args',
    'resolve_cli_path',
]

# ============================================================================
# Types and Constants
# ============================================================================

CONFIG_OPTION = typer.Option(
    None,
    '--config',
    help='Config file path (prefer TOML; JSON only for tool-native machine mappings).',
)

CONFIG_SECTION_OPTION = typer.Option(
    None,
    '--config-section',
    help='Config section path (TOML tables; JSON key path only for compatibility).',
)

LOG_JSON_OPTION = typer.Option(False, '--log-json', help='Emit JSON logs.')

# ============================================================================
# Public API
# ============================================================================


def apply_config(
    ctx: typer.Context,
    args: Any,
    *,
    config_path: Optional[str],
    config_section: Optional[str],
    env_prefix: Optional[str] = None,
    script_path: Optional[Path] = None,
    base_dir: Optional[Path] = None,
    ignore: Optional[Iterable[str]] = None,
) -> Dict[str, str]:
    """Apply config and env defaults to CLI args.

    Args:
        ctx (typer.Context): Typer context.
        args (Any): Parsed CLI args namespace.
        config_path (Optional[str]): Config file path.
        config_section (Optional[str]): Config section or JSON key path.
        env_prefix (Optional[str]): Environment variable prefix override.
        script_path (Optional[Path]): Script path for env prefix derivation.
        base_dir (Optional[Path]): Base directory for relative config paths.
        ignore (Optional[Iterable[str]]): Keys to ignore when applying defaults.

    Returns:
        Dict[str, str]: Mapping of applied keys to their source.

    Raises:
        CLIError: If the config file cannot be loaded.
    """
    values = vars(args)
    ignored = set(ignore or ())
    keys = [key for key in values if key not in ignored]
    explicit = _explicit_params(ctx, keys)

    config_values: Dict[str, Any] = {}
    if config_path:
        try:
            base_dir = base_dir or repo_root()
            config_values = load_config_mapping(
                config_path,
                section=config_section,
                base=base_dir,
            )
        except ConfigError as exc:
            raise CLIError(exc.message, exit_code=2) from exc

    if env_prefix is None and script_path is not None:
        env_prefix = env_prefix_from_path(script_path)
    env_values: Dict[str, Any] = {}
    if env_prefix:
        env_values = env_overrides(env_prefix, keys)

    applied: Dict[str, str] = {}
    for key in keys:
        if key in explicit:
            continue
        if key in env_values:
            values[key] = env_values[key]
            applied[key] = 'env'
            continue
        if key in config_values:
            values[key] = config_values[key]
            applied[key] = 'file'
    return applied


def prepare_cli_args(
    ctx: typer.Context,
    *,
    config_path: Optional[str],
    config_section: Optional[str],
    log_json: bool,
    script_path: Path,
    env_prefix: Optional[str] = None,
    base_dir: Optional[Path] = None,
    ignore: Optional[Iterable[str]] = None,
    applied_attr: Optional[str] = None,
    **values: Any,
) -> Any:
    """Build a namespace args object and apply governed CLI config defaults.

    Args:
        ctx (typer.Context): Typer context.
        config_path (Optional[str]): Config file path.
        config_section (Optional[str]): Config section or JSON key path.
        log_json (bool): Whether to emit JSON logs.
        script_path (Path): Current script path for env-prefix derivation.
        env_prefix (Optional[str]): Environment variable prefix override.
        base_dir (Optional[Path]): Base directory for relative config paths.
        ignore (Optional[Iterable[str]]): Keys to ignore when applying defaults.
        applied_attr (Optional[str]): Namespace attribute name used to capture
            config/env source mappings applied during default resolution.
        **values (Any): Initial CLI argument values.

    Returns:
        Any: Populated namespace used by the CLI entrypoint.
    """
    args = SimpleNamespace(**values)
    configure_logging(log_json)
    applied = apply_config(
        ctx,
        args,
        config_path=config_path,
        config_section=config_section,
        env_prefix=env_prefix,
        script_path=script_path,
        base_dir=base_dir,
        ignore=ignore,
    )
    if applied_attr:
        setattr(args, applied_attr, dict(applied))
    return args


def resolve_cli_path(raw_path: Optional[str], *, cwd: Optional[Path] = None) -> Optional[Path]:
    """Resolve one optional CLI path override into one absolute path.

    Args:
        raw_path (Optional[str]): Raw CLI path value.
        cwd (Optional[Path]): Base directory for relative paths. Defaults to the
            current working directory.

    Returns:
        Optional[Path]: Absolute path when the input is non-empty; otherwise None.
    """
    token = str(raw_path or '').strip()
    if not token:
        return None
    candidate = Path(token).expanduser()
    if candidate.is_absolute():
        return candidate.resolve()
    base = (cwd or Path.cwd()).resolve()
    return (base / candidate).resolve()


# ============================================================================
# Private Helpers
# ============================================================================


def _explicit_params(ctx: typer.Context, keys: Iterable[str]) -> Set[str]:
    """Return the CLI params explicitly set by the caller.

    Args:
        ctx (typer.Context): Typer context.
        keys (Iterable[str]): Parameter names to inspect.

    Returns:
        Set[str]: Parameter names with an explicit source.
    """
    explicit = set()
    if ctx is None or ParameterSource is None:
        return explicit
    get_source = getattr(ctx, 'get_parameter_source', None)
    if get_source is None:
        return explicit
    for key in keys:
        source = get_source(key)
        if source is None:
            continue
        if source != ParameterSource.DEFAULT:
            explicit.add(key)
    return explicit
