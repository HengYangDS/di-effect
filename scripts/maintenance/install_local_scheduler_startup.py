"""Install/check/remove local scheduler startup registration across platforms."""

# ============================================================================
# Imports
# ============================================================================

import json
import os
import shlex
import shutil
import sys
from datetime import datetime
from datetime import timezone
from pathlib import Path
from types import SimpleNamespace
from typing import Dict
from typing import List
from typing import Optional
from typing import Sequence
from xml.sax.saxutils import escape as xml_escape

from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import apply_cli_options
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.process.commands import run_command
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
SUPPORTED_PLATFORMS = {'windows', 'linux', 'macos'}
SUPPORTED_MODES = {'plan', 'check', 'apply', 'remove'}

_DEFAULTS = SimpleNamespace(
    apply=False,
    check=False,
    remove=False,
    platform='auto',
    scheduler_module='scripts.maintenance.run_local_scheduler',
    scheduler_args='--profile daily --cycle-phase full --verify-mode fast',
    python_executable=sys.executable,
    windows_task_name='di-effect-local-scheduler',
    windows_wrapper_path='var/tools/autonomy/startup/run_local_scheduler.cmd',
    windows_stdout_log='var/tools/autonomy/logs/scheduler.stdout.log',
    windows_stderr_log='var/tools/autonomy/logs/scheduler.stderr.log',
    systemd_unit_path='~/.config/systemd/user/di-effect-local-scheduler.service',
    launchd_plist_path='~/Library/LaunchAgents/com.di_effect.local_scheduler.plist',
    launchd_label='com.di_effect.local_scheduler',
    report_path='var/artifacts/autonomy/local_scheduler_startup.json',
)

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Install/check/remove startup registration for run_local_scheduler.',
    add_completion=False,
)


