"""Fake dataframe engines for the DataFrame I/O example."""

# ============================================================================
# Private Helpers
# ============================================================================


class _FakePandasFrame:
    """Private fake Pandas Frame."""

    def __init__(self, data: object, **kwargs: object) -> None:
        self.data = data
        self.kwargs = kwargs

    def to_csv(self, path: str, **kwargs: object) -> object:
        return ("pandas", "csv", self.data, path, kwargs)

    def to_parquet(self, path: str, **kwargs: object) -> object:
        return ("pandas", "parquet", self.data, path, kwargs)

    def to_feather(self, path: str, **kwargs: object) -> object:
        return ("pandas", "feather", self.data, path, kwargs)


class _FakePandas:
    """Private fake Pandas."""

    DataFrame = _FakePandasFrame

    @staticmethod
    def read_csv(path: str, **kwargs: object) -> object:
        return ("pandas", "csv", path, kwargs)

    @staticmethod
    def read_parquet(path: str, **kwargs: object) -> object:
        return ("pandas", "parquet", path, kwargs)

    @staticmethod
    def read_feather(path: str, **kwargs: object) -> object:
        return ("pandas", "feather", path, kwargs)


class _FakePolarsFrame:
    """Private fake Polars Frame."""

    def __init__(self, data: object, **kwargs: object) -> None:
        self.data = data
        self.kwargs = kwargs

    def write_csv(self, path: str, **kwargs: object) -> object:
        return ("polars", "csv", self.data, path, kwargs)

    def write_parquet(self, path: str, **kwargs: object) -> object:
        return ("polars", "parquet", self.data, path, kwargs)

    def write_ipc(self, path: str, **kwargs: object) -> object:
        return ("polars", "feather", self.data, path, kwargs)


class _FakePolars:
    """Private fake Polars."""

    DataFrame = _FakePolarsFrame

    @staticmethod
    def read_csv(path: str, **kwargs: object) -> object:
        return ("polars", "csv", path, kwargs)

    @staticmethod
    def read_parquet(path: str, **kwargs: object) -> object:
        return ("polars", "parquet", path, kwargs)

    @staticmethod
    def read_ipc(path: str, **kwargs: object) -> object:
        return ("polars", "feather", path, kwargs)


class _FakeArrowParquet:
    """Private fake Arrow Parquet."""

    @staticmethod
    def read_table(path: str, **kwargs: object) -> object:
        return ("arrow", "parquet", path, kwargs)

    @staticmethod
    def write_table(table: object, path: str, **kwargs: object) -> object:
        return ("arrow", "parquet", table, path, kwargs)


class _FakeArrowFeather:
    """Private fake Arrow Feather."""

    @staticmethod
    def read_table(path: str, **kwargs: object) -> object:
        return ("arrow", "feather", path, kwargs)

    @staticmethod
    def write_feather(table: object, path: str, **kwargs: object) -> object:
        return ("arrow", "feather", table, path, kwargs)


class _FakeArrow:
    """Private fake Arrow."""

    parquet = _FakeArrowParquet
    feather = _FakeArrowFeather
