"""Code artifact helpers for the quant daily factor example."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import Mapping

from di_effect_data.artifacts.code.hashing import compute_hash_path
from di_effect_data.artifacts.code.model import CodeArtifact
from di_effect_data.artifacts.code.registry import CodeArtifactRegistry
from di_effect_stdlib.resources.resolver import resolve_resource_path
from examples.quant_scenarios._daily_factor_pipeline.constants import DOS_RESOURCE_URI
from examples.quant_scenarios._daily_factor_pipeline.constants import SQL_RESOURCE_URI
from examples.quant_scenarios._daily_factor_pipeline.constants import TABLE_NAME

# ============================================================================
# Private Helpers
# ============================================================================


def _register_code_artifacts(base_dir: Path) -> Dict[str, object]:
    """Register code artifacts."""
    registry = CodeArtifactRegistry()
    sql_path = resolve_resource_path(str(SQL_RESOURCE_URI), resource_type='sql')
    dos_path = resolve_resource_path(str(DOS_RESOURCE_URI), resource_type='ddb')
    sql_artifact = CodeArtifact(
        artifact_id='a_share_daily_snapshot_sql',
        path=str(sql_path),
        hash=compute_hash_path(str(sql_path)),
        owner='quant-research',
        reads=(TABLE_NAME,),
        writes=('daily_snapshot',),
        tags=('researcher', 'sql'),
    )
    dos_artifact = CodeArtifact(
        artifact_id='quant_factor_daily',
        path=str(dos_path),
        hash=compute_hash_path(str(dos_path)),
        owner='quant-research',
        reads=('a_share_daily_zipper',),
        writes=('a_share_factor_daily',),
        tags=('researcher', 'dos'),
    )
    registry.register(sql_artifact)
    registry.register(dos_artifact)
    artifacts_path = base_dir / 'code_artifacts.json'
    registry.save_json(str(artifacts_path))
    return {
        'artifacts_path': str(artifacts_path),
        'artifacts': [sql_artifact.to_dict(), dos_artifact.to_dict()],
    }


def _resolve_dos_code_artifact_path(code_artifacts_info: Mapping[str, object]) -> Path:
    """Resolve dos code artifact path."""
    dos_code_artifact_path = resolve_resource_path(str(DOS_RESOURCE_URI), resource_type='ddb')
    for artifact in code_artifacts_info.get('artifacts', []):
        if not isinstance(artifact, Mapping):
            continue
        if artifact.get('code.id') == 'quant_factor_daily':
            path_value = artifact.get('code.path')
            if path_value:
                dos_code_artifact_path = resolve_resource_path(
                    str(path_value),
                    resource_type='ddb',
                )
            break
    return Path(dos_code_artifact_path)
