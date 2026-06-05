"""Native hot-path matrix evidence records.

Responsibility: define representative matrix shapes and bounded benchmark observations.
Usage: import from terminal hot-path proof-pack row producers and validation tests.
Boundary: value construction only; no benchmark execution, provider IO, or mutation.
"""

# ============================================================================
# Imports
# ============================================================================

from attrs import field
from attrs import frozen

from di_effect_contracts.repo.proofs.hot_path.shared.constants import (
    HOT_PATH_BENCHMARK_SCHEMA_VERSION,
)
from di_effect_contracts.repo.proofs.hot_path.shared.constants import HOT_PATH_SHAPE_SCHEMA_VERSION
from di_effect_contracts.repo.proofs.hot_path.shared.normalization import normalize_hot_path_shape
from di_effect_contracts.repo.proofs.hot_path.shared.normalization import normalize_hot_path_text

# ============================================================================
# Public API
# ============================================================================


@frozen
class HotPathRepresentativeShape:
    """One representative hot-path matrix shape from proof evidence."""

    shape_id: str
    shape: tuple[int, ...] = field(converter=normalize_hot_path_shape)
    dtype: str
    readers: int
    reps_per_reader: int
    source_ref: str = ''

    def __attrs_post_init__(self) -> None:
        """Normalize representative-shape scalar fields."""
        object.__setattr__(self, 'shape_id', normalize_hot_path_text(self.shape_id))
        object.__setattr__(self, 'dtype', normalize_hot_path_text(self.dtype))
        object.__setattr__(self, 'source_ref', normalize_hot_path_text(self.source_ref))

    def to_dict(self) -> dict[str, object]:
        """Return a JSON-friendly representative-shape projection."""
        return {
            'schema_version': HOT_PATH_SHAPE_SCHEMA_VERSION,
            'shape_id': self.shape_id,
            'shape': list(self.shape),
            'dtype': self.dtype,
            'readers': self.readers,
            'reps_per_reader': self.reps_per_reader,
            'source_ref': self.source_ref,
        }


@frozen
class HotPathBenchmarkObservation:
    """One bounded benchmark observation for a carrier and access pattern."""

    benchmark_id: str
    shape_id: str
    carrier_id: str
    access_pattern: str
    logical_read_mb_per_wall_s: float
    logical_read_mb: float = 0.0
    wall_seconds: float = 0.0
    source_ref: str = ''
    interpretation: str = ''

    def __attrs_post_init__(self) -> None:
        """Normalize benchmark-observation scalar fields."""
        object.__setattr__(self, 'benchmark_id', normalize_hot_path_text(self.benchmark_id))
        object.__setattr__(self, 'shape_id', normalize_hot_path_text(self.shape_id))
        object.__setattr__(self, 'carrier_id', normalize_hot_path_text(self.carrier_id))
        object.__setattr__(self, 'access_pattern', normalize_hot_path_text(self.access_pattern))
        object.__setattr__(self, 'source_ref', normalize_hot_path_text(self.source_ref))
        object.__setattr__(self, 'interpretation', normalize_hot_path_text(self.interpretation))

    def to_dict(self) -> dict[str, object]:
        """Return a JSON-friendly benchmark-observation projection."""
        return {
            'schema_version': HOT_PATH_BENCHMARK_SCHEMA_VERSION,
            'benchmark_id': self.benchmark_id,
            'shape_id': self.shape_id,
            'carrier_id': self.carrier_id,
            'access_pattern': self.access_pattern,
            'logical_read_mb_per_wall_s': self.logical_read_mb_per_wall_s,
            'logical_read_mb': self.logical_read_mb,
            'wall_seconds': self.wall_seconds,
            'source_ref': self.source_ref,
            'interpretation': self.interpretation,
        }


def build_hot_path_representative_shape(
    *,
    shape_id: str,
    shape: object,
    dtype: str,
    readers: int,
    reps_per_reader: int,
    source_ref: str = '',
) -> HotPathRepresentativeShape:
    """Build one normalized hot-path representative shape."""
    return HotPathRepresentativeShape(
        shape_id=shape_id,
        shape=shape,
        dtype=dtype,
        readers=readers,
        reps_per_reader=reps_per_reader,
        source_ref=source_ref,
    )


def build_hot_path_benchmark_observation(
    *,
    benchmark_id: str,
    shape_id: str,
    carrier_id: str,
    access_pattern: str,
    logical_read_mb_per_wall_s: float,
    logical_read_mb: float = 0.0,
    wall_seconds: float = 0.0,
    source_ref: str = '',
    interpretation: str = '',
) -> HotPathBenchmarkObservation:
    """Build one normalized hot-path benchmark observation."""
    return HotPathBenchmarkObservation(
        benchmark_id=benchmark_id,
        shape_id=shape_id,
        carrier_id=carrier_id,
        access_pattern=access_pattern,
        logical_read_mb_per_wall_s=logical_read_mb_per_wall_s,
        logical_read_mb=logical_read_mb,
        wall_seconds=wall_seconds,
        source_ref=source_ref,
        interpretation=interpretation,
    )
