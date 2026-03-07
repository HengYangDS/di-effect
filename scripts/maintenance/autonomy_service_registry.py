"""SSOT registry for Temporal-first autonomy services and lifecycle-governed files."""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import List
from typing import Sequence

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
            'schedule_report_path': 'var/artifacts/autonomy/temporal_schedules_report.json',
            'runtime_report_path': 'var/artifacts/autonomy/autonomy_runtime_report.json',
            'runtime_state_path': 'var/tools/autonomy/runtime/runtime_state.json',
            'temporal_runtime_report_path': 'var/artifacts/autonomy/temporal_runtime_report.json',
            'temporal_dispatch_path': 'var/artifacts/autonomy/temporal_dispatch.jsonl',
            'control_plane_report_path': 'var/artifacts/autonomy/autonomy_service_report.json',
            'host_residue_report_path': 'var/artifacts/autonomy/host_runtime_residue_cleanup.json',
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


def list_services() -> List[Dict[str, object]]:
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


# Backward-compatible alias for legacy imports.
_list_services = list_services
