"""Canonical strict mdformat audit mode.

Responsibility: validate Markdown files with the repository mdformat runtime.
Usage: called by the strict quality audit orchestration surface.
Boundary: mdformat comparison only; scope expansion and mode selection stay in the caller.
"""

# ============================================================================
# Imports
# ============================================================================

import multiprocessing
import os
from concurrent.futures import ProcessPoolExecutor
from multiprocessing.context import BaseContext
from pathlib import Path
from typing import List
from typing import Optional
from typing import Sequence
from typing import Tuple

from di_effect_stdlib.io.text import read_text
from di_effect_tooling.cli.reporting.output import emit_line
from di_effect_tooling.docs.runtime.mdformat import format_strict_markdown
from di_effect_tooling.repo.runtime.artifacts.writing.text import write_text_path

# ============================================================================
# Public API
# ============================================================================


def run_strict_mdformat_check(
    *,
    root: Path,
    config: str,
    files: Sequence[str],
) -> int:
    """Return non-zero when any selected Markdown file needs canonical formatting."""
    return run_strict_mdformat(root=root, config=config, files=files, check=True)


def apply_strict_mdformat(
    *,
    root: Path,
    config: str,
    files: Sequence[str],
) -> int:
    """Write canonical mdformat output for selected Markdown files."""
    return run_strict_mdformat(root=root, config=config, files=files, check=False)


def run_strict_mdformat(
    *,
    root: Path,
    config: str,
    files: Sequence[str],
    check: bool,
) -> int:
    """Check or write canonical mdformat output for selected Markdown files."""
    config_path = _resolve_config_path(root, config)
    file_list = list(files)
    worker_count = _strict_mdformat_workers(len(file_list))
    if worker_count > 1:
        return _run_strict_mdformat_parallel(
            root=root,
            config_path=config_path,
            files=file_list,
            check=check,
            workers=worker_count,
        )
    return _run_strict_mdformat_serial(
        root=root,
        config_path=config_path,
        files=file_list,
        check=check,
    )


def _run_strict_mdformat_serial(
    *,
    root: Path,
    config_path: Path,
    files: Sequence[str],
    check: bool,
) -> int:
    """Check or write strict mdformat output in the current process."""
    exit_code = 0
    for raw_path in files:
        result = _run_strict_mdformat_file(
            root_text=root.as_posix(),
            config_text=config_path.as_posix(),
            raw_path=raw_path,
            check=check,
        )
        code, message = result
        if message:
            emit_line(message)
        if code:
            exit_code = 1
    return exit_code


def _run_strict_mdformat_parallel(
    *,
    root: Path,
    config_path: Path,
    files: Sequence[str],
    check: bool,
    workers: int,
) -> int:
    """Check or write strict mdformat output with process-level file parallelism."""
    chunks = _chunk_sequence(list(files), chunk_count=workers * _MDFORMAT_CHUNKS_PER_WORKER)
    if not chunks:
        return 0
    task_args = [(root.as_posix(), config_path.as_posix(), tuple(chunk), check) for chunk in chunks]
    context = _fork_process_context()
    if context is None:
        return _run_strict_mdformat_serial(
            root=root,
            config_path=config_path,
            files=files,
            check=check,
        )
    exit_code = 0
    with _open_process_pool(workers=workers, context=context) as executor:
        for chunk_results in executor.map(_run_strict_mdformat_chunk, task_args):
            for code, message in chunk_results:
                if message:
                    emit_line(message)
                if code:
                    exit_code = 1
    return exit_code


def _run_strict_mdformat_chunk(
    args: Tuple[str, str, Tuple[str, ...], bool],
) -> List[Tuple[int, str]]:
    """Return strict mdformat results for one process-owned file chunk."""
    root_text, config_text, files, check = args
    return [
        _run_strict_mdformat_file(
            root_text=root_text,
            config_text=config_text,
            raw_path=raw_path,
            check=check,
        )
        for raw_path in files
    ]


def _run_strict_mdformat_file(
    *,
    root_text: str,
    config_text: str,
    raw_path: str,
    check: bool,
) -> Tuple[int, str]:
    """Return one strict mdformat file result as ``(exit_code, message)``."""
    root = Path(root_text)
    config_path = Path(config_text)
    path = _resolve_file_path(root, raw_path)
    text = read_text(path, encoding='utf-8')
    formatted = format_strict_markdown(
        path,
        text,
        config_dir=config_path.parent,
        config_path=config_path,
    )
    if formatted == text:
        return 0, ''
    if check:
        return 1, f'Error: File "{path}" is not formatted.'
    write_text_path(path, formatted, encoding='utf-8', newline='\n')
    return 0, f'Formatted: {path.relative_to(root)}'


def _strict_mdformat_workers(file_count: int) -> int:
    """Return dynamic strict-mdformat worker count."""
    count = max(0, int(file_count or 0))
    if count <= 1:
        return 1
    override = _env_int('DI_EFFECT_STRICT_MDFORMAT_JOBS')
    if override is not None:
        return min(count, max(1, override))
    cpu_count = max(1, os.cpu_count() or 1)
    return min(count, max(1, cpu_count // 3))


def _env_int(name: str) -> Optional[int]:
    raw = os.environ.get(name)
    if not raw:
        return None
    try:
        return int(raw)
    except ValueError:
        return None


def _chunk_sequence(items: Sequence[str], *, chunk_count: int) -> List[List[str]]:
    """Return ordered chunks sized for stable process-pool scheduling."""
    if not items:
        return []
    size = max(1, (len(items) + max(1, chunk_count) - 1) // max(1, chunk_count))
    return [list(items[index : index + size]) for index in range(0, len(items), size)]


def _open_process_pool(*, workers: int, context: BaseContext) -> ProcessPoolExecutor:
    """Return a process pool using fork context on runtimes that support it."""
    return ProcessPoolExecutor(max_workers=workers, mp_context=context)


def _fork_process_context() -> Optional[BaseContext]:
    """Return a fork process context when the host supports safe CLI-local forking."""
    if 'fork' not in multiprocessing.get_all_start_methods():
        return None
    return multiprocessing.get_context('fork')


# ============================================================================
# Private Helpers
# ============================================================================


def _resolve_config_path(root: Path, config: str) -> Path:
    path = Path(config)
    return path if path.is_absolute() else root / path


def _resolve_file_path(root: Path, raw_path: str) -> Path:
    path = Path(raw_path)
    return path if path.is_absolute() else root / path


# ============================================================================
# Module State
# ============================================================================

_MDFORMAT_CHUNKS_PER_WORKER = 4
