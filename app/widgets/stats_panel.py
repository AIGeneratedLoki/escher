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

    def create_stat_block(self, y_pos, title, main_val, mod_val, bg_filename):
        """Helper to generate a complete stat block with dynamic text overlays."""
        # Now uses the distinct background file passed for each stat
        frame = self.load_asset(bg_filename, self, 25, y_pos, scale=0.80)
        
        cyber_font = "font-family: 'CoNthrax'; font-weight: bold; color: #ffffff; background: transparent;"
        
        # Removed the lbl_title creation since the graphic already has it!
        
        lbl_main = QLabel(str(main_val), self)
        lbl_main.setStyleSheet(f"{cyber_font} font-size: 26px;")
        lbl_main.resize(30, 30)
        lbl_main.move(40, y_pos + 18)
        
        lbl_mod = QLabel(f"+{mod_val}" if mod_val >= 0 else str(mod_val), self)
        lbl_mod.setStyleSheet(f"{cyber_font} font-size: 16px;")
        lbl_mod.resize(30, 20)
        lbl_mod.move(72, y_pos + 12)
        
        # We can still return None or just omit the title label from the return
        return frame, None, lbl_main, lbl_mod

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
        self.hp_bar = self.load_asset("stats_healthbar.png", self, 12, 40, scale=0.75)
        # --- HEALTH BAR DOTS ---
        self.hp_dots = [] # Storing these in a list so they aren't garbage collected
        
        # 1. Large Dots Setup
        start_x_lg = 62      # X-coordinate for the first large dot
        y_pos_lg = 48        # Y-coordinate for all large dots
        spacing_lg = 17      # Space between each large dot
        
        for i in range(6):
            dot_x = start_x_lg + (i * spacing_lg)
            dot = self.load_asset("stats_healthbar_big_dot.png", self, dot_x, y_pos_lg, scale=0.75)
            self.hp_dots.append(dot)
            
        # 2. Small Dots Setup
        # Starts the small dots shortly after the last large dot
        start_x_sm = start_x_lg + (6 * spacing_lg) + 5
        y_pos_sm = 48        # Y-coordinate for all small dots
        spacing_sm = 16      # Space between each small dot
        
        for i in range(6):
            dot_x = start_x_sm + (i * spacing_sm)
            dot = self.load_asset("stats_healthbar_sml_dot.png", self, dot_x, y_pos_sm, scale=0.73)
            self.hp_dots.append(dot)

        # --- LEVEL DISPLAY ---
        # Adjust these variables to fine-tune the position and size (scale)
        lvl_x = 7
        lvl_y = 39
        lvl_font_size = 30  # Adjust this to scale the number up or down
        starting_level = 1  # Your current level
        
        self.lbl_level = QLabel(str(starting_level), self)
        self.lbl_level.setStyleSheet(f"font-family: 'CoNthrax'; font-weight: bold; color: #ffffff; background: transparent; font-size: {lvl_font_size}px;")
        
        # We make the label box a bit larger than needed so the custom font doesn't get clipped
        self.lbl_level.resize(50, 50) 
        self.lbl_level.move(lvl_x, lvl_y)
        
        # This keeps the number perfectly centered inside its 50x50 box even if you change the font size
        self.lbl_level.setAlignment(Qt.AlignmentFlag.AlignCenter)

        # --- HP TEXT DISPLAY ---
        self.max_hp = 120 
        self.current_hp = 120  # Starting at full health

        self.lbl_hp = QLabel(f"{self.current_hp} / {self.max_hp}", self)
        # Font size 14 should fit nicely, adjust as needed
        self.lbl_hp.setStyleSheet(f"font-family: 'CoNthrax'; font-weight: bold; color: #ffffff; background: transparent; font-size: 12px;")
        
        self.lbl_hp.resize(80, 25)
        self.lbl_hp.move(247, 46)
        # Aligning right so the numbers grow backwards and don't bleed off the edge
        self.lbl_hp.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)

        # --- XP TEXT DISPLAY ---
        self.current_xp = 0
        self.next_level_xp = 16000  # XP required to hit Level 6

        # The {:,} automatically formats the numbers with commas
        self.lbl_xp = QLabel(f"{self.current_xp:,} / {self.next_level_xp:,}", self)
        
        # Font size 10px should fit nicely in that small slot
        self.lbl_xp.setStyleSheet(f"font-family: 'CoNthrax'; font-weight: bold; color: #ffffff; background: transparent; font-size: 10px;")
        
        self.lbl_xp.resize(100, 20)
        self.lbl_xp.move(155, 73)
        self.lbl_xp.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        # --- LEFT COLUMN: LOADOUT & STATS ---
        self.itm_frame = self.load_asset("stats_itm_frame.png", self, 30, 160, scale=0.80)
        
        # --- RESTORED STAT BLOCKS WITH DISTINCT FRAMES ---
        # Spaced perfectly beneath the item frame using the rolled values
        self.str_frame, self.lbl_str, self.lbl_str_val, self.lbl_str_mod = self.create_stat_block(235, "STR", 3, 2, "stats_str_frame.png")
        self.dex_frame, self.lbl_dex, self.lbl_dex_val, self.lbl_dex_mod = self.create_stat_block(300, "DEX", 2, 1, "stats_dex_frame.png")
        self.con_frame, self.lbl_con, self.lbl_con_val, self.lbl_con_mod = self.create_stat_block(365, "CON", 4, 0, "stats_con_frame.png")

        # --- ACTIVE LOADOUT ICONS (Initial Load) ---
        self.test_weapons = ["Icon_arc_revolver.png", "Icon_daggers.png", "Icon_ion_rifle.png", "icon_k77.png", "icon_neutron_blaster.png", "Icon_plasma_whip.png", "Icon_scatter_gun.png", "Icon_singularity.png", "Icon_smg.png", "Icon_tesla_spike.png", "icon_annihilator.png"]
        
        self.wpn_layouts = {
            "Icon_arc_revolver.png": (40, 90, 0.35),
            "Icon_daggers.png": (30, 90, 0.40),
            "Icon_ion_rifle.png": (35, 90, 0.40),
            "icon_k77.png": (40, 90, 0.30),
            "icon_neutron_blaster.png": (40, 85, 0.35),
            "Icon_plasma_whip.png": (30, 90, 0.35),
            "Icon_scatter_gun.png": (30, 95, 0.40),
            "Icon_singularity.png": (30, 90, 0.40),
            "Icon_smg.png": (30, 80, 0.40),
            "Icon_tesla_spike.png": (30, 95, 0.40),
            "icon_annihilator.png": (30, 90, 0.40),
        }

        self.test_items = ["icon_chest_module.png", "Icon_respirator.png", "Icon_iridium.png", "Icon_data_shard.png", "Icon_energy_core.png", "Icon_injection.png", "Icon_visor.png"]
        
        self.itm_layouts = {
            "icon_chest_module.png": (40, 160, 0.04),
            "Icon_respirator.png": (55, 155, 0.04),
            "Icon_iridium.png": (45, 150, 0.08),
            "Icon_data_shard.png": (35, 143, 0.10),
            "Icon_energy_core.png": (50, 155, 0.07),
            "Icon_injection.png": (35, 145, 0.10),
            "Icon_visor.png": (35, 165, 0.07),
        }

        self.test_wpn_idx = 0
        self.test_itm_idx = 0
        
        first_wpn = self.test_weapons[self.test_wpn_idx]
        w_x, w_y, w_scale = self.wpn_layouts.get(first_wpn, (40, 90, 0.35))
        self.wpn_icon = self.load_asset(first_wpn, self, w_x, w_y, scale=w_scale)
        
        first_itm = self.test_items[self.test_itm_idx]
        i_x, i_y, i_scale = self.itm_layouts.get(first_itm, (86, 186, 0.15))
        self.itm_icon = self.load_asset(first_itm, self, i_x, i_y, scale=i_scale)

        # --- TESTING CYCLE BUTTONS ---
        self.btn_cycle_wpn = QPushButton("W", self)
        self.btn_cycle_wpn.resize(20, 20)
        self.btn_cycle_wpn.move(5, 105) 
        self.btn_cycle_wpn.setStyleSheet("background-color: #333; color: white; border: 1px solid #00ffcc; font-size: 10px;")
        self.btn_cycle_wpn.clicked.connect(self.cycle_weapon)

        self.btn_cycle_itm = QPushButton("I", self)
        self.btn_cycle_itm.resize(20, 20)
        self.btn_cycle_itm.move(5, 175) 
        self.btn_cycle_itm.setStyleSheet("background-color: #333; color: white; border: 1px solid #00ffcc; font-size: 10px;")
        self.btn_cycle_itm.clicked.connect(self.cycle_item)

        # --- CENTER: BOSS / TARGET AREA ---
        self.enemy_frame = self.load_asset("stats_enemy_frame_nopic.png", self, 160, 110, scale=0.8)

        # --- BOTTOM RIGHT: BIO-MOD / SKILL GRID SLOTS ---
        self.mod_slots = [
            (114, 345),  # Slot 0 (Row 1, Left)
            (191, 345),  # Slot 1 (Row 1, Center)
            (270, 345),  # Slot 2 (Row 1, Right)
            (114, 380),  # Slot 3 (Row 2, Left)
            (191, 380),  # Slot 4 (Row 2, Center)
            (270, 380)   # Slot 5 (Row 2, Right)
        ]

        # --- TEMPORARY TEST BLOCK ---
        test_mods = [
            "icon_shield.png",
            "icon_mem_buff.png",
            "icon_motor.png",
            "icon_phase.png",
            "icon_mesh.png",
            "icon_epidermis.png"
        ]
        
        self.loaded_test_mods = [] 
        
        for index, (x, y) in enumerate(self.mod_slots):
            lbl = self.load_asset(test_mods[index], self, x, y, scale=0.37)
            self.loaded_test_mods.append(lbl)

    def cycle_weapon(self):
        self.test_wpn_idx = (self.test_wpn_idx + 1) % len(self.test_weapons)
        current_wpn = self.test_weapons[self.test_wpn_idx]
        
        x, y, scale = self.wpn_layouts.get(current_wpn, (40, 90, 0.35))
        
        print(f"\n--- NOW TESTING: {current_wpn} | X:{x} Y:{y} Scale:{scale} ---")
        
        self.wpn_icon.deleteLater() 
        self.wpn_icon = self.load_asset(current_wpn, self, x, y, scale=scale)
        self.wpn_icon.show()

    def cycle_item(self):
        self.test_itm_idx = (self.test_itm_idx + 1) % len(self.test_items)
        current_itm = self.test_items[self.test_itm_idx]
        
        x, y, scale = self.itm_layouts.get(current_itm, (86, 186, 0.15))
        
        print(f"\n--- NOW TESTING ITEM: {current_itm} | X:{x} Y:{y} Scale:{scale} ---")
        
        self.itm_icon.deleteLater() 
        self.itm_icon = self.load_asset(current_itm, self, x, y, scale=scale)
        self.itm_icon.show()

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