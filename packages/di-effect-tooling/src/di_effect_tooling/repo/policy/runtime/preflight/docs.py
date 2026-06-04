"""Documentation policy preflight probes.

Responsibility: Short-circuit cached documentation checks before process spawning.
Usage: Imported by the policy runtime step registry for docs step identities.
Boundary: Probe documentation caches only; concrete validation stays in docs packages.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Callable
from collections.abc import Sequence
from pathlib import Path

import di_effect_tooling.docs.content.markdown.line_breaks.validation as line_break_validation
import di_effect_tooling.docs.content.markdown.reference_labels.validation as reference_label_validation
import di_effect_tooling.docs.quality.markdown.cache as markdown_check_cache
import di_effect_tooling.docs.quality.markdown.lint_check as markdown_lint_check
import di_effect_tooling.docs.quality.scan_runtime as scan_runtime
from di_effect_tooling.cli.runtime_support.cache import load_cache_entries
from di_effect_tooling.repo.python.target_files import merge_scoped_target_strings

from .cache_hits.core import CommandCacheContext
from .cache_hits.core import step_command
from .cache_hits.model import PreflightCacheBindingSpec

# ============================================================================
# Types and Constants
# ============================================================================

_VALUE_OPTIONS = frozenset(
    {
        '--cache-path',
        '--config',
        '--config-section',
        '--lint-config',
        '--root',
    }
)
_FLAG_OPTION_TOKENS = {
    '--all': 'scan_all=True',
    '--check': 'check=True',
    '--include-ssot': 'include_ssot=True',
    '--warn-only': 'warn_only=True',
}
_COMMAND_PLANE_PREFIX_TOKEN_LIMIT = 3

# ============================================================================
# Private Helpers
# ============================================================================


def _bind_markdown_check_preflight_cache_hit(
    key: str,
) -> Callable[[Path, dict, dict[str, str]], bool]:
    def _preflight_cache_hit(root: Path, step: dict, step_env: dict[str, str]) -> bool:
        return _markdown_check_preflight_cache_hit(root, step, step_env, key=key)

    return _preflight_cache_hit


def _markdown_check_preflight_cache_hit(
    root: Path,
    step: dict,
    step_env: dict[str, str],
    *,
    key: str,
) -> bool:
    cache_spec = markdown_check_cache.cache_spec_for_key(key)
    if cache_spec is None:
        return False
    cache_context = CommandCacheContext(
        step_command(step),
        step_env,
        PreflightCacheBindingSpec.from_authority(
            cache_spec,
            cache_env_attr='cache_env',
            cache_path_env_attr='cache_path_env',
            default_cache_path_attr='default_path',
            cache_version_attr='version',
        ),
    )
    if not cache_context.enabled():
        return False
    command = step_command(step)
    raw_paths = _path_arguments(root, command)
    selected_paths = scan_runtime.selected_markdown_paths(
        raw_paths,
        default_roots=scan_runtime.default_markdown_roots(include_ssot='--include-ssot' in command),
        root=root,
    )
    return cache_context.entry_matches(
        root,
        load_entries=load_cache_entries,
        key=cache_spec.key,
        fingerprint=markdown_check_cache.compute_markdown_check_fingerprint(
            root,
            key=cache_spec.key,
            selected_paths=selected_paths,
            raw_paths=raw_paths,
            option_tokens=_option_tokens_for_command(key, command),
            extra_input_paths=_extra_input_paths_for_key(key),
        ),
    )


def _path_arguments(root: Path, command: Sequence[str]) -> tuple[str, ...]:
    paths: list[str] = []
    target_files: list[str] = []
    index = 0
    while index < len(command):
        arg = str(command[index])
        if arg == '--targets-file':
            if index + 1 < len(command):
                target_files.append(str(command[index + 1]))
            index += 2
            continue
        if arg.startswith('--targets-file='):
            target_files.append(arg.split('=', 1)[1])
            index += 1
            continue
        if arg in _VALUE_OPTIONS:
            index += 2
            continue
        if any(arg.startswith(f'{option}=') for option in _VALUE_OPTIONS):
            index += 1
            continue
        if arg.startswith('-'):
            index += 1
            continue
        if _is_command_plane_token(command, index):
            index += 1
            continue
        paths.append(arg)
        index += 1
    return _expand_target_file_arguments(root, paths, target_files)


def _option_tokens_for_command(key: str, command: Sequence[str]) -> tuple[str, ...]:
    tokens = [
        cache_token
        for option, cache_token in sorted(_FLAG_OPTION_TOKENS.items())
        if option in command
    ]
    root = _option_value(command, '--root')
    if root is not None:
        tokens.append(f'root={root}')
    if key == markdown_check_cache.KEY_MARKDOWN_LINT:
        tokens.append(
            f'config={_option_value(command, "--lint-config") or markdown_lint_check.DEFAULT_CONFIG}'
        )
    return tuple(tokens)


def _option_value(command: Sequence[str], option: str) -> str | None:
    prefixed = option + '='
    for index, token in enumerate(command):
        value = str(token)
        if value.startswith(prefixed):
            return value[len(prefixed) :]
        if value == option and index + 1 < len(command):
            return str(command[index + 1])
    return None


def _extra_input_paths_for_key(key: str) -> tuple[Path, ...]:
    if key == markdown_check_cache.KEY_MARKDOWN_LINE_BREAKS:
        return (Path(line_break_validation.__file__).resolve(),)
    if key == markdown_check_cache.KEY_MARKDOWN_REFERENCE_LABELS:
        return (
            Path(reference_label_validation.__file__).resolve(),
            reference_label_validation.REFERENCE_LABEL_POLICY_PATH,
        )
    return ()


def _expand_target_file_arguments(
    root: Path,
    paths: Sequence[str],
    target_files: Sequence[str],
) -> tuple[str, ...]:
    merged = list(paths)
    for raw_target_file in target_files:
        target_file = Path(raw_target_file)
        if not target_file.is_absolute():
            target_file = root / target_file
        merged = merge_scoped_target_strings(merged, targets_file=target_file, root=root)
    return tuple(merged)


def _is_command_plane_token(command: Sequence[str], index: int) -> bool:
    token = str(command[index])
    if index == 0:
        return True
    if index <= _COMMAND_PLANE_PREFIX_TOKEN_LIMIT and str(command[0]) == 'di-effect':
        return True
    if token.startswith('di_effect_tooling.'):
        return True
    return token in _COMMAND_SUBCOMMANDS


# ============================================================================
# Module State
# ============================================================================

_COMMAND_SUBCOMMANDS = frozenset(
    {
        'content',
        'docs',
        'decision',
        'drift',
        'format',
        'markdown',
        'quality',
        'check',
        'markdown-format',
        'markdown-lint',
        'markdown-line-breaks',
        'markdown-math-formulas',
        'reference-labels',
        'markdown-structure',
        'mermaid-render',
        'ssot-metadata',
        'version-history',
        'decision-boundary',
    }
)
markdown_line_breaks_preflight_cache_hit = _bind_markdown_check_preflight_cache_hit(
    markdown_check_cache.KEY_MARKDOWN_LINE_BREAKS
)
markdown_mdformat_preflight_cache_hit = _bind_markdown_check_preflight_cache_hit(
    markdown_check_cache.KEY_MARKDOWN_MDFORMAT
)
markdown_format_preflight_cache_hit = _bind_markdown_check_preflight_cache_hit(
    markdown_check_cache.KEY_MARKDOWN_FORMAT
)
markdown_math_formulas_preflight_cache_hit = _bind_markdown_check_preflight_cache_hit(
    markdown_check_cache.KEY_MARKDOWN_MATH_FORMULAS
)
markdown_reference_labels_preflight_cache_hit = _bind_markdown_check_preflight_cache_hit(
    markdown_check_cache.KEY_MARKDOWN_REFERENCE_LABELS
)
markdown_structure_preflight_cache_hit = _bind_markdown_check_preflight_cache_hit(
    markdown_check_cache.KEY_MARKDOWN_STRUCTURE
)
markdown_lint_preflight_cache_hit = _bind_markdown_check_preflight_cache_hit(
    markdown_check_cache.KEY_MARKDOWN_LINT
)
mermaid_render_preflight_cache_hit = _bind_markdown_check_preflight_cache_hit(
    markdown_check_cache.KEY_MERMAID_RENDER
)
ssot_metadata_preflight_cache_hit = _bind_markdown_check_preflight_cache_hit(
    markdown_check_cache.KEY_SSOT_METADATA
)
version_history_preflight_cache_hit = _bind_markdown_check_preflight_cache_hit(
    markdown_check_cache.KEY_VERSION_HISTORY
)
