"""Misc utilities."""

from __future__ import annotations

import hashlib
import uuid
from datetime import datetime
from typing import Any


def generate_client_order_id(prefix: str = "QNT") -> str:
    """Generate a unique client order ID."""
    return f"{prefix}-{datetime.now().strftime('%Y%m%d')}-{uuid.uuid4().hex[:12]}"


def hash_dict(d: dict[str, Any]) -> str:
    """Stable hash of a dict's sorted items."""
    import json
    return hashlib.sha256(json.dumps(d, sort_keys=True, default=str).encode()).hexdigest()[:16]
