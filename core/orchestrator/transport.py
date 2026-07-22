import sqlite3
import json
from typing import Callable, List

# This is the line Python was looking for!
from core.orchestrator.events import Event

class EventBus:
    def __init__(self, db_path: str = "app/data/events.sqlite"):
        self.db_path = db_path
        self.subscribers: List[Callable[[Event], None]] = []
        self._init_db()

    def _init_db(self):
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS events (
                    id TEXT PRIMARY KEY, ts TEXT, app TEXT, type TEXT,
                    user_id TEXT, entity_id TEXT, payload_json TEXT, context_json TEXT
                )
            """)

    def subscribe(self, handler: Callable[[Event], None]):
        self.subscribers.append(handler)

    def publish(self, event: Event):
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                "INSERT INTO events VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (event.event_id, event.ts, event.app, event.type, event.user_id, 
                 event.entity_id, json.dumps(event.payload), json.dumps(event.context))
            )
        for sub in self.subscribers:
            sub(event)

# UI Helper functions to call from your panels
def emit_focus_completed(bus: EventBus, user_id: str, duration_mins: int):
    bus.publish(Event(
        app="focus_timer", type="focus.completed", user_id=user_id,
        payload={"duration": duration_mins}, context={"device": "desktop"}
    ))