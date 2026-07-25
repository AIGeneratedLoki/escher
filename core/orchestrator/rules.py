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

@dataclass
class XPAward:
    base_xp: int
    multiplier: float
    bonus_xp: int
    total_xp: int
    reason: str

class XPEngine:
    @staticmethod
    def calculate_xp(event: Event) -> Optional[XPAward]:
        payload = event.payload
        app = event.app
        event_type = event.type

        base_xp = 0
        multiplier = 1.0
        bonus_xp = 0
        reasons = []

        # --- TODAY PANEL ---
        if app == "today" and event_type == "task.completed":
            impact = payload.get("impact_tier", 2)  # 1=High, 2=Medium, 3=Low
            if impact == 1:
                base_xp = 35
                reasons.append("High-Impact Task")
            elif impact == 3:
                base_xp = 5
                reasons.append("Micro-Task")
            else:
                base_xp = 15
                reasons.append("Standard Task")

            if payload.get("is_focus_locked"):
                multiplier *= 1.5
                reasons.append("Focus Bonus (1.5x)")

            rollover_days = payload.get("rollover_days", 0)
            if rollover_days >= 2:
                bonus_xp += rollover_days * 10
                reasons.append(f"Dragon Slayed ({rollover_days}d delayed)")

        # --- JOURNAL / BRAINDUMP ---
        elif app == "quick_capture" and event_type == "journal.created":
            words = payload.get("word_count", 0)
            if words >= 500:
                base_xp = 30
                reasons.append("Deep Dive Journal")
            elif words >= 100:
                base_xp = 15
                reasons.append("Standard Journal")
            else:
                base_xp = 5
                reasons.append("Braindump")

            if payload.get("is_night_owl"):
                bonus_xp += 15
                reasons.append("Night Owl Bonus")

        # --- FOCUS TIMER ---
        elif app == "focus" and event_type == "session.completed":
            duration = payload.get("duration_minutes", 25)
            if duration >= 60:
                base_xp = 60
                reasons.append("Deep Focus Session")
            elif duration >= 30:
                base_xp = 30
                reasons.append("Standard Focus Session")
            else:
                base_xp = 15
                reasons.append("Short Focus Session")

            if payload.get("flawless", False):
                bonus_xp += 15
                reasons.append("Flawless Execution")

        # --- HABITS ---
        elif app == "habits" and event_type == "habit.completed":
            difficulty = payload.get("difficulty", "medium")
            base_xp = 20 if difficulty == "hard" else 10
            reasons.append(f"{difficulty.capitalize()} Habit")

            if payload.get("is_bounce_back"):
                bonus_xp += 25
                reasons.append("Bounce-Back Bonus")

        # --- MEMORY VAULT ---
        elif app == "vault" and event_type == "item.created":
            base_xp = 5
            if payload.get("is_cross_linked"):
                bonus_xp += 10
                reasons.append("Cross-Link Bonus")

        # --- CHAT ---
        elif app == "chat" and event_type == "prompt.asked":
            base_xp = 5
            if payload.get("converted_to_action"):
                bonus_xp += 10
                reasons.append("Action Converted")

        if base_xp == 0 and bonus_xp == 0:
            return None

        total = int((base_xp * multiplier) + bonus_xp)
        return XPAward(base_xp, multiplier, bonus_xp, total, ", ".join(reasons))

class RuleEngine:
    def __init__(self, state: StateStore):
        self.state = state

    def evaluate_live_event(self, event: Event) -> Optional[Trigger]:
        # Process XP Calculation
        xp_award = XPEngine.calculate_xp(event)
        if xp_award:
            self.state.record_xp_award(event.user_id, event.app, event.type, xp_award)

        # Habit Rules
        if event.app == "habits" and event.type == "habit.completed":
            habit_name = event.payload.get("habit", "Unknown")
            daily_count = self.state.get_todays_completed_habits_count(event.user_id)
            
            if daily_count > 0 and daily_count % 3 == 0:
                return Trigger(f"habit_milestone_{daily_count}", event.app, 2, "praise", event.ts, event.user_id, {"habit_just_finished": habit_name, "total_today": daily_count})
        
        # Today Panel Tasks Rules
        if event.app == "today" and event.type == "task.completed":
            task_title = event.payload.get("task_title", "Unknown")
            daily_tasks = self.state.get_todays_completed_tasks_count(event.user_id)
            
            if daily_tasks > 0 and daily_tasks % 4 == 0:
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

        # Wednesday 9:00 PM - Enemy Generation Trigger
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

        # Friday 6:00 PM - Combat Unlock Trigger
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