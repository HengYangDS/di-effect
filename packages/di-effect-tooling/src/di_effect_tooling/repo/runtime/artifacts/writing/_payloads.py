"""Private artifact payload writing primitives."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Callable
from typing import Optional
from typing import Union

from di_effect_tooling.repo.runtime.artifacts.loading import resolve_artifact_output_path

# ============================================================================
# Private Helpers
# ============================================================================


def _write_artifact_payload(
    artifact_dir: Optional[Path],
    filename: Union[str, Path],
    payload: object,
    *,
    writer: Callable[..., None],
    **kwargs: object,
) -> Optional[Path]:
    if artifact_dir is None:
        return None
    target = artifact_dir / Path(filename)
    writer(target, payload, **kwargs)
    return target


def _write_path_payload(
    path: Union[str, Path],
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
    output_path: Union[str, Path],
    payload: object,
    *,
    writer: Callable[..., None],
    **kwargs: object,
) -> Path:
    target = resolve_artifact_output_path(root, output_path)
    writer(target, payload, **kwargs)
    return target
