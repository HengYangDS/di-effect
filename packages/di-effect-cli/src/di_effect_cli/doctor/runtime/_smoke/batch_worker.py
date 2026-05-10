"""CLI smoke batch worker.

Responsibility: Probe public command-plane help/version surfaces in one Python process.
Usage: Invoked by the CLI smoke execution parent via ``python -m``.
Boundary: Worker-local command execution only; cache policy and result reporting stay in the parent.
"""

# ============================================================================
# Imports
# ============================================================================

import os
import shlex
import sys
import time
from contextlib import redirect_stderr
from contextlib import redirect_stdout
from io import BytesIO
from io import StringIO
from pathlib import Path
from typing import Any
from typing import Dict
from typing import List
from typing import Mapping
from typing import Optional
from typing import Sequence
from typing import Tuple
from typing import cast

from di_effect_cli.doctor.runtime.app import build_app
from di_effect_stdlib.config.loaders.formats.json.load import load_json_mapping
from di_effect_stdlib.config.loaders.formats.json.write import write_json_document
from di_effect_tooling.cli.runtime_support.entrypoint import run_typer_app
from di_effect_tooling.repo.runtime.checks.cli.smoke.version import should_check_version
from di_effect_tooling.repo.runtime.command_plane_registry.model.constants import (
    COMMAND_PLANE_PUBLIC_ENTRYPOINT,
)

# ============================================================================
# Types and Constants
# ============================================================================

Failure = Tuple[str, str, str]
Timing = Dict[str, object]
TEXT_ERRORS = 'replace'

# ============================================================================
# Public API
# ============================================================================


def main(argv: Optional[Sequence[str]] = None) -> int:
    """Run the batch worker command."""
    input_path, output_path = _worker_paths(sys.argv[1:] if argv is None else argv)
    payload = load_json_mapping(input_path, encoding='utf-8')
    root = Path(str(payload.get('root') or '.')).resolve()
    raw_entries = payload.get('entries')
    if not isinstance(raw_entries, list):
        raise SystemExit('CLI smoke batch payload missing entries.')
    response = run_batch(
        cast(Sequence[Mapping[str, object]], raw_entries),
        root=root,
        verbose=bool(payload.get('verbose')),
        check_version=bool(payload.get('check_version', True)),
    )
    write_json_document(output_path, response, encoding='utf-8')
    return 0


def run_batch(
    entries: Sequence[Mapping[str, object]],
    *,
    root: Path,
    verbose: bool,
    check_version: bool,
) -> Dict[str, object]:
    """Run a sequence of CLI smoke probes in one initialized command-plane runtime."""
    os.chdir(root)
    base_env = dict(os.environ)
    app = build_app()
    results = [
        _check_entry(
            entry,
            app=app,
            root=root,
            base_env=base_env,
            verbose=verbose,
            check_version=check_version,
        )
        for entry in entries
    ]
    return {'results': results}


# ============================================================================
# Private Helpers
# ============================================================================


def _worker_paths(argv: Sequence[str]) -> Tuple[Path, Path]:
    values: Dict[str, Path] = {}
    tokens = list(argv)
    index = 0
    while index < len(tokens):
        flag = tokens[index]
        if flag not in {'--input', '--output'} or index + 1 >= len(tokens):
            raise SystemExit('Usage: batch_worker --input PATH --output PATH')
        values[flag] = Path(tokens[index + 1])
        index += 2
    try:
        return values['--input'], values['--output']
    except KeyError as exc:
        raise SystemExit('Usage: batch_worker --input PATH --output PATH') from exc


