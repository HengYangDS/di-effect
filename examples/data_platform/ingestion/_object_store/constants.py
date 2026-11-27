"""Constants for the object store example."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_stdlib.config.defaults import resolve_default_host
from di_effect_stdlib.config.env import get_env

# ============================================================================
# Types and Constants
# ============================================================================

ENV_PREFIX = "DI_EFFECT_EXAMPLE_DATA_INGESTION_OBJECT_STORE_"

# ============================================================================
# Private Helpers
# ============================================================================


def _env(key: str, default: object) -> object:
    """Read environment value."""
    return get_env(f"{ENV_PREFIX}{key}", default=default)


# ============================================================================
# Module State
# ============================================================================

PIPELINE_NAME = "a_share_object_store_ingestion"
DEFAULT_TRADE_DATE = "2026-01-02"
S3_BUCKET = _env("S3_BUCKET", "demo-bucket")
S3_KEY = _env("S3_KEY", "a_share_daily.csv")
OSS_URI = _env("OSS_URI", "oss://warehouse/a_share_daily.json")
DEFAULT_HOST = resolve_default_host()
FTP_URI = _env("FTP_URI", f"ftp://{DEFAULT_HOST}/a_share_daily.json")
OSS_OBJECT_KEY = _env("OSS_OBJECT_KEY", "a_share_daily.json")
FTP_OBJECT_KEY = _env("FTP_OBJECT_KEY", "a_share_daily.json")
