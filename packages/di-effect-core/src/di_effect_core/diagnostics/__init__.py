"""Diagnostics data structures for core runtime.

Responsibility: Define diagnostic payloads for reporting so behavior stays consistent.
Usage: Use when emitting diagnostics from core components.
Boundary: No collection or IO.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping as MappingABC
from typing import Any
from typing import Iterator
from typing import Mapping
from typing import Optional

import di_effect_compat.attrs as attrs  # noqa: PLR0402

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'DiagnosticsReport',
]

# ============================================================================
# Public API
# ============================================================================


@attrs.frozen
class DiagnosticsReport(MappingABC):
    """Structured diagnostics payload.

    Attributes:
        code (Optional[str]): Optional diagnostic code.
        message (Optional[str]): Optional diagnostic message.
        payload (Mapping[str, Any]): Additional diagnostic payload fields.
    """

    code: Optional[str] = None
    message: Optional[str] = None
    payload: Mapping[str, Any] = attrs.field(factory=dict)

    @classmethod
    def from_payload(
        cls,
        payload: Any,
        *,
        code: Optional[str] = None,
        message: Optional[str] = None,
    ) -> 'DiagnosticsReport':
        """Coerce an arbitrary payload into a DiagnosticsReport.

        Args:
            payload (Any): DiagnosticsReport, mapping, or raw value.
            code (Optional[str]): Optional diagnostic code override.
            message (Optional[str]): Optional diagnostic message override.

        Returns:
            DiagnosticsReport: Diagnostics report instance.
        """
        if isinstance(payload, DiagnosticsReport):
            return payload
        if isinstance(payload, Mapping):
            payload_dict = dict(payload)
            if code is None:
                code = payload_dict.get('code')
            if message is None:
                message = payload_dict.get('message')
            return cls(code=code, message=message, payload=payload_dict)
        return cls(code=code, message=message, payload={'value': payload})

    def to_dict(self) -> dict:
        """Return the payload as a dictionary with code/message.

        Returns:
            dict: Mapping that includes payload plus code/message fields.
        """
        data = dict(self.payload)
        if self.code is not None and 'code' not in data:
            data['code'] = self.code
        if self.message is not None and 'message' not in data:
            data['message'] = self.message
        return data

    def __getitem__(self, key: str) -> Any:
        """Return a payload field by key.

        Args:
            key (str): Payload key to resolve.

        Returns:
            Any: Payload value for the requested key.

        Raises:
            KeyError: If the key is not exposed by the diagnostics report.
        """
        if key in self.payload:
            return self.payload[key]
        if key == 'code' and self.code is not None:
            return self.code
        if key == 'message' and self.message is not None:
            return self.message
        raise KeyError(key)

    def __iter__(self) -> Iterator[str]:
        """Iterate over payload keys including code/message.

        Yields:
            str: Exposed payload key.
        """
        seen = set()
        for key in self.payload:
            seen.add(key)
            yield key
        if self.code is not None and 'code' not in seen:
            yield 'code'
        if self.message is not None and 'message' not in seen:
            yield 'message'

    def __len__(self) -> int:
        """Return the number of exposed fields.

        Returns:
            int: Number of exposed fields.
        """
        count = len(self.payload)
        if self.code is not None and 'code' not in self.payload:
            count += 1
        if self.message is not None and 'message' not in self.payload:
            count += 1
        return count
