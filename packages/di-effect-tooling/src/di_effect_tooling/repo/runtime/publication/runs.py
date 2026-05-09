"""Shared runtime publication kernels.

Responsibility: normalize run identifiers, resolve run publication paths, and publish latest/archive/index artifacts.
Usage: import from repo-local runtimes that publish indexed run outputs.
Boundary: publication plumbing only; workflow-specific execution and index payload semantics stay in caller modules.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Callable
from typing import Dict
from typing import Mapping
from typing import Optional
from typing import Tuple

from di_effect_compat.runtime.attrs import frozen
from di_effect_stdlib.runtime.time import utc_now
from di_effect_stdlib.runtime.time import utc_now_token
from di_effect_tooling.repo.paths.publication import resolve_publication_paths
from di_effect_tooling.repo.runtime.artifacts.loading import build_publication_path_fields
from di_effect_tooling.repo.runtime.artifacts.writing.publication import (
    write_archived_json_mapping_publication,
)
from di_effect_tooling.repo.runtime.artifacts.writing.publication import (
    write_json_mapping_publication,
)
from di_effect_tooling.runtime.shape import int_value
from di_effect_tooling.runtime.shape import mapping_or_empty

from .identifiers import normalize_execution_id

# ============================================================================
# Public API
# ============================================================================


@frozen
class SummaryIndexSpec:
    """Declarative rules for projecting one payload summary into one index row."""

    success_status: str = 'pass'
    failure_status: str = 'blocked'
    summary_status_key: str = 'status'
    summary_int_fields: Tuple[str, ...] = ()
    payload_fields: Tuple[Tuple[str, str], ...] = ()


@frozen
class RunPublication:
    """Resolved publication paths for one runtime run."""

    run_id: str
    latest_path: Path
    archive_path: Path
    index_path: Path

    @classmethod
    def resolve(
        cls,
        root: Path,
        *,
        latest_output: str,
        archive_dir: str,
        archive_stem: str,
        index_file: str,
        default_run_id: str,
        run_id: object = None,
    ) -> 'RunPublication':
        """Resolve latest/archive/index paths for one runtime run."""
        normalized_run_id = normalize_execution_id(
            str(run_id or '').strip() or utc_now_token(separator='_', suffix=''),
            default=default_run_id,
        )
        publication = resolve_publication_paths(
            root,
            latest_output=latest_output,
            archive_dir=archive_dir,
            archive_stem=archive_stem,
            run_id=normalized_run_id,
            index_file=index_file,
        )
        return cls(
            run_id=normalized_run_id,
            latest_path=publication.latest_path,
            archive_path=publication.archive_path,
            index_path=publication.index_path,
        )

    def index_entry(
        self,
        root: Path,
        *,
        fields: Optional[Mapping[str, object]] = None,
        latest_key: str = 'latest_path',
        archive_key: str = 'archive_path',
    ) -> Dict[str, object]:
        """Build one index row with shared publication metadata."""
        normalized_fields = dict(fields or {})
        generated_at = normalized_fields.pop('generated_at', None)
        run_id = str(normalized_fields.pop('run_id', self.run_id))
        return _build_publication_payload(
            {'run_id': run_id},
            generated_at=generated_at,
            static_fields={
                **normalized_fields,
                **self._path_fields(
                    root,
                    latest_key=latest_key,
                    archive_key=archive_key,
                ),
            },
            str_fields=('run_id',),
        )

    def _path_fields(
        self,
        root: Path,
        *,
        latest_key: str = 'latest_path',
        archive_key: str = 'archive_path',
    ) -> Dict[str, str]:
        """Build relative publication path fields for this run."""
        return build_publication_path_fields(
            root,
            latest_path=self.latest_path,
            archive_path=self.archive_path,
            latest_key=latest_key,
            archive_key=archive_key,
        )

    def _publish_payload(
        self,
        *,
        payload: Mapping[str, object],
        index_entry: Mapping[str, object],
    ) -> Dict[str, object]:
        """Publish this run from one in-memory payload."""
        write_json_mapping_publication(
            self.latest_path,
            self.archive_path,
            self.index_path,
            payload,
            index_entry,
        )
        return dict(index_entry)

    def _summary_index_entry(
        self,
        root: Path,
        *,
        payload: Mapping[str, object],
        exit_code: int,
        spec: SummaryIndexSpec,
        fields: Optional[Mapping[str, object]] = None,
    ) -> Dict[str, object]:
        """Build one summary-derived index row for this publication."""
        summary = _summary_mapping(payload)
        entry_fields: Dict[str, object] = dict(fields or {})
        for index_key, payload_key in spec.payload_fields:
            raw = payload.get(payload_key)
            if raw is None:
                continue
            if isinstance(raw, str) and not raw.strip():
                continue
            entry_fields[index_key] = raw
        entry_fields['status'] = str(
            summary.get(spec.summary_status_key)
            or (spec.success_status if int(exit_code) == 0 else spec.failure_status)
        )
        for field in spec.summary_int_fields:
            entry_fields[field] = _safe_int(summary.get(field), default=0)
        entry_fields['exit_code'] = int(exit_code)
        return self.index_entry(root, fields=entry_fields)

    def publish_payload_summary(
        self,
        root: Path,
        *,
        payload: Mapping[str, object],
        exit_code: int,
        spec: SummaryIndexSpec,
        fields: Optional[Mapping[str, object]] = None,
    ) -> Dict[str, object]:
        """Publish one in-memory payload and derive its index row from summary rules."""
        index_entry = self._summary_index_entry(
            root,
            payload=payload,
            exit_code=exit_code,
            spec=spec,
            fields=fields,
        )
        return self._publish_payload(payload=payload, index_entry=index_entry)

    def _publish_archive(
        self,
        *,
        missing_output_message: str,
        build_index_entry: Callable[[Mapping[str, object]], Mapping[str, object]],
    ) -> Dict[str, object]:
        """Publish this run from one already-written archive payload."""
        if not self.archive_path.is_file():
            raise RuntimeError(missing_output_message.format(self.archive_path))
        _, built_index_entry = write_archived_json_mapping_publication(
            self.latest_path,
            self.archive_path,
            self.index_path,
            index_entry_builder=build_index_entry,
        )
        return dict(built_index_entry)

    def publish_archive_summary(
        self,
        root: Path,
        *,
        missing_output_message: str,
        exit_code: int,
        spec: SummaryIndexSpec,
        fields: Optional[Mapping[str, object]] = None,
    ) -> Dict[str, object]:
        """Publish one archived payload and derive its index row from summary rules."""
        return self._publish_archive(
            missing_output_message=missing_output_message,
            build_index_entry=lambda payload: self._summary_index_entry(
                root,
                payload=payload,
                exit_code=exit_code,
                spec=spec,
                fields=fields,
            ),
        )


# ============================================================================
# Private Helpers
# ============================================================================


def _safe_int(raw: object, *, default: int) -> int:
    try:
        return int_value(raw, default=default)
    except (TypeError, ValueError):
        return default


def _build_publication_payload(
    source: Mapping[str, object],
    *,
    generated_at: object = None,
    static_fields: Optional[Mapping[str, object]] = None,
    str_fields: Tuple[str, ...] = (),
) -> Dict[str, object]:
    payload: Dict[str, object] = {
        'generated_at': str(generated_at if generated_at is not None else utc_now())
    }
    source_fields = mapping_or_empty(source)
    for field in str_fields:
        if field in source_fields:
            payload[field] = str(source_fields.pop(field) or '')
    payload.update(source_fields)
    payload.update(mapping_or_empty(static_fields))
    return payload


def _summary_mapping(payload: Mapping[str, object]) -> Dict[str, object]:
    return mapping_or_empty(payload.get('summary'))
