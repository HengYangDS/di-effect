"""Repo env inspection helpers.

Responsibility: parse governed env files and extract endpoint/reference facts for validation.
Usage: import in config/env contract checks and related runtime policy helpers.
Boundary: inspection/parsing only; no check-entrypoint orchestration.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import List
from typing import Optional
from typing import Tuple
from urllib.parse import urlparse

from di_effect_stdlib.io.text import read_lines
from di_effect_stdlib.io.text import read_text
from di_effect_tooling.repo.config.layout_runtime.constants.env.patterns import (
    ENV_SECTION_SEPARATOR_RE,
)
from di_effect_tooling.repo.config.layout_runtime.constants.env.patterns import ENV_SECTION_TITLE_RE
from di_effect_tooling.repo.config.layout_runtime.constants.env.patterns import (
    HOST_PORT_VALUE_PATTERN,
)
from di_effect_tooling.repo.config.layout_runtime.constants.env.patterns import (
    MSSQL_DSN_SERVER_PATTERN,
)
from di_effect_tooling.repo.config.layout_runtime.constants.env.patterns import (
    TOOLS_COMPOSE_ENV_REF_PATTERN,
)
from di_effect_tooling.repo.config.layout_runtime.constants.env.patterns import (
    TOOLS_ENV_JINJA_ENV_VAR_PATTERN,
)

# ============================================================================
# Public API
# ============================================================================


def collect_env_refs_from_file(root: Path, path: Path) -> dict:
    """Return env references from one file with repo-relative locations."""
    refs = {}
    rel = path.relative_to(root).as_posix()
    for line_no, line in enumerate(read_lines(path, encoding='utf-8'), 1):
        for match in TOOLS_COMPOSE_ENV_REF_PATTERN.finditer(line):
            key = match.group(1)
            refs.setdefault(key, []).append(f'{rel}:{line_no}')
        for match in TOOLS_ENV_JINJA_ENV_VAR_PATTERN.finditer(line):
            key = match.group(1)
            refs.setdefault(key, []).append(f'{rel}:{line_no}')
    return refs


def collect_compose_service_env_aliases(
    root: Path,
    path: Path,
    *,
    service_name: str,
    issues: List[str],
) -> dict:
    """Return runtime env alias mappings for one compose service."""
    rel = path.relative_to(root).as_posix()
    payload = _load_compose_payload(path, rel=rel, issues=issues)
    if payload is None:
        return {}
    environment = _resolve_compose_service_environment(
        payload,
        rel=rel,
        service_name=service_name,
        issues=issues,
    )
    if environment is None:
        return {}
    return _collect_compose_env_aliases(environment)


def parse_env_keys(path: Path) -> set:
    """Parse key names from a dotenv-like file."""
    return set(parse_env_key_values(path))


def parse_env_key_values(path: Path) -> dict:
    """Parse dotenv key/value pairs from one file."""
    values = {}
    for raw_line in read_lines(path, encoding='utf-8'):
        line = raw_line.strip()
        if not line or line.startswith('#') or '=' not in line:
            continue
        key, value = line.split('=', 1)
        name = key.strip()
        if not name:
            continue
        values[name] = value.strip()
    return values


def check_env_endpoint_port_alignment(
    *,
    env_path: Path,
    contracts: tuple,
    label: str,
    issue_prefix: str,
) -> list:
    """Ensure tracked endpoint values keep host/port/path aligned with canonical env keys."""
    issues = []
    if not env_path.is_file():
        return issues
    values = parse_env_key_values(env_path)
    for contract in contracts:
        value_key = str(contract.get('value_key') or '').strip()
        port_key = str(contract.get('port_key') or '').strip()
        endpoint_type = str(contract.get('type') or '').strip()
        expected_host = str(contract.get('host') or '').strip()
        expected_path = contract.get('path')
        raw_value = str(values.get(value_key) or '').strip()
        raw_port = str(values.get(port_key) or '').strip()
        if not value_key or not port_key or not endpoint_type or not raw_value or not raw_port:
            continue
        try:
            expected_port = int(raw_port)
        except ValueError:
            issues.append(
                f'{issue_prefix} in {label}: {port_key} must be an integer-like port, got {raw_port!r}'
            )
            continue
        endpoint = extract_endpoint_host_port(raw_value, endpoint_type=endpoint_type)
        if endpoint is None:
            issues.append(f'{issue_prefix} in {label}: could not parse {value_key}={raw_value!r}')
            continue
        actual_host, actual_port, actual_path = endpoint
        expected_display = _format_expected_endpoint(
            host=expected_host or actual_host,
            port=expected_port,
            path=expected_path if isinstance(expected_path, str) else actual_path,
        )
        actual_display = _format_expected_endpoint(
            host=actual_host,
            port=actual_port,
            path=actual_path,
        )
        if expected_host and actual_host != expected_host:
            issues.append(
                f'{issue_prefix} in {label}: {value_key} -> {actual_display} (expected host {expected_host!r} from {port_key})'
            )
            continue
        if actual_port != expected_port:
            issues.append(
                f'{issue_prefix} in {label}: {value_key} -> {actual_display} (expected {expected_display} from {port_key})'
            )
            continue
        if isinstance(expected_path, str) and actual_path != expected_path:
            issues.append(
                f'{issue_prefix} in {label}: {value_key} -> {actual_display} (expected path {expected_path!r})'
            )
    return issues


def extract_endpoint_host_port(value: str, *, endpoint_type: str) -> Optional[Tuple[str, int, str]]:
    """Extract host/port/path from one governed endpoint string."""
    if endpoint_type == 'url':
        parsed = urlparse(value)
        if parsed.hostname is None or parsed.port is None:
            return None
        return (parsed.hostname, parsed.port, parsed.path or '')
    if endpoint_type == 'host_port':
        match = HOST_PORT_VALUE_PATTERN.fullmatch(value)
        if match is None:
            return None
        return (match.group(1), int(match.group(2)), '')
    if endpoint_type == 'mssql_dsn':
        match = MSSQL_DSN_SERVER_PATTERN.search(value)
        if match is None or match.group(2) is None:
            return None
        return (match.group(1), int(match.group(2)), '')
    return None


def parse_env_section_titles(path: Path) -> list:
    """Parse section titles in '# ===' / '# Title' / '# ===' blocks."""
    titles = []
    lines = read_lines(path, encoding='utf-8')
    line_count = len(lines)
    for index in range(line_count - 2):
        if not ENV_SECTION_SEPARATOR_RE.match(lines[index].strip()):
            continue
        title_match = ENV_SECTION_TITLE_RE.match(lines[index + 1].strip())
        if title_match is None:
            continue
        if not ENV_SECTION_SEPARATOR_RE.match(lines[index + 2].strip()):
            continue
        title = title_match.group(1).strip()
        if not title:
            continue
        titles.append((title, index + 2))
    return titles


# ============================================================================
# Private Helpers
# ============================================================================


def _format_expected_endpoint(*, host: str, port: int, path: str) -> str:
    suffix = path if path else ''
    return f'{host}:{port}{suffix}'


def _load_compose_payload(path: Path, *, rel: str, issues: List[str]) -> Optional[dict]:
    try:
        import yaml

        payload = yaml.safe_load(read_text(path, encoding='utf-8'))
    except Exception as exc:  # noqa: BLE001 - validation path
        issues.append(f'Failed to parse compose env aliases {rel}: {exc}')
        return None
    if not isinstance(payload, dict):
        issues.append(f'Invalid compose env aliases payload: {rel}')
        return None
    return payload


def _resolve_compose_service_environment(
    payload: dict,
    *,
    rel: str,
    service_name: str,
    issues: List[str],
) -> object:
    services = payload.get('services')
    if not isinstance(services, dict):
        issues.append(f'Compose services block missing for env alias contract: {rel}')
        return None
    service = services.get(service_name)
    if not isinstance(service, dict):
        issues.append(f'Compose service missing for env alias contract in {rel}: {service_name}')
        return None
    environment = service.get('environment')
    if isinstance(environment, (dict, list)):
        return environment
    issues.append(f'Compose environment block missing for env alias contract: {rel}')
    return None


def _collect_compose_env_aliases(environment: object) -> dict:
    aliases = {}
    if isinstance(environment, dict):
        for runtime_key, raw_value in environment.items():
            if not isinstance(runtime_key, str) or not isinstance(raw_value, str):
                continue
            match = TOOLS_COMPOSE_ENV_REF_PATTERN.fullmatch(raw_value.strip())
            if match is not None:
                aliases[runtime_key] = match.group(1)
        return aliases
    if not isinstance(environment, (list, tuple)):
        return aliases
    for raw_value in environment:
        if not isinstance(raw_value, str) or '=' not in raw_value:
            continue
        runtime_key, value = raw_value.split('=', 1)
        match = TOOLS_COMPOSE_ENV_REF_PATTERN.fullmatch(value.strip())
        if match is not None:
            aliases[runtime_key.strip()] = match.group(1)
    return aliases
