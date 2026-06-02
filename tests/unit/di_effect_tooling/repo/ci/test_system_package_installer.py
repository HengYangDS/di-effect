"""Tests for the shared CI system package installer."""

# ============================================================================
# Imports
# ============================================================================

import os
import subprocess
from pathlib import Path

from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Test Data
# ============================================================================

_CI_SYSTEM_PACKAGE_INSTALLER = Path('.config/ci/scripts/install_system_packages.sh')

# ============================================================================
# Private Helpers
# ============================================================================


def _write_executable(path: Path, content: str) -> None:
    path.write_text(content, encoding='utf-8')
    path.chmod(0o755)


def _read_installer() -> str:
    return (repo_root() / _CI_SYSTEM_PACKAGE_INSTALLER).read_text(encoding='utf-8')


def _write_fake_apt_tools(
    fake_bin: Path,
    *,
    apt_log: Path,
    install_status: int,
) -> None:
    fake_bin.mkdir()
    _write_executable(
        fake_bin / 'id',
        """#!/bin/sh
if [ "${1:-}" = "-u" ]; then
  printf '0\\n'
  exit 0
fi
exit 1
""",
    )
    _write_executable(
        fake_bin / 'apt-get',
        f"""#!/bin/sh
printf '%s\\n' "$*" >>"{apt_log}"
case " $* " in
  *' update '*)
    printf '%s\\n' 'W: Failed to fetch http://deb.debian.org/debian/dists/trixie/InRelease  Connection failed'
    printf '%s\\n' 'W: Some index files failed to download. They have been ignored, or old ones used instead.'
    exit 0
    ;;
  *' install '*)
    printf '%s\\n' 'install invoked' >&2
    exit {install_status}
    ;;
esac
exit 2
""",
    )


def _run_system_package_installer(
    tmp_path: Path,
    fake_bin: Path,
) -> subprocess.CompletedProcess[str]:
    env = os.environ.copy()
    env['PATH'] = f'{fake_bin}{os.pathsep}{env["PATH"]}'
    env['DI_EFFECT_CI_PACKAGE_ATTEMPTS'] = '1'
    env['DI_EFFECT_CI_PACKAGE_RETRY_DELAY_SECONDS'] = '0'
    script = repo_root() / _CI_SYSTEM_PACKAGE_INSTALLER
    return subprocess.run(
        ['sh', str(script), 'git'],
        cwd=tmp_path,
        env=env,
        text=True,
        capture_output=True,
        check=False,
    )


# ============================================================================
# Tests
# ============================================================================


def test_installer_owns_strict_package_retry() -> None:
    content = _read_installer()

    assert 'DI_EFFECT_CI_PACKAGE_ATTEMPTS' in content
    assert 'di_effect_ci_package_retry()' in content
    assert 'command_status=$?' in content
    assert 'DI_EFFECT_CI_APT_CACHE_DIR:-var/cache/apt' in content
    assert '-o Acquire::Retries=3' in content
    assert '-o Dir::State::lists=${apt_lists_dir}' in content
    assert '-o Dir::Cache::archives=${apt_archives_dir}' in content
    assert 'di_effect_ci_apt_update_strict()' in content
    assert 'di_effect_ci_apt_lists_available()' in content
    assert "grep -Eq '^(W: Failed to fetch|W: Some index files failed|E:)'" in content
    assert 'using cached package lists' in content
    assert 'install -y --no-install-recommends "$@"' in content
    assert 'apk add --no-cache "$@"' in content
    assert 'microdnf install -y "$@"' in content


def test_fails_before_install_on_cold_apt_warning(tmp_path: Path) -> None:
    fake_bin = tmp_path / 'bin'
    apt_log = tmp_path / 'apt-calls.log'
    _write_fake_apt_tools(fake_bin, apt_log=apt_log, install_status=42)

    result = _run_system_package_installer(tmp_path, fake_bin)

    assert result.returncode == 1
    assert 'Command failed after 1 attempt(s): di_effect_ci_apt_update_strict' in result.stderr
    assert 'di_effect_ci_apt_install' not in result.stderr
    assert ' install ' not in apt_log.read_text(encoding='utf-8')


def test_uses_warm_apt_lists_after_update_warning(tmp_path: Path) -> None:
    fake_bin = tmp_path / 'bin'
    apt_log = tmp_path / 'apt-calls.log'
    _write_fake_apt_tools(fake_bin, apt_log=apt_log, install_status=0)
    cached_list = tmp_path / 'var/cache/apt/lists/deb.debian.org_debian_dists_trixie_InRelease'
    cached_list.parent.mkdir(parents=True)
    cached_list.write_text('cached apt index\n', encoding='utf-8')

    result = _run_system_package_installer(tmp_path, fake_bin)

    assert result.returncode == 0
    assert 'using cached package lists' in result.stderr
    apt_calls = apt_log.read_text(encoding='utf-8')
    assert ' update' in apt_calls
    assert ' install -y --no-install-recommends git' in apt_calls
