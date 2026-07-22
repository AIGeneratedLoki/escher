from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Dict, Any, Optional
import uuid

@dataclass
class Event:
    app: str
    type: str
    user_id: str
    payload: Dict[str, Any]
    context: Dict[str, Any]
    entity_id: Optional[str] = None
    event_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    ts: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())