import os
import json
from datetime import datetime
from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel, 
                             QPushButton, QSpacerItem, QSizePolicy, QFrame, QScrollArea)
from PyQt6.QtCore import Qt, QSize, QTimer, pyqtSignal
from PyQt6.QtGui import QIcon

from app.widgets.base_panel import BasePanel

class HabitRow(QWidget):
    """A custom row widget for individual habits for frictionless checking."""
    def __init__(self, habit_name, is_completed, assets_dir, toggle_callback, parent=None):
        super().__init__(parent)
        self.habit_name = habit_name
        self.is_completed = is_completed
        self.assets_dir = assets_dir
        self.toggle_callback = toggle_callback

        self.init_ui()

    def init_ui(self):
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 2, 0, 2)
        layout.setSpacing(12)

        # 1. Custom Radio Button
        self.check_btn = QPushButton(self)
        self.check_btn.setFixedSize(30, 30)
        self.check_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.check_btn.setStyleSheet("QPushButton { background: transparent; border: none; }")
        self.check_btn.clicked.connect(self.toggle_state)
        layout.addWidget(self.check_btn)

        # 2. Habit Text Label
        self.text_label = QLabel(self.habit_name)
        self.text_label.setCursor(Qt.CursorShape.PointingHandCursor)
        self.text_label.setWordWrap(True)
        self.text_label.setStyleSheet("""
            QLabel {
                background: transparent;
                color: #ffffff;
                font-size: 13px;
                border: none;
                padding: 4px 0px;
            }
        """)
        layout.addWidget(self.text_label)
        
        layout.addSpacerItem(QSpacerItem(40, 20, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum))

        # Make clicking the text label also toggle the checkbox
        self.text_label.mousePressEvent = lambda event: self.toggle_state()

        self.update_icon()

    def toggle_state(self):
        self.is_completed = not self.is_completed
        self.update_icon()
        self.toggle_callback(self.habit_name, self.is_completed)

    def set_state(self, state):
        """Forces the row into a specific state (useful for the global reset)."""
        self.is_completed = state
        self.update_icon()

    def update_icon(self):
        icon_file = "bt_radio_on.png" if self.is_completed else "bt_radio_off.png"
        icon_path = os.path.join(self.assets_dir, icon_file)
        if os.path.exists(icon_path):
            self.check_btn.setIcon(QIcon(icon_path))
            self.check_btn.setIconSize(QSize(24, 24))


