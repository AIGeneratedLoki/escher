import os
import json
from datetime import datetime, timedelta
from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel, 
                             QPushButton, QSpacerItem, QSizePolicy, QFrame, 
                             QScrollArea, QStackedWidget, QLineEdit, QListWidget, QComboBox,
                             QDialog)
from PyQt6.QtCore import Qt, QSize, QTimer, pyqtSignal, QDate
from PyQt6.QtGui import QIcon, QPainter, QPixmap, QColor

from app.widgets.base_panel import BasePanel
from core.orchestrator.events import Event

class StreakBox(QWidget):
    """Custom widget to draw the streak background and overlay the text."""
    def __init__(self, count, assets_dir, parent=None):
        super().__init__(parent)
        self.count = count
        self.bg_img = os.path.join(assets_dir, "habits_streakbox.png").replace("\\", "/")
        
        self.setFixedSize(70, 24)
        
        # Keep background transparent so the paintEvent handles the image natively
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setStyleSheet("background: transparent;")
        
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 8, 0) # Push text slightly left
        layout.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        
        self.label = QLabel(str(self.count))
        self.label.setStyleSheet("color: white; font-size: 12px; font-weight: bold; background: transparent;")
        layout.addWidget(self.label)

    def paintEvent(self, event):
        if os.path.exists(self.bg_img):
            painter = QPainter(self)
            painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
            pixmap = QPixmap(self.bg_img)
            painter.drawPixmap(self.rect(), pixmap)

    def update_streak(self, count):
        self.count = count
        self.label.setText(str(self.count))


