"""Canonical package release-history contract vocabulary and guidance helpers.

Responsibility: define shared package release-history paths, README contract requirements, semantic tokens, and canonical guidance renderers.
Usage: import from layout, deployment, CLI, and tests that need canonical package release-history semantics.
Boundary: semantic constants and lightweight string renderers only; scanning, file writes, and policy loading live in sibling modules.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Tuple

# ============================================================================
# Types and Constants
# ============================================================================

PACKAGE_RELEASE_HISTORY_CHANGELOG_PATH = 'docs/operations/release/CHANGELOG.md'
PACKAGE_RELEASE_HISTORY_HUB_PATH = 'docs/operations/release/README.md'
PACKAGE_RELEASE_HISTORY_SUMMARY_HEADING = 'Package impact summary'
PACKAGE_RELEASE_HISTORY_HUB_ONLY_SURFACE_TOKEN = 'only release-history surface'  # noqa: S105
PACKAGE_RELEASE_HISTORY_FORBIDDEN_ROOT_FILE_STEMS = (
    'CHANGELOG',
    'HISTORY',
    'NEWS',
    'RELEASE',
    'RELEASES',
    'RELEASE_HISTORY',
    'RELEASE-HISTORY',
    'RELEASE_NOTES',
    'RELEASE-NOTES',
)
_PACKAGE_ROOT_README_RELEASE_HISTORY_CHANGELOG_LINK = (
    f'../../{PACKAGE_RELEASE_HISTORY_CHANGELOG_PATH}'
)
_PACKAGE_ROOT_README_RELEASE_HISTORY_HUB_LINK = f'../../{PACKAGE_RELEASE_HISTORY_HUB_PATH}'
_PACKAGE_ROOT_README_RELEASE_HISTORY_ENTRIES = (
    (
        PACKAGE_RELEASE_HISTORY_CHANGELOG_PATH,
        _PACKAGE_ROOT_README_RELEASE_HISTORY_CHANGELOG_LINK,
    ),
    (
        PACKAGE_RELEASE_HISTORY_HUB_PATH,
        _PACKAGE_ROOT_README_RELEASE_HISTORY_HUB_LINK,
    ),
)
PACKAGES_ROOT_GUIDANCE_PATH = 'packages/README.md'
_PACKAGES_ROOT_GUIDANCE_CHANGELOG_LINK = (
    f'[`{PACKAGE_RELEASE_HISTORY_CHANGELOG_PATH}`](../{PACKAGE_RELEASE_HISTORY_CHANGELOG_PATH})'
)
_PACKAGES_ROOT_GUIDANCE_HUB_LINK = (
    f'[`{PACKAGE_RELEASE_HISTORY_HUB_PATH}`](../{PACKAGE_RELEASE_HISTORY_HUB_PATH})'
)
_PACKAGES_ROOT_GUIDANCE_REQUIRED_TOKENS = (
    (
        'package-local overview and public entrypoint scope',
        'package-local overview, public entrypoints',
    ),
    ('canonical release hub link', _PACKAGES_ROOT_GUIDANCE_HUB_LINK),
    ('canonical release changelog link', _PACKAGES_ROOT_GUIDANCE_CHANGELOG_LINK),
    (
        'central release-history ownership guidance',
        'package roots never own release history; keep it only in',
    ),
    ('package README release-doc linking guidance', 'and link both it and'),
    ('package README release-doc backlink guidance', 'from each package README.'),
    (
        'package-local changelog prohibition',
        'Do not add release-history-like files (`CHANGELOG.md`, `HISTORY.md`, `NEWS.md`, `RELEASE_HISTORY.md`, and similar), forwarding stubs, or any secondary release-history surface.',
    ),
)

# ============================================================================
# Public API
# ============================================================================


def package_root_release_history_requirements() -> Tuple[Tuple[str, str], ...]:
    """Return ordered `(link_target, canonical_line)` requirements for one package README."""
    return tuple(
        (
            link_target,
            f'- [{label_path}]({link_target})',
        )
        for label_path, link_target in _PACKAGE_ROOT_README_RELEASE_HISTORY_ENTRIES
    )


def render_package_root_release_history_lines() -> Tuple[str, ...]:
    """Return canonical release-history link lines for one package README."""
    return tuple(line for _, line in package_root_release_history_requirements())


def render_release_history_hub_current_example_lines(
    current_example_version: str,
) -> Tuple[str, ...]:
    """Return canonical current-example lines for the release hub README."""
    return (
        '- Versioned release notes (`release-notes-v<semver>.md`; current example',
        f'  [release-notes-v{current_example_version}.md](release-notes-v{current_example_version}.md)).',
    )


def render_packages_root_guidance_lines() -> Tuple[str, ...]:
    """Return canonical release-history guidance lines for `packages/README.md`."""
    return (
        '- package-local overview, public entrypoints, and the canonical release-doc links to '
        f'{_PACKAGES_ROOT_GUIDANCE_HUB_LINK} and {_PACKAGES_ROOT_GUIDANCE_CHANGELOG_LINK}.',
        '- package roots never own release history; keep it only in '
        f'{_PACKAGES_ROOT_GUIDANCE_CHANGELOG_LINK}, and link both it and {_PACKAGES_ROOT_GUIDANCE_HUB_LINK} from each package README.',
        '- Do not add release-history-like files (`CHANGELOG.md`, `HISTORY.md`, `NEWS.md`, '
        '`RELEASE_HISTORY.md`, and similar), forwarding stubs, or any secondary release-history surface.',
    )


def packages_root_guidance_requirements() -> Tuple[Tuple[str, str], ...]:
    """Return normalized `(label, token)` requirements for `packages/README.md` guidance."""
    return _PACKAGES_ROOT_GUIDANCE_REQUIRED_TOKENS
