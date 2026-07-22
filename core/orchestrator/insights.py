from dataclasses import dataclass
from typing import Dict, Any

@dataclass
class Insight:
    intent: str
    app: str
    severity: int
    user_id: str
    payload: Dict[str, Any]