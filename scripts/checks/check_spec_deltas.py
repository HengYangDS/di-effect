"""Require OpenSpec capability deltas when code changes."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import List
from typing import Optional

from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.git.commands import git_changed_files
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.openspec_change_contract import REQUIRED_ACTIVE_CHANGE_ARTIFACTS
from di_effect_tooling.repo.openspec_change_contract import read_openspec_change_contract
from di_effect_tooling.repo.openspec_change_surface import classify_changed_surface
from di_effect_tooling.repo.openspec_spec_validation import OPEN_SPEC_PREFIXES
from di_effect_tooling.repo.openspec_spec_validation import is_archive_openspec_path
from di_effect_tooling.repo.openspec_spec_validation import is_change_delta_spec_path
from di_effect_tooling.repo.openspec_spec_validation import is_live_capability_spec_path
from di_effect_tooling.repo.openspec_spec_validation import layout_issue_for_openspec_markdown
from di_effect_tooling.repo.openspec_spec_validation import validate_delta_spec
from di_effect_tooling.repo.openspec_spec_validation import validate_live_capability_spec
from di_effect_tooling.repo.paths.strings import normalize_slash_path
from di_effect_tooling.repo.root import repo_root
from di_effect_tooling.repo.spec_deltas_policy import CODE_PREFIXES
from di_effect_tooling.repo.spec_deltas_policy import IGNORED_PREFIXES
from di_effect_tooling.repo.spec_deltas_policy import SPEC_PREFIXES

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))


def _is_archive_path(path: str) -> bool:
    """Return whether path is inside an archive directory."""
    return is_archive_openspec_path(path)


def _validate_capability_spec(path: str, text: str) -> List[str]:
    """Backward-compatible wrapper for shared live capability validation."""
    return list(validate_live_capability_spec(path, text))


_validate_domain_spec = _validate_capability_spec


def _validate_change_folder(folder: Path) -> List[str]:
    """Validate a change folder has the required artifacts."""
    contract = read_openspec_change_contract(folder)
    issues: List[str] = []
    rel = normalize_slash_path(str(folder))
    for artifact in REQUIRED_ACTIVE_CHANGE_ARTIFACTS:
        if artifact in contract.missing_required_artifacts:
            issues.append(f'{rel}: missing required {artifact} artifact.')
    if not contract.has_delta_specs:
        issues.append(f'{rel}: missing required spec delta under specs/<capability>/spec.md.')
    return issues


def _validate_delta_spec(path: str, text: str) -> List[str]:
    """Backward-compatible wrapper for shared delta validation."""
    return list(validate_delta_spec(path, text))


def _layout_issue(path: str) -> Optional[str]:
    """Return a layout issue when OpenSpec markdown is in an invalid location."""
    issue = layout_issue_for_openspec_markdown(path)
    return issue if issue else None


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    root = repo_root()
    changed = git_changed_files(root, base=None, head=None)
    if not changed:
        emit_line('No changed files detected.')
        return 0

    surface = classify_changed_surface(
        root,
        changed,
        spec_prefixes=SPEC_PREFIXES,
        code_prefixes=CODE_PREFIXES,
        ignored_prefixes=IGNORED_PREFIXES,
    )

    if not surface.code_touched:
        emit_line('No code changes detected.')
        return 0

    if surface.spec_touched:
        issues: List[str] = []
        for path in surface.normalized_paths:
            if not path.endswith('.md') or not path.startswith(OPEN_SPEC_PREFIXES):
                continue
            if _is_archive_path(path):
                continue

            layout = _layout_issue(path)
            if layout is not None:
                issues.append(layout)
                continue

            abs_path = root / path
            if not abs_path.exists():
                continue
            text = abs_path.read_text(encoding='utf-8')

            if is_live_capability_spec_path(path):
                issues.extend(_validate_capability_spec(path, text))
            elif is_change_delta_spec_path(path):
                issues.extend(_validate_delta_spec(path, text))

        for folder in surface.active_change_dirs:
            issues.extend(_validate_change_folder(folder))

        if issues:
            emit_line('OpenSpec validation failed.')
            for issue in issues:
                emit_line(f'- {issue}')
            return 1
        emit_line('Spec delta detected.')
        return 0

    emit_line('Spec delta required for code changes.')
    emit_line(
        'Create a change folder under openspec/changes/<slug>/ with proposal.md, tasks.md, '
        'and a delta spec under specs/<capability>/spec.md, or update a live capability spec at '
        'openspec/specs/<capability>/spec.md.'
    )
    return 1


if __name__ == '__main__':
    raise SystemExit(main())
