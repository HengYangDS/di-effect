"""Script registry helpers for the quant daily factor example."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import Mapping

from di_effect_data.script_registry import ScriptArtifact
from di_effect_data.script_registry import ScriptRegistry
from di_effect_data.script_registry import compute_hash_path

from examples.quant_scenarios._daily_factor_pipeline.constants import DOS_PATH
from examples.quant_scenarios._daily_factor_pipeline.constants import SQL_PATH
from examples.quant_scenarios._daily_factor_pipeline.constants import TABLE_NAME

# ============================================================================
# Helpers
# ============================================================================


def _register_scripts(base_dir: Path) -> Dict[str, object]:
    """Register scripts."""
    registry = ScriptRegistry()
    sql_artifact = ScriptArtifact(
        script_id='a_share_daily_snapshot_sql',
        path=str(SQL_PATH),
        hash=compute_hash_path(str(SQL_PATH)),
        owner='quant-research',
        reads=(TABLE_NAME,),
        writes=('daily_snapshot',),
        tags=('researcher', 'sql'),
    )
    dos_artifact = ScriptArtifact(
        script_id='quant_factor_daily',
        path=str(DOS_PATH),
        hash=compute_hash_path(str(DOS_PATH)),
        owner='quant-research',
        reads=('a_share_daily_zipper',),
        writes=('a_share_factor_daily',),
        tags=('researcher', 'dos'),
    )
    registry.register(sql_artifact)
    registry.register(dos_artifact)
    registry_path = base_dir / 'script_registry.json'
    registry.save_json(str(registry_path))
    return {
        'registry_path': str(registry_path),
        'scripts': [sql_artifact.to_dict(), dos_artifact.to_dict()],
    }


def _resolve_dos_script_path(script_registry_info: Mapping[str, object]) -> Path:
    dos_script_path = DOS_PATH
    for script in script_registry_info.get('scripts', []):
        if script.get('script.id') == 'quant_factor_daily':
            path_value = script.get('script.path')
            if path_value:
                dos_script_path = Path(str(path_value))
            break
    return dos_script_path