def _check_entry(
    entry: Mapping[str, object],
    *,
    app: object,
    root: Path,
    base_env: Mapping[str, str],
    verbose: bool,
    check_version: bool,
) -> Dict[str, object]:
    command = str(entry.get('command') or '')
    timing = _timing(entry)
    tokens = _command_tokens(command)
    if not tokens or tokens[0] != COMMAND_PLANE_PUBLIC_ENTRYPOINT:
        timing.update({'ok': False})
        return {
            'failures': [(command, '--help', 'invalid command')],
            'logs': [],
            'timing': timing,
        }

    args = tokens[1:]
    failures: List[Failure] = []
    logs: List[str] = []
    help_code, help_output, help_elapsed = _run_app_command(
        app,
        [*args, '--help'],
        root=root,
        base_env=base_env,
    )
    _append_call(timing, flag='--help', code=help_code, elapsed=help_elapsed)
    if verbose and help_output:
        logs.append(help_output.strip())
    if help_code != 0:
        failures.append((command, '--help', help_output.strip()))
    elif check_version and should_check_version(help_output):
        version_code, version_output, version_elapsed = _run_app_command(
            app,
            [*args, '--version'],
            root=root,
            base_env=base_env,
        )
        _append_call(timing, flag='--version', code=version_code, elapsed=version_elapsed)
        if verbose and version_output:
            logs.append(version_output.strip())
        if version_code != 0:
            failures.append((command, '--version', version_output.strip()))
    timing.update({'ok': not failures})
    return {'failures': failures, 'logs': logs, 'timing': timing}


def _run_app_command(
    app: object,
    argv: Sequence[str],
    *,
    root: Path,
    base_env: Mapping[str, str],
) -> Tuple[int, str, float]:
    _restore_process_state(root=root, base_env=base_env)
    stdout = _CaptureStream()
    stderr = _CaptureStream()
    started = time.monotonic()
    try:
        with redirect_stdout(cast(Any, stdout)), redirect_stderr(cast(Any, stderr)):
            code = run_typer_app(
                app,
                argv,
                prog_name=COMMAND_PLANE_PUBLIC_ENTRYPOINT,
            )
    finally:
        elapsed = time.monotonic() - started
        _restore_process_state(root=root, base_env=base_env)
    return code, (stdout.text() + stderr.text()).strip(), elapsed


def _restore_process_state(*, root: Path, base_env: Mapping[str, str]) -> None:
    os.chdir(root)
    os.environ.clear()
    os.environ.update(base_env)


class _CaptureStream:
    """Text capture stream with a binary buffer for CLI libraries that need it."""

    encoding = 'utf-8'

    def __init__(self) -> None:
        """Initialize the text and binary capture buffers."""
        self._text = StringIO()
        self.buffer = BytesIO()

    def write(self, value: str) -> int:
        """Capture one text write."""
        return self._text.write(str(value))

    def flush(self) -> None:
        """Provide the file-like flush hook expected by CLI libraries."""

    def isatty(self) -> bool:
        """Return false so rich/click output stays non-interactive in smoke probes."""
        return False

    def text(self) -> str:
        """Return captured text and binary writes as one decoded payload."""
        binary = self.buffer.getvalue().decode(errors=TEXT_ERRORS)
        return self._text.getvalue() + binary


def _timing(entry: Mapping[str, object]) -> Timing:
    return {
        'command': str(entry.get('command') or ''),
        'source': str(entry.get('source') or ''),
        'calls': [],
        'cache_key': str(entry.get('cache_key') or ''),
        'fingerprint': str(entry.get('fingerprint') or ''),
    }


def _append_call(timing: Timing, *, flag: str, code: int, elapsed: float) -> None:
    raw_calls = timing.get('calls')
    if isinstance(raw_calls, list):
        calls = cast(List[Dict[str, object]], raw_calls)
    else:
        new_calls: List[Dict[str, object]] = []
        timing['calls'] = new_calls
        calls = new_calls
    calls.append({'flag': flag, 'seconds': elapsed, 'code': code})


def _command_tokens(command: str) -> Optional[List[str]]:
    try:
        tokens = shlex.split(command.strip())
    except ValueError:
        return None
    return tokens or None


# ============================================================================
# Entrypoint
# ============================================================================

if __name__ == '__main__':
    raise SystemExit(main())
