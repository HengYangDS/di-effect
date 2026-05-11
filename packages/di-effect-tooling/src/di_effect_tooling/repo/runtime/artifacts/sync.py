"""Artifact synchronization protocol.

Responsibility: compare, check, and write generated artifact projections.
Usage: build artifact projections in domain runtimes, then dispatch via ``run_artifact_sync``.
Boundary: artifact lifecycle mechanics only; payload collection and rendering stay with domains.
"""

# ============================================================================
# Imports
# ============================================================================

import json
import sys
from collections.abc import Mapping as MappingABC
from pathlib import Path
from typing import Callable
from typing import Iterable
from typing import List
from typing import Optional
from typing import Sequence
from typing import TextIO
from typing import Union

from di_effect_compat.runtime.attrs import frozen
from di_effect_stdlib.config.loaders.formats.json.dump import dump_json_document
from di_effect_stdlib.io.text import read_text_optional
from di_effect_tooling.repo.runtime.artifacts.writing.json_document import write_json_document_path
from di_effect_tooling.repo.runtime.artifacts.writing.model import JsonWriteOptions
from di_effect_tooling.repo.runtime.artifacts.writing.options import resolve_json_write_options
from di_effect_tooling.repo.runtime.artifacts.writing.text import write_text_path

# ============================================================================
# Types and Constants
# ============================================================================

ArtifactNormalizer = Callable[[str], str]
ArtifactWriter = Callable[[], Path]

# ============================================================================
# Public API
# ============================================================================


def normalize_exact_artifact_text(content: str) -> str:
    """Return artifact text unchanged for exact comparison."""
    return content


@frozen(slots=True)
class ArtifactProjection:
    """One generated artifact projection with lifecycle behavior attached."""

    path: Path
    expected_text: str
    write: ArtifactWriter
    normalize: ArtifactNormalizer = normalize_exact_artifact_text
    encoding: str = 'utf-8'
    label: Optional[str] = None

    def is_mismatched(self) -> bool:
        """Return whether the current artifact differs from the expected projection."""
        return _projection_is_mismatched(self)


@frozen(slots=True)
class ArtifactCheckReport:
    """Human-facing check report messages for artifact synchronization."""

    success_message: Optional[str] = None
    failure_header: Optional[str] = None
    failure_footer: Optional[str] = None
    failure_message: str = '{path} is out of date.'
    match_message: Optional[str] = None
    failure_file: Optional[TextIO] = None


def resolve_artifact_path(root: Path, path: Union[str, Path]) -> Path:
    """Resolve one artifact path against a repo root."""
    candidate = Path(path)
    return candidate if candidate.is_absolute() else root / candidate


def text_artifact_projection(
    root: Path,
    path: Union[str, Path],
    content: str,
    *,
    encoding: str = 'utf-8',
    newline: str = '\n',
    ensure_parent: bool = True,
    normalize: ArtifactNormalizer = normalize_exact_artifact_text,
    label: Optional[str] = None,
) -> ArtifactProjection:
    """Return one text artifact projection."""
    resolved_path = resolve_artifact_path(root, path)

    def _write() -> Path:
        return write_text_path(
            resolved_path,
            content,
            encoding=encoding,
            newline=newline,
            ensure_parent=ensure_parent,
        )

    return ArtifactProjection(
        path=resolved_path,
        expected_text=content,
        write=_write,
        normalize=normalize,
        encoding=encoding,
        label=label,
    )


def json_document_artifact_projection(
    root: Path,
    path: Union[str, Path],
    payload: object,
    *,
    options: Optional[JsonWriteOptions] = None,
    compare_ignored_keys: Sequence[str] = (),
    label: Optional[str] = None,
    **kwargs: object,
) -> ArtifactProjection:
    """Return one JSON document artifact projection."""
    resolved_options = resolve_json_write_options(
        options=options,
        kwargs=dict(kwargs),
        sort_keys_default=False,
    )
    ignored_keys = tuple(compare_ignored_keys)
    resolved_path = resolve_artifact_path(root, path)
    expected_text = _render_json_compare_text(
        payload,
        ignored_keys=ignored_keys,
        options=resolved_options,
    )

    def _write() -> Path:
        return write_json_document_path(resolved_path, payload, options=resolved_options)

    return ArtifactProjection(
        path=resolved_path,
        expected_text=expected_text,
        write=_write,
        normalize=_json_normalizer(ignored_keys=ignored_keys, options=resolved_options),
        encoding=resolved_options.encoding,
        label=label,
    )


