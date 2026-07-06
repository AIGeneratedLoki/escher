import os
from PyQt6.QtWidgets import (QVBoxLayout, QHBoxLayout, QLabel, 
                             QGridLayout, QFrame, QWidget, QSizePolicy, QPushButton)
from PyQt6.QtCore import Qt, pyqtSlot, pyqtSignal
from PyQt6.QtGui import QPixmap, QPainter, QColor

from app.widgets.base_panel import BasePanel
from app.rewards import config

class CustomXPBar(QWidget):
    def __init__(self, bg_image_path, dot_image_path, parent=None):
        super().__init__(parent)
        self.setFixedSize(180, 28) 
        self.frame = QFrame(self)
        self.frame.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.frame.setStyleSheet(f"""
            QFrame {{
                border-image: url({bg_image_path}) 0 0 0 0 stretch stretch;
                background: transparent;
            }}
        """)
        layout = QHBoxLayout(self.frame)
        layout.setContentsMargins(6, 4, 24, 4) 
        layout.setSpacing(0) 
        self.dots = []
        for _ in range(11):
            dot = QLabel()
            dot.setPixmap(QPixmap(dot_image_path))
            dot.setScaledContents(True)
            policy = dot.sizePolicy()
            policy.setRetainSizeWhenHidden(True) 
            dot.setSizePolicy(policy)
            dot.setVisible(False)
            layout.addWidget(dot)
            self.dots.append(dot)
            
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.addWidget(self.frame)

    def update_progress(self, current_val, goal_val):
        ratio = current_val / goal_val if goal_val > 0 else 0
        ratio = min(1.0, max(0.0, ratio)) 
        dot_count = int(ratio * 11)
        for i, dot in enumerate(self.dots):
            dot.setVisible(i < dot_count)

class StatsPanel(BasePanel):
    reset_triggered = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__("SYSTEM STATS", parent=parent)
        self.setObjectName("StatsPanel")
        self.base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        self.bg_image = os.path.join(self.base_dir, "assets", "stats_panel.png").replace("\\", "/")
        self.init_ui()

    def init_ui(self):
        self.setStyleSheet("""
            QLabel {
                color: #00f0ff;
                background: transparent;
                font-family: 'Courier New', monospace;
                font-size: 14px;
            }
            #SystemMessage {
                color: #00ffcc; 
                font-style: italic;
                font-size: 13px;
            }
        """)

        self.layout.setContentsMargins(30, 40, 30, 30)
        self.layout.setSpacing(15)

        assets = os.path.join(self.base_dir, "assets").replace("\\", "/")
        
        # --- DAY BAR ROW ---
        day_layout = QHBoxLayout()
        self.day_bar = CustomXPBar(f"{assets}/xp_bar_day.png", f"{assets}/xp_dot_day.png")
        self.day_label = QLabel("DAY: 0 / 0")
        day_layout.addWidget(self.day_bar)
        day_layout.addWidget(self.day_label)
        self.layout.addLayout(day_layout)

        # --- LIFE BAR ROW ---
        life_layout = QHBoxLayout()
        self.life_bar = CustomXPBar(f"{assets}/xp_bar_life.png", f"{assets}/xp_dot_life.png")
        self.life_label = QLabel("LIFE: 0 / 0")
        life_layout.addWidget(self.life_bar)
        life_layout.addWidget(self.life_label)
        self.layout.addLayout(life_layout)

        # --- 2x2 DATA GRID ---
        self.grid = QGridLayout()
        self.grid.setVerticalSpacing(15)
        self.grid.setHorizontalSpacing(20)
        self.stat_widgets = {
            "Level": QLabel("Lvl: 1"),
            "Tasks": QLabel("Tasks: 0"),
            "Focus": QLabel("Focus: 0m"),
            "Journal": QLabel("Logs: 0")
        }
        self.grid.addWidget(self.stat_widgets["Level"], 0, 0)
        self.grid.addWidget(self.stat_widgets["Tasks"], 0, 1)
        self.grid.addWidget(self.stat_widgets["Focus"], 1, 0)
        self.grid.addWidget(self.stat_widgets["Journal"], 1, 1)
        self.layout.addLayout(self.grid)
        
        # --- DYNAMIC MESSAGE BOARD ---
        separator = QFrame()
        separator.setFrameShape(QFrame.Shape.HLine)
        separator.setStyleSheet("background-color: rgba(0, 240, 255, 0.2);")
        self.layout.addWidget(separator)
        
        msg_layout = QHBoxLayout()
        self.message_label = QLabel("> SYSTEM: Diagnostics clear. Ready to build momentum.")
        self.message_label.setObjectName("SystemMessage")
        self.message_label.setWordWrap(True)
        self.reset_btn = QPushButton()
        self.reset_btn.setFixedSize(24, 24)
        self.reset_btn.setStyleSheet(f"""
            QPushButton {{ border-image: url({assets}/bt_radio_off.png) 0 0 0 0 stretch stretch; background: transparent; }}
            QPushButton:pressed {{ border-image: url({assets}/bt_radio_on.png) 0 0 0 0 stretch stretch; }}
        """)
        self.reset_btn.clicked.connect(self.reset_triggered.emit)
        
        msg_layout.addWidget(self.message_label)
        msg_layout.addWidget(self.reset_btn, alignment=Qt.AlignmentFlag.AlignBottom)
        self.layout.addLayout(msg_layout)
        self.layout.addStretch()

    def paintEvent(self, event):
        """Forces the background image and dark text block to draw."""
        painter = QPainter(self)
        if os.path.exists(self.bg_image):
            pixmap = QPixmap(self.bg_image)
            painter.drawPixmap(self.rect(), pixmap.scaled(self.size(), Qt.AspectRatioMode.IgnoreAspectRatio))
        
        painter.setBrush(QColor(0, 0, 0, 230))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawRoundedRect(20, 50, self.width() - 40, self.height() - 70, 6, 6)

    @pyqtSlot(int, int, int)
    def update_xp(self, added, total_xp, daily_xp):
        current_lvl = config.calculate_level(total_xp)
        current_base = config.xp_for_next_level(current_lvl - 1)
        next_req = config.xp_for_next_level(current_lvl)
        life_progress = total_xp - current_base
        life_goal = next_req - current_base
        self.life_bar.update_progress(life_progress, life_goal)
        self.life_label.setText(f"LIFE: {life_progress} / {life_goal}")
        self.day_bar.update_progress(daily_xp, config.DAILY_XP_GOAL)
        self.day_label.setText(f"DAY: {daily_xp} / {config.DAILY_XP_GOAL}")

    @pyqtSlot(dict)
    def update_stats(self, stats):
        self.stat_widgets["Tasks"].setText(f"Tasks: {stats.get('tasks_terminated', 0)}")
        self.stat_widgets["Focus"].setText(f"Focus: {stats.get('focus_minutes_total', 0)}m")
        self.stat_widgets["Journal"].setText(f"Logs: {stats.get('journal_entries', 0)}")
        
    @pyqtSlot(str)
    def update_message(self, message: str):
        self.message_label.setText(message)