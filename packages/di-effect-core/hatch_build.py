"""Hatchling metadata hook that floors each requirement on a workspace package at the version.

Responsibility: derive the version floors between the packages of this workspace from `VERSION`.
Usage: every package manifest names this file in `[tool.hatch.metadata.hooks.custom]`.
Boundary: sets the specifier of a workspace requirement, which the manifest writes without one;
other requirements stay as written.
"""

# ============================================================================
# Imports
# ============================================================================

import tomllib
from pathlib import Path

from hatchling.metadata.plugin.interface import MetadataHookInterface
from packaging.requirements import Requirement
from packaging.specifiers import SpecifierSet
from packaging.utils import canonicalize_name

# ============================================================================
# Public API
# ============================================================================


class CustomMetadataHook(MetadataHookInterface):
    """Floor each requirement on another workspace package at this package's version."""

    def update(self, metadata: dict) -> None:
        """Rewrite the workspace requirements of the `project` table in place."""
        if "dependencies" not in metadata and "optional-dependencies" not in metadata:
            return
        members = _workspace_packages(Path(self.root)) - {canonicalize_name(metadata["name"])}
        floor = SpecifierSet(f">={metadata['version']}")
        if "dependencies" in metadata:
            metadata["dependencies"] = _floored(metadata["dependencies"], members, floor)
        extras = metadata.get("optional-dependencies", {})
        for extra, requirements in extras.items():
            extras[extra] = _floored(requirements, members, floor)


# ============================================================================
# Private Helpers
# ============================================================================


def _floored(requirements: list[str], members: set[str], floor: SpecifierSet) -> list[str]:
    rewritten = []
    for text in requirements:
        requirement = Requirement(text)
        if canonicalize_name(requirement.name) not in members:
            rewritten.append(text)
            continue
        if requirement.specifier or requirement.url:
            message = f"the build sets the version of a workspace requirement: {text}"
            raise ValueError(message)
        requirement.specifier = floor
        rewritten.append(str(requirement))
    return rewritten


def _workspace_packages(package: Path) -> set[str]:
    """Return the packages that the sources of the uv workspace of `package` take from it."""
    package = package.resolve()
    for directory in package.parents:
        manifest = directory / "pyproject.toml"
        if not manifest.is_file():
            continue
        uv = tomllib.loads(manifest.read_text(encoding="utf-8")).get("tool", {}).get("uv", {})
        if "workspace" not in uv:
            continue
        if _is_member(package, directory, uv["workspace"]):
            sources = uv.get("sources", {})
            return {
                canonicalize_name(name)
                for name, source in sources.items()
                if source.get("workspace")
            }
        break
    message = f"no uv workspace has {package} as a member"
    raise RuntimeError(message)


def _is_member(package: Path, root: Path, workspace: dict) -> bool:
    """Return whether a `members` glob of the workspace matches `package` and no `exclude` one."""

    def matched(key: str) -> bool:
        return any(
            path.resolve() == package
            for pattern in workspace.get(key, [])
            for path in root.glob(pattern)
        )

    return matched("members") and not matched("exclude")
