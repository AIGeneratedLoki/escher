from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Dict, Any, List, Optional
from core.orchestrator.events import Event
from core.orchestrator.state import StateStore

@dataclass
class Trigger:
    name: str
    app: str
    severity: int
    message_type: str
    ts: str
    user_id: str
    context: Dict[str, Any]

class RuleEngine:
    def __init__(self, state: StateStore):
        self.state = state

    def evaluate_live_event(self, event: Event) -> Optional[Trigger]:
        # Habit Rules
        if event.app == "habits" and event.type == "habit.completed":
            habit_name = event.payload.get("habit", "Unknown")
            daily_count = self.state.get_todays_completed_habits_count(event.user_id)
            
            if daily_count > 0 and daily_count % 3 == 0:
                # NEW: Add the count to the name to bypass the cooldown (e.g., habit_milestone_3)
                return Trigger(f"habit_milestone_{daily_count}", event.app, 2, "praise", event.ts, event.user_id, {"habit_just_finished": habit_name, "total_today": daily_count})
        
        # Today Panel Tasks Rules
        if event.app == "today" and event.type == "task.completed":
            task_title = event.payload.get("task_title", "Unknown")
            daily_tasks = self.state.get_todays_completed_tasks_count(event.user_id)
            
            # Fire every 4th task completed
            if daily_tasks > 0 and daily_tasks % 4 == 0:
                # NEW: Add the count to the name to bypass the cooldown (e.g., task_milestone_4)
                return Trigger(f"task_milestone_{daily_tasks}", event.app, 2, "praise", event.ts, event.user_id, {"task_just_finished": task_title, "total_today": daily_tasks})
                
        return None

    def evaluate_periodic(self, user_id: str) -> List[Trigger]:
        new_triggers = []
        now = datetime.now(timezone.utc)
        local_now = datetime.now() 
        
        # 1. Evening Routine Nudge (7:00 PM hour)
        if local_now.hour == 19:
            new_triggers.append(Trigger("evening_routine", "habits", 3, "nudge", now.isoformat(), user_id, {"action_needed": "Time for Loki's evening walk and winding down."}))
            
        # 2. Journal Inactivity Gap (3 Days)
        last_journal = self.state.get_last_event_time(user_id, "quick_capture", "journal.created")
        if not last_journal or (now - last_journal).days >= 3:
            gap = (now - last_journal).days if last_journal else 3
            new_triggers.append(Trigger("no_journal_3d", "quick_capture", 2, "nudge", now.isoformat(), user_id, {"days_missing": gap, "action_needed": "Suggest a quick brain-dump."}))

        # 3. End of Day Task Overload (5:00 PM hour)
        if local_now.hour == 17:
            open_tasks = self.state.get_open_task_count(user_id)
            if open_tasks >= 10:
                new_triggers.append(Trigger(
                    name="eod_task_overload", 
                    app="today", 
                    severity=3, 
                    message_type="nudge", 
                    ts=now.isoformat(), 
                    user_id=user_id, 
                    context={"open_tasks_remaining": open_tasks, "action_needed": "Suggest moving some items to tomorrow so the list isn't overwhelming."}
                ))
            # --- NEW: WEDNESDAY 9:00 PM - Enemy Generation Trigger ---
        if local_now.weekday() == 2 and local_now.hour == 21:
            last_gen = self.state.get_last_event_time(user_id, "orchestrator", "enemy.generated")
            if not last_gen or (now - last_gen).days >= 1:
                new_triggers.append(Trigger(
                    name="generate_cyber_threat", 
                    app="orchestrator", 
                    severity=4, 
                    message_type="system", 
                    ts=now.isoformat(), 
                    user_id=user_id, 
                    context={"action": "trigger_llm_boss_gen"}
                ))

        # --- NEW: FRIDAY 6:00 PM - Combat Unlock Trigger ---
        if local_now.weekday() == 4 and local_now.hour == 18:
            last_combat = self.state.get_last_event_time(user_id, "orchestrator", "combat.unlocked")
            if not last_combat or (now - last_combat).days >= 1:
                new_triggers.append(Trigger(
                    name="unlock_friday_combat", 
                    app="stats_panel", 
                    severity=5, 
                    message_type="alert", 
                    ts=now.isoformat(), 
                    user_id=user_id, 
                    context={"action": "enable_combat_ui"}
                ))
            
        return new_triggers
        return new_triggers