@app.command()
def run(  # noqa: PLR0913
    ctx: typer.Context,
    apply: bool = typer.Option(
        _DEFAULTS.apply,
        '--apply',
        help='Apply startup registration on target platform.',
    ),
    check: bool = typer.Option(
        _DEFAULTS.check,
        '--check',
        help='Check startup registration on target platform.',
    ),
    remove: bool = typer.Option(
        _DEFAULTS.remove,
        '--remove',
        help='Remove startup registration on target platform.',
    ),
    platform: str = typer.Option(
        _DEFAULTS.platform,
        '--platform',
        help='Target platform: auto, windows, linux, or macos.',
    ),
    scheduler_module: str = typer.Option(
        _DEFAULTS.scheduler_module,
        '--scheduler-module',
        help='Scheduler module path executed at startup.',
    ),
    scheduler_args: str = typer.Option(
        _DEFAULTS.scheduler_args,
        '--scheduler-args',
        help='Arguments forwarded to the scheduler module.',
    ),
    python_executable: str = typer.Option(
        _DEFAULTS.python_executable,
        '--python-executable',
        help='Python executable used in startup command.',
    ),
    windows_task_name: str = typer.Option(
        _DEFAULTS.windows_task_name,
        '--windows-task-name',
        help='Windows Task Scheduler task name.',
    ),
    windows_wrapper_path: str = typer.Option(
        _DEFAULTS.windows_wrapper_path,
        '--windows-wrapper-path',
        help='Repo-relative .cmd wrapper path for Windows startup.',
    ),
    windows_stdout_log: str = typer.Option(
        _DEFAULTS.windows_stdout_log,
        '--windows-stdout-log',
        help='Repo-relative stdout log path for Windows startup wrapper.',
    ),
    windows_stderr_log: str = typer.Option(
        _DEFAULTS.windows_stderr_log,
        '--windows-stderr-log',
        help='Repo-relative stderr log path for Windows startup wrapper.',
    ),
    systemd_unit_path: str = typer.Option(
        _DEFAULTS.systemd_unit_path,
        '--systemd-unit-path',
        help='systemd user service file path.',
    ),
    launchd_plist_path: str = typer.Option(
        _DEFAULTS.launchd_plist_path,
        '--launchd-plist-path',
        help='launchd plist file path.',
    ),
    launchd_label: str = typer.Option(
        _DEFAULTS.launchd_label,
        '--launchd-label',
        help='launchd service label.',
    ),
    report_path: str = typer.Option(
        _DEFAULTS.report_path,
        '--report-path',
        help='Report JSON path (repo-relative).',
    ),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run startup registration management."""
    args = SimpleNamespace(
        apply=apply,
        check=check,
        remove=remove,
        platform=platform,
        scheduler_module=scheduler_module,
        scheduler_args=scheduler_args,
        python_executable=python_executable,
        windows_task_name=windows_task_name,
        windows_wrapper_path=windows_wrapper_path,
        windows_stdout_log=windows_stdout_log,
        windows_stderr_log=windows_stderr_log,
        systemd_unit_path=systemd_unit_path,
        launchd_plist_path=launchd_plist_path,
        launchd_label=launchd_label,
        report_path=report_path,
    )
    apply_cli_options(
        ctx,
        args,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    return _run(args)


# ============================================================================
# Helpers
# ============================================================================


def _run(args: SimpleNamespace) -> int:
    """Execute startup registration workflow."""
    mode = _resolve_mode(args)
    root = repo_root()
    scheduler_argv = _build_scheduler_argv(
        python_executable=args.python_executable,
        scheduler_module=str(args.scheduler_module),
        scheduler_args=str(args.scheduler_args),
    )
    if mode == 'apply':
        report_path = _resolve_repo_path(root, str(args.report_path))
        records = [
            {
                'action': 'startup_apply_blocked',
                'reason': 'host_startup_registration_forbidden_docker_only_policy',
                'exit_code': 1,
            }
        ]
        report = _build_report(
            mode=mode,
            current_platform=_detect_platform(),
            target_platform=_detect_platform(),
            scheduler_argv=scheduler_argv,
            records=records,
        )
        _write_json(report_path, report)
        emit_line(
            'Startup registration apply is forbidden by Docker FIRST policy. report={0}'.format(
                report_path
            )
        )
        return 1

    current_platform = _detect_platform()
    target_platform = _resolve_target_platform(args.platform, current=current_platform)
    if mode in {'apply', 'check', 'remove'} and target_platform != current_platform:
        emit_line(
            'Refusing cross-platform execution: current={0}, target={1}, mode={2}'.format(
                current_platform,
                target_platform,
                mode,
            )
        )
        return 2

    if target_platform == 'windows':
        records = _run_windows(mode=mode, root=root, args=args, scheduler_argv=scheduler_argv)
    elif target_platform == 'linux':
        records = _run_linux(mode=mode, root=root, args=args, scheduler_argv=scheduler_argv)
    else:
        records = _run_macos(mode=mode, root=root, args=args, scheduler_argv=scheduler_argv)

    report = _build_report(
        mode=mode,
        current_platform=current_platform,
        target_platform=target_platform,
        scheduler_argv=scheduler_argv,
        records=records,
    )
    report_path = _resolve_repo_path(root, str(args.report_path))
    _write_json(report_path, report)
    failures = [row for row in records if int(row.get('exit_code', 0)) != 0]
    emit_line(
        'Startup registration {0} for {1}: records={2} failures={3} report={4}'.format(
            mode,
            target_platform,
            len(records),
            len(failures),
            report_path,
        )
    )
    return 1 if failures else 0


def _resolve_mode(args: SimpleNamespace) -> str:
    """Resolve mode from mutually-exclusive flags."""
    selected = [
        name
        for name, enabled in (
            ('check', bool(args.check)),
            ('apply', bool(args.apply)),
            ('remove', bool(args.remove)),
        )
        if enabled
    ]
    if len(selected) > 1:
        raise typer.BadParameter('Only one of --check, --apply, --remove may be set.')
    if not selected:
        return 'plan'
    mode = selected[0]
    if mode not in SUPPORTED_MODES:
        message = 'Unsupported mode: {0}'.format(mode)
        raise typer.BadParameter(message)
    return mode


def _detect_platform() -> str:
    """Detect current host platform family."""
    if os.name == 'nt':
        return 'windows'
    if sys.platform == 'darwin':
        return 'macos'
    return 'linux'


def _resolve_target_platform(raw: str, *, current: str) -> str:
    """Resolve requested target platform token."""
    token = str(raw).strip().lower()
    if not token or token == 'auto':
        return current
    if token not in SUPPORTED_PLATFORMS:
        raise typer.BadParameter('platform must be one of: auto, windows, linux, macos')
    return token


def _build_scheduler_argv(
    *, python_executable: str, scheduler_module: str, scheduler_args: str
) -> List[str]:
    """Build argv for scheduler startup command."""
    argv = [
        str(Path(str(python_executable).strip() or sys.executable).expanduser()),
        '-m',
        scheduler_module.strip(),
    ]
    argv.extend(_split_cli_args(scheduler_args))
    return argv


def _split_cli_args(raw: str) -> List[str]:
    """Split CLI argument string into argv tokens."""
    text = str(raw).strip()
    if not text:
        return []
    return shlex.split(text, posix=(os.name != 'nt'))


def _run_windows(
    *,
    mode: str,
    root: Path,
    args: SimpleNamespace,
    scheduler_argv: Sequence[str],
) -> List[Dict[str, object]]:
    """Run Windows startup registration flow."""
    wrapper_path = _resolve_repo_path(root, str(args.windows_wrapper_path))
    stdout_log = _resolve_repo_path(root, str(args.windows_stdout_log))
    stderr_log = _resolve_repo_path(root, str(args.windows_stderr_log))
    task_name = str(args.windows_task_name).strip()
    if not task_name:
        raise typer.BadParameter('windows-task-name must not be empty.')

    records: List[Dict[str, object]] = []
    if mode == 'plan':
        records.append(
            {
                'action': 'plan_windows_startup',
                'task_name': task_name,
                'wrapper_path': str(wrapper_path),
                'command': _windows_create_command(task_name=task_name, wrapper_path=wrapper_path),
                'exit_code': 0,
            }
        )
        return records

    if mode == 'check':
        query = _exec_command(['schtasks', '/Query', '/TN', task_name], cwd=root)
        query['action'] = 'windows_check_task'
        query['task_name'] = task_name
        query['wrapper_exists'] = wrapper_path.exists()
        records.append(query)
        return records

    if mode == 'remove':
        delete_result = _exec_command(['schtasks', '/Delete', '/TN', task_name, '/F'], cwd=root)
        delete_result['action'] = 'windows_remove_task'
        delete_result['task_name'] = task_name
        records.append(delete_result)
        if wrapper_path.exists():
            wrapper_path.unlink()
            records.append(
                {
                    'action': 'windows_remove_wrapper',
                    'path': str(wrapper_path),
                    'exit_code': 0,
                }
            )
        return records

    wrapper_path.parent.mkdir(parents=True, exist_ok=True)
    stdout_log.parent.mkdir(parents=True, exist_ok=True)
    stderr_log.parent.mkdir(parents=True, exist_ok=True)
    wrapper_payload = _build_windows_wrapper_payload(
        root=root,
        scheduler_argv=scheduler_argv,
        stdout_log=stdout_log,
        stderr_log=stderr_log,
    )
    wrapper_path.write_text(wrapper_payload, encoding='utf-8', newline='\n')
    records.append(
        {
            'action': 'windows_write_wrapper',
            'path': str(wrapper_path),
            'exit_code': 0,
        }
    )
    create_result = _exec_command(
        _windows_create_command(task_name=task_name, wrapper_path=wrapper_path),
        cwd=root,
    )
    create_result['action'] = 'windows_create_task'
    create_result['task_name'] = task_name
    records.append(create_result)
    return records


def _windows_create_command(*, task_name: str, wrapper_path: Path) -> List[str]:
    """Build schtasks create command for startup wrapper."""
    return [
        'schtasks',
        '/Create',
        '/TN',
        task_name,
        '/SC',
        'ONLOGON',
        '/TR',
        str(wrapper_path),
        '/F',
    ]


def _build_windows_wrapper_payload(
    *,
    root: Path,
    scheduler_argv: Sequence[str],
    stdout_log: Path,
    stderr_log: Path,
) -> str:
    """Render Windows .cmd wrapper content."""
    command = ' '.join(_quote_windows_token(token) for token in scheduler_argv)
    return '\n'.join(
        [
            '@echo off',
            'cd /d {0}'.format(_quote_windows_token(str(root))),
            '{0} 1>>{1} 2>>{2}'.format(
                command,
                _quote_windows_token(str(stdout_log)),
                _quote_windows_token(str(stderr_log)),
            ),
            '',
        ]
    )


def _quote_windows_token(token: str) -> str:
    """Quote one token for safe Windows command invocation."""
    text = str(token)
    if not text:
        return '""'
    if any(ch.isspace() for ch in text) or '"' in text:
        escaped = text.replace('"', '""')
        return '"{0}"'.format(escaped)
    return text


def _run_linux(
    *,
    mode: str,
    root: Path,
    args: SimpleNamespace,
    scheduler_argv: Sequence[str],
) -> List[Dict[str, object]]:
    """Run Linux systemd user startup registration flow."""
    unit_path = _resolve_host_path(str(args.systemd_unit_path), root=root)
    unit_name = unit_path.name
    records: List[Dict[str, object]] = []
    systemctl_available = _command_available('systemctl')
    containerized = _running_in_docker_gate()
    if mode != 'plan' and not systemctl_available:
        records.append(
            {
                'action': 'linux_systemctl_unavailable',
                'mode': mode,
                'unit_name': unit_name,
                'containerized': containerized,
                'not_applicable': containerized,
                'reason': 'systemctl_not_found',
                'exit_code': 0 if containerized else 1,
            }
        )
        return records
    if mode == 'plan':
        records.append(
            {
                'action': 'plan_systemd_startup',
                'unit_path': str(unit_path),
                'unit_name': unit_name,
                'commands': [
                    ['systemctl', '--user', 'daemon-reload'],
                    ['systemctl', '--user', 'enable', '--now', unit_name],
                ],
                'exit_code': 0,
            }
        )
        return records
    if mode == 'check':
        records.append(
            {
                'action': 'linux_check_unit_file',
                'unit_path': str(unit_path),
                'exists': unit_path.exists(),
                'exit_code': 0 if unit_path.exists() else 1,
            }
        )
        enabled = _exec_command(['systemctl', '--user', 'is-enabled', unit_name], cwd=root)
        enabled['action'] = 'linux_check_unit_enabled'
        enabled['unit_name'] = unit_name
        records.append(enabled)
        return records
    if mode == 'remove':
        disable = _exec_command(
            ['systemctl', '--user', 'disable', '--now', unit_name],
            cwd=root,
        )
        disable['action'] = 'linux_disable_unit'
        disable['unit_name'] = unit_name
        records.append(disable)
        if unit_path.exists():
            unit_path.unlink()
            records.append(
                {
                    'action': 'linux_remove_unit_file',
                    'unit_path': str(unit_path),
                    'exit_code': 0,
                }
            )
        reload_result = _exec_command(['systemctl', '--user', 'daemon-reload'], cwd=root)
        reload_result['action'] = 'linux_daemon_reload'
        records.append(reload_result)
        return records

    unit_payload = _build_systemd_unit_payload(root=root, scheduler_argv=scheduler_argv)
    unit_path.parent.mkdir(parents=True, exist_ok=True)
    unit_path.write_text(unit_payload, encoding='utf-8', newline='\n')
    records.append(
        {
            'action': 'linux_write_unit_file',
            'unit_path': str(unit_path),
            'exit_code': 0,
        }
    )
    reload_result = _exec_command(['systemctl', '--user', 'daemon-reload'], cwd=root)
    reload_result['action'] = 'linux_daemon_reload'
    records.append(reload_result)
    enable_result = _exec_command(['systemctl', '--user', 'enable', '--now', unit_name], cwd=root)
    enable_result['action'] = 'linux_enable_unit'
    enable_result['unit_name'] = unit_name
    records.append(enable_result)
    return records


def _build_systemd_unit_payload(*, root: Path, scheduler_argv: Sequence[str]) -> str:
    """Render systemd user unit payload."""
    exec_start = ' '.join(shlex.quote(str(token)) for token in scheduler_argv)
    return '\n'.join(
        [
            '[Unit]',
            'Description=di-effect local autonomy scheduler',
            'After=network-online.target',
            '',
            '[Service]',
            'Type=simple',
            'WorkingDirectory={0}'.format(str(root)),
            'ExecStart={0}'.format(exec_start),
            'Restart=always',
            'RestartSec=15',
            '',
            '[Install]',
            'WantedBy=default.target',
            '',
        ]
    )


def _run_macos(
    *,
    mode: str,
    root: Path,
    args: SimpleNamespace,
    scheduler_argv: Sequence[str],
) -> List[Dict[str, object]]:
    """Run macOS launchd startup registration flow."""
    plist_path = _resolve_host_path(str(args.launchd_plist_path), root=root)
    label = str(args.launchd_label).strip()
    if not label:
        raise typer.BadParameter('launchd-label must not be empty.')
    records: List[Dict[str, object]] = []
    if mode == 'plan':
        records.append(
            {
                'action': 'plan_launchd_startup',
                'plist_path': str(plist_path),
                'label': label,
                'commands': [
                    ['launchctl', 'unload', str(plist_path)],
                    ['launchctl', 'load', '-w', str(plist_path)],
                ],
                'exit_code': 0,
            }
        )
        return records
    if mode == 'check':
        records.append(
            {
                'action': 'macos_check_plist_file',
                'plist_path': str(plist_path),
                'exists': plist_path.exists(),
                'exit_code': 0 if plist_path.exists() else 1,
            }
        )
        launchctl_result = _exec_command(['launchctl', 'list', label], cwd=root)
        launchctl_result['action'] = 'macos_check_launchctl'
        launchctl_result['label'] = label
        records.append(launchctl_result)
        return records
    if mode == 'remove':
        unload_result = _exec_command(['launchctl', 'unload', str(plist_path)], cwd=root)
        unload_result['action'] = 'macos_unload_launchd'
        unload_result['label'] = label
        records.append(unload_result)
        if plist_path.exists():
            plist_path.unlink()
            records.append(
                {
                    'action': 'macos_remove_plist_file',
                    'plist_path': str(plist_path),
                    'exit_code': 0,
                }
            )
        return records

    plist_payload = _build_launchd_plist_payload(label=label, scheduler_argv=scheduler_argv)
    plist_path.parent.mkdir(parents=True, exist_ok=True)
    plist_path.write_text(plist_payload, encoding='utf-8', newline='\n')
    records.append(
        {
            'action': 'macos_write_plist_file',
            'plist_path': str(plist_path),
            'exit_code': 0,
        }
    )
    unload_result = _exec_command(['launchctl', 'unload', str(plist_path)], cwd=root)
    unload_result['action'] = 'macos_unload_launchd'
    unload_result['label'] = label
    records.append(unload_result)
    load_result = _exec_command(['launchctl', 'load', '-w', str(plist_path)], cwd=root)
    load_result['action'] = 'macos_load_launchd'
    load_result['label'] = label
    records.append(load_result)
    return records


def _build_launchd_plist_payload(*, label: str, scheduler_argv: Sequence[str]) -> str:
    """Render launchd plist payload."""
    args_xml = '\n'.join(
        '    <string>{0}</string>'.format(xml_escape(str(item))) for item in scheduler_argv
    )
    return '\n'.join(
        [
            '<?xml version="1.0" encoding="UTF-8"?>',
            '<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN"'
            ' "http://www.apple.com/DTDs/PropertyList-1.0.dtd">',
            '<plist version="1.0">',
            '<dict>',
            '  <key>Label</key>',
            '  <string>{0}</string>'.format(xml_escape(label)),
            '  <key>ProgramArguments</key>',
            '  <array>',
            args_xml,
            '  </array>',
            '  <key>RunAtLoad</key>',
            '  <true/>',
            '  <key>KeepAlive</key>',
            '  <true/>',
            '</dict>',
            '</plist>',
            '',
        ]
    )


def _resolve_repo_path(root: Path, raw: str) -> Path:
    """Resolve repo-relative path."""
    path = Path(str(raw).strip())
    if path.is_absolute():
        return path
    return root / path


def _resolve_host_path(raw: str, *, root: Path) -> Path:
    """Resolve host path from raw string, allowing ~ and repo-relative forms."""
    path = Path(str(raw).strip()).expanduser()
    if path.is_absolute():
        return path
    return root / path


def _exec_command(command: Sequence[str], *, cwd: Path) -> Dict[str, object]:
    """Run one command and normalize result payload."""
    try:
        result = run_command(command, cwd=cwd, capture_output=True)
    except OSError as exc:
        return {
            'command': list(command),
            'exit_code': 1,
            'stdout': '',
            'stderr': str(exc),
        }
    return {
        'command': list(command),
        'exit_code': int(result.returncode),
        'stdout': str(result.stdout or '').strip(),
        'stderr': str(result.stderr or '').strip(),
    }


def _command_available(command_name: str) -> bool:
    """Return True when one command is available on PATH."""
    return bool(shutil.which(str(command_name).strip()))


def _running_in_docker_gate() -> bool:
    """Return True when running inside Docker gate/runtime container."""
    marker = str(os.environ.get('DI_EFFECT_IN_DOCKER_GATE') or '').strip().lower()
    if marker in {'1', 'true', 'yes', 'y', 'on'}:
        return True
    return Path('/.dockerenv').exists()


def _build_report(
    *,
    mode: str,
    current_platform: str,
    target_platform: str,
    scheduler_argv: Sequence[str],
    records: Sequence[Dict[str, object]],
) -> Dict[str, object]:
    """Build report payload."""
    failures = [row for row in records if int(row.get('exit_code', 0)) != 0]
    return {
        'generated_at': _utc_now(),
        'mode': mode,
        'current_platform': current_platform,
        'target_platform': target_platform,
        'scheduler_argv': list(scheduler_argv),
        'records_total': len(records),
        'records_failed': len(failures),
        'ok': len(failures) == 0,
        'records': list(records),
    }


def _write_json(path: Path, payload: Dict[str, object]) -> None:
    """Write report payload to JSON."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=True) + '\n', encoding='utf-8')


def _utc_now() -> str:
    """Return UTC timestamp."""
    return datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
