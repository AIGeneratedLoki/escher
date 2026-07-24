import os
import calendar
from datetime import datetime
from PyQt6.QtWidgets import (QWidget, QLabel, QPushButton, QVBoxLayout, 
                             QHBoxLayout, QGridLayout, QScrollArea)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QPixmap, QPainter, QColor

class FinalizePanel(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("FinalizePanel")
        
        # --- SCALE FACTOR ---
        # 1.0 is 100%. Change to 0.95 for 95% size, 0.85 for 85% size, etc.
        self.scale = 0.98 
        
        self.setFixedSize(self.s(1180), self.s(890)) 
        
        self.base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        self.assets_dir = os.path.join(self.base_dir, "assets").replace("\\", "/")
        
        self.bg_image_path = os.path.join(self.assets_dir, "final_frame.png")
        
        self.init_ui()

    # --- SCALING HELPERS ---
    def s(self, value):
        """Multiplies a single value by the scale factor."""
        return int(value * self.scale)

    def s_rect(self, x, y, w, h):
        """Scales an entire geometry block (X, Y, Width, Height)."""
        return self.s(x), self.s(y), self.s(w), self.s(h)

    def paintEvent(self, event):
        painter = QPainter(self)
        if os.path.exists(self.bg_image_path):
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
            pixmap = QPixmap(self.bg_image_path)
            # The background automatically scales to fit self.setFixedSize
            painter.drawPixmap(self.rect(), pixmap.scaled(self.size(), Qt.AspectRatioMode.IgnoreAspectRatio, Qt.TransformationMode.SmoothTransformation))
        else:
            painter.fillRect(self.rect(), QColor(50, 0, 0, 230))

    def mousePressEvent(self, event):
        event.accept()

    def init_ui(self):
        # --- 1. HABITS ZONE (Left Column) ---
        self.habits_container = QScrollArea(self)
        self.habits_container.setGeometry(*self.s_rect(60, 240, 220, 420)) 
        self.habits_container.setStyleSheet("background: transparent; border: none;")
        self.habits_widget = QWidget()
        self.habits_layout = QVBoxLayout(self.habits_widget)
        self.habits_layout.setSpacing(self.s(15)) 
        self.habits_container.setWidget(self.habits_widget)
        self.habits_container.setWidgetResizable(True)
        self.load_habits()

        # --- 2. CALENDAR ZONE (Center Top) ---
        self.calendar_bg = QLabel(self)
        self.calendar_bg.setGeometry(*self.s_rect(320, 100, 470, 400)) 
        self.calendar_bg.setStyleSheet(f"border-image: url({self.assets_dir}/final_calendar.png) 0 0 0 0 stretch stretch; background: transparent;")
        
        # Container pushed down to skip the baked-in image headers
        self.calendar_container = QWidget(self)
        self.calendar_container.setGeometry(*self.s_rect(320, 185, 510, 440)) 
        self.calendar_layout = QGridLayout(self.calendar_container)
        self.calendar_layout.setSpacing(0)
        self.build_calendar()

        # --- 3. GOOGLE TASKS / EVENTS ZONE (Center Bottom) ---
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

        # --- 4. STATS ZONE (Right Column Top) ---
        self.stats_bg = QLabel(self)
        self.stats_bg.setGeometry(*self.s_rect(765, 100, 385, 385)) 
        self.stats_bg.setStyleSheet(f"border-image: url({self.assets_dir}/final_stats_frame.png) 0 0 0 0 stretch stretch; background: transparent;")
        
        self.stats_container = QWidget(self)
        self.stats_container.setGeometry(*self.s_rect(820, 170, 300, 300)) 
        self.stats_layout = QVBoxLayout(self.stats_container)
        self.load_stats()
        
        # Absolute positioning to hit the specific XP cutout in the image
        self.lbl_xp = QLabel("XP: 12000 / 16000", self)
        self.lbl_xp.setGeometry(*self.s_rect(760, 520, 180, 30))
        self.lbl_xp.setStyleSheet(f"color: #00ffcc; font-weight: bold; font-family: 'Conthrax'; font-size: {self.s(14)}px; background: transparent;")
        self.lbl_xp.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)

        # --- 5. REWARDS ZONE (Right Column Bottom) ---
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
        self.lbl_xp.raise_()

    # --- DATA LOADING PLACEHOLDERS ---
    def load_habits(self):
        test_habits = ["[AM] Hydration Protocol", "[AM] Morning Walk", "[AM] System Sync"]
        for h in test_habits:
            lbl = QLabel(h)
            lbl.setStyleSheet(f"color: white; font-size: {self.s(13)}px; font-weight: bold;")
            self.habits_layout.addWidget(lbl)
        
        self.habits_layout.addStretch()

    def build_calendar(self):
        now = datetime.now()
        cal = calendar.monthcalendar(now.year, now.month)
        
        # Removed text headers since they are baked into the image
        for row, week in enumerate(cal):
            for col, day in enumerate(week):
                if day != 0:
                    lbl = QLabel(str(day))
                    
                    # Align to the Top and Horizontal Center
                    lbl.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignHCenter)
                    
                    # Added padding-top to push the numbers down slightly from the top edge
                    default_style = f"color: white; font-size: {self.s(14)}px; font-weight: bold; padding-top: {self.s(8)}px;"
                    special_style = f"color: #ffaa00; font-size: {self.s(14)}px; font-weight: bold; border-bottom: {self.s(3)}px solid #00ffcc; padding-top: {self.s(8)}px;"
                    
                    if day in [14, 25]: 
                        lbl.setStyleSheet(special_style)
                    else:
                        lbl.setStyleSheet(default_style)
                        
                    self.calendar_layout.addWidget(lbl, row, col)
                    self.calendar_container.setGeometry(*self.s_rect(320, 185, 510, 440))
                     
    def load_google_tasks(self):
        test_task = QLabel("PRIORITY: Finalize Etsy Listing")
        test_task.setStyleSheet(f"color: #ffaa00; font-weight: bold; font-size: {self.s(13)}px;")
        self.events_layout.addWidget(test_task)
        self.events_layout.addStretch()

    def load_stats(self):
        stats = [
            "DAILY STATS (PREVIOUS DAY)",
            " • Data Vaulted: 4\n • Code Cycles: 12",
            "\nWEEKLY STATS",
            " • Focus Mins: 345\n • Habits: 88%",
            "\nLIFETIME STATS",
            " • Max Streak: 14\n • Total XP: 45,200"
        ]
        for s in stats:
            lbl = QLabel(s)
            color = "#00ffcc" if "STATS" in s else "white"
            lbl.setStyleSheet(f"color: {color}; font-size: {self.s(11)}px; font-weight: bold;")
            self.stats_layout.addWidget(lbl)
            
        self.stats_layout.addStretch()

    def load_pending_reward(self):
        # Left side icon
        reward_icon = QLabel()
        reward_icon.setPixmap(QPixmap(f"{self.assets_dir}/Icon_arc_revolver.png").scaled(self.s(100), self.s(100), Qt.AspectRatioMode.KeepAspectRatio))
        
        # Right side info block
        reward_info = QLabel("ARC REVOLVER\n\nBONUS = +2 DEX\nMODIFIER = +5% Crit")
        reward_info.setStyleSheet(f"color: white; font-weight: bold; font-family: 'Conthrax'; font-size: {self.s(10)}px;")
        reward_info.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft)
        
        btn_equip = QPushButton("EQUIP")
        btn_equip.setStyleSheet(f"background-color: #00ffcc; color: black; font-weight: bold; padding: {self.s(5)}px; border-radius: {self.s(4)}px; font-family: 'Conthrax';")
        
        btn_trash = QPushButton("TRASH")
        btn_trash.setStyleSheet(f"background-color: #333333; color: white; padding: {self.s(5)}px; border-radius: {self.s(4)}px; font-family: 'Conthrax';")
        
        # Assembly
        self.rewards_layout.addWidget(reward_icon, 1) # Give icon some stretch space
        
        v_layout = QVBoxLayout()
        v_layout.addWidget(reward_info)
        
        btn_layout = QHBoxLayout()
        btn_layout.addStretch()
        btn_layout.addWidget(btn_equip)
        btn_layout.addWidget(btn_trash)
        
        v_layout.addLayout(btn_layout)
        self.rewards_layout.addLayout(v_layout, 2)

    # --- DATA LOADING PLACEHOLDERS ---
    def load_habits(self):
        test_habits = ["[AM] Hydration Protocol", "[AM] Morning Walk", "[AM] System Sync"]
        for h in test_habits:
            lbl = QLabel(h)
            lbl.setStyleSheet(f"color: white; font-size: {self.s(13)}px;")
            self.habits_layout.addWidget(lbl)
        
        self.habits_layout.addStretch()

    def build_calendar(self):
        now = datetime.now()
        cal = calendar.monthcalendar(now.year, now.month)
        
        days = ['M', 'T', 'W', 'T', 'F', 'S', 'S']
        for col, day in enumerate(days):
            lbl = QLabel(day)
            lbl.setStyleSheet(f"color: #00ffcc; font-weight: bold; font-size: {self.s(12)}px;")
            lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
            self.calendar_layout.addWidget(lbl, 0, col)

        for row, week in enumerate(cal):
            for col, day in enumerate(week):
                if day != 0:
                    lbl = QLabel(str(day))
                    lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
                    lbl.setStyleSheet(f"color: white; font-size: {self.s(12)}px;")
                    
                    if day in [14, 25]: 
                        lbl.setStyleSheet(f"color: white; font-size: {self.s(12)}px; border-bottom: {self.s(2)}px solid #ff0055;")
                        
                    self.calendar_layout.addWidget(lbl, row + 1, col)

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
        
        self.lbl_xp = QLabel("XP: 12000 / 16000", self.stats_container)
        self.lbl_xp.setStyleSheet(f"color: #00ffcc; font-weight: bold; font-family: 'Conthrax'; font-size: {self.s(14)}px;")
        self.stats_layout.addWidget(self.lbl_xp, alignment=Qt.AlignmentFlag.AlignBottom)

    def load_pending_reward(self):
        reward_icon = QLabel()
        reward_icon.setPixmap(QPixmap(f"{self.assets_dir}/Icon_arc_revolver.png").scaled(self.s(48), self.s(48)))
        
        # Wrapped text so it fits better in the narrow column
        reward_info = QLabel("ARC REVOLVER\n+2 DEX\n+5% Crit")
        reward_info.setStyleSheet(f"color: white; font-weight: bold; font-family: 'Conthrax'; font-size: {self.s(10)}px;")
        
        btn_equip = QPushButton("EQUIP")
        btn_equip.setStyleSheet(f"background-color: #00ffcc; color: black; font-weight: bold; padding: {self.s(4)}px; border-radius: {self.s(3)}px; font-size: {self.s(10)}px;")
        
        btn_trash = QPushButton("TRASH")
        btn_trash.setStyleSheet(f"background-color: #333333; color: white; padding: {self.s(4)}px; border-radius: {self.s(3)}px; font-size: {self.s(10)}px;")
        
        # Add them in order horizontally
        self.rewards_layout.addWidget(reward_icon)
        
        # Create a mini vertical layout for the text and buttons so they stack neatly next to the icon
        v_layout = QVBoxLayout()
        v_layout.addWidget(reward_info)
        
        btn_layout = QHBoxLayout()
        btn_layout.addWidget(btn_equip)
        btn_layout.addWidget(btn_trash)
        
        v_layout.addLayout(btn_layout)
        self.rewards_layout.addLayout(v_layout)
    def load_habits(self):
        test_habits = ["[AM] Hydration Protocol", "[AM] Morning Walk", "[AM] System Sync"]
        for h in test_habits:
            lbl = QLabel(h)
            lbl.setStyleSheet(f"color: white; font-size: {self.s(13)}px;")
            self.habits_layout.addWidget(lbl)
        
        self.habits_layout.addStretch()

    def build_calendar(self):
        now = datetime.now()
        cal = calendar.monthcalendar(now.year, now.month)
        
        days = ['M', 'T', 'W', 'T', 'F', 'S', 'S']
        for col, day in enumerate(days):
            lbl = QLabel(day)
            lbl.setStyleSheet(f"color: #00ffcc; font-weight: bold; font-size: {self.s(12)}px;")
            lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
            self.calendar_layout.addWidget(lbl, 0, col)

        for row, week in enumerate(cal):
            for col, day in enumerate(week):
                if day != 0:
                    lbl = QLabel(str(day))
                    lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
                    lbl.setStyleSheet(f"color: white; font-size: {self.s(12)}px;")
                    
                    if day in [14, 25]: 
                        lbl.setStyleSheet(f"color: white; font-size: {self.s(12)}px; border-bottom: {self.s(2)}px solid #ff0055;")
                        
                    self.calendar_layout.addWidget(lbl, row + 1, col)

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
        
        self.lbl_xp = QLabel("XP: 12000 / 16000", self.stats_container)
        self.lbl_xp.setStyleSheet(f"color: #00ffcc; font-weight: bold; font-family: 'Conthrax'; font-size: {self.s(14)}px;")
        self.stats_layout.addWidget(self.lbl_xp, alignment=Qt.AlignmentFlag.AlignBottom)

    def load_pending_reward(self):
        reward_icon = QLabel()
        reward_icon.setPixmap(QPixmap(f"{self.assets_dir}/Icon_arc_revolver.png").scaled(self.s(64), self.s(64)))
        
        reward_info = QLabel("ARC REVOLVER\n+2 DEX | +5% Crit")
        reward_info.setStyleSheet(f"color: white; font-weight: bold; font-family: 'Conthrax'; font-size: {self.s(12)}px;")
        
        btn_equip = QPushButton("EQUIP")
        btn_equip.setStyleSheet(f"background-color: #00ffcc; color: black; font-weight: bold; padding: {self.s(5)}px; border-radius: {self.s(4)}px; font-size: {self.s(12)}px;")
        
        btn_trash = QPushButton("TRASH")
        btn_trash.setStyleSheet(f"background-color: #333333; color: white; padding: {self.s(5)}px; border-radius: {self.s(4)}px; font-size: {self.s(12)}px;")
        
        self.rewards_layout.addWidget(reward_icon)
        self.rewards_layout.addWidget(reward_info)
        self.rewards_layout.addWidget(btn_equip)
        self.rewards_layout.addWidget(btn_trash)
        self.rewards_layout.addStretch()