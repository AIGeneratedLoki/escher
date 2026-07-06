from PyQt6.QtCore import QObject, pyqtSignal, pyqtSlot
from datetime import date
from . import config
from .state_manager import load_profile, save_profile

class RewardEngine(QObject):
    # Signals
    xp_added = pyqtSignal(int, int, int) 
    leveled_up = pyqtSignal(int)         
    stats_updated = pyqtSignal(dict)     
    message_updated = pyqtSignal(str)    # New signal for the motivational text

    def __init__(self):
        super().__init__()
        self.state = load_profile()
        self._check_daily_reset()

    def _check_daily_reset(self):
        today = str(date.today())
        last_sync = self.state["player"]["last_sync_date"]
        
        if today != last_sync:
            # Check if yesterday was a zero-XP day to handle Momentum decay gracefully
            if self.state["player"]["daily_xp"] == 0 and self.state["player"]["momentum_level"] > 1:
                self.state["player"]["momentum_level"] -= 1
                missed_yesterday = True
            else:
                missed_yesterday = False
                
            self.state["player"]["daily_xp"] = 0
            self.state["player"]["last_sync_date"] = today
            save_profile(self.state)
            
            # Broadcast the morning message based on yesterday's performance
            self._broadcast_message(missed_yesterday)
        else:
            # If opening the app later in the same day
            self._broadcast_message(False)

    def _broadcast_message(self, missed_yesterday: bool):
        """Generates the soft-streak motivational message."""
        momentum = self.state["player"]["momentum_level"]
        daily = self.state["player"]["daily_xp"]
        
        if missed_yesterday:
            msg = "> SYSTEM: Looks like you missed some targets yesterday. No stress—cooldown active. Let's just get back on track today."
        elif momentum > 1:
            msg = f"> SYSTEM: Momentum is surging at Level {momentum}. You are on a solid streak right now, keep it up!"
        elif daily > 0:
            msg = "> SYSTEM: Good start today. Keep logging actions to build your Momentum multiplier."
        else:
            msg = "> SYSTEM: Diagnostics clear. Ready to build momentum. Check off a habit to initialize."
            
        # We use a slight delay or emit directly depending on UI load order, 
        # but emitting here ensures the UI can request it or catch it.
        self.message_updated.emit(msg)

    @pyqtSlot()
    def hard_reset(self):
        """Temporary nuke function to clear all stats for testing."""
        self.state["player"] = {
            "level": 1, "total_xp": 0, "daily_xp": 0, 
            "momentum_level": 1, "last_sync_date": str(date.today())
        }
        self.state["stats"] = {
            "tasks_terminated": 0, "focus_minutes_total": 0, "journal_entries": 0
        }
        save_profile(self.state)
        
        # Broadcast the zeroes back to the UI
        self.xp_added.emit(0, 0, 0)
        self.stats_updated.emit(self.state["stats"])
        self.leveled_up.emit(1)
        self.message_updated.emit("> SYSTEM: MEMORY WIPE COMPLETE. ALL STATS RESET.")

    @pyqtSlot(str, int)
    def handle_action(self, action_type: str, custom_xp_modifier: int = 1):
        self._check_daily_reset() 
        
        base_xp = config.XP_VALUES.get(action_type, 10)
        
        # Grow momentum if you hit a good action and are at level 1
        if self.state["player"]["momentum_level"] < 5 and action_type in ["habit_completed", "task_completed_med", "task_completed_high"]:
            # Simplified growth: hitting major tasks naturally nudges momentum up
            # (In a full build, you'd trigger this on Daily Goal met)
            pass 
            
        momentum = 1.0 + (0.1 * self.state["player"]["momentum_level"])
        gained_xp = int((base_xp * custom_xp_modifier) * momentum)
        
        self._add_xp(gained_xp)
        self._update_specific_stat(action_type, custom_xp_modifier)
        
        # Give a quick hit of encouragement if they cross the daily goal
        if self.state["player"]["daily_xp"] >= config.DAILY_XP_GOAL:
            self.message_updated.emit("> SYSTEM: Daily XP goal achieved! Outstanding work. All systems nominal.")

    def _add_xp(self, amount: int):
        old_level = self.state["player"]["level"]
        
        self.state["player"]["total_xp"] += amount
        self.state["player"]["daily_xp"] += amount
        
        new_total = self.state["player"]["total_xp"]
        daily_total = self.state["player"]["daily_xp"]
        
        new_level = config.calculate_level(new_total)
        self.state["player"]["level"] = new_level
        
        save_profile(self.state)
        
        self.xp_added.emit(amount, new_total, daily_total)
        
        if new_level > old_level:
            self.leveled_up.emit(new_level)
            self.message_updated.emit(f"> SYSTEM: LEVEL UP ACHIEVED. You are now Level {new_level}.")

    def _update_specific_stat(self, action_type: str, amount: int):
        if "task" in action_type:
            self.state["stats"]["tasks_terminated"] += 1
        elif action_type == "focus_minute":
            self.state["stats"]["focus_minutes_total"] += amount
        elif action_type == "journal_entry":
            self.state["stats"]["journal_entries"] += 1
            
        save_profile(self.state)
        self.stats_updated.emit(self.state["stats"])