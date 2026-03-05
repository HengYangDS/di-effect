"""SSOT registry for managed autonomy services and lifecycle-governed files."""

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
        'service_id': 'local_scheduler',
        'service_name': 'Local Scheduler',
        'runtime_module': 'scripts.maintenance.run_local_scheduler',
        'manager_module': 'scripts.maintenance.manage_local_scheduler',
        'control_plane_module': 'scripts.maintenance.manage_autonomy_service',
        'startup_module': 'scripts.maintenance.install_local_scheduler_startup',
        'paths': {
            'lock_path': 'var/tools/autonomy/locks/local_scheduler.lock',
            'stop_signal_path': 'var/tools/autonomy/locks/local_scheduler.stop',
            'heartbeat_path': 'var/artifacts/autonomy/heartbeat.json',
            'scheduler_state_path': 'var/artifacts/autonomy/scheduler_state.json',
            'scheduler_report_path': 'var/artifacts/autonomy/scheduler_runs.jsonl',
            'manager_report_path': 'var/artifacts/autonomy/local_scheduler_manager.json',
            'control_plane_report_path': 'var/artifacts/autonomy/autonomy_service_report.json',
            'startup_report_path': 'var/artifacts/autonomy/local_scheduler_startup.json',
        },
        'managed_files': (
            'scripts/maintenance/audit_process_lifecycle.py',
            'scripts/maintenance/manage_local_scheduler.py',
            'scripts/maintenance/run_local_scheduler.py',
            'scripts/maintenance/install_local_scheduler_startup.py',
            'scripts/maintenance/manage_autonomy_service.py',
            'scripts/maintenance/manage_autonomy_runtime.py',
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
