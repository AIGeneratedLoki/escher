import os
import json
import calendar
from datetime import datetime
from PyQt6.QtWidgets import (QWidget, QLabel, QPushButton, QVBoxLayout, 
                             QHBoxLayout, QGridLayout, QScrollArea, QCheckBox, QFrame)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QPixmap, QPainter, QColor

# --- TOP LEVEL IMPORT ---
from core.orchestrator.events import Event

class FinalizePanel(QWidget):
    def __init__(self, parent=None, today_panel=None, orchestrator=None):
        super().__init__(parent)
        self.setObjectName("FinalizePanel")
        
        # Save the references
        self.today_panel = today_panel 
        self.orchestrator = orchestrator
        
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
        self.events_container.setGeometry(*self.s_rect(370, 630, 310, 200)) 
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
        self.rewards_container.setGeometry(*self.s_rect(810, 630, 330, 200)) 
        self.rewards_layout = QHBoxLayout(self.rewards_container)
        self.rewards_layout.setContentsMargins(0,0,0,0)
        self.load_pending_reward()

        self.calendar_bg.raise_()
        self.calendar_container.raise_()
        self.events_bg.raise_()
        self.events_container.raise_()
        self.stats_bg.raise_()
        self.stats_container.raise_()
        self.rewards_bg.raise_()
        self.rewards_container.raise_()
        self.habits_container.raise_()
        self.lbl_month_year.raise_()

    # --- LIVE METRICS UPDATE ---
    def update_hud_metrics(self, data: dict):
        total_xp = data.get("total_xp", 0)
        if hasattr(self, 'lbl_xp'):
            self.lbl_xp.setText(f"XP: {total_xp:,} / 16000")

    # --- DATA LOADING METHODS ---
    def load_habits(self):
        self.habit_file = os.path.join(self.base_dir, "data", "habit_state.json")
        self.full_state = {}
        
        if os.path.exists(self.habit_file):
            with open(self.habit_file, "r") as f:
                try:
                    self.full_state = json.load(f)
                except json.JSONDecodeError:
                    self.full_state = {}
        
        if not isinstance(self.full_state, dict):
            self.full_state = {"completed": {}}
            
        completed_dict = self.full_state.get("completed", {})
        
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
            lbl.setWordWrap(True)
            
            if is_completed:
                lbl.setStyleSheet(f"color: #777777; font-size: {self.s(13)}px; font-weight: bold; text-decoration: line-through; background: transparent;")
            else:
                lbl.setStyleSheet(f"color: white; font-size: {self.s(13)}px; font-weight: bold; text-decoration: none; background: transparent;")

            checkbox.toggled.connect(lambda checked, l=lbl, h_name=habit_name: self.toggle_habit(checked, l, h_name))

            row_layout.addWidget(checkbox, 0, Qt.AlignmentFlag.AlignTop)
            row_layout.addWidget(lbl, 1, Qt.AlignmentFlag.AlignTop)

            self.habits_layout.addWidget(row_widget)
        
        self.habits_layout.addStretch()

    def toggle_habit(self, checked, label, habit_name):
        if checked:
            label.setStyleSheet(f"color: #777777; font-size: {self.s(13)}px; font-weight: bold; text-decoration: line-through; background: transparent;")
        else:
            label.setStyleSheet(f"color: white; font-size: {self.s(13)}px; font-weight: bold; text-decoration: none; background: transparent;")
            
        if "completed" not in self.full_state:
            self.full_state["completed"] = {}
            
        self.full_state["completed"][habit_name] = checked
        
        try:
            with open(self.habit_file, "w") as f:
                json.dump(self.full_state, f, indent=4)
        except Exception as e:
            print(f"Failed to save habits to JSON: {e}")
            
        # --- ORCHESTRATOR XP FIRING ---
        if self.orchestrator:
            event_type = "habit.completed" if checked else "habit.uncompleted"
            event = Event(
                app="habits",
                type=event_type,
                user_id="rick",
                payload={"habit": habit_name},
                context={"panel": "finalize_panel"}
            )
            self.orchestrator.handle_event(event)

    def build_calendar(self):
        now = datetime.now()
        cal = calendar.monthcalendar(now.year, now.month)
        
        self.calendar_container.setGeometry(*self.s_rect(315, 190, 460, 300))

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

        month_year_text = now.strftime("%B %Y").upper()
        
        self.lbl_month_year = QLabel(month_year_text, self)
        self.lbl_month_year.setGeometry(*self.s_rect(345, 110, 300, 40)) 
        self.lbl_month_year.setStyleSheet(f"color: #00ffcc; font-family: 'CoNthrax'; font-size: {self.s(28)}px; font-weight: bold; background: transparent;")
        self.lbl_month_year.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        self.lbl_month_year.show()

    def load_google_tasks(self):
        # 1. Clear out any old widgets in the layout to prevent ghosting
        for i in reversed(range(self.events_layout.count())): 
            widget = self.events_layout.itemAt(i).widget()
            if widget is not None:
                widget.setParent(None)

        # 2. Fetch the live events from Google
        events = self.get_six_months_of_events() 
        
        if not events:
            lbl = QLabel("No upcoming events found, or awaiting Google Sync.")
            lbl.setStyleSheet(f"color: #777777; font-size: {self.s(12)}px; font-style: italic;")
            lbl.setWordWrap(True)
            self.events_layout.addWidget(lbl)
            self.events_layout.addStretch()
            return

        # 3. Load our Pinned Events list
        self.pinned_file = os.path.join(self.base_dir, "data", "pinned_events.json")
        pinned_titles = []
        if os.path.exists(self.pinned_file):
            try:
                with open(self.pinned_file, 'r') as f:
                    pinned_titles = json.load(f).get("pinned", [])
            except:
                pass

        # 4. Sort events into Pinned and Regular
        pinned_events = []
        regular_events = []
        for event in events:
            if event['title'] in pinned_titles:
                pinned_events.append(event)
            else:
                regular_events.append(event)

        # 5. Render Pinned Events First
        for event in pinned_events:
            self.render_event_item(event, is_pinned=True)

        # 6. Render Regular Events Below
        for event in regular_events:
            self.render_event_item(event, is_pinned=False)
            
        self.events_layout.addStretch()

    def render_event_item(self, event, is_pinned):
        """Helper method to construct the UI for a single event."""
        event_widget = QWidget()
        event_layout = QHBoxLayout(event_widget)
        event_layout.setContentsMargins(0, 0, 0, 0)
        
        # Text Column
        text_layout = QVBoxLayout()
        text_layout.setSpacing(self.s(4))
        
        date_lbl = QLabel(event['date'])
        # Highlight pinned dates in bright pink to make them stand out
        date_color = "#ff0055" if is_pinned else "#00ffcc"
        date_lbl.setStyleSheet(f"color: {date_color}; font-size: {self.s(10)}px; font-family: 'CoNthrax'; background: transparent;")
        
        title_lbl = QLabel(event['title'])
        title_lbl.setStyleSheet(f"color: white; font-size: {self.s(12)}px; font-weight: bold; background: transparent;")
        title_lbl.setWordWrap(True) 
        
        text_layout.addWidget(date_lbl)
        text_layout.addWidget(title_lbl)
        
        # Pin Button Column
        btn_pin = QPushButton("📌" if is_pinned else "📍")
        btn_pin.setFixedSize(self.s(24), self.s(24))
        # Fade out unpinned icons so they aren't distracting
        btn_opacity = "1.0" if is_pinned else "0.3"
        btn_pin.setStyleSheet(f"background: transparent; border: none; font-size: {self.s(14)}px; opacity: {btn_opacity};")
        btn_pin.setCursor(Qt.CursorShape.PointingHandCursor)
        
        # Pass the exact title string to the toggle function
        btn_pin.clicked.connect(lambda _, t=event['title']: self.toggle_pin(t))
        
        event_layout.addLayout(text_layout)
        event_layout.addWidget(btn_pin, alignment=Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignRight)
        
        self.events_layout.addWidget(event_widget)
        
        # Add a subtle separator line
        line = QFrame()
        line.setFrameShape(QFrame.Shape.HLine)
        line.setStyleSheet(f"background-color: #333333; max-height: {self.s(1)}px; margin-top: {self.s(4)}px; margin-bottom: {self.s(4)}px;")
        self.events_layout.addWidget(line)

    def toggle_pin(self, title):
        """Adds or removes an event title from the pinned JSON file, then refreshes."""
        data = {"pinned": []}
        if os.path.exists(self.pinned_file):
            try:
                with open(self.pinned_file, 'r') as f:
                    data = json.load(f)
            except:
                pass
                
        if title in data.get("pinned", []):
            data["pinned"].remove(title)
        else:
            if "pinned" not in data:
                data["pinned"] = []
            data["pinned"].append(title)
            
        # Ensure the data directory exists just in case
        os.makedirs(os.path.dirname(self.pinned_file), exist_ok=True)
        
        with open(self.pinned_file, 'w') as f:
            json.dump(data, f, indent=4)
            
        # Immediately refresh the list so the UI updates
        self.load_google_tasks()

    def get_six_months_of_events(self):
        if not self.today_panel or not self.today_panel.creds:
            return []
            
        try:
            from googleapiclient.discovery import build
            from dateutil.relativedelta import relativedelta
            
            service = build('calendar', 'v3', credentials=self.today_panel.creds)
            now = datetime.now().astimezone()
            end = now + relativedelta(months=6) 
            
            raw_events = service.events().list(
                calendarId='rickrice2nd@gmail.com', 
                timeMin=now.isoformat(), 
                timeMax=end.isoformat(), 
                singleEvents=True, 
                orderBy='startTime'
            ).execute().get('items', [])
            
            formatted_events = []
            for event in raw_events:
                start = event['start'].get('dateTime', event['start'].get('date'))
                try:
                    if 'T' in start:
                        dt = datetime.fromisoformat(start.replace('Z', '+00:00'))
                        date_str = dt.strftime('%B %d, %Y - %I:%M %p').upper() 
                    else:
                        dt = datetime.strptime(start, '%Y-%m-%d')
                        date_str = dt.strftime('%B %d, %Y - All Day').upper()
                except Exception: 
                    date_str = start[:10]
                
                event_title = event.get('summary', 'Event')
                formatted_events.append({"date": date_str, "title": event_title})
                
            return formatted_events
            
        except Exception as e:
            print(f"FinalizePanel Calendar Sync Error: {e}")
            return []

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
        
        self.lbl_xp = QLabel("XP: 12000 / 16000", self.stats_container)
        self.lbl_xp.setStyleSheet(f"color: #00ffcc; font-weight: bold; font-family: 'CoNthrax'; font-size: {self.s(14)}px;")
        self.stats_layout.addWidget(self.lbl_xp, alignment=Qt.AlignmentFlag.AlignBottom)

    def load_pending_reward(self):
        # --- TEST DATA SETUP ---
        self.current_test_idx = 0
        
        # 1. Point to the universal JSON file in your data folder
        loot_file = os.path.join(self.base_dir, "data", "loot_table.json")
        
        # 2. Load the JSON and combine the categories into one test list
        try:
            with open(loot_file, "r") as f:
                master_loot = json.load(f)
                
            self.test_rewards = (
                master_loot.get("weapons", []) + 
                master_loot.get("items", []) + 
                master_loot.get("upgrades", [])
            )
        except Exception as e:
            print(f"Failed to load loot_table.json: {e}")
            # Safe fallback so the UI doesn't crash if the file is missing
            self.test_rewards = [{"tier": 1, "type": "ERROR", "name": "FILE MISSING", "stats": "Check JSON", "icon_img": ""}]

        # 0. Reward Type (Tiny text above title)
        self.lbl_reward_type = QLabel("", self.rewards_container)
        self.lbl_reward_type.setStyleSheet(f"color: #ffaa00; font-weight: bold; font-family: 'CoNthrax'; font-size: {self.s(9)}px; background: transparent;")
        self.lbl_reward_type.setGeometry(self.s(25), self.s(2), self.s(150), self.s(15))

        # 1. Reward Name 
        self.lbl_reward_name = QLabel("", self.rewards_container)
        self.lbl_reward_name.setStyleSheet(f"color: white; font-weight: bold; font-family: 'CoNthrax'; font-size: {self.s(16)}px; background: transparent;")
        self.lbl_reward_name.setGeometry(self.s(25), self.s(15), self.s(200), self.s(25))
        
        # 2. Reward Stats 
        self.lbl_reward_stats = QLabel("", self.rewards_container)
        self.lbl_reward_stats.setStyleSheet(f"color: white; font-family: 'CoNthrax'; font-size: {self.s(11)}px; background: transparent;")
        self.lbl_reward_stats.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignTop)
        self.lbl_reward_stats.setGeometry(self.s(190), self.s(15), self.s(120), self.s(35))
        
        # 3. Reward Image 
        self.lbl_reward_icon = QLabel(self.rewards_container)
        self.lbl_reward_icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_reward_icon.setGeometry(self.s(10), self.s(45), self.s(310), self.s(115))
        
        # 4. Equip Button
        btn_equip = QPushButton("EQUIP", self.rewards_container)
        btn_equip.setStyleSheet(f"background-color: #00ffcc; color: black; font-family: 'CoNthrax'; font-weight: bold; padding: {self.s(2)}px; border-radius: {self.s(2)}px; font-size: {self.s(12)}px;")
        btn_equip.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_equip.setGeometry(self.s(185), self.s(160), self.s(75), self.s(25))
        
        # 5. Trash Button
        btn_trash = QPushButton("TRASH", self.rewards_container) 
        btn_trash.setStyleSheet(f"background-color: #333333; color: white; font-family: 'CoNthrax'; font-weight: bold; padding: {self.s(2)}px; border-radius: {self.s(2)}px; font-size: {self.s(10)}px;")
        btn_trash.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_trash.setGeometry(self.s(265), self.s(160), self.s(50), self.s(25))

        # --- NEW: Tier Icon (Bottom Left) ---
        self.lbl_reward_tier = QLabel(self.rewards_container)
        self.lbl_reward_tier.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_reward_tier.setStyleSheet("background: transparent;")
        self.lbl_reward_tier.setGeometry(self.s(10), self.s(160), self.s(25), self.s(25))

        # --- 6. TINY TESTER BUTTONS (Shifted slightly right to make room for tier icon) ---
        btn_prev = QPushButton("<", self.rewards_container)
        btn_prev.setStyleSheet(f"background-color: #222222; color: #00ffcc; font-weight: bold; border-radius: {self.s(2)}px;")
        btn_prev.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_prev.setGeometry(self.s(40), self.s(160), self.s(25), self.s(25))
        btn_prev.clicked.connect(lambda: self.cycle_test_reward(-1))

        btn_next = QPushButton(">", self.rewards_container)
        btn_next.setStyleSheet(f"background-color: #222222; color: #00ffcc; font-weight: bold; border-radius: {self.s(2)}px;")
        btn_next.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_next.setGeometry(self.s(70), self.s(160), self.s(25), self.s(25))
        btn_next.clicked.connect(lambda: self.cycle_test_reward(1))

        # Initialize the first reward
        self.cycle_test_reward(0)

    def cycle_test_reward(self, direction):
        # Update index and loop back around if it goes out of bounds
        self.current_test_idx = (self.current_test_idx + direction) % len(self.test_rewards)
        reward = self.test_rewards[self.current_test_idx]
        
        # Update the UI text
        self.lbl_reward_type.setText(f"[ {reward.get('type', 'ITEM')} ]") 
        self.lbl_reward_name.setText(reward.get("name", "Unknown"))
        self.lbl_reward_stats.setText(reward.get("stats", ""))
        
        # Attempt to load the weapon image (UPDATED TO icon_img)
        img_name = reward.get("icon_img", "")
        img_path = os.path.join(self.assets_dir, img_name).replace("\\", "/")
        
        if img_name and os.path.exists(img_path):
            pixmap = QPixmap(img_path)
            scaled_pixmap = pixmap.scaled(self.s(310), self.s(115), Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
            self.lbl_reward_icon.setPixmap(scaled_pixmap)
        else:
            self.lbl_reward_icon.clear()
            self.lbl_reward_icon.setText(f"[ MISSING: {img_name} ]")
            self.lbl_reward_icon.setStyleSheet(f"color: #ff0055; font-family: 'CoNthrax'; font-size: {self.s(14)}px; background: transparent;")
            
        # Attempt to load the tier icon
        tier = reward.get("tier", 1)
        tier_img_path = os.path.join(self.assets_dir, f"icon_Tier_{tier}.png").replace("\\", "/")
        if os.path.exists(tier_img_path):
            tier_pixmap = QPixmap(tier_img_path)
            scaled_tier = tier_pixmap.scaled(self.s(25), self.s(25), Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
            self.lbl_reward_tier.setPixmap(scaled_tier)
            self.lbl_reward_tier.setText("")
        else:
            # Fallback if the tier image is missing
            self.lbl_reward_tier.clear()
            self.lbl_reward_tier.setText(f"T{tier}")
            self.lbl_reward_tier.setStyleSheet(f"color: #ff0055; font-weight: bold; font-family: 'CoNthrax'; font-size: {self.s(10)}px;")