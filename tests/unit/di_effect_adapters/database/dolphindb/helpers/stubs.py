"""Shared DolphinDB test helpers for stubs and doubles."""

# ============================================================================
# Imports
# ============================================================================

from typing import Mapping
from typing import Optional

# ============================================================================
# Private Helpers
# ============================================================================


class RecordingSession:
    def __init__(self) -> None:
        self.connected = None
        self.calls = []

    def connect(self, *args: object) -> None:
        self.connected = args

    def run(self, script: str, params: Optional[Mapping[str, object]] = None) -> str:
        self.calls.append(('run', script, params))
        return 'ok'


class NoConnectSession:
    pass


class HostPortSession:
    def __init__(self) -> None:
        self.connected = None

    def connect(self, host: str, port: int) -> None:
        self.connected = (host, port)


class AddressSession:
    def __init__(self) -> None:
        self.connected = None

    def connect(self, address: str) -> None:
        self.connected = address


class AddressCredentialSession:
    def __init__(self) -> None:
        self.connected = None

    def connect(self, address: str, user: str, password: str) -> None:
        self.connected = (address, user, password)


class KeywordSession:
    def __init__(self, **kwargs: object) -> None:
        self.factory_kwargs = kwargs
        self.connected = None

    def connect(self, **kwargs: object) -> None:
        self.connected = kwargs


class RunFileSession:
    def __init__(self) -> None:
        self.calls = []

    def runFile(self, path: str, params: Optional[Mapping[str, object]] = None) -> str:  # noqa: N802
        self.calls.append(('runFile', path, params))
        return 'ok'


class RunFileNoParamsSession:
    def __init__(self) -> None:
        self.calls = []

    def runFile(self, path: str) -> str:  # noqa: N802
        self.calls.append(('runFile', path))
        return 'ok'


class NoRunSession:
    pass


class StaticSessionModule:
    def __init__(self, session: object) -> None:
        self._session = session

    def session(self) -> object:
        return self._session


class KeywordModule:
    Session = KeywordSession
