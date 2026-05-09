"""Build-manifest alignment checks for deployment metadata.

Responsibility: validate build artifact filenames align with one release train.
Usage: import from sibling version-alignment scan composition or focused tests.
Boundary: build-manifest issues only; package-version and dependency-floor checks live elsewhere.
"""

# ============================================================================
# Imports
# ============================================================================

import re
from pathlib import Path
from typing import List
from typing import Optional

from di_effect_stdlib.config.loaders.formats.json.load import load_json_mapping
from di_effect_tooling.repo.artifact_defaults import PACKAGE_ARTIFACTS_ROOT
from di_effect_tooling.runtime.shape import mapping_or_empty
from di_effect_tooling.runtime.shape import string_sequence

# ============================================================================
# Types and Constants
# ============================================================================

ARTIFACT_VERSION_RE = re.compile(r'-(?P<version>\d+\.\d+\.\d+)(?:-|\.tar\.gz$)')

# ============================================================================
# Public API
# ============================================================================


def collect_build_manifest_release_version_alignment_issues(
    root: Path,
    *,
    expected_version: str,
) -> List[str]:
    """Validate build-manifest artifact versions align with one expected release version."""
    manifest_rel_path = Path(PACKAGE_ARTIFACTS_ROOT) / 'build_manifest.json'
    manifest_path = root / manifest_rel_path
    if not manifest_path.is_file():
        return []

    try:
        payload = load_json_mapping(manifest_path, encoding='utf-8')
    except (TypeError, ValueError) as exc:
        return [f'{manifest_rel_path.as_posix()}: invalid JSON build manifest ({exc!s})']

    packages = payload.get('packages')
    if not isinstance(packages, list):
        return [f'{manifest_rel_path.as_posix()}: build manifest must expose a packages list']

    issues: List[str] = []
    for package in packages:
        package_payload = mapping_or_empty(package)
        if not package_payload:
            issues.append(
                f'{manifest_rel_path.as_posix()}: build manifest package entry must be an object'
            )
            continue
        package_name = str(package_payload.get('package_name') or '<unknown-package>')
        artifacts = package_payload.get('artifacts')
        if not isinstance(artifacts, list):
            issues.append(
                f'{manifest_rel_path.as_posix()}: build manifest package {package_name} must expose an artifacts list'
            )
            continue
        for artifact in string_sequence(artifacts):
            filename = Path(str(artifact)).name
            actual_version = _artifact_version_from_name(filename)
            if actual_version == expected_version:
                continue
            issues.append(
                f'{manifest_rel_path.as_posix()}: build artifact {filename} for {package_name} does not match latest release notes version {expected_version}'
            )
    return issues


# ============================================================================
# Private Helpers
# ============================================================================


def _artifact_version_from_name(filename: str) -> Optional[str]:
    match = ARTIFACT_VERSION_RE.search(filename)
    if match is None:
        return None
    return match.group('version')