def collect_mismatched_artifact_projections(
    projections: Iterable[ArtifactProjection],
) -> List[ArtifactProjection]:
    """Return projections whose current artifact text differs from expected text."""
    return [projection for projection in projections if projection.is_mismatched()]


def check_artifact_projections(
    projections: Iterable[ArtifactProjection],
    *,
    report: Optional[ArtifactCheckReport] = None,
    extra_failures: Iterable[str] = (),
) -> int:
    """Emit a standard check report for generated artifact projections."""
    active_report = ArtifactCheckReport() if report is None else report
    projection_tuple = tuple(projections)
    failures: List[Union[ArtifactProjection, str]] = []
    for projection in projection_tuple:
        if projection.is_mismatched():
            failures.append(projection)
            continue
        if active_report.match_message is not None:
            sys.stdout.write(_format_projection_message(active_report.match_message, projection))
            sys.stdout.write('\n')
    failures.extend(str(issue) for issue in extra_failures)
    if failures:
        if active_report.failure_header is not None:
            (active_report.failure_file or sys.stdout).write(active_report.failure_header + '\n')
        for failure in failures:
            (active_report.failure_file or sys.stdout).write(
                _format_failure_message(active_report.failure_message, failure) + '\n'
            )
        if active_report.failure_footer is not None:
            (active_report.failure_file or sys.stdout).write(active_report.failure_footer + '\n')
        return 1
    if active_report.success_message is not None:
        sys.stdout.write(active_report.success_message)
        sys.stdout.write('\n')
    return 0


def write_artifact_projections(
    projections: Iterable[ArtifactProjection],
    *,
    write_message: Optional[str] = None,
) -> None:
    """Write generated artifact projections and optionally emit one line per write."""
    for projection in projections:
        written_path = projection.write()
        if write_message is not None:
            sys.stdout.write(
                _format_projection_message(write_message, projection, path=written_path)
            )
            sys.stdout.write('\n')


def run_artifact_sync(
    projections: Iterable[ArtifactProjection],
    *,
    check: bool,
    report: Optional[ArtifactCheckReport] = None,
    extra_failures: Iterable[str] = (),
    write_message: Optional[str] = None,
    after_write: Optional[Callable[[], None]] = None,
) -> int:
    """Run the standard check-or-write lifecycle for artifact projections."""
    projection_tuple = tuple(projections)
    if check:
        return check_artifact_projections(
            projection_tuple,
            report=report,
            extra_failures=extra_failures,
        )
    write_artifact_projections(projection_tuple, write_message=write_message)
    if after_write is not None:
        after_write()
    return 0


# ============================================================================
# Private Helpers
# ============================================================================


def _projection_is_mismatched(projection: ArtifactProjection) -> bool:
    current = read_text_optional(projection.path, encoding=projection.encoding)
    return projection.normalize(current or '') != projection.normalize(projection.expected_text)


def _format_failure_message(
    template: str,
    failure: Union[ArtifactProjection, str],
) -> str:
    if isinstance(failure, ArtifactProjection):
        return _format_projection_message(template, failure)
    return template.format(path=failure, label=failure)


def _format_projection_message(
    template: str,
    projection: ArtifactProjection,
    *,
    path: Optional[Path] = None,
) -> str:
    active_path = projection.path if path is None else path
    return template.format(
        path=active_path,
        label=projection.label or active_path.as_posix(),
    )


def _json_normalizer(
    *,
    ignored_keys: Sequence[str],
    options: JsonWriteOptions,
) -> ArtifactNormalizer:
    def _normalize(content: str) -> str:
        if not content:
            return ''
        try:
            payload = json.loads(content)
        except json.JSONDecodeError:
            return ''
        if not isinstance(payload, MappingABC):
            return ''
        return _render_json_compare_text(
            payload,
            ignored_keys=ignored_keys,
            options=options,
        )

    return _normalize


def _render_json_compare_text(
    payload: object,
    *,
    ignored_keys: Sequence[str],
    options: JsonWriteOptions,
) -> str:
    return (
        dump_json_document(
            _payload_without_keys(payload, ignored_keys),
            indent=options.indent,
            ensure_ascii=options.ensure_ascii,
            sort_keys=options.sort_keys,
            default=options.default,
        )
        + '\n'
    )


def _payload_without_keys(payload: object, ignored_keys: Sequence[str]) -> object:
    if not ignored_keys or not isinstance(payload, MappingABC):
        return payload
    normalized = {str(key): value for key, value in payload.items()}
    for key in ignored_keys:
        normalized.pop(key, None)
    return normalized
