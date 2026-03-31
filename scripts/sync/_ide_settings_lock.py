"""Backward-compatible private alias for IDE settings sync lock helpers."""

# ============================================================================
# Imports
# ============================================================================

from scripts.sync.ide_settings_lock import ide_sync_lock as _ide_sync_lock

# ============================================================================
# Exports
# ============================================================================

__all__ = ['_ide_sync_lock']