class HabitsPanel(BasePanel):
    
    # The signal that fires when a habit is completed to send XP
    action_triggered = pyqtSignal(str, int)

    def __init__(self, parent=None):
        super().__init__(title=None, bg_image="assets/habits_bg.png", parent=parent)
        
        # Paths Setup
        BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        self.assets_dir = os.path.join(BASE_DIR, "assets").replace("\\", "/")
        self.data_dir = os.path.join(BASE_DIR, "data").replace("\\", "/")
        
        self.defs_file = os.path.join(self.data_dir, "habit_definitions.json")
        self.state_file = os.path.join(self.data_dir, "habit_state.json")
        
        os.makedirs(self.data_dir, exist_ok=True)
        
        # State Data
        self.habit_definitions = {}
        self.current_state = {}
        self.habit_rows = [] # Keeps track of the UI widgets to reset them globally
        self.active_date = datetime.now().date()
        
        # Midnight Rollover Watchdog (Checks every 60 seconds)
        self.rollover_timer = QTimer(self)
        self.rollover_timer.timeout.connect(self.check_day_rollover)
        self.rollover_timer.start(60000)

        self.ensure_data_files()
        self.load_data()
        self.init_ui()

    def ensure_data_files(self):
        """Creates default tracking files formatted by category."""
        if not os.path.exists(self.defs_file):
            defaults = {
                "Morning": [
                    "Take meds.",
                    "Brush teeth.",
                    "Get dressed.",
                    "Eat breakfast",
                    "Grab keys, phone, wallet.",
                    "Set alarms or reminders."
                ],
                "Day": [
                    "Clear out inbox",
                    "Eat lunch.",
                    "Drink water.",
                    "Take breaks instead of forgetting to pause.",
                    "Keep track of time so you do not run late.",
                    "Eat a snack if you skipped food earlier.",
                    "Feed Loki",
                    "Walk Loki #1",
                    "Walk Loki #2"
                ],
                "Night": [
                    "Take night meds.",
                    "Shower.",
                    "Don’t Eat a ton of crap before bed",
                    "Set out meds, keys, wallet, and phone.",
                    "Charge devices.",
                    "Go to bed on time. 12am"
                ]
            }
            with open(self.defs_file, 'w') as f:
                json.dump(defaults, f, indent=4)
                
        if not os.path.exists(self.state_file):
            initial_state = {"date": "", "completed": {}}
            with open(self.state_file, 'w') as f:
                json.dump(initial_state, f, indent=4)

    def load_data(self):
        """Loads permanent definitions and today's volatile check states."""
        with open(self.defs_file, 'r') as f:
            self.habit_definitions = json.load(f)
            
        # --- DEFENSIVE FAILSAFE ---
        if isinstance(self.habit_definitions, list):
            os.remove(self.defs_file)
            if os.path.exists(self.state_file):
                os.remove(self.state_file)
            self.ensure_data_files()
            with open(self.defs_file, 'r') as f:
                self.habit_definitions = json.load(f)
        # --------------------------
            
        with open(self.state_file, 'r') as f:
            state_data = json.load(f)
            
        today_str = self.active_date.strftime("%Y-%m-%d")
        
        all_habits = []
        for category, habits in self.habit_definitions.items():
            all_habits.extend(habits)
        
        # If the date in the JSON doesn't match today, reset the completion states
        if state_data.get("date") != today_str:
            self.current_state = {habit: False for habit in all_habits}
            self.save_state()
        else:
            self.current_state = state_data.get("completed", {})
            for habit in all_habits:
                if habit not in self.current_state:
                    self.current_state[habit] = False

    def save_state(self):
        """Commits the daily completion array to disk."""
        today_str = self.active_date.strftime("%Y-%m-%d")
        payload = {
            "date": today_str,
            "completed": self.current_state
        }
        with open(self.state_file, 'w') as f:
            json.dump(payload, f, indent=4)

    def init_ui(self):
        # 1. Header Area Layout
        header_layout = QHBoxLayout()
        header_layout.setContentsMargins(0, 0, 0, 0)
        
        self.progress_label = QLabel()
        self.progress_label.setStyleSheet("color: #00ffcc; font-size: 16px; font-weight: bold; padding-bottom: 5px; background: transparent;")
        header_layout.addWidget(self.progress_label)
        
        header_layout.addSpacerItem(QSpacerItem(40, 20, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum))
        
        # Add the Clear Button
        self.clear_btn = QPushButton()
        self.clear_btn.setFixedSize(80, 28) # Adjust dimensions if needed to match the graphic
        self.clear_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        
        norm_path = os.path.join(self.assets_dir, "bt_clr_norm.png").replace("\\", "/")
        press_path = os.path.join(self.assets_dir, "bt_clr_press.png").replace("\\", "/")
        
        # QSS to handle image swapping for standard and pressed states
        self.clear_btn.setStyleSheet(f"""
            QPushButton {{
                border-image: url({norm_path}) 0 0 0 0 stretch stretch;
                background: transparent;
            }}
            QPushButton:pressed {{
                border-image: url({press_path}) 0 0 0 0 stretch stretch;
            }}
        """)
        self.clear_btn.clicked.connect(self.reset_all_habits)
        header_layout.addWidget(self.clear_btn)
        
        self.layout.addLayout(header_layout)
        
        # 2. Scroll Area
        self.scroll_area = QScrollArea()
        self.scroll_area.setWidgetResizable(True)
        self.scroll_area.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.scroll_area.setStyleSheet("QScrollArea { background: transparent; border: none; }")
        self.scroll_area.viewport().setStyleSheet("background: transparent;")
        
        # 3. Main container inside the scroll area
        self.rows_container = QWidget()
        self.rows_container.setStyleSheet("background: transparent;")
        self.rows_layout = QVBoxLayout(self.rows_container)
        self.rows_layout.setContentsMargins(0, 0, 0, 0)
        self.rows_layout.setSpacing(15)
        
        # 4. Build the continuous dark boxes for each category
        for category, habits in self.habit_definitions.items():
            category_frame = QFrame()
            category_frame.setObjectName("CategoryBox")
            
            # --- STRIPPED SOLID BACKGROUND HERE ---
            category_frame.setStyleSheet("""
                QFrame#CategoryBox {
                    background-color: transparent;
                    border: none;
                }
            """)
            
            cat_layout = QVBoxLayout(category_frame)
            cat_layout.setContentsMargins(15, 15, 15, 15)
            cat_layout.setSpacing(4)
            
            cat_label = QLabel(category.upper())
            cat_label.setStyleSheet("color: #00ffcc; font-size: 15px; font-weight: bold; background: transparent; border: none; padding-bottom: 5px;")
            cat_layout.addWidget(cat_label)
            
            for habit in habits:
                is_checked = self.current_state.get(habit, False)
                row = HabitRow(habit, is_checked, self.assets_dir, self.on_habit_toggled)
                self.habit_rows.append(row) # Track the row for bulk resetting
                cat_layout.addWidget(row)
                
            self.rows_layout.addWidget(category_frame)
            
        self.rows_layout.addSpacerItem(QSpacerItem(20, 40, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Expanding))
        
        self.scroll_area.setWidget(self.rows_container)
        self.layout.addWidget(self.scroll_area)
        
        self.update_progress_display()

    def on_habit_toggled(self, habit_name, is_completed):
        """Callback fired when a user interacts with a HabitRow."""
        self.current_state[habit_name] = is_completed
        self.save_state()
        self.update_progress_display()
        
        # Transmit the signal to the Reward Engine if the habit is checked off
        if is_completed:
            self.action_triggered.emit("habit_completed", 1)

    def reset_all_habits(self):
        """Wipes the slate clean for a new day or manual clearing."""
        # Wipe backend state
        for habit in self.current_state:
            self.current_state[habit] = False
            
        # Update UI visually
        for row in self.habit_rows:
            row.set_state(False)
            
        self.save_state()
        self.update_progress_display()

    def check_day_rollover(self):
        """Called every 60 seconds to detect midnight."""
        actual_current_date = datetime.now().date()
        
        if actual_current_date > self.active_date:
            self.active_date = actual_current_date
            # Trigger full reset, which also saves the new date into the state file
            self.reset_all_habits()

    def update_progress_display(self):
        """Calculates and updates the 'X / Y done' display."""
        total = len(self.current_state)
        completed = sum(1 for status in self.current_state.values() if status)
        
        if total == 0:
            self.progress_label.setText("NO HABITS CONFIGURED")
        elif completed == total:
            self.progress_label.setText("ALL DONE - GREAT WORK")
        else:
            self.progress_label.setText(f"{completed} / {total} DONE")