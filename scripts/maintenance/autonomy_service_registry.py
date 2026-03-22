"""SSOT registry for Temporal-first autonomy services and lifecycle-governed files."""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import List
from typing import Sequence

from di_effect_tooling.repo.autonomy_defaults import AUTONOMY_HOST_RUNTIME_RESIDUE_CLEANUP_JSON
from di_effect_tooling.repo.autonomy_defaults import AUTONOMY_RUNTIME_REPORT_JSON
from di_effect_tooling.repo.autonomy_defaults import AUTONOMY_SERVICE_REPORT_JSON
from di_effect_tooling.repo.autonomy_defaults import AUTONOMY_TEMPORAL_DISPATCH_NDJSON
from di_effect_tooling.repo.autonomy_defaults import AUTONOMY_TEMPORAL_RUNTIME_REPORT_JSON
from di_effect_tooling.repo.autonomy_defaults import AUTONOMY_TEMPORAL_SCHEDULES_REPORT_JSON

# ============================================================================
# Types and Constants
# ============================================================================

_SERVICES: Sequence[Dict[str, object]] = (
    {
        'service_id': 'temporal_scheduler',
        'service_name': 'Temporal Scheduler',
        'schedule_manager_module': 'scripts.maintenance.manage_temporal_schedules',
        'runtime_control_module': 'scripts.maintenance.manage_autonomy_runtime',
        'temporal_runtime_module': 'scripts.maintenance.manage_temporal_runtime',
        'control_plane_module': 'scripts.maintenance.manage_autonomy_service',
        'paths': {
            'schedule_report_path': AUTONOMY_TEMPORAL_SCHEDULES_REPORT_JSON,
            'runtime_report_path': AUTONOMY_RUNTIME_REPORT_JSON,
            'runtime_state_path': 'var/tools/autonomy/runtime/runtime_state.json',
            'temporal_runtime_report_path': AUTONOMY_TEMPORAL_RUNTIME_REPORT_JSON,
            'temporal_dispatch_path': AUTONOMY_TEMPORAL_DISPATCH_NDJSON,
            'control_plane_report_path': AUTONOMY_SERVICE_REPORT_JSON,
            'host_residue_report_path': AUTONOMY_HOST_RUNTIME_RESIDUE_CLEANUP_JSON,
        },
        'managed_files': (
            'scripts/maintenance/audit_process_lifecycle.py',
            'scripts/maintenance/manage_temporal_schedules.py',
            'scripts/maintenance/manage_temporal_runtime.py',
            'scripts/maintenance/manage_autonomy_service.py',
            'scripts/maintenance/manage_autonomy_runtime.py',
            'scripts/maintenance/cleanup_host_runtime_residue.py',
            'scripts/maintenance/process_lifecycle.py',
            'scripts/ops/cleanup_mcp_memory_processes.py',
        ),
    },
)

MANAGED_PROCESS_LIFECYCLE_ALLOWLIST = frozenset(
    path
    for service in _SERVICES
    for path in service.get('managed_files', ())
    if isinstance(path, str) and path
)

# ============================================================================
# Helpers
# ============================================================================


def _list_services() -> List[Dict[str, object]]:
    """Return copy-safe autonomy service registry records."""
    out: List[Dict[str, object]] = []
    for item in _SERVICES:
        row = dict(item)
        paths = item.get('paths')
        row['paths'] = dict(paths) if isinstance(paths, dict) else {}
        managed_files = item.get('managed_files')
        row['managed_files'] = list(managed_files) if isinstance(managed_files, tuple) else []
        out.append(row)
    return out


list_services = _list_services
