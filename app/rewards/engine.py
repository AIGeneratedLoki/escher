import random
import requests
from PyQt6.QtCore import QObject, pyqtSignal, QThread
from data.save_manager import SaveManager

# --- BACKGROUND AI WORKER ---
class AILoreWorker(QThread):
    lore_received = pyqtSignal(str, str)

    def __init__(self, chip_id, level, model_name="gemma-4-e4b"):
        super().__init__()
        self.chip_id = chip_id
        self.level = level
        self.model_name = model_name
        self.api_url = "http://127.0.0.1:1234/v1/chat/completions"

    def run(self):
        prompt = (
            f"System Instruction: You are Escher. Generate a punchy, 2-sentence tactical "
            f"description for a cybernetic hardware upgrade called '{self.chip_id.upper()}' at Level {self.level}. "
            f"Tone: Gritty, 90s sci-fi horror. NO space themes. NO blacksmithing references."
        )
        payload = {
            "model": self.model_name,
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0.7,
            "max_tokens": 60
        }
        try:
            resp = requests.post(self.api_url, json=payload, timeout=10)
            if resp.status_code == 200:
                text = resp.json()["choices"][0]["message"]["content"].strip()
                self.lore_received.emit(self.chip_id, text)
            else:
                self.lore_received.emit(self.chip_id, f"Level {self.level} active. Neural link degraded.")
        except:
            self.lore_received.emit(self.chip_id, f"Level {self.level} active. Offline mode.")


class RewardEngine(QObject):
    xp_added = pyqtSignal(int, int, str)
    stats_updated = pyqtSignal(dict)
    message_updated = pyqtSignal(str)
    loot_conflict_triggered = pyqtSignal(str, int) 

    def __init__(self):
        super().__init__()
        self.saver = SaveManager()
        self.state = self.saver.load()
        self.ai_workers = []

    def handle_action(self, action_type, value):
        points_earned = 0
        
        if action_type == "task_complete":
            self.state["tasks_completed"] += 1
            self.add_xp('day', 10)
            self.add_xp('life', 5)
            self.message_updated.emit("Task verified. Momentum rising.")
            points_earned = 1
            if self.state["tasks_completed"] % 5 == 0: self.roll_loot()
            
        elif action_type == "focus_session":
            old_focus = self.state.get("focus_minutes", 0)
            self.state["focus_minutes"] += value
            points_earned = value // 15 # 1 Hex Point per 15 mins of focus
            if (old_focus // 60) < (self.state["focus_minutes"] // 60): self.roll_loot()
            
        elif action_type == "log_entry":
            self.state["logs_entered"] += 1
            self.add_xp('day', 15)
            self.message_updated.emit("Memory cache updated.")
            points_earned = 2

        # --- DAILY HEX PROGRESSION ---
        if points_earned > 0:
            current_hex = self.state.get("daily_hex_points", 0)
            bonus_claimed = self.state.get("daily_hex_bonus_claimed", False)
            new_hex = min(10, current_hex + points_earned)
            self.state["daily_hex_points"] = new_hex

            if new_hex == 10 and not bonus_claimed:
                self.state["daily_hex_bonus_claimed"] = True
                self.add_xp('life', 50)
                self.message_updated.emit("DAILY HEX COMPLETE. +50 XP. BONUS HARDWARE DROP.")
                self.roll_loot()
                
        self._commit_state()

    def add_xp(self, xp_type, amount):
        if xp_type == 'life':
            self.state["xp_life_current"] = self.state.get("xp_life_current", 0) + amount
            if self.state["xp_life_current"] >= self.state.get("xp_life_max", 1000):
                self.state["level"] = self.state.get("level", 1) + 1
                self.state["xp_life_current"] -= self.state["xp_life_max"]
                self.state["xp_life_max"] = int(self.state["xp_life_max"] * 1.2)
                self.roll_loot()
            self.xp_added.emit(self.state["xp_life_current"], self.state["xp_life_max"], 'life')

    def roll_loot(self):
        upgrades = list(self.state["inventory"].keys())
        drop = random.choice(upgrades)
        
        new_level = self.state["inventory"].get(drop, 0) + 1
        self.state["inventory"][drop] = new_level
        self.request_ai_flavor(drop, new_level)
        
        equipped = self.state.get("equipped_slots", [])
        if drop in equipped:
            self.message_updated.emit(f"UPGRADE PROTOCOL: {drop.upper()} LVL {new_level}")
            self._commit_state()
        else:
            if len(equipped) < 5:
                equipped.append(drop) 
                self.state["equipped_slots"] = equipped
                self.message_updated.emit(f"NEW HARDWARE SLOTTED: {drop.upper()}")
                self._commit_state()
            else:
                self.loot_conflict_triggered.emit(drop, new_level)

    def request_ai_flavor(self, chip_id, level):
        self.state["ai_lore"][chip_id] = f"Authenticating Level {level} neural link..."
        self._commit_state()
        
        worker = AILoreWorker(chip_id, level)
        worker.lore_received.connect(self._on_lore_ready)
        self.ai_workers.append(worker)
        worker.start()

    def _on_lore_ready(self, chip_id, text):
        self.state["ai_lore"][chip_id] = text
        self._commit_state()
        
        # Clean up dead threads
        self.ai_workers = [w for w in self.ai_workers if w.isRunning()]

    def swap_equipped_chip(self, new_chip, replaced_chip):
        equipped = self.state["equipped_slots"]
        if replaced_chip in equipped:
            idx = equipped.index(replaced_chip)
            equipped[idx] = new_chip
            self.state["equipped_slots"] = equipped
            self._commit_state()

    def hard_reset(self):
        self.state = self.saver.default_data.copy()
        self._commit_state()
        self.message_updated.emit("SYSTEM PURGED. STARTING FRESH.")

    def _commit_state(self):
        self.saver.save(self.state)
        self.stats_updated.emit(self.state)