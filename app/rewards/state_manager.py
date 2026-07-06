import json
import os
from datetime import date

REWARDS_DIR = os.path.dirname(__file__)
APP_DIR = os.path.dirname(REWARDS_DIR)
ROOT_DIR = os.path.dirname(APP_DIR)
SAVE_FILE = os.path.join(ROOT_DIR, 'data', 'escher_profile.json')

DEFAULT_STATE = {
    "player": {
        "level": 1,
        "total_xp": 0,
        "daily_xp": 0,
        "momentum_level": 1,
        "last_sync_date": str(date.today())
    },
    "stats": {
        "tasks_terminated": 0,
        "focus_minutes_total": 0,
        "journal_entries": 0
    },
    "inventory": {
        "badges": [],
        "active_theme": "neon_blue_default"
    }
}

def load_profile() -> dict:
    os.makedirs(os.path.dirname(SAVE_FILE), exist_ok=True)
    if not os.path.exists(SAVE_FILE):
        return DEFAULT_STATE.copy()
    try:
        with open(SAVE_FILE, 'r') as f:
            state = json.load(f)
            # Failsafe if daily_xp is missing from an older save file
            if "daily_xp" not in state["player"]:
                state["player"]["daily_xp"] = 0
            return state
    except json.JSONDecodeError:
        return DEFAULT_STATE.copy()

def save_profile(state_data: dict):
    os.makedirs(os.path.dirname(SAVE_FILE), exist_ok=True)
    with open(SAVE_FILE, 'w') as f:
        json.dump(state_data, f, indent=4)