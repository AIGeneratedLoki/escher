import sqlite3
from datetime import datetime, timezone
from typing import Optional

class StateStore:
    def __init__(self, db_path: str):
        self.db_path = db_path

    def get_last_event_time(self, user_id: str, app: str, event_type: str) -> Optional[datetime]:
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.execute(
                "SELECT ts FROM events WHERE user_id=? AND app=? AND type=? ORDER BY ts DESC LIMIT 1",
                (user_id, app, event_type)
            )
            row = cursor.fetchone()
            return datetime.fromisoformat(row[0]) if row else None

    def get_todays_completed_habits_count(self, user_id: str) -> int:
        today_str = datetime.now(timezone.utc).isoformat()[:10] # YYYY-MM-DD
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.execute(
                "SELECT COUNT(*) FROM events WHERE user_id=? AND app='habits' AND type='habit.completed' AND ts LIKE ?",
                (user_id, f"{today_str}%")
            )
            return cursor.fetchone()[0]
    def get_open_task_count(self, user_id: str) -> int:
        import json
        with sqlite3.connect(self.db_path) as conn:
            # Grab the payload from the most recent sync event
            cursor = conn.execute(
                "SELECT payload FROM events WHERE user_id=? AND app='today' AND type='tasks.sync' ORDER BY ts DESC LIMIT 1",
                (user_id,)
            )
            row = cursor.fetchone()
            if row:
                try:
                    # Parse the JSON string payload back into a dictionary
                    payload_dict = json.loads(row[0])
                    return payload_dict.get("open_count", 0)
                except Exception:
                    pass
            return 0

    def get_todays_completed_tasks_count(self, user_id: str) -> int:
        today_str = datetime.now(timezone.utc).isoformat()[:10]
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.execute(
                "SELECT COUNT(*) FROM events WHERE user_id=? AND app='today' AND type='task.completed' AND ts LIKE ?",
                (user_id, f"{today_str}%")
            )
            return cursor.fetchone()[0]