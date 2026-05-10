"""Shared entrypoint for repo-root issue checks.

Responsibility: run issue-collector style checks against the repository root.
Usage: import from simple check scripts whose only behavior is collect plus emit.
Boundary: coordinates root resolution and report emission only; no check logic.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Any
from typing import Callable
from typing import Mapping
from typing import Optional
from typing import Sequence
from typing import Tuple
from typing import Union

from di_effect_compat.runtime.attrs import field
from di_effect_compat.runtime.attrs import frozen
from di_effect_tooling.cli.reporting.checks.command_lifecycle import handle_no_arg_check_cli
from di_effect_tooling.cli.reporting.checks.lifecycle.changed_scope import changed_scope_check_main
from di_effect_tooling.cli.reporting.checks.lifecycle.targets import expand_targets_file_args
from di_effect_tooling.cli.reporting.checks.report import emit_check_error
from di_effect_tooling.cli.reporting.checks.report import emit_check_skip
from di_effect_tooling.cli.reporting.checks.result.cache import FingerprintIssueCheckCache
from di_effect_tooling.cli.reporting.checks.result.cache import run_fingerprint_check
from di_effect_tooling.cli.reporting.checks.result.cache import run_fingerprint_issue_check
from di_effect_tooling.cli.reporting.checks.result.issues import emit_issue_check
from di_effect_tooling.cli.reporting.checks.result.issues import emit_scoped_issue_check_result
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Public API
# ============================================================================


@frozen
class RootIssueCheck:
    """Declarative contract for repo-root issue-check CLIs."""

    title: Optional[str] = None
    title_provider: Optional[Callable[[], str]] = None
    collect_issues: Optional[Callable[[Path], Sequence[str]]] = None
    collect_issues_with_args: Optional[Callable[[Path, Sequence[str]], Sequence[str]]] = None
    rows: Sequence[Tuple[str, Any]] = field(factory=tuple, converter=tuple)
    rows_provider: Optional[Callable[[Path], Sequence[Tuple[str, Any]]]] = None
    hint: Optional[str] = None
    hint_provider: Optional[Callable[[], Optional[str]]] = None
    hint_from_issues: Optional[Callable[[Path, Sequence[str]], Optional[str]]] = None
    issue_title: str = 'Issues'
    success_title: Optional[str] = None
    success_detail: Optional[str] = None
    skip_when: Optional[Callable[[Path], bool]] = None
    skip_reason: Optional[str] = None
    resolve_root: Optional[Callable[[], Path]] = None
    usage: Optional[str] = None
    description: Optional[str] = None
    allow_positional_args: bool = False
    error_exit_code: int = 2
    cache: Optional[FingerprintIssueCheckCache] = None
    cache_provider: Optional[Callable[[Sequence[str]], FingerprintIssueCheckCache]] = None

    def __call__(
        self,
        argv: Optional[Sequence[str]] = None,
        *,
        command_name: Optional[str] = None,
    ) -> int:
        """Execute this check as a command-plane callable."""
        return self.run(argv=argv, usage=command_name)

    def run(
        self,
        argv: Optional[Sequence[str]] = None,
        *,
        usage: Optional[str] = None,
        description: Optional[str] = None,
    ) -> int:
        """Execute this declared issue-check CLI."""
        title = self.title
        if self.title_provider is not None:
            title = self.title_provider()
        if title is None:
            message = 'root issue check title is required'
            raise ValueError(message)

        tokens = tuple(() if argv is None else argv)
        tokens, targets_file_error = expand_targets_file_args(tokens)
        if targets_file_error is not None:
            emit_check_error(title, reason=targets_file_error)
            return self.error_exit_code
        collect_issues = self.collect_issues
        if self.collect_issues_with_args is not None:
            positional_args = tuple(token for token in tokens if not token.startswith('-'))
            collect_issues_with_args = self.collect_issues_with_args

            def _collect_issues_with_args(root: Path) -> Sequence[str]:
                return collect_issues_with_args(root, positional_args)

            collect_issues = _collect_issues_with_args

        hint = self.hint_provider() if self.hint_provider is not None else self.hint
        cache = self.cache_provider(tokens) if self.cache_provider is not None else self.cache
        return run_root_issue_check(
            title,
            collect_issues=collect_issues,
            rows=self.rows,
            rows_provider=self.rows_provider,
            hint=hint,
            hint_from_issues=self.hint_from_issues,
            issue_title=self.issue_title,
            success_title=self.success_title,
            success_detail=self.success_detail,
            skip_when=self.skip_when,
            skip_reason=self.skip_reason,
            resolve_root=self.resolve_root,
            argv=tokens,
            usage=usage or self.usage,
            description=description or self.description,
            allow_positional_args=self.allow_positional_args,
            error_exit_code=self.error_exit_code,
            cache=cache,
        )


@frozen
class ScopedIssueCheck:
    """Declarative contract for changed-scope issue-result CLIs."""

    title: str
    collect_result: Callable[..., object]
    hint: Optional[str] = None
    hint_provider: Optional[Callable[[], Optional[str]]] = None
    issue_title: str = 'Issues'
    success_detail: Optional[str] = None
    resolve_root: Callable[[], Path] = repo_root
    cache_provider: Optional[Callable[[object], Optional[FingerprintIssueCheckCache]]] = None

    def run(self, args: object) -> int:
        """Execute this scoped issue check from prepared Typer arguments."""
        paths = tuple(getattr(args, 'paths', ()) or ())
        hint = self.hint_provider() if self.hint_provider is not None else self.hint
        root = self.resolve_root()

        def _run_check() -> int:
            result = self.collect_result(
                root,
                explicit_paths=paths or None,
                changed_only=bool(getattr(args, 'changed_only', False)),
                base=getattr(args, 'base', None),
                head=getattr(args, 'head', None),
            )
            return emit_scoped_issue_check_result(
                title=self.title,
                result=result,
                hint=hint,
                issue_title=self.issue_title,
                success_detail=self.success_detail,
            )

        cache = self.cache_provider(args) if self.cache_provider is not None else None
        if cache is None:
            return _run_check()
        return run_fingerprint_check(
            title=self.title,
            root=root,
            cache_env=cache.cache_env,
            cache_path_env=cache.cache_path_env,
            default_path=cache.default_path,
            cache_version=cache.version,
            cache_key=cache.key,
            fingerprint_provider=lambda: cache.fingerprint_provider(root),
            run_check=lambda _cache_state: _run_check(),
        )


def issue_check_main(
    check: Union[RootIssueCheck, Callable[[], RootIssueCheck]],
) -> Callable[..., int]:
    """Return the standard ``main(argv=None)`` callable for one root issue check."""

    def main(
        argv: Optional[Sequence[str]] = None,
        *,
        command_name: Optional[str] = None,
    ) -> int:
        """CLI entrypoint."""
        declared_check = check if isinstance(check, RootIssueCheck) else check()
        return declared_check.run(argv=argv, usage=command_name)

    return main


def issue_check_dispatch_main(
    checks_by_command: Mapping[str, Union[RootIssueCheck, Callable[[], RootIssueCheck]]],
) -> Callable[..., int]:
    """Return one ``main(argv=None)`` callable for a family of declared issue checks."""
    checks = {_normalize_command_name(key): value for key, value in checks_by_command.items()}

    def main(
        argv: Optional[Sequence[str]] = None,
        *,
        command_name: Optional[str] = None,
    ) -> int:
        """CLI entrypoint."""
        check = checks.get(_normalize_command_name(command_name or ''))
        if check is None and len(checks) == 1:
            check = next(iter(checks.values()))
        if check is None:
            emit_check_error('Declared issue check', reason=f'unknown command: {command_name}')
            return 2
        declared_check = check if isinstance(check, RootIssueCheck) else check()
        return declared_check.run(argv=argv, usage=command_name or declared_check.usage)

    return main


def scoped_issue_check_main(
    title: str,
    check: Union[ScopedIssueCheck, Callable[[], ScopedIssueCheck]],
    *,
    usage: str,
    description: str,
) -> Callable[[Optional[Sequence[str]]], int]:
    """Return the standard ``main(argv=None)`` callable for one scoped issue check."""

    def _run(args: object) -> int:
        declared_check = check if isinstance(check, ScopedIssueCheck) else check()
        return declared_check.run(args)

    return changed_scope_check_main(
        title,
        usage=usage,
        description=description,
        run_check=_run,
    )


def run_root_issue_check(
    title: str,
    *,
    collect_issues: Optional[Callable[[Path], Sequence[str]]] = None,
    rows: Sequence[Tuple[str, Any]] = (),
    rows_provider: Optional[Callable[[Path], Sequence[Tuple[str, Any]]]] = None,
    hint: Optional[str] = None,
    hint_from_issues: Optional[Callable[[Path, Sequence[str]], Optional[str]]] = None,
    issue_title: str = 'Issues',
    success_title: Optional[str] = None,
    success_detail: Optional[str] = None,
    skip_when: Optional[Callable[[Path], bool]] = None,
    skip_reason: Optional[str] = None,
    resolve_root: Optional[Callable[[], Path]] = None,
    argv: Optional[Sequence[str]] = None,
    usage: Optional[str] = None,
    description: Optional[str] = None,
    allow_positional_args: bool = False,
    error_exit_code: int = 2,
    cache: Optional[FingerprintIssueCheckCache] = None,
) -> int:
    """Run one repo-root issue collector and emit the standard success/failure contract."""
    tokens = tuple(() if argv is None else argv)
    tokens, targets_file_error = expand_targets_file_args(tokens)
    if targets_file_error is not None:
        emit_check_error(title, reason=targets_file_error)
        return error_exit_code
    cli_exit_code = handle_no_arg_check_cli(
        title,
        argv=tokens,
        usage=usage,
        description=description,
        allow_positional_args=allow_positional_args,
    )
    if cli_exit_code is not None:
        return cli_exit_code

    if collect_issues is None:
        message = 'root issue check collector is required'
        raise ValueError(message)

    root = (resolve_root or repo_root)()
    if skip_when is not None and skip_when(root):
        emit_check_skip(title, reason=skip_reason or 'not applicable')
        return 0
    return _evaluate_root_issue_check(
        title=title,
        root=root,
        issue_collector=collect_issues,
        rows=rows,
        row_collector=rows_provider,
        hint=hint,
        issue_hint_provider=hint_from_issues,
        issue_title=issue_title,
        success_title=success_title,
        success_detail=success_detail,
        error_exit_code=error_exit_code,
        cache=cache,
    )


# ============================================================================
# Private Helpers
# ============================================================================


class _IssueCollectionAlreadyReportedError(Exception):
    """Raised when a collector already emitted its own blocking error."""


def _normalize_command_name(command_name: str) -> str:
    tokens = tuple(str(command_name or '').strip().split())
    if tokens[:1] == ('di-effect',):
        return ' '.join(tokens[1:])
    return ' '.join(tokens)


def _evaluate_root_issue_check(
    *,
    title: str,
    root: Path,
    issue_collector: Callable[[Path], Sequence[str]],
    rows: Sequence[Tuple[str, Any]],
    row_collector: Optional[Callable[[Path], Sequence[Tuple[str, Any]]]],
    hint: Optional[str],
    issue_hint_provider: Optional[Callable[[Path, Sequence[str]], Optional[str]]],
    issue_title: str,
    success_title: Optional[str],
    success_detail: Optional[str],
    error_exit_code: int,
    cache: Optional[FingerprintIssueCheckCache],
) -> int:
    def _collect_required_issues(subject: Path) -> Sequence[str]:
        collected = issue_collector(subject)
        if collected is None:
            raise _IssueCollectionAlreadyReportedError
        return collected

    try:
        if cache is not None:
            cache_save_extra_provider = cache.save_extra_provider
            return run_fingerprint_issue_check(
                title=title,
                root=root,
                cache_env=cache.cache_env,
                cache_path_env=cache.cache_path_env,
                default_path=cache.default_path,
                cache_version=cache.version,
                cache_key=cache.key,
                fingerprint_provider=lambda: cache.fingerprint_provider(root),
                collect_issues=lambda: _collect_required_issues(root),
                hint=hint,
                rows=rows,
                rows_provider=(
                    (lambda _cache_state: tuple(row_collector(root)))
                    if row_collector is not None
                    else None
                ),
                save_extra_provider=(
                    (lambda _cache_state: cache_save_extra_provider(root))
                    if cache_save_extra_provider is not None
                    else None
                ),
                issue_title=issue_title,
                success_title=success_title,
                success_detail=success_detail,
            )
        return emit_issue_check(
            title,
            root,
            collect_issues=_collect_required_issues,
            rows=tuple(rows),
            rows_provider=row_collector,
            hint=hint,
            hint_provider=issue_hint_provider,
            issue_title=issue_title,
            success_title=success_title,
            success_detail=success_detail,
        )
    except _IssueCollectionAlreadyReportedError:
        return error_exit_code
    except (OSError, TypeError, ValueError, RuntimeError) as exc:
        emit_check_error(title, reason=str(exc))
        return error_exit_code
