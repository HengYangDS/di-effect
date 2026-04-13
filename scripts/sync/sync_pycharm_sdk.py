"""Sync the canonical PyCharm Python SDK to the tracked host env.

Responsibility: keep one shared PyCharm SDK aligned with the canonical host env.
Usage: call from workspace bootstrap or run directly for local IDE repair/check.
Boundary: writes user-level PyCharm XML config only; never touches remote state.
"""

# ============================================================================
# Imports
# ============================================================================

import json
import os
import subprocess
import sys
import time
import uuid
import xml.etree.ElementTree as ET
from contextlib import contextmanager
from contextlib import suppress
from pathlib import Path
from types import SimpleNamespace
from typing import NamedTuple
from typing import Optional
from typing import Sequence
from typing import Tuple

from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import prepare_cli_args
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.mcp.runtime.pycharm import resolve_pycharm_root
from di_effect_tooling.repo.env_contract import default_ide_sdk_name
from di_effect_tooling.repo.env_contract import load_host_env_contract
from di_effect_tooling.repo.env_contract import resolve_repo_root
from di_effect_tooling.repo.env_management import apply_host_env
from di_effect_tooling.repo.env_management import doctor_host_env

# ============================================================================
# Types and Constants
# ============================================================================

_TYPESHED_STDLIB_URL = 'file://$APPLICATION_HOME_DIR$/plugins/python-ce/helpers/typeshed/stdlib'
_PYCHARM_SDK_LOCK_TIMEOUT_SECONDS = 60.0
_PYCHARM_SDK_LOCK_POLL_SECONDS = 0.2
_PYCHARM_SDK_LOCK_STALE_SECONDS = 300.0
_ACTIVE_PYCHARM_SDK_LOCKS = set()
_PYTHON_METADATA_CODE = """
import json
import os
import sys
import sysconfig
paths = sysconfig.get_paths()
root_paths = []
stdlib = str(paths.get('stdlib') or '')
for key in ('stdlib', 'platstdlib', 'purelib', 'platlib'):
    value = str(paths.get(key) or '').strip()
    if value and value not in root_paths:
        root_paths.append(value)
dynload = os.path.join(stdlib, 'lib-dynload') if stdlib else ''
if dynload and os.path.isdir(dynload) and dynload not in root_paths:
    root_paths.insert(1, dynload)
payload = {'python_version': '.'.join(str(part) for part in sys.version_info[:3]), 'root_paths': root_paths}
print(json.dumps(payload, sort_keys=True))
""".strip()

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Sync the canonical PyCharm Python SDK.', add_completion=False)


