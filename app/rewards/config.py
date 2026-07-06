import math

# --- XP REWARDS ---
XP_VALUES = {
    "journal_entry": 15,
    "habit_completed": 25,
    "task_completed_low": 20,
    "task_completed_med": 50,
    "task_completed_high": 100,
    "focus_minute": 5,
    "all_habits_cleared": 150
}

# --- DAILY GOAL ---
DAILY_XP_GOAL = 250

# --- LEVELING MATH ---
def calculate_level(total_xp: int) -> int:
    """Standard RPG flattening curve. Level 1 starts at 0 XP."""
    if total_xp < 0:
        return 1
    return math.floor(math.sqrt(total_xp / 100.0)) + 1

def xp_for_next_level(current_level: int) -> int:
    """Calculates the total XP required to hit the *next* level."""
    return ((current_level) ** 2) * 100