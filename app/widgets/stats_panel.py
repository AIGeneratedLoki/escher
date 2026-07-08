import os
from PyQt6.QtWidgets import (QVBoxLayout, QHBoxLayout, QLabel, 
                             QGridLayout, QFrame, QWidget, QSizePolicy, QPushButton)
from PyQt6.QtCore import Qt, pyqtSlot, pyqtSignal
from PyQt6.QtGui import QPixmap, QPainter, QColor

class CustomXPBar(QWidget):
    def __init__(self, bg_image_path, dot_image_path, parent=None):
        super().__init__(parent)
        self.setFixedSize(180, 28)
        self.bg_path = bg_image_path
        self.dot_path = dot_image_path
        self.dots = []
        for _ in range(11):
            dot = QLabel(self)
            dot.setPixmap(QPixmap(dot_image_path))
            dot.setFixedSize(14, 14)
            dot.setVisible(False)
            self.dots.append(dot)

    def update_progress(self, current_val, goal_val):
        ratio = min(1.0, max(0.0, current_val / goal_val if goal_val > 0 else 0))
        for i, dot in enumerate(self.dots):
            dot.setVisible(i < int(ratio * 11))
            dot.move(6 + (i * 15), 7)

    def paintEvent(self, event):
        painter = QPainter(self)
        if os.path.exists(self.bg_path):
            painter.drawPixmap(self.rect(), QPixmap(self.bg_path))

class StatsPanel(QWidget):
    reset_triggered = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        self.bg_image_path = os.path.join(self.base_dir, "assets", "stats_panel_bg.png")
        
        self.layout = QVBoxLayout(self)
        self.init_ui()

    def init_ui(self):
        # FORCE VISIBILITY: Hardcoded styles to ensure they aren't hidden
        style = "color: #00f0ff; background-color: rgba(0,0,0,100); font-size: 14px; font-weight: bold;"
        
        assets = os.path.join(self.base_dir, "assets")
        
        self.day_bar = CustomXPBar(f"{assets}/xp_bar_day.png", f"{assets}/xp_dot_day.png")
        self.day_label = QLabel("DAY: 0 / 0")
        self.day_label.setStyleSheet(style)
        
        self.life_bar = CustomXPBar(f"{assets}/xp_bar_life.png", f"{assets}/xp_dot_life.png")
        self.life_label = QLabel("LIFE: 0 / 0")
        self.life_label.setStyleSheet(style)
        
        self.layout.addWidget(self.day_bar)
        self.layout.addWidget(self.day_label)
        self.layout.addWidget(self.life_bar)
        self.layout.addWidget(self.life_label)
        
        self.grid = QGridLayout()
        self.stats = [QLabel("Lvl: 1"), QLabel("Tasks: 0"), QLabel("Focus: 0m"), QLabel("Logs: 0")]
        for i, lbl in enumerate(self.stats):
            lbl.setStyleSheet(style)
            self.grid.addWidget(lbl, i // 2, i % 2)
        self.layout.addLayout(self.grid)

    def paintEvent(self, event):
        # This draws the background graphic for the panel
        painter = QPainter(self)
        if os.path.exists(self.bg_image_path):
            painter.drawPixmap(self.rect(), QPixmap(self.bg_image_path).scaled(self.size()))

    # These are needed so the main window doesn't crash on startup
    def update_xp(self, a, b, c): pass
    def update_stats(self, s): pass
    def update_message(self, m): pass