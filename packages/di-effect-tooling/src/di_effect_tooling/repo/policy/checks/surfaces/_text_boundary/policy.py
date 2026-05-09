"""Text-boundary usage policy helpers.

Responsibility: load tracked rule inventory for the text-boundary proof lane.
Usage: import the cached policy from text-boundary checks.
Boundary: Parse and normalize policy only; AST enforcement stays in calling checks.
"""

# ============================================================================
# Imports
# ============================================================================

from functools import lru_cache
from pathlib import Path
from typing import Dict
from typing import Tuple
from typing import cast

from di_effect_compat.runtime.attrs import frozen
from di_effect_tooling.repo.runtime.policy.loading import load_toml_policy_strict
from di_effect_tooling.repo.runtime.policy.require_sequence import require_guidance_hint
from di_effect_tooling.repo.runtime.policy.require_sequence import require_rel_path_tuple
from di_effect_tooling.repo.runtime.policy.require_sequence import require_string_tuple

# ============================================================================
# Types and Constants
# ============================================================================

TEXT_BOUNDARY_USAGE_POLICY_ENV = 'DI_EFFECT_TEXT_BOUNDARY_USAGE_POLICY_PATH'
TEXT_BOUNDARY_USAGE_POLICY_DEFAULT_PATH = Path('.config/tooling/repo/text_boundary_usage.toml')
TEXT_BOUNDARY_USAGE_POLICY_PATH = TEXT_BOUNDARY_USAGE_POLICY_DEFAULT_PATH.as_posix()

# ============================================================================
# Public API
# ============================================================================


@frozen
class TextBoundaryUsagePolicy:
    """One loaded text-boundary usage policy."""

    python_scan_roots: Tuple[Path, ...] = ()
    example_python_scan_roots: Tuple[Path, ...] = ()
    githook_python_scan_roots: Tuple[Path, ...] = ()
    repo_python_scan_roots: Tuple[Path, ...] = ()
    test_python_scan_roots: Tuple[Path, ...] = ()
    json_file_write_scan_roots: Tuple[Path, ...] = ()
    direct_toml_parser_allowed_paths: Tuple[Path, ...] = ()
    direct_line_read_allowed_paths: Tuple[Path, ...] = ()
    direct_text_io_allowed_paths: Tuple[Path, ...] = ()
    direct_text_handle_allowed_paths: Tuple[Path, ...] = ()
    test_boundary_attribute_chains: Tuple[str, ...] = ()
    direct_toml_write_allow_markers: Tuple[str, ...] = ()
    canonical_private_writer_helpers: Tuple[str, ...] = ()
    retired_modules: Tuple[str, ...] = ()
    guidance_hint: str = ''
    text_handle_open_text_keywords: Tuple[str, ...] = ()
    text_handle_open_ignored_bases: Tuple[str, ...] = ()


@lru_cache(maxsize=1)
def load_text_boundary_usage_policy() -> TextBoundaryUsagePolicy:
    """Return the cached text-boundary usage policy."""
    payload = load_toml_policy_strict(
        env_key=TEXT_BOUNDARY_USAGE_POLICY_ENV,
        default_rel=TEXT_BOUNDARY_USAGE_POLICY_DEFAULT_PATH,
    )
    if not isinstance(payload, dict):
        raise TypeError('Text boundary usage policy must load as a dict payload.')
    return _apply_payload(payload)


# ============================================================================
# Private Helpers
# ============================================================================


def _apply_payload(payload: dict) -> TextBoundaryUsagePolicy:
    scan = cast(Dict[str, object], payload['scan'])
    allow = cast(Dict[str, object], payload['allow'])
    test_boundary = cast(Dict[str, object], payload['test_boundary'])
    toml_write = cast(Dict[str, object], payload['toml_write'])
    writers = cast(Dict[str, object], payload['writers'])
    retired = cast(Dict[str, object], payload.get('retired', {}))
    guidance = cast(Dict[str, object], payload['guidance'])
    text_handle_open = cast(Dict[str, object], payload['text_handle_open'])

    python_scan_roots = require_rel_path_tuple(scan['python_roots'], label='scan.python_roots')
    example_python_scan_roots = require_rel_path_tuple(
        scan['example_python_roots'],
        label='scan.example_python_roots',
    )
    githook_python_scan_roots = require_rel_path_tuple(
        scan['githook_python_roots'],
        label='scan.githook_python_roots',
    )
    test_python_scan_roots = require_rel_path_tuple(
        scan['test_python_roots'],
        label='scan.test_python_roots',
    )
    repo_python_scan_roots = (
        python_scan_roots + example_python_scan_roots + githook_python_scan_roots
    )
    return TextBoundaryUsagePolicy(
        python_scan_roots=python_scan_roots,
        example_python_scan_roots=example_python_scan_roots,
        githook_python_scan_roots=githook_python_scan_roots,
        repo_python_scan_roots=repo_python_scan_roots,
        test_python_scan_roots=test_python_scan_roots,
        json_file_write_scan_roots=repo_python_scan_roots + test_python_scan_roots,
        direct_toml_parser_allowed_paths=require_rel_path_tuple(
            allow['direct_toml_parser_paths'],
            label='allow.direct_toml_parser_paths',
        ),
        direct_line_read_allowed_paths=require_rel_path_tuple(
            allow['direct_line_read_paths'],
            label='allow.direct_line_read_paths',
        ),
        direct_text_io_allowed_paths=require_rel_path_tuple(
            allow['direct_text_io_paths'],
            label='allow.direct_text_io_paths',
        ),
        direct_text_handle_allowed_paths=require_rel_path_tuple(
            allow['direct_text_handle_paths'],
            label='allow.direct_text_handle_paths',
        ),
        test_boundary_attribute_chains=require_string_tuple(
            test_boundary['attribute_chains'],
            label='test_boundary.attribute_chains',
        ),
        direct_toml_write_allow_markers=require_string_tuple(
            toml_write['allow_markers'],
            label='toml_write.allow_markers',
        ),
        canonical_private_writer_helpers=require_string_tuple(
            writers['canonical_private_helpers'],
            label='writers.canonical_private_helpers',
        ),
        retired_modules=require_string_tuple(
            retired.get('modules', []),
            label='retired.modules',
        ),
        guidance_hint=require_guidance_hint(
            guidance['segments'],
            label='guidance.segments',
        ),
        text_handle_open_text_keywords=require_string_tuple(
            text_handle_open['text_keywords'],
            label='text_handle_open.text_keywords',
        ),
        text_handle_open_ignored_bases=require_string_tuple(
            text_handle_open['ignored_bases'],
            label='text_handle_open.ignored_bases',
        ),
    )