@app.command()
def run_cli(
    ctx: typer.Context,
    check: bool = typer.Option(False, '--check', help='Check without writing changes.'),
    repo_root: str = typer.Option('', '--repo-root', help='Repository root override.'),
    pycharm_config_root: str = typer.Option(
        '',
        '--pycharm-config-root',
        help='PyCharm config root override.',
    ),
    python: str = typer.Option(
        '',
        '--python',
        help='Explicit canonical Python interpreter path.',
    ),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Sync or validate the canonical PyCharm Python SDK."""
    args = SimpleNamespace(
        check=check,
        repo_root=repo_root,
        pycharm_config_root=pycharm_config_root,
        python=python,
    )
    prepare_cli_args(
        ctx,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
        **vars(args),
    )
    root = (
        resolve_repo_root(Path(str(args.repo_root or '')).expanduser())
        if args.repo_root
        else resolve_repo_root()
    )
    result = _sync_canonical_pycharm_sdk(
        root=root,
        check=bool(args.check),
        pycharm_config_root=str(args.pycharm_config_root or '') or None,
        python_path=str(args.python or ''),
    )
    return _emit_result(result, check=bool(args.check))


class PythonSdkMetadata(NamedTuple):
    """Resolved metadata for one Python executable."""

    python_path: str
    python_version: str
    root_urls: Tuple[str, ...]


class SyncResult(NamedTuple):
    """Structured result for one PyCharm SDK sync/check."""

    config_root: Path
    jdk_table_path: Path
    sdk_name: str
    python_path: str
    python_version: str
    changed: Tuple[str, ...]
    issues: Tuple[str, ...]


# ============================================================================
# Helpers
# ============================================================================


def _sync_canonical_pycharm_sdk(
    *,
    root: Path,
    check: bool,
    pycharm_config_root: Optional[str],
    python_path: str,
) -> SyncResult:
    """Sync or validate the canonical PyCharm SDK entry."""
    contract = load_host_env_contract(root)
    resolved_python = str(python_path or '').strip()
    if not resolved_python:
        status = (
            doctor_host_env(root)
            if check
            else apply_host_env(root)
        )
        if not status.ready:
            return SyncResult(
                config_root=Path('.'),
                jdk_table_path=Path('.'),
                sdk_name=default_ide_sdk_name(contract),
                python_path=str(status.python_path or ''),
                python_version=str(status.python_version or ''),
                changed=(),
                issues=tuple(status.issues),
            )
        resolved_python = status.python_path
    config_root = Path(resolve_pycharm_root(override=pycharm_config_root)).resolve()
    jdk_table_path = config_root / 'options' / 'jdk.table.xml'
    metadata = _query_python_sdk_metadata(resolved_python)
    issues = ()
    with _pycharm_sdk_lock(config_root):
        tree = _load_or_create_jdk_table(jdk_table_path)
        changed = _sync_sdk_entry(
            tree=tree,
            sdk_name=default_ide_sdk_name(contract),
            metadata=metadata,
        )
        if check and changed:
            issues = (
                'PyCharm canonical SDK drifted. Run python -m scripts.sync.sync_pycharm_sdk --python {0}'.format(
                    resolved_python
                ),
            )
        elif changed:
            jdk_table_path.parent.mkdir(parents=True, exist_ok=True)
            tree.write(str(jdk_table_path), encoding='utf-8', xml_declaration=False)
    return SyncResult(
        config_root=config_root,
        jdk_table_path=jdk_table_path,
        sdk_name=default_ide_sdk_name(contract),
        python_path=metadata.python_path,
        python_version=metadata.python_version,
        changed=tuple(changed),
        issues=issues,
    )


def _emit_result(result: SyncResult, *, check: bool) -> int:
    """Emit one human-readable sync result."""
    print('pycharm_config_root={0}'.format(result.config_root))
    print('jdk_table={0}'.format(result.jdk_table_path))
    print('sdk_name={0}'.format(result.sdk_name))
    print('python_path={0}'.format(result.python_path or '-'))
    print('python_version={0}'.format(result.python_version or '-'))
    status = 'aligned'
    if result.changed and check:
        status = 'out-of-date'
    elif result.changed:
        status = 'updated'
    print('status={0}'.format(status))
    if result.changed:
        print('changes={0}'.format(', '.join(result.changed)))
    if result.issues:
        for issue in result.issues:
            print(issue, file=sys.stderr)
        return 1
    return 0


def _query_python_sdk_metadata(python_path: str) -> PythonSdkMetadata:
    """Return resolved PyCharm SDK metadata for one Python executable."""
    result = subprocess.run(
        [python_path, '-c', _PYTHON_METADATA_CODE],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        universal_newlines=True,
        check=False,
    )
    if result.returncode != 0:
        message = 'Failed to query Python SDK metadata: {0}'.format(python_path)
        raise RuntimeError(message)
    payload = json.loads(str(result.stdout or '').strip())
    if not isinstance(payload, dict):
        raise TypeError('Python SDK metadata payload must be a JSON object.')
    python_version = str(payload.get('python_version') or '').strip()
    root_paths = payload.get('root_paths')
    if not python_version or not isinstance(root_paths, list):
        message = 'Python SDK metadata is incomplete for: {0}'.format(python_path)
        raise RuntimeError(message)
    root_urls = []
    for raw_path in root_paths:
        token = str(raw_path or '').strip()
        if not token:
            continue
        url = _path_to_file_url(token)
        if url not in root_urls:
            root_urls.append(url)
    if _TYPESHED_STDLIB_URL not in root_urls:
        root_urls.append(_TYPESHED_STDLIB_URL)
    return PythonSdkMetadata(
        python_path=str(Path(python_path).expanduser().resolve()),
        python_version=python_version,
        root_urls=tuple(root_urls),
    )


@contextmanager
def _pycharm_sdk_lock(config_root: Path):
    """Serialize user-level PyCharm SDK sync/check calls."""
    lock_path = config_root / 'options' / '.di-effect-pycharm-sdk.lock'
    lock_key = str(lock_path)
    if lock_key in _ACTIVE_PYCHARM_SDK_LOCKS:
        yield
        return
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    deadline = time.time() + _PYCHARM_SDK_LOCK_TIMEOUT_SECONDS
    while True:
        try:
            fd = os.open(str(lock_path), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        except FileExistsError:
            if _pycharm_sdk_lock_is_stale(lock_path):
                with suppress(FileNotFoundError):
                    lock_path.unlink()
                continue
            if time.time() >= deadline:
                message = 'Timed out waiting for PyCharm SDK lock: {0}'.format(lock_path)
                raise RuntimeError(message) from None
            time.sleep(_PYCHARM_SDK_LOCK_POLL_SECONDS)
            continue
        try:
            payload = 'pid={0}\nstarted_at={1}\n'.format(os.getpid(), int(time.time()))
            os.write(fd, payload.encode('utf-8'))
        except Exception:
            try:
                os.close(fd)
            finally:
                with suppress(OSError):
                    lock_path.unlink()
            raise
        else:
            os.close(fd)
        break
    _ACTIVE_PYCHARM_SDK_LOCKS.add(lock_key)
    try:
        yield
    finally:
        _ACTIVE_PYCHARM_SDK_LOCKS.discard(lock_key)
        with suppress(FileNotFoundError):
            lock_path.unlink()


def _pycharm_sdk_lock_is_stale(lock_path: Path) -> bool:
    """Return whether the SDK lock is older than the stale threshold."""
    try:
        age = time.time() - lock_path.stat().st_mtime
    except OSError:
        return False
    return age > _PYCHARM_SDK_LOCK_STALE_SECONDS


def _load_or_create_jdk_table(path: Path) -> ET.ElementTree:
    """Load the PyCharm SDK table or create an empty in-memory table."""
    if path.is_file():
        return ET.parse(str(path))  # noqa: S314
    root = ET.Element('application')
    component = ET.SubElement(root, 'component')
    component.set('name', 'ProjectJdkTable')
    return ET.ElementTree(root)


def _sync_sdk_entry(*, tree: ET.ElementTree, sdk_name: str, metadata: PythonSdkMetadata):
    """Sync one SDK entry and return the change tokens."""
    root = tree.getroot()
    component = _find_or_create_component(root)
    entry = _find_sdk_entry(component, sdk_name)
    changed = []
    if entry is None:
        entry = _seed_sdk_entry(component, metadata.python_version)
        component.append(entry)
        changed.append('created-sdk-entry')
    changed.extend(_set_simple_child(entry, 'name', sdk_name))
    changed.extend(_set_simple_child(entry, 'type', 'Python SDK'))
    changed.extend(
        _set_simple_child(entry, 'version', 'Python {0}'.format(metadata.python_version))
    )
    changed.extend(_set_simple_child(entry, 'homePath', metadata.python_path))
    changed.extend(_sync_roots(entry, metadata.root_urls))
    changed.extend(_sync_additional(entry, metadata.python_path))
    return tuple(changed)


def _find_or_create_component(root: ET.Element) -> ET.Element:
    """Return the ProjectJdkTable component, creating it when missing."""
    component = root.find("./component[@name='ProjectJdkTable']")
    if component is None:
        component = ET.SubElement(root, 'component')
        component.set('name', 'ProjectJdkTable')
    return component


def _find_sdk_entry(component: ET.Element, sdk_name: str) -> Optional[ET.Element]:
    """Return the SDK entry matching one canonical SDK name."""
    for entry in component.findall('jdk'):
        name_node = entry.find('name')
        if name_node is not None and str(name_node.get('value') or '').strip() == sdk_name:
            return entry
    return None


def _seed_sdk_entry(component: ET.Element, python_version: str) -> ET.Element:
    """Return a seeded SDK entry derived from existing entries when possible."""
    major_minor = '.'.join(python_version.split('.')[:2])
    for entry in component.findall('jdk'):
        version_node = entry.find('version')
        version_value = str(version_node.get('value') or '') if version_node is not None else ''
        if version_value.startswith('Python {0}'.format(major_minor)):
            return ET.fromstring(ET.tostring(entry, encoding='unicode'))  # noqa: S314
    first = component.find('jdk')
    if first is not None:
        return ET.fromstring(ET.tostring(first, encoding='unicode'))  # noqa: S314
    entry = ET.Element('jdk')
    entry.set('version', '2')
    return entry


def _set_simple_child(entry: ET.Element, tag: str, value: str):
    """Set one simple child node value and report the applied change tokens."""
    node = entry.find(tag)
    if node is None:
        node = ET.SubElement(entry, tag)
        node.set('value', value)
        return ('added-{0}'.format(tag),)
    current = str(node.get('value') or '')
    if current == value:
        return ()
    node.set('value', value)
    return ('updated-{0}'.format(tag),)


def _sync_roots(entry: ET.Element, root_urls: Tuple[str, ...]):
    """Sync SDK class and source roots and return the applied change tokens."""
    roots = entry.find('roots')
    if roots is None:
        roots = ET.SubElement(entry, 'roots')
    class_path = roots.find('classPath')
    if class_path is None:
        class_path = ET.SubElement(roots, 'classPath')
    composite = class_path.find("./root[@type='composite']")
    if composite is None:
        composite = ET.SubElement(class_path, 'root')
        composite.set('type', 'composite')
    current_urls = tuple(str(node.get('url') or '') for node in composite.findall('root'))
    if current_urls == root_urls:
        changed = []
    else:
        for node in list(composite.findall('root')):
            composite.remove(node)
        for url in root_urls:
            node = ET.SubElement(composite, 'root')
            node.set('url', url)
            node.set('type', 'simple')
        changed = ['updated-classPath']
    source_path = roots.find('sourcePath')
    if source_path is None:
        source_path = ET.SubElement(roots, 'sourcePath')
    source_root = source_path.find("./root[@type='composite']")
    if source_root is None:
        source_root = ET.SubElement(source_path, 'root')
        source_root.set('type', 'composite')
        changed.append('added-sourcePath')
    return tuple(changed)


def _sync_additional(entry: ET.Element, python_path: str):
    """Sync the SDK additional metadata block and return the applied change tokens."""
    additional = entry.find('additional')
    if additional is None:
        additional = ET.SubElement(entry, 'additional')
        changed = ['added-additional']
    else:
        changed = []
    flavor = _suggest_flavor_id(python_path)
    for attr_name in (
        'ASSOCIATED_PROJECT_PATH',
        'IS_UV',
        'UV_WORKING_DIR',
        'UV_VENV_PATH',
        'UV_TOOL_PATH',
    ):
        if attr_name in additional.attrib:
            del additional.attrib[attr_name]
            changed.append('removed-{0}'.format(attr_name))
    if not str(additional.get('SDK_UUID') or '').strip():
        additional.set('SDK_UUID', str(uuid.uuid4()))
        changed.append('set-SDK_UUID')
    changed.extend(_set_setting(additional, 'FLAVOR_ID', flavor))
    changed.extend(_set_setting(additional, 'FLAVOR_DATA', '{}'))
    return tuple(changed)


def _set_setting(additional: ET.Element, name: str, value: str):
    """Set one additional metadata setting and report the applied change tokens."""
    for node in additional.findall('setting'):
        if str(node.get('name') or '') != name:
            continue
        current = str(node.get('value') or '')
        if current == value:
            return ()
        node.set('value', value)
        return ('updated-setting-{0}'.format(name),)
    node = ET.SubElement(additional, 'setting')
    node.set('name', name)
    node.set('value', value)
    return ('added-setting-{0}'.format(name),)


def _suggest_flavor_id(python_path: str) -> str:
    """Return the JetBrains SDK flavor id for one Python path."""
    normalized = python_path.replace('\\', '/').lower()
    if '/.conda/' in normalized or '/miniconda' in normalized or '/anaconda' in normalized:
        return 'CondaEnvSdkFlavor'
    if '/envs/' in normalized:
        return 'CondaEnvSdkFlavor'
    if '/.venv/' in normalized or '/venv/' in normalized:
        return 'VirtualEnvSdkFlavor'
    if sys.platform == 'darwin':
        return 'MacPythonSdkFlavor'
    return 'PythonSdkFlavor'


def _path_to_file_url(raw_path: str) -> str:
    """Return one local file URL for a Python SDK root path."""
    normalized = Path(raw_path).expanduser().resolve().as_posix()
    if len(normalized) >= 2 and normalized[1] == ':':
        return 'file:///{0}'.format(normalized)
    return 'file://{0}'.format(normalized)


# ============================================================================
# Main
# ============================================================================


def main(argv: Optional[Sequence[str]] = None) -> int:
    """CLI entrypoint."""
    if argv is None:
        return run_app(app)
    original_argv = list(sys.argv)
    sys.argv = [original_argv[0], *list(argv)]
    try:
        return run_app(app)
    finally:
        sys.argv = original_argv


if __name__ == '__main__':
    raise SystemExit(main())
