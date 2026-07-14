import json
import os

class SaveManager:
    def __init__(self):
        self.base_dir = os.getcwd() 
        self.save_file = os.path.join(self.base_dir, "escher_save.json")
        
        self.default_data = {
            "level": 1,
            "xp_day_current": 0,
            "xp_day_max": 100,
            "xp_life_current": 0,
            "xp_life_max": 1000,
            "tasks_completed": 0,
            "focus_minutes": 0,
            "logs_entered": 0,
            "momentum_index": 50,
            "equipped_slots": [], # Max 5 IDs
            "inventory": {
                "purge_filter": 0, "overclock": 0, "carbon_fiber": 0, "neural": 0, 
                "optics": 0, "frequency": 0, "k9_chasis": 0, "resonance_emitter": 0, 
                "adrenal": 0, "heatsink": 0
            },
            "ai_lore": {} # Stores the local LLM generated descriptions: {"k9_chasis": "Level 2: ..."}
        }

    def load(self):
        if not os.path.exists(self.save_file):
            self.save(self.default_data) 
            return self.default_data.copy()
            
        try:
            with open(self.save_file, "r") as f:
                data = json.load(f)
                if "inventory" not in data: data["inventory"] = self.default_data["inventory"].copy()
                if "equipped_slots" not in data: data["equipped_slots"] = []
                if "ai_lore" not in data: data["ai_lore"] = {}
                return {**self.default_data, **data} 
        except (json.JSONDecodeError, IOError):
            return self.default_data.copy()

    def save(self, data):
        try:
            with open(self.save_file, "w") as f:
                json.dump(data, f, indent=4)
        except IOError as e:
            print(f"CRITICAL: Failed to write save state. {e}")