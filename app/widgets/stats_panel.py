import os
from PyQt6.QtWidgets import QLabel, QWidget, QPushButton, QVBoxLayout, QHBoxLayout, QTextEdit, QLineEdit
from PyQt6.QtCore import Qt, pyqtSignal, QTimer
from PyQt6.QtGui import QPixmap, QPainter, QColor, QPen, QFont

class StatsPanel(QWidget):
    # --- RESTORED SIGNALS ---
    reset_triggered = pyqtSignal()
    swap_requested = pyqtSignal(str, str) 
    test_loot_triggered = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        self.assets_dir = os.path.join(self.base_dir, "assets").replace("\\", "/")
        
        self.bg_image_path = os.path.join(self.assets_dir, "stats_panel.png")
        self.bg_pixmap = QPixmap(self.bg_image_path) if os.path.exists(self.bg_image_path) else None
        
        self.init_ui()

    def load_asset(self, filename, parent, x, y, scale=0.85):
        """Helper to load a pixmap, assign it to a QLabel, scale it, and position it."""
        lbl = QLabel(parent)
        path = os.path.join(self.assets_dir, filename)
        pixmap = QPixmap(path)
        
        if not pixmap.isNull():
            # Apply scaling for high-res exports
            scaled_width = int(pixmap.width() * scale)
            scaled_height = int(pixmap.height() * scale)
            scaled_pixmap = pixmap.scaled(
                scaled_width, scaled_height, 
                Qt.AspectRatioMode.KeepAspectRatio, 
                Qt.TransformationMode.SmoothTransformation
            )
            lbl.setPixmap(scaled_pixmap)
            lbl.resize(scaled_width, scaled_height)
        else:
            # Fallback if asset is missing
            lbl.setStyleSheet("border: 1px solid red; background-color: rgba(255,0,0,50);")
            lbl.resize(50, 50) 
            lbl.setText(filename)
            
        lbl.move(x, y)
        return lbl

    def init_ui(self):
        cyber_font = "font-family: 'CoNthrax'; font-weight: bold; color: #00ffcc; background: transparent;"
        
        # --- TOP HEADER TICKER ---
        self.ticker_text = "OPERATOR: ESCHER /// LVL: 5 /// XP: 12000/4000 /// SYSTEM: NOMINAL /// "
        self.ticker_pos = 0
        
        self.lbl_header = QLabel(self)
        self.lbl_header.setStyleSheet(f"{cyber_font} font-size: 16px; color: #ffffff;")
        self.lbl_header.resize(325, 30)
        self.lbl_header.move(10, 7)
        
        self.ticker_timer = QTimer(self)
        self.ticker_timer.timeout.connect(self.animate_ticker)
        self.ticker_timer.start(150)

        # --- TOP BAR: HEALTH & XP ---
        # Adjusted X/Y and locked scale to 0.75
        self.hp_bar = self.load_asset("stats_healthbar.png", self, 12, 40, scale=0.75)

        # --- LEFT COLUMN: LOADOUT & STATS ---
        self.wpn_frame = self.load_asset("stats_wpn_frame.png", self, 30, 90, scale=0.80)
        self.itm_frame = self.load_asset("stats_itm_frame.png", self, 30, 160, scale=0.80)
        
        self.str_frame = self.load_asset("stats_str_frame.png", self, 30, 230, scale=0.75)
        self.dex_frame = self.load_asset("stats_dex_frame.png", self, 30, 293, scale=0.75)
        self.con_frame = self.load_asset("stats_con_frame.png", self, 30, 358, scale=0.75)

        # --- CENTER: BOSS / TARGET AREA ---
        # Pulled left to get off the border
        self.enemy_frame = self.load_asset("stats_enemy_frame_nopic.png", self, 160, 110, scale=0.8)

        # --- BOTTOM RIGHT: BIO-MOD / SKILL GRID ---
        # Row 1
        self.mod_1 = self.load_asset("stats_upg_shield_card.png", self, 195, 415, scale=0.75)
        self.mod_2 = self.load_asset("upg_mem_buff_card.png", self, 270, 415, scale=0.75)
        self.mod_3 = self.load_asset("stats_upg_motor_card.png", self, 345, 415, scale=0.75)
        
        # Row 2
        self.mod_4 = self.load_asset("stat_upg_phase_card.png", self, 195, 470, scale=0.75)
        self.mod_5 = self.load_asset("stats_upg_mesh_card.png", self, 270, 470, scale=0.75)
        self.mod_6 = self.load_asset("stats_upg_epidermis_card.png", self, 345, 470, scale=0.75)

    def paintEvent(self, event):
        if self.bg_pixmap:
            painter = QPainter(self)
            painter.drawPixmap(self.rect(), self.bg_pixmap.scaled(self.size()))

    def animate_ticker(self):
        display_chars = 45 
        doubled_text = self.ticker_text * 2
        display_string = doubled_text[self.ticker_pos : self.ticker_pos + display_chars]
        self.lbl_header.setText(display_string)
        self.ticker_pos += 1
        if self.ticker_pos >= len(self.ticker_text):
            self.ticker_pos = 0

    def mousePressEvent(self, event):
        # Keeps your coordinate tracking active so you can fine-tune asset placement
        print(f"UI CLICKED: X={event.pos().x()} | Y={event.pos().y()}")
        super().mousePressEvent(event)

    # --- RESTORED BACKEND PLACEHOLDERS ---
    def update_initial_state(self, state):
        pass

    def update_xp(self, current, maximum, xp_type): 
        pass

    def update_stats(self, state):
        pass
        
    def trigger_conflict(self, chip_id, level):
        pass

    def update_message(self, message):
        pass