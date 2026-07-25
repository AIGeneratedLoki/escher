import datetime
from PyQt6.QtCore import QObject, pyqtSignal
from core.orchestrator.transport import EventBus
from core.orchestrator.state import StateStore
from core.orchestrator.rules import RuleEngine
from core.orchestrator.policy import PolicyEngine
from core.orchestrator.llm_bridge import LLMBridge
from core.orchestrator.delivery import DeliveryRouter
from core.orchestrator.events import Event
from core.orchestrator.insights import Insight

class AssistantOrchestrator(QObject):
    stats_updated = pyqtSignal(dict)

    def __init__(self, db_path, parent=None):
        super().__init__(parent)
        self.bus = EventBus(db_path)
        self.state = StateStore(db_path)
        self.rules = RuleEngine(self.state)
        self.policy = PolicyEngine(db_path)
        self.llm = LLMBridge()
        self.delivery = DeliveryRouter()

        # Wire the event bus to the orchestrator logic
        self.bus.subscribe(self.handle_event)
        
        # Wire the background LLM worker to the delivery router
        self.llm.message_ready.connect(self._route_message)
        
        # --- NEW: State trackers for proactive features ---
        self.last_active_time = datetime.datetime.now()
        self.reminders_sent = set()
        # ------------------------------------------------
        
        print("[ORCHESTRATOR] Initialized and listening for events...")

    def _route_message(self, user_id, message):
        print(f"[ORCHESTRATOR] 🚀 Background generation complete. Sending to DeliveryRouter (Chat)...")
        self.delivery.send_to_chat(user_id, message)

    def handle_event(self, event: Event):
        # --- NEW: Update active time whenever an event hits the bus ---
        self.last_active_time = datetime.datetime.now()
        # --------------------------------------------------------------
        
        print(f"[ORCHESTRATOR] 📥 Received live event: {event.app} -> {event.type}")
        trigger = self.rules.evaluate_live_event(event)
        
        if trigger:
            print(f"[ORCHESTRATOR] 🎯 Rule matched! Trigger generated: {trigger.name}")
            self._process_trigger(trigger)
        else:
            print("[ORCHESTRATOR] 🛑 No rules matched this event. Discarding.")

        # --- NEW: Broadcast Stats to the UI ---
        total_xp = self.state.get_total_user_xp(event.user_id)
        habits_today = self.state.get_todays_completed_habits_count(event.user_id)
        
        metrics_payload = {
            "total_xp": total_xp,
            "habits_today": habits_today,
        }
        
        self.stats_updated.emit(metrics_payload)

    def run_periodic_checks(self, user_id: str):
        print(f"[ORCHESTRATOR] ⏰ Running periodic checks for {user_id}...")
        
        # 1. Evaluate your existing rules engine
        triggers = self.rules.evaluate_periodic(user_id)
        for t in triggers:
            self._process_trigger(t)

        # --- NEW: Hardcoded Proactive Logic ---
        now = datetime.datetime.now()
        current_time = now.strftime("%H:%M")
        day_of_week = now.weekday() # 0 = Mon, 2 = Wed

        # Time-Based Reminders
        if current_time == "13:00" and "loki_walk_1" not in self.reminders_sent:
            self.delivery.send_to_chat(user_id, "Hey! It's 1:00 PM. Perfect time to take Loki for his afternoon walk.")
            self.reminders_sent.add("loki_walk_1")
            
        elif current_time == "19:00" and "loki_walk_2" not in self.reminders_sent:
            self.delivery.send_to_chat(user_id, "Evening! Time for Loki's 7:00 PM walk.")
            self.reminders_sent.add("loki_walk_2")
            
        elif day_of_week == 2 and current_time == "12:00" and "pee_pad" not in self.reminders_sent:
            self.delivery.send_to_chat(user_id, "Just a quick heads up! It's noon on Wednesday—time to clean the pee pad.")
            self.reminders_sent.add("pee_pad")

        # Reset daily trackers at midnight so they can fire again tomorrow
        if current_time == "00:00":
            self.reminders_sent.clear()

        # Idle Summaries
        idle_hours = (now - self.last_active_time).total_seconds() / 3600
        if idle_hours > 4:
            self.delivery.send_to_chat(user_id, "Welcome back! The HUD is refreshed and ready whenever you are.")
            # Reset active time so it doesn't loop the welcome message
            self.last_active_time = now 
        # --------------------------------------

    def _process_trigger(self, trigger):
        insight = Insight(
            intent=trigger.name, 
            app=trigger.app, 
            severity=trigger.severity, 
            user_id=trigger.user_id, 
            payload=trigger.context
        )
        
        print("[ORCHESTRATOR] 🛡️ Checking policy engine...")
        if self.policy.should_notify(insight):
            print("[ORCHESTRATOR] ✅ Policy approved. Spinning up background LLM worker...")
            self.llm.generate_message(insight)
        else:
            print("[ORCHESTRATOR] ❌ Policy denied notification.")
            
    # --- NEW: Explicit UI Action Hooks ---
    def handle_user_action(self, user_id: str, action_type: str, details: str):
        """Allows front-end panels to explicitly push lightweight actions to the Orchestrator."""
        self.last_active_time = datetime.datetime.now() 
        
        if action_type == "habit_completed":
            self.delivery.send_to_chat(user_id, f"Great job knocking out: {details}! Keep up the good work.")