class HabitRow(QWidget):
    """A custom row widget for individual habits with alternating backgrounds."""
    def __init__(self, habit_name, is_completed, streak_count, is_highlighted, assets_dir, toggle_callback, parent=None):
        super().__init__(parent)
        self.habit_name = habit_name
        self.is_completed = is_completed
        self.streak_count = streak_count
        self.is_highlighted = is_highlighted
        self.assets_dir = assets_dir
        self.toggle_callback = toggle_callback
        
        self.bg_img = os.path.join(self.assets_dir, "habits_linesplit.png").replace("\\", "/")

        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setStyleSheet("background: transparent;")

        self.init_ui()

    def init_ui(self):
        layout = QHBoxLayout(self)
        layout.setContentsMargins(10, 4, 10, 4)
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
                font-weight: bold;
                border: none;
                padding: 4px 0px;
            }
        """)
        layout.addWidget(self.text_label)
        
        layout.addSpacerItem(QSpacerItem(40, 20, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum))

        # 3. Streak Counter
        self.streak_box = StreakBox(self.streak_count, self.assets_dir)
        layout.addWidget(self.streak_box)

        # Make clicking the text label also toggle the checkbox
        self.text_label.mousePressEvent = lambda event: self.toggle_state()
        self.update_icon()

    def paintEvent(self, event):
        """Draws the alternating gradient background natively."""
        if self.is_highlighted and os.path.exists(self.bg_img):
            painter = QPainter(self)
            painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
            pixmap = QPixmap(self.bg_img)
            painter.drawPixmap(self.rect(), pixmap)

    def toggle_state(self):
        self.is_completed = not self.is_completed
        self.update_icon()
        self.toggle_callback(self.habit_name, self.is_completed)

    def set_state(self, state):
        self.is_completed = state
        self.update_icon()

    def update_icon(self):
        icon_file = "bt_radio_on.png" if self.is_completed else "bt_radio_off.png"
        icon_path = os.path.join(self.assets_dir, icon_file)
        if os.path.exists(icon_path):
            self.check_btn.setIcon(QIcon(icon_path))
            self.check_btn.setIconSize(QSize(24, 24))

class DoubleCheckDialog(QDialog):
    """A dialog to confirm habits from the previous day."""
    def __init__(self, previous_date_str, previous_habits, definitions, assets_dir, parent=None):
        super().__init__(parent)
        self.previous_habits = previous_habits.copy()
        self.definitions = definitions
        self.assets_dir = assets_dir

        self.setWindowTitle("Confirm Previous Day")
        self.setModal(True)
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.Dialog)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setFixedSize(400, 500)

        bg_path = os.path.join(self.assets_dir, "habits_main_bg.png").replace("\\", "/")
        self.setStyleSheet(f"QDialog {{ border-image: url('{bg_path}'); }}")

        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(20, 20, 20, 20)

        title = QLabel(f"DOUBLE CHECK: {previous_date_str}")
        title.setStyleSheet("color: #00ffcc; font-size: 16px; font-weight: bold; background: transparent;")
        main_layout.addWidget(title)

        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_area.setStyleSheet("QScrollArea { background: transparent; border: none; }")
        scroll_area.viewport().setStyleSheet("background: transparent;")

        container = QWidget()
        self.rows_layout = QVBoxLayout(container)
        self.rows_layout.setSpacing(2)
        self.rows_layout.addSpacerItem(QSpacerItem(20, 40, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Expanding))
        scroll_area.setWidget(container)
        main_layout.addWidget(scroll_area)

        self.habit_rows = []
        all_habits = [h for habits in self.definitions.values() for h in habits]
        for i, habit in enumerate(all_habits):
            is_checked = self.previous_habits.get(habit, False)
            row = HabitRow(habit, is_checked, 0, (i % 2 == 1), self.assets_dir, self.on_habit_toggled)
            row.streak_box.hide() # No need to show streaks here
            self.habit_rows.append(row)
            self.rows_layout.insertWidget(self.rows_layout.count() - 1, row)

        finalize_btn = QPushButton("FINALIZE PREVIOUS DAY")
        finalize_btn.setStyleSheet("""
            QPushButton {
                background-color: #00ffcc;
                color: black;
                font-weight: bold;
                padding: 10px;
                border: none;
            }
            QPushButton:hover { background-color: #ffffff; }
        """)
        finalize_btn.clicked.connect(self.accept)
        main_layout.addWidget(finalize_btn)

    def on_habit_toggled(self, habit_name, is_completed):
        self.current_state[habit_name] = is_completed
        self.save_state()

        # --- NEW: ORCHESTRATION LAYER ---
        if self.orchestrator:
            event_type = "habit.completed" if is_completed else "habit.uncompleted"
            self.orchestrator.bus.publish(Event(
                app="habits", 
                type=event_type, 
                user_id="rick",
                payload={"habit": habit_name}, 
                context={}
            ))
            
            # --- NEW: Trigger Immediate AI Feedback ---
            if is_completed:
                self.orchestrator.handle_user_action("rick", "habit_completed", habit_name)
            # ----------------------------------------

    def get_finalized_habits(self):
        return self.previous_habits

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.fillRect(self.rect(), QColor(0, 0, 0, 180))
        super().paintEvent(event)

class HabitsPanel(BasePanel):
    
    # Bulk XP signal for midnight batch processing
    action_triggered = pyqtSignal(str, int)

    def __init__(self, parent=None, orchestrator=None):
        # Pass the background image back to BasePanel so it handles the main frame drawing
        super().__init__(title=None, bg_image="assets/habits_main_bg.png", parent=parent)
        
        self.orchestrator = orchestrator # <-- NEW
        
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
        self.streaks = {} 
        self.habit_rows = [] 
        self.active_date = datetime.now().date()
        
        # Midnight Rollover Watchdog
        self.rollover_timer = QTimer(self)
        self.rollover_timer.timeout.connect(self.check_day_rollover)
        self.rollover_timer.start(60000)

        self.ensure_data_files()
        self.load_data()
        self.init_ui() # This will now trigger check_day_rollover

    def paintEvent(self, event):
        if self.size().width() <= 0 or self.size().height() <= 0:
            return
            
        if self.bg_image and os.path.exists(self.bg_image):
            painter = QPainter(self)
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
            
            pixmap = QPixmap(self.bg_image)
            painter.drawPixmap(self.rect(), pixmap.scaled(
                self.size(), 
                Qt.AspectRatioMode.IgnoreAspectRatio, 
                Qt.TransformationMode.SmoothTransformation
            ))

    def ensure_data_files(self):
        if not os.path.exists(self.defs_file):
            defaults = {
                "AM": ["Take meds.", "Brush teeth.", "Get dressed.", "Eat breakfast", "Grab keys, phone, wallet.", "Set alarms or reminders."],
                "DAY": ["Clear out inbox", "Eat lunch.", "Drink water.", "Feed Loki", "Walk Loki #1", "Walk Loki #2"],
                "PM": ["Take night meds.", "Shower.", "Set out meds, keys, wallet, and phone.", "Go to bed on time. 12am"]
            }
            with open(self.defs_file, 'w') as f:
                json.dump(defaults, f, indent=4)
                
        if not os.path.exists(self.state_file):
            yesterday = (datetime.now().date() - timedelta(days=1)).strftime("%Y-%m-%d")
            initial_state = {
                "last_processed_date": yesterday, 
                "completed": {}, 
                "streaks": {}
            }
            with open(self.state_file, 'w') as f:
                json.dump(initial_state, f, indent=4)

    def load_data(self):
        with open(self.defs_file, 'r') as f:
            self.habit_definitions = json.load(f)
            
        # Purge old JSON if it uses "Morning" instead of "AM"
        if "Morning" in self.habit_definitions:
            os.remove(self.defs_file)
            if os.path.exists(self.state_file):
                os.remove(self.state_file)
            self.ensure_data_files()
            with open(self.defs_file, 'r') as f:
                self.habit_definitions = json.load(f)
            
        with open(self.state_file, 'r') as f:
            state_data = json.load(f)

        today_str = self.active_date.strftime("%Y-%m-%d")
        all_habits = []
        for habits in self.habit_definitions.values():
            all_habits.extend(habits)

        self.streaks = state_data.get("streaks", {})
        last_processed_str = state_data.get("last_processed_date", "")

        # If the last processed date is today, we are good. Load today's state.
        if last_processed_str == today_str:
            self.current_state = state_data.get("completed", {})
        else:
            # Otherwise, we are on a new day. Load an empty state for today.
            # The check_day_rollover will handle the previous day's data.
            self.current_state = {habit: False for habit in all_habits}

        for habit in all_habits:
            if habit not in self.current_state:
                self.current_state[habit] = False
            if habit not in self.streaks:
                self.streaks[habit] = 0

    def save_state(self):
        today_str = self.active_date.strftime("%Y-%m-%d")
        payload = {
            "last_processed_date": today_str,
            "completed": self.current_state,
            "streaks": self.streaks
        }
        with open(self.state_file, 'w') as f:
            json.dump(payload, f, indent=4)

    def save_definitions(self):
        """Writes the updated AM/DAY/PM definitions back to the JSON file."""
        with open(self.defs_file, 'w') as f:
            json.dump(self.habit_definitions, f, indent=4)

    def create_tab_button(self, norm_img, press_img):
        btn = QPushButton()
        btn.setFixedSize(65, 35)
        btn.setCursor(Qt.CursorShape.PointingHandCursor)
        btn.setCheckable(True)
        
        norm_path = os.path.join(self.assets_dir, norm_img).replace("\\", "/")
        press_path = os.path.join(self.assets_dir, press_img).replace("\\", "/")
        
        # Single quotes added to protect against spaces in Windows directory paths
        btn.setStyleSheet(f"""
            QPushButton {{
                border-image: url('{norm_path}') 0 0 0 0 stretch stretch;
                background: transparent;
            }}
            QPushButton:checked, QPushButton:pressed {{
                border-image: url('{press_path}') 0 0 0 0 stretch stretch;
            }}
        """)
        return btn

    def init_ui(self):
        # 1. Header Navigation Layout
        nav_layout = QHBoxLayout()
        nav_layout.setContentsMargins(10, 0, 10, 10)
        
        self.btn_am = self.create_tab_button("bt_habits_AM_norm.png", "bt_habits_AM_press.png")
        self.btn_day = self.create_tab_button("bt_habits_DAY_norm.png", "bt_habits_DAY_press.png")
        self.btn_pm = self.create_tab_button("bt_habits_PM_norm.png", "bt_habits_PM_press.png")
        
        nav_layout.addWidget(self.btn_am)
        nav_layout.addWidget(self.btn_day)
        nav_layout.addWidget(self.btn_pm)
        nav_layout.addSpacerItem(QSpacerItem(40, 20, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum))
        
        # Edit Button
        self.btn_edit = self.create_tab_button("bt_habits_edit_norm.png", "bt_habits_edit_press.png")
        self.btn_edit.setFixedSize(40, 35)
        self.btn_edit.clicked.connect(self.toggle_edit_mode)
        nav_layout.addWidget(self.btn_edit)
        
        self.layout.addLayout(nav_layout)
        
        # 2. View Stack (Index 0: Task Lists, Index 1: Edit Mode)
        self.view_stack = QStackedWidget()
        self.layout.addWidget(self.view_stack)
        
        # --- TASK LIST VIEW ---
        self.task_view_widget = QWidget()
        task_view_layout = QVBoxLayout(self.task_view_widget)
        task_view_layout.setContentsMargins(0, 0, 0, 0)
        
        # Sub-header labels
        subheader_layout = QHBoxLayout()
        self.routine_label = QLabel("AM ROUTINE")
        self.routine_label.setStyleSheet("color: white; font-weight: bold; border-bottom: 2px solid white;")
        streak_label = QLabel("STREAKS")
        streak_label.setStyleSheet("color: white; font-weight: bold; border-bottom: 2px solid white;")
        
        subheader_layout.addWidget(self.routine_label)
        subheader_layout.addSpacerItem(QSpacerItem(40, 20, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum))
        subheader_layout.addWidget(streak_label)
        task_view_layout.addLayout(subheader_layout)

        # Scroll Area for tasks
        self.scroll_area = QScrollArea()
        self.scroll_area.setWidgetResizable(True)
        self.scroll_area.setStyleSheet("QScrollArea { background: transparent; border: none; }")
        self.scroll_area.viewport().setStyleSheet("background: transparent;")
        
        self.rows_container = QWidget()
        self.rows_container.setStyleSheet("background: transparent;")
        self.rows_layout = QVBoxLayout(self.rows_container)
        self.rows_layout.setContentsMargins(0, 5, 0, 0)
        self.rows_layout.setSpacing(2)
        
        self.scroll_area.setWidget(self.rows_container)
        task_view_layout.addWidget(self.scroll_area)
        self.view_stack.addWidget(self.task_view_widget)
        
        # --- EDIT MODE VIEW ---
        self.edit_view_widget = QWidget()
        edit_layout = QVBoxLayout(self.edit_view_widget)
        edit_layout.setContentsMargins(0,0,0,0)
        edit_label = QLabel("EDIT HABITS")
        edit_label.setStyleSheet("color: #00ffcc; font-weight: bold;")
        edit_layout.addWidget(edit_label)
        
        self.edit_list = QListWidget()
        self.edit_list.setStyleSheet("background: rgba(0,0,0,100); color: white; border: 1px solid #00ffcc;")
        self.edit_list.itemClicked.connect(self.on_edit_item_selected) 
        edit_layout.addWidget(self.edit_list)
        
        edit_controls = QHBoxLayout()
        
        self.edit_cat_combo = QComboBox()
        self.edit_cat_combo.addItems(["AM", "DAY", "PM"])
        self.edit_cat_combo.setStyleSheet("background: rgba(255,255,255,20); color: white; padding: 5px;")
        
        self.new_task_input = QLineEdit()
        self.new_task_input.setStyleSheet("background: rgba(255,255,255,20); color: white; padding: 5px;")
        
        self.btn_add_task = QPushButton("ADD")
        self.btn_update_task = QPushButton("UPDATE")
        self.btn_remove_task = QPushButton("REMOVE")
        
        for btn in [self.btn_add_task, self.btn_update_task, self.btn_remove_task]:
            btn.setStyleSheet("background: #00ffcc; color: black; font-weight: bold; padding: 5px;")
            
        self.btn_add_task.clicked.connect(self.add_habit)
        self.btn_update_task.clicked.connect(self.update_habit)
        self.btn_remove_task.clicked.connect(self.remove_habit)
            
        edit_controls.addWidget(self.edit_cat_combo)
        edit_controls.addWidget(self.new_task_input)
        edit_controls.addWidget(self.btn_add_task)
        edit_controls.addWidget(self.btn_update_task)
        edit_controls.addWidget(self.btn_remove_task)
        edit_layout.addLayout(edit_controls)
        
        self.view_stack.addWidget(self.edit_view_widget)
        
        # --- BULLETPROOF CONNECTIONS ---
        self.btn_am.clicked.connect(lambda checked=False: self.switch_tab(0))
        self.btn_day.clicked.connect(lambda checked=False: self.switch_tab(1))
        self.btn_pm.clicked.connect(lambda checked=False: self.switch_tab(2))
        
        self.switch_tab(0)
        QTimer.singleShot(100, self.check_day_rollover) # Check for rollover after UI is built

    def switch_tab(self, tab_id):
        """Rebuilds the list based on the selected time of day."""
        categories = ["AM", "DAY", "PM"]
        active_cat = categories[tab_id]
        self.routine_label.setText(f"{active_cat} ROUTINE")
        
        # Manually enforce the visual check states
        self.btn_am.setChecked(tab_id == 0)
        self.btn_day.setChecked(tab_id == 1)
        self.btn_pm.setChecked(tab_id == 2)
        
        # Clear existing rows AND spacers completely
        while self.rows_layout.count():
            item = self.rows_layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.deleteLater()
                
        self.habit_rows.clear()
        
        # Re-populate rows for the selected category
        habits = self.habit_definitions.get(active_cat, [])
        for index, habit in enumerate(habits):
            is_checked = self.current_state.get(habit, False)
            streak = self.streaks.get(habit, 0)
            is_even = (index % 2 == 1) # Alternating gradient logic
            
            row = HabitRow(habit, is_checked, streak, is_even, self.assets_dir, self.on_habit_toggled)
            self.habit_rows.append(row)
            self.rows_layout.addWidget(row)
            
        # Add a single spacer at the very bottom to push everything up
        self.rows_layout.addSpacerItem(QSpacerItem(20, 40, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Expanding))

    def on_habit_toggled(self, habit_name, is_completed):
        self.current_state[habit_name] = is_completed
        self.save_state()

        # --- NEW: ORCHESTRATION LAYER ---
        if self.orchestrator:
            event_type = "habit.completed" if is_completed else "habit.uncompleted"
            self.orchestrator.bus.publish(Event(
                app="habits", 
                type=event_type, 
                user_id="rick",
                payload={"habit": habit_name}, 
                context={}
            ))

    def toggle_edit_mode(self):
        if self.view_stack.currentIndex() == 0:
            self.view_stack.setCurrentIndex(1)
            self.edit_list.clear()
            for cat, items in self.habit_definitions.items():
                for item in items:
                    self.edit_list.addItem(f"[{cat}] {item}")
        else:
            self.view_stack.setCurrentIndex(0)
            # Safely determine the active tab based on explicit widget states
            current_tab = 0
            if self.btn_day.isChecked(): current_tab = 1
            elif self.btn_pm.isChecked(): current_tab = 2
            
            self.switch_tab(current_tab)

    def on_edit_item_selected(self, item):
        text = item.text()
        if "]" in text:
            cat_part, task_part = text.split("]", 1)
            cat = cat_part.replace("[", "").strip()
            task = task_part.strip()
            
            index = self.edit_cat_combo.findText(cat)
            if index >= 0:
                self.edit_cat_combo.setCurrentIndex(index)
            self.new_task_input.setText(task)

    def add_habit(self):
        cat = self.edit_cat_combo.currentText()
        task = self.new_task_input.text().strip()
        if not task: return
        
        if task not in self.habit_definitions.get(cat, []):
            if cat not in self.habit_definitions:
                self.habit_definitions[cat] = []
            self.habit_definitions[cat].append(task)
            self.save_definitions()
            self.edit_list.addItem(f"[{cat}] {task}")
            
            if task not in self.current_state:
                self.current_state[task] = False
            if task not in self.streaks:
                self.streaks[task] = 0
            self.save_state()
            
            self.new_task_input.clear()

    def update_habit(self):
        selected = self.edit_list.currentItem()
        if not selected: return
        
        old_text = selected.text()
        if "]" not in old_text: return
        
        old_cat = old_text.split("]")[0].replace("[", "").strip()
        old_task = old_text.split("]", 1)[1].strip()
        
        new_cat = self.edit_cat_combo.currentText()
        new_task = self.new_task_input.text().strip()
        if not new_task: return
        
        if old_task in self.habit_definitions.get(old_cat, []):
            self.habit_definitions[old_cat].remove(old_task)
            
        if new_cat not in self.habit_definitions:
            self.habit_definitions[new_cat] = []
        self.habit_definitions[new_cat].append(new_task)
        
        was_completed = self.current_state.pop(old_task, False)
        old_streak = self.streaks.pop(old_task, 0)
        
        self.current_state[new_task] = was_completed
        self.streaks[new_task] = old_streak
        
        self.save_definitions()
        self.save_state()
        
        selected.setText(f"[{new_cat}] {new_task}")
        self.new_task_input.clear()

    def remove_habit(self):
        selected = self.edit_list.currentItem()
        if not selected: return
        
        text = selected.text()
        if "]" not in text: return
        
        cat = text.split("]")[0].replace("[", "").strip()
        task = text.split("]", 1)[1].strip()
        
        if task in self.habit_definitions.get(cat, []):
            self.habit_definitions[cat].remove(task)
            self.save_definitions()
            
        self.current_state.pop(task, None)
        self.streaks.pop(task, None)
        self.save_state()
        
        row = self.edit_list.row(selected)
        self.edit_list.takeItem(row)
        self.new_task_input.clear()

    def check_day_rollover(self):
        """Midnight processing: Updates streaks, calculates daily XP payload, resets boxes."""
        with open(self.state_file, 'r') as f:
            state_data = json.load(f)

        last_processed_date_str = state_data.get("last_processed_date", "")
        
        if not last_processed_date_str:
            # If the date is missing (e.g., from an old state file), assume yesterday
            # to safely trigger the rollover logic without crashing.
            last_processed_date = datetime.now().date() - timedelta(days=1)
        else:
            last_processed_date = QDate.fromString(last_processed_date_str, "yyyy-MM-dd").toPyDate()

        today = datetime.now().date()

        if today > last_processed_date:
            # A new day has started and the previous day hasn't been processed.
            previous_day_habits = state_data.get("completed", {})

            dialog = DoubleCheckDialog(last_processed_date_str, previous_day_habits, self.habit_definitions, self.assets_dir, self)
            if dialog.exec():
                finalized_habits = dialog.get_finalized_habits()
                daily_xp = 0

                # Now, calculate streaks based on the finalized habits
                for habit, is_completed in finalized_habits.items():
                    if is_completed:
                        self.streaks[habit] = self.streaks.get(habit, 0) + 1
                        daily_xp += 1
                        
                        # --- NEW: Emit Streak Update ---
                        if self.orchestrator:
                            self.orchestrator.bus.publish(Event(
                                app="habits", type="habit.streak_updated", user_id="rick",
                                payload={"habit": habit, "streak": self.streaks[habit]}, context={}
                            ))
                    else:
                        # Only reset streak if the habit existed on that day
                        if habit in self.streaks:
                            old_streak = self.streaks[habit]
                            self.streaks[habit] = 0
                            
                            # --- NEW: Emit Missed & Broken Streaks ---
                            if self.orchestrator:
                                self.orchestrator.bus.publish(Event(
                                    app="habits", type="habit.missed", user_id="rick",
                                    payload={"habit": habit}, context={}
                                ))
                                if old_streak > 0:
                                    self.orchestrator.bus.publish(Event(
                                        app="habits", type="habit.streak_broken", user_id="rick",
                                        payload={"habit": habit, "lost_streak": old_streak}, context={}
                                    ))

                # Set current state to a fresh, empty day
                all_habits = [h for habits in self.habit_definitions.values() for h in habits]
                self.current_state = {habit: False for habit in all_habits}
                self.active_date = today

                # Save the newly processed state
                self.save_state()

                if daily_xp > 0:
                    self.action_triggered.emit("daily_habits_rollover", daily_xp)

                # Refresh the UI to show the new empty day
                current_tab = 0
                if self.btn_day.isChecked(): current_tab = 1
                elif self.btn_pm.isChecked(): current_tab = 2
                self.switch_tab(current_tab)