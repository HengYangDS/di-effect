"""Private artifact payload writing primitives."""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Callable
from pathlib import Path

from di_effect_tooling.repo.runtime.artifacts.loading import resolve_artifact_output_path

# ============================================================================
# Private Helpers
# ============================================================================


def _write_artifact_payload(
    artifact_dir: Path | None,
    filename: str | Path,
    payload: object,
    *,
    writer: Callable[..., None],
    **kwargs: object,
) -> Path | None:
    if artifact_dir is None:
        return None
    target = artifact_dir / Path(filename)
    writer(target, payload, **kwargs)
    return target


def _write_path_payload(
    path: str | Path,
    payload: object,
    *,
    writer: Callable[..., None],
    **kwargs: object,
) -> Path:
    target = Path(path).resolve()
    writer(target, payload, **kwargs)
    return target


def _write_output_payload(
    root: Path,
    output_path: str | Path,
    payload: object,
    *,
    writer: Callable[..., None],
    **kwargs: object,
) -> Path:
    target = resolve_artifact_output_path(root, output_path)
    writer(target, payload, **kwargs)
    return target
