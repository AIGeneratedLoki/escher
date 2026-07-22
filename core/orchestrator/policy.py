import sqlite3
from datetime import datetime, timezone
from core.orchestrator.insights import Insight

class PolicyEngine:
    def __init__(self, db_path: str):
        self.db_path = db_path
        self._init_db()

    def _init_db(self):
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("CREATE TABLE IF NOT EXISTS cooldowns (trigger_name TEXT, user_id TEXT, last_fired TEXT, PRIMARY KEY(trigger_name, user_id))")

    def should_notify(self, insight: Insight, cooldown_hours: int = 24) -> bool:
        now = datetime.now(timezone.utc)
        
        with sqlite3.connect(self.db_path) as conn:
            # 1. Check when this trigger last fired
            cursor = conn.execute("SELECT last_fired FROM cooldowns WHERE trigger_name=? AND user_id=?", (insight.intent, insight.user_id))
            row = cursor.fetchone()
            
            if row:
                last_fired = datetime.fromisoformat(row[0])
                hours_since = (now - last_fired).total_seconds() / 3600
                
                # 2. Block if it hasn't been long enough
                if hours_since < cooldown_hours:
                    print(f"[POLICY] 🚫 Blocked '{insight.intent}'. On cooldown for {cooldown_hours - hours_since:.1f} more hours.")
                    return False

            # 3. If allowed, record this exact moment so the cooldown starts
            conn.execute(
                "INSERT OR REPLACE INTO cooldowns (trigger_name, user_id, last_fired) VALUES (?, ?, ?)",
                (insight.intent, insight.user_id, now.isoformat())
            )
            
        return True