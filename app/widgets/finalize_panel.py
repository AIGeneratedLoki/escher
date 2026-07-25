import os
import json
import calendar
from datetime import datetime
from PyQt6.QtWidgets import (QWidget, QLabel, QPushButton, QVBoxLayout, 
                             QHBoxLayout, QGridLayout, QScrollArea, QCheckBox)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QPixmap, QPainter, QColor

class FinalizePanel(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("FinalizePanel")
        
        # --- SCALE FACTOR ---
        self.scale = 0.98 
        
        self.setFixedSize(self.s(1180), self.s(890)) 
        
        self.base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        self.assets_dir = os.path.join(self.base_dir, "assets").replace("\\", "/")
        
        self.bg_image_path = os.path.join(self.assets_dir, "final_frame.png")
        
        self.init_ui()

    # --- SCALING HELPERS ---
    def s(self, value):
        return int(value * self.scale)

    def s_rect(self, x, y, w, h):
        return self.s(x), self.s(y), self.s(w), self.s(h)

    def paintEvent(self, event):
        painter = QPainter(self)
        if os.path.exists(self.bg_image_path):
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
            pixmap = QPixmap(self.bg_image_path)
            painter.drawPixmap(self.rect(), pixmap.scaled(self.size(), Qt.AspectRatioMode.IgnoreAspectRatio, Qt.TransformationMode.SmoothTransformation))
        else:
            painter.fillRect(self.rect(), QColor(50, 0, 0, 230))

    def mousePressEvent(self, event):
        event.accept()

    def init_ui(self):
        # --- 1. HABITS ZONE ---
        self.habits_container = QScrollArea(self)
        self.habits_container.setGeometry(*self.s_rect(60, 240, 220, 420)) 
        
        # Apply custom scrollbar styling
        self.habits_container.setStyleSheet(f"""
            QScrollArea {{ background: transparent; border: none; }}
            QScrollArea > QWidget > QWidget {{ background: transparent; }}
            
            QScrollBar:vertical {{
                border: none;
                background-image: url({self.assets_dir}/final_tasks_scrollbar.png);
                background-repeat: repeat-y;
                background-position: center;
                width: {self.s(12)}px;
                margin: 0px;
            }}
            QScrollBar::handle:vertical {{
                border-image: url({self.assets_dir}/final_scrollbar_handle.png);
                min-height: {self.s(30)}px;
            }}
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0px; }}
            QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{ background: none; }}
        """)
        
        self.habits_widget = QWidget()
        
        # Absolute transparency attributes to kill the dark grey box
        self.habits_container.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.habits_container.viewport().setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.habits_widget.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        
        self.habits_layout = QVBoxLayout(self.habits_widget)
        self.habits_layout.setSpacing(self.s(15)) 
        self.habits_container.setWidget(self.habits_widget)
        self.habits_container.setWidgetResizable(True)
        self.load_habits()

        # --- 2. CALENDAR ZONE ---
        self.calendar_bg = QLabel(self)
        self.calendar_bg.setGeometry(*self.s_rect(320, 100, 470, 400)) 
        self.calendar_bg.setStyleSheet(f"border-image: url({self.assets_dir}/final_calendar.png) 0 0 0 0 stretch stretch; background: transparent;")
        
        self.calendar_container = QWidget(self)
        self.calendar_layout = QGridLayout(self.calendar_container)
        self.calendar_layout.setSpacing(0)
        self.build_calendar()

        # --- 3. GOOGLE TASKS / EVENTS ZONE ---
        self.events_bg = QLabel(self)
        self.events_bg.setGeometry(*self.s_rect(330, 590, 410, 270)) 
        self.events_bg.setStyleSheet(f"border-image: url({self.assets_dir}/final_events_frame.png) 0 0 0 0 stretch stretch; background: transparent;")
        
        self.events_container = QScrollArea(self)
        self.events_container.setGeometry(*self.s_rect(370, 630, 290, 140)) 
        self.events_container.setStyleSheet("background: transparent; border: none;")
        self.events_widget = QWidget()
        self.events_layout = QVBoxLayout(self.events_widget)
        self.events_container.setWidget(self.events_widget)
        self.events_container.setWidgetResizable(True)
        self.load_google_tasks()

        # --- 4. STATS ZONE ---
        self.stats_bg = QLabel(self)
        self.stats_bg.setGeometry(*self.s_rect(765, 100, 385, 385)) 
        self.stats_bg.setStyleSheet(f"border-image: url({self.assets_dir}/final_stats_frame.png) 0 0 0 0 stretch stretch; background: transparent;")
        
        self.stats_container = QWidget(self)
        self.stats_container.setGeometry(*self.s_rect(820, 170, 300, 300)) 
        self.stats_layout = QVBoxLayout(self.stats_container)
        self.load_stats()

        # --- 5. REWARDS ZONE ---
        self.rewards_bg = QLabel(self)
        self.rewards_bg.setGeometry(*self.s_rect(780, 620, 370, 220)) 
        self.rewards_bg.setStyleSheet(f"border-image: url({self.assets_dir}/final_rewards_frame.png) 0 0 0 0 stretch stretch; background: transparent;")
        
        self.rewards_container = QWidget(self)
        self.rewards_container.setGeometry(*self.s_rect(740, 650, 300, 130)) 
        self.rewards_layout = QHBoxLayout(self.rewards_container)
        self.rewards_layout.setContentsMargins(0,0,0,0)
        self.load_pending_reward()

        # Raise the functional containers so they aren't blocked by their backgrounds
        self.calendar_bg.raise_()
        self.calendar_container.raise_()
        self.events_bg.raise_()
        self.events_container.raise_()
        self.stats_bg.raise_()
        self.stats_container.raise_()
        self.rewards_bg.raise_()
        self.rewards_container.raise_()
        self.habits_container.raise_()
        
        # Finally, raise the month/year label so it renders on top!
        self.lbl_month_year.raise_()

    # --- DATA LOADING METHODS ---
    def load_habits(self):
        # 1. Build the correct path to the JSON file
        self.habit_file = os.path.join(self.base_dir, "data", "habit_state.json")
        self.full_state = {}
        
        # 2. Read the JSON data safely
        if os.path.exists(self.habit_file):
            with open(self.habit_file, "r") as f:
                try:
                    self.full_state = json.load(f)
                except json.JSONDecodeError:
                    self.full_state = {}
        
        if not isinstance(self.full_state, dict):
            self.full_state = {"completed": {}}
            
        # 3. FORCE targeting the "completed" dictionary specifically
        completed_dict = self.full_state.get("completed", {})
        
        # Fallback with your COMPLETE list if the completed dict is missing/empty
        # Fallback with your COMPLETE list if the completed dict is missing/empty
        if not completed_dict:
            completed_dict = {
                "[AM] Take meds.": False,
                "[AM] Eat breakfast": False,
                "[AM] Feed Loki": False,
                "[AM] Walk Loki #1": False,
                "[AM] Grab keys, phone, wallet.": False,
                "[MD] Eat lunch.": False,
                "[ALL] Drink water.": False,
                "[PM] Walk Loki #2": False,
                "[PM] Clear out inbox": False,
                "[PM] Set out meds, keys, wallet, and phone.": False,
                "[PM] Set alarms or reminders.": False,
                "[PM] Shower.": False,
                "[PM] Brush Teeth": False,
                "[PM] Take night meds.": False,
                "[PM] Go to bed on time. 12am": False
            }
            self.full_state["completed"] = completed_dict

        # 4. Generate the UI for each habit in the dictionary
        for habit_name, is_completed in completed_dict.items():
            row_widget = QWidget()
            row_layout = QHBoxLayout(row_widget)
            row_layout.setContentsMargins(0, 0, 0, 0)
            row_layout.setSpacing(self.s(10))

            checkbox = QCheckBox()
            checkbox.setChecked(bool(is_completed))
            checkbox.setCursor(Qt.CursorShape.PointingHandCursor)
            
            checkbox.setStyleSheet(f"""
                QCheckBox {{ background: transparent; }}
                QCheckBox::indicator {{
                    width: {self.s(18)}px;
                    height: {self.s(18)}px;
                }}
                QCheckBox::indicator:unchecked {{
                    image: url({self.assets_dir}/final_tasks_radio_off.png);
                }}
                QCheckBox::indicator:checked {{
                    image: url({self.assets_dir}/final_tasks_radio_on.png);
                }}
            """)

            lbl = QLabel(habit_name)
            lbl.setWordWrap(True) # Ensure long text wraps
            
            if is_completed:
                lbl.setStyleSheet(f"color: #777777; font-size: {self.s(13)}px; font-weight: bold; text-decoration: line-through; background: transparent;")
            else:
                lbl.setStyleSheet(f"color: white; font-size: {self.s(13)}px; font-weight: bold; text-decoration: none; background: transparent;")

            checkbox.toggled.connect(lambda checked, l=lbl, h_name=habit_name: self.toggle_habit(checked, l, h_name))

            # --- THE ALIGNMENT FIX ---
            # Add checkbox with NO stretch, aligned to top
            row_layout.addWidget(checkbox, 0, Qt.AlignmentFlag.AlignTop)
            
            # Add label WITH stretch (1) so it doesn't squish, aligned to top
            row_layout.addWidget(lbl, 1, Qt.AlignmentFlag.AlignTop)

            self.habits_layout.addWidget(row_widget)
        
        self.habits_layout.addStretch()

    def toggle_habit(self, checked, label, habit_name):
        """Dynamically applies strikethrough and saves to the JSON file safely."""
        # Update the visual text
        if checked:
            label.setStyleSheet(f"color: #777777; font-size: {self.s(13)}px; font-weight: bold; text-decoration: line-through; background: transparent;")
        else:
            label.setStyleSheet(f"color: white; font-size: {self.s(13)}px; font-weight: bold; text-decoration: none; background: transparent;")
            
        # Update the specific key in the completed dictionary
        if "completed" not in self.full_state:
            self.full_state["completed"] = {}
            
        self.full_state["completed"][habit_name] = checked
        
        # Save the updated data directly back to the JSON file
        try:
            with open(self.habit_file, "w") as f:
                json.dump(self.full_state, f, indent=4)
        except Exception as e:
            print(f"Failed to save habits to JSON: {e}")

    def build_calendar(self):
        now = datetime.now()
        cal = calendar.monthcalendar(now.year, now.month)
        
        # Ensure the container geometry is set just ONCE, outside the loop
        self.calendar_container.setGeometry(*self.s_rect(315, 190, 460, 300))

        # Loop through the calendar data
        for row, week in enumerate(cal):
            for col, day in enumerate(week):
                if day != 0:
                    lbl = QLabel(str(day))
                    
                    lbl.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignHCenter)
                    
                    default_style = f"color: white; font-size: {self.s(14)}px; padding-top: {self.s(8)}px;"
                    special_style = f"color: white; font-size: {self.s(14)}px; border-bottom: {self.s(2)}px solid #ff0055; padding-top: {self.s(8)}px;"
                    
                    if day in [14, 25]: 
                        lbl.setStyleSheet(special_style)
                    else:
                        lbl.setStyleSheet(default_style)
                        
                    self.calendar_layout.addWidget(lbl, row, col)

        # Format the date to something like "JULY 2026"
        month_year_text = now.strftime("%B %Y").upper()
        
        self.lbl_month_year = QLabel(month_year_text, self)
        
        # Adjust X and Y here if it needs to slide left/right or up/down
        self.lbl_month_year.setGeometry(*self.s_rect(345, 110, 300, 40)) 
        
        self.lbl_month_year.setStyleSheet(f"""
            color: #00ffcc; 
            font-family: 'CoNthrax'; 
            font-size: {self.s(28)}px; 
            font-weight: bold; 
            background: transparent;
        """)
        
        self.lbl_month_year.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        self.lbl_month_year.show()

    def load_google_tasks(self):
        test_task = QLabel("PRIORITY: Finalize Etsy Listing")
        test_task.setStyleSheet(f"color: #ffaa00; font-weight: bold; font-size: {self.s(12)}px;")
        self.events_layout.addWidget(test_task)
        self.events_layout.addStretch()

    def load_stats(self):
        stats = [
            "DAILY // Data Vaulted: 4 | Code Cycles: 12",
            "\nWEEKLY // Focus Mins: 345 | Habits: 88%",
            "\nLIFETIME // Max Streak: 14 | Total XP: 45,200"
        ]
        for s in stats:
            lbl = QLabel(s)
            lbl.setStyleSheet(f"color: white; font-size: {self.s(13)}px;")
            self.stats_layout.addWidget(lbl)
            
        self.stats_layout.addStretch()
        
        # Added XP Label here where it belongs with the stats container
        self.lbl_xp = QLabel("XP: 12000 / 16000", self.stats_container)
        self.lbl_xp.setStyleSheet(f"color: #00ffcc; font-weight: bold; font-family: 'CoNthrax'; font-size: {self.s(14)}px;")
        self.stats_layout.addWidget(self.lbl_xp, alignment=Qt.AlignmentFlag.AlignBottom)

    def load_pending_reward(self):
        reward_icon = QLabel()
        reward_icon.setPixmap(QPixmap(f"{self.assets_dir}/Icon_arc_revolver.png").scaled(self.s(64), self.s(64)))
        
        reward_info = QLabel("ARC REVOLVER\n+2 DEX | +5% Crit")
        reward_info.setStyleSheet(f"color: white; font-weight: bold; font-family: 'CoNthrax'; font-size: {self.s(12)}px;")
        
        btn_equip = QPushButton("EQUIP")
        btn_equip.setStyleSheet(f"background-color: #00ffcc; color: black; font-weight: bold; padding: {self.s(5)}px; border-radius: {self.s(4)}px; font-size: {self.s(12)}px;")
        
        btn_trash = QPushButton("TRASH")
        btn_trash.setStyleSheet(f"background-color: #333333; color: white; padding: {self.s(5)}px; border-radius: {self.s(4)}px; font-size: {self.s(12)}px;")
        
        self.rewards_layout.addWidget(reward_icon)
        self.rewards_layout.addWidget(reward_info)
        self.rewards_layout.addWidget(btn_equip)
        self.rewards_layout.addWidget(btn_trash)
        self.rewards_layout.addStretch()