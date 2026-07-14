from PyQt6.QtCore import QObject, pyqtSignal
from app.data.save_manager import SaveManager

class RewardEngine(QObject):
    # Signals to tell the StatsPanel to update its visuals
    xp_added = pyqtSignal(int, int, str) # current, max, type ('day' or 'life')
    stats_updated = pyqtSignal(dict)
    message_updated = pyqtSignal(str)

    def __init__(self):
        super().__init__()
        self.saver = SaveManager()
        self.state = self.saver.load()

    def handle_action(self, action_type, value):
        """The main gameplay loop trigger."""
        if action_type == "task_complete":
            self.state["tasks_completed"] += 1
            self.add_xp('day', 10)
            self.add_xp('life', 5)
            self.message_updated.emit("Task verified. Momentum rising.")
            
        elif action_type == "focus_session":
            self.state["focus_minutes"] += value
            self.add_xp('day', value * 2)
            self.add_xp('life', value)
            self.message_updated.emit(f"{value}m Focus sync complete.")
            
        elif action_type == "log_entry":
            self.state["logs_entered"] += 1
            self.add_xp('day', 15)
            self.message_updated.emit("Memory cache updated.")

        self._commit_state()

    def add_xp(self, xp_type, amount):
        """Handles the math and potential level-ups."""
        if xp_type == 'day':
            self.state["xp_day_current"] = min(self.state["xp_day_current"] + amount, self.state["xp_day_max"])
            self.xp_added.emit(self.state["xp_day_current"], self.state["xp_day_max"], 'day')
        elif xp_type == 'life':
            self.state["xp_life_current"] += amount
            # Basic level up logic: 1000 XP per level
            if self.state["xp_life_current"] >= self.state["xp_life_max"]:
                self.state["level"] += 1
                self.state["xp_life_current"] -= self.state["xp_life_max"]
                self.state["xp_life_max"] = int(self.state["xp_life_max"] * 1.2) # Next level is harder
                self.message_updated.emit("LEVEL UP ACHIEVED.")
            
            self.xp_added.emit(self.state["xp_life_current"], self.state["xp_life_max"], 'life')

    def hard_reset(self):
        """Wipes the slate clean."""
        self.state = self.saver.default_data.copy()
        self._commit_state()
        self.message_updated.emit("SYSTEM PURGED. STARTING FRESH.")

    def _commit_state(self):
        """Saves to disk and blasts the updated stats to the UI."""
        self.saver.save(self.state)
        self.stats_updated.emit(self.state)