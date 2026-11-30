"""Shared DolphinDB test helpers for stubs and doubles."""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping

# ============================================================================
# Public API
# ============================================================================


class RecordingSession:
    def __init__(self) -> None:
        self.connected = None
        self.calls = []

    def connect(self, *args: object) -> None:
        self.connected = args

    def upload(self, variables: Mapping[str, object]) -> None:
        self.calls.append(("upload", dict(variables)))

    def run(self, script: str) -> str:
        self.calls.append(("run", script))
        return "ok"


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


class NoRunSession:
    pass


class StaticSessionModule:
    def __init__(self, session: object) -> None:
        self._session = session

    def session(self) -> object:
        return self._session


class KeywordModule:
    Session = KeywordSession


class FakeDataFrame:
    """What the runner builds from row mappings, without pandas."""

    def __init__(self, rows: list[dict[str, object]]) -> None:
        self.rows = rows


class FakePandasDependency:
    """The adapters' lazy pandas dependency, answering with `FakeDataFrame`."""

    DataFrame = FakeDataFrame

    def require(self, _feature: str) -> object:
        return self
