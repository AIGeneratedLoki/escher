import os
from PyQt6.QtWidgets import QLabel, QWidget, QPushButton, QVBoxLayout, QHBoxLayout
from PyQt6.QtCore import Qt, pyqtSignal, QRect, QTimer
from PyQt6.QtGui import QPixmap, QPainter, QColor, QPen, QTransform

class DescriptionBox(QWidget):
    def __init__(self, bg_image_path, parent=None):
        super().__init__(parent)
        self.setFixedSize(250, 150)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        self.hide()
        self.bg_pixmap = QPixmap(bg_image_path) if os.path.exists(bg_image_path) else None
        
        self.layout = QVBoxLayout(self)
        self.layout.setContentsMargins(15, 15, 15, 15)
        
        self.title_label = QLabel("", self)
        self.title_label.setStyleSheet("color: #00ffcc; font-family: 'Courier New'; font-size: 14px; font-weight: bold;")
        self.desc_label = QLabel("", self)
        self.desc_label.setStyleSheet("color: #ffffff; font-family: 'Courier New'; font-size: 11px;")
        self.desc_label.setWordWrap(True)
        
        self.layout.addWidget(self.title_label)
        self.layout.addWidget(self.desc_label)
        self.layout.addStretch()

    def paintEvent(self, event):
        if self.bg_pixmap:
            painter = QPainter(self)
            painter.drawPixmap(self.rect(), self.bg_pixmap)

    def show_info(self, title, desc, pos_x, pos_y):
        self.title_label.setText(title)
        self.desc_label.setText(desc)
        calc_x = min(pos_x + 60, self.parent().width() - self.width())
        calc_y = max(pos_y - 20, 0)
        self.move(calc_x, calc_y)
        self.raise_()
        self.show()

class SkillNode(QPushButton):
    def __init__(self, internal_id, norm_img, press_img, parent=None):
        super().__init__(parent)
        self.internal_id = internal_id
        
        self.setFixedSize(76, 40) 
        self.setFlat(True) 
        self.setStyleSheet(f"""
            QPushButton {{ 
                border: none; 
                background: transparent; 
                border-image: url({norm_img}) 0 0 0 0 stretch stretch; 
            }}
            QPushButton:pressed {{ 
                border: none; 
                background: transparent; 
                border-image: url({press_img}) 0 0 0 0 stretch stretch; 
            }}
        """)

class BodyProgressWidget(QWidget):
    def __init__(self, hollow_img, full_img, scan_img, scale_factor=0.80, parent=None):
        super().__init__(parent)
        
        raw_hollow = QPixmap(hollow_img)
        raw_full = QPixmap(full_img)

        if not raw_hollow.isNull() and not raw_full.isNull():
            self.hollow_pm = raw_hollow.scaled(
                int(raw_hollow.width() * scale_factor), 
                int(raw_hollow.height() * scale_factor), 
                Qt.AspectRatioMode.KeepAspectRatio, 
                Qt.TransformationMode.SmoothTransformation
            )
            self.full_pm = raw_full.scaled(
                int(raw_full.width() * scale_factor), 
                int(raw_full.height() * scale_factor), 
                Qt.AspectRatioMode.KeepAspectRatio, 
                Qt.TransformationMode.SmoothTransformation
            )
            self.setFixedSize(self.hollow_pm.width(), self.hollow_pm.height())
        else:
            self.hollow_pm = QPixmap()
            self.full_pm = QPixmap()
            self.setFixedSize(120, 250) 

        # --- LOAD & FLIP SCANLINE IMAGE ---
        raw_scan = QPixmap(scan_img)
        if not raw_scan.isNull() and not self.full_pm.isNull():
            target_w = self.full_pm.width() + 20 
            target_h = int(raw_scan.height() * (target_w / max(1, raw_scan.width())))
            
            self.scan_pm_up = raw_scan.scaled(
                target_w, target_h, 
                Qt.AspectRatioMode.IgnoreAspectRatio, 
                Qt.TransformationMode.SmoothTransformation
            )
            
            transform = QTransform().scale(1, -1)
            self.scan_pm_down = self.scan_pm_up.transformed(transform)
        else:
            self.scan_pm_up = QPixmap()
            self.scan_pm_down = QPixmap()

        self.percentage = 0
        
        self.scan_direction = 1     
        self.scan_speed = 1.5       
        
        self.anim_timer = QTimer(self)
        self.anim_timer.timeout.connect(self.animate_scan)
        self.anim_timer.start(30)   

    def animate_scan(self):
        self.percentage += (self.scan_speed * self.scan_direction)
        
        if self.percentage >= 100:
            self.percentage = 100
            self.scan_direction = -1
        elif self.percentage <= 0:
            self.percentage = 0
            self.scan_direction = 1
            
        self.update() 

    def set_percentage(self, percent):
        pass

    def paintEvent(self, event):
        painter = QPainter(self)
        if self.hollow_pm.isNull() or self.full_pm.isNull(): return

        painter.drawPixmap(0, 0, self.hollow_pm)
        fill_h = int(self.full_pm.height() * (self.percentage / 100.0))
        
        if fill_h > 0:
            src_y = self.full_pm.height() - fill_h
            src_rect = QRect(0, src_y, self.full_pm.width(), fill_h)
            dest_rect = QRect(0, src_y, self.full_pm.width(), fill_h)
            
            painter.drawPixmap(dest_rect, self.full_pm, src_rect)

            if not self.scan_pm_up.isNull():
                scan_img = self.scan_pm_up if self.scan_direction == 1 else self.scan_pm_down
                draw_x = -10
                draw_y = src_y - (scan_img.height() // 2)
                painter.drawPixmap(draw_x, draw_y, scan_img)
                
            elif fill_h < self.full_pm.height():
                painter.setPen(QPen(QColor("#00ffcc"), 2))
                painter.drawLine(-5, src_y, self.full_pm.width() + 5, src_y)

class EKGWidget(QWidget):
    def __init__(self, bg_img, parent=None):
        super().__init__(parent)
        self.bg_pm = QPixmap(bg_img)
        if not self.bg_pm.isNull():
            self.setFixedSize(self.bg_pm.width(), self.bg_pm.height())
        else:
            self.setFixedSize(150, 40) 

        self.offset = 0
        self.anim_timer = QTimer(self)
        self.anim_timer.timeout.connect(self.animate_line)
        self.anim_timer.start(40) 

    def animate_line(self):
        self.offset += 2  
        if self.offset >= 100:  
            self.offset = 0
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        
        w = self.width()
        h = self.height()
        mid_y = h // 2

        if not self.bg_pm.isNull():
            painter.drawPixmap(0, 0, self.bg_pm)
        else:
            painter.setPen(QPen(QColor("#005544"), 1))
            painter.drawRect(0, 0, w - 1, h - 1)
            
            painter.setPen(QPen(QColor("#00ffcc"), 2))
            painter.drawLine(0, 0, 10, 0); painter.drawLine(0, 0, 0, 10) 
            painter.drawLine(w-1, 0, w-11, 0); painter.drawLine(w-1, 0, w-1, 10) 
            painter.drawLine(0, h-1, 10, h-1); painter.drawLine(0, h-1, 0, h-11) 
            painter.drawLine(w-1, h-1, w-11, h-1); painter.drawLine(w-1, h-1, w-1, h-11) 
            
            painter.setPen(QPen(QColor(0, 255, 204, 40), 1))
            painter.drawLine(0, mid_y, w, mid_y)

        painter.setClipRect(0, 0, w, h)
        painter.setPen(QPen(QColor("#00ffcc"), 1.5))
        painter.translate(-self.offset, 0)
        
        segments = (w // 100) + 2

        for i in range(segments):
            x = i * 100
            
            painter.drawLine(x, mid_y, x + 20, mid_y)                 
            painter.drawLine(x + 20, mid_y, x + 25, mid_y - 5)        
            painter.drawLine(x + 25, mid_y - 5, x + 30, mid_y)        
            painter.drawLine(x + 30, mid_y, x + 40, mid_y)            
            painter.drawLine(x + 40, mid_y, x + 43, mid_y + 5)        
            painter.drawLine(x + 43, mid_y + 5, x + 47, mid_y - 20)   
            painter.drawLine(x + 47, mid_y - 20, x + 52, mid_y + 15)  
            painter.drawLine(x + 52, mid_y + 15, x + 55, mid_y)       
            painter.drawLine(x + 55, mid_y, x + 65, mid_y)            
            painter.drawLine(x + 65, mid_y, x + 75, mid_y - 8)        
            painter.drawLine(x + 75, mid_y - 8, x + 80, mid_y)        
            painter.drawLine(x + 80, mid_y, x + 100, mid_y)           

class ConflictOverlay(QWidget):
    decision_made = pyqtSignal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.resize(parent.size())
        self.hide()
        self.setAutoFillBackground(True)
        p = self.palette()
        p.setColor(self.backgroundRole(), QColor(0, 0, 0, 200))
        self.setPalette(p)
        
        self.layout = QVBoxLayout(self)
        self.layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        
        self.lbl_warning = QLabel("BAYS FULL. OVERFLOW DETECTED.")
        self.lbl_warning.setStyleSheet("color: #ff003c; font-size: 16px; font-weight: bold; font-family: 'Courier New';")
        self.lbl_warning.setAlignment(Qt.AlignmentFlag.AlignCenter)
        
        self.lbl_chip = QLabel("")
        self.lbl_chip.setStyleSheet("color: #00ffcc; font-size: 14px; font-family: 'Courier New';")
        self.lbl_chip.setAlignment(Qt.AlignmentFlag.AlignCenter)
        
        btn_layout = QHBoxLayout()
        self.btn_keep = QPushButton("KEEP (SELECT TO REPLACE)")
        self.btn_trash = QPushButton("TRASH")
        
        for btn in [self.btn_keep, self.btn_trash]:
            btn.setStyleSheet("background-color: #111; color: #fff; border: 1px solid #00ffcc; padding: 10px;")
            btn_layout.addWidget(btn)
            
        self.btn_keep.clicked.connect(lambda: self.make_decision('keep'))
        self.btn_trash.clicked.connect(lambda: self.make_decision('trash'))
        
        self.layout.addWidget(self.lbl_warning)
        self.layout.addWidget(self.lbl_chip)
        self.layout.addLayout(btn_layout)

    def trigger(self, chip_id, level):
        self.lbl_chip.setText(f"NEW HARDWARE: {chip_id.upper()} (LVL {level})")
        self.raise_()
        self.show()

    def make_decision(self, choice):
        self.hide()
        self.decision_made.emit(choice)


class StatsPanel(QWidget):
    reset_triggered = pyqtSignal()
    swap_requested = pyqtSignal(str, str) 
    test_loot_triggered = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        self.bg_image_path = os.path.join(self.base_dir, "assets", "stats_panel.png")
        self.bg_pixmap = QPixmap(self.bg_image_path) if os.path.exists(self.bg_image_path) else None
        
        self.pending_conflict_chip = None 
        self.replacement_mode_active = False
        
        self.init_ui()

    def init_ui(self):
        assets = os.path.join(self.base_dir, "assets").replace("\\", "/")
        
        text_style = "color: #00ffcc; background-color: transparent; font-size: 12px; font-weight: bold; font-family: 'Courier New'; letter-spacing: 1px;"
        
        # --- BOTTOM STAT READOUTS ---
        self.lbl_momentum = QLabel("⚡ MOMENTUM: 50%", self); self.lbl_momentum.setStyleSheet(text_style); self.lbl_momentum.move(132, 352)
        self.lbl_adherence = QLabel("☑ ADHERENCE: 0%", self); self.lbl_adherence.setStyleSheet(text_style); self.lbl_adherence.move(132, 372) 
        self.lbl_relics = QLabel("🛡 RELICS: 0", self); self.lbl_relics.setStyleSheet(text_style); self.lbl_relics.move(132, 392)

        # --- DEV TOOLS ---
        self.btn_force_loot = QPushButton("FORCE DROP", self)
        self.btn_force_loot.setStyleSheet("background-color: #222; color: #ff00cc; border: 1px solid #ff00cc; font-family: 'Courier New'; font-weight: bold;")
        self.btn_force_loot.resize(90, 25)
        self.btn_force_loot.move(260, 10)
        self.btn_force_loot.clicked.connect(self.test_loot_triggered.emit)

        self.btn_reset_bays = QPushButton("RESET", self)
        self.btn_reset_bays.setStyleSheet("background-color: #222; color: #ff3333; border: 1px solid #ff3333; font-family: 'Courier New'; font-weight: bold;")
        self.btn_reset_bays.resize(90, 25)
        self.btn_reset_bays.move(260, 40)
        self.btn_reset_bays.clicked.connect(self.reset_triggered.emit)

        # --- BOTTOM LEFT DEV TOOLS (HEX TREE) ---
        self.btn_force_hex = QPushButton("+1 HEX", self)
        self.btn_force_hex.setStyleSheet("background-color: #222; color: #00ffcc; border: 1px solid #00ffcc; font-family: 'Courier New'; font-size: 10px; font-weight: bold;")
        self.btn_force_hex.resize(60, 20)
        self.btn_force_hex.move(20, 390)
        self.btn_force_hex.clicked.connect(self.test_add_hex)

        self.btn_reset_hex = QPushButton("CLR HEX", self)
        self.btn_reset_hex.setStyleSheet("background-color: #222; color: #ff3333; border: 1px solid #ff3333; font-family: 'Courier New'; font-size: 10px; font-weight: bold;")
        self.btn_reset_hex.resize(60, 20)
        self.btn_reset_hex.move(20, 420)
        self.btn_reset_hex.clicked.connect(self.test_clear_hex)

        # --- SCALED LEFT SIDE HEX TREE ---
        self.skill_tree_bg = QLabel(self)
        tree_pixmap = QPixmap(f"{assets}/skill_tree.png")
        
        if not tree_pixmap.isNull():
            scale_factor = 0.75
            scaled_tree = tree_pixmap.scaled(
                int(tree_pixmap.width() * scale_factor), 
                int(tree_pixmap.height() * scale_factor), 
                Qt.AspectRatioMode.KeepAspectRatio, 
                Qt.TransformationMode.SmoothTransformation
            )
            self.skill_tree_bg.setPixmap(scaled_tree)
            
        self.skill_tree_bg.move(20, 20) 

        self.hex_nodes = []
       
        self.hex_coords = [
            (25, 114), 
            (55, 136), 
            (23, 193), 
            (55, 215), 
            (26, 231),
            (52, 282), 
            (21, 306), 
            (51, 325), 
            (22, 344), 
            (55, 361)
        ]
        
        for i in range(10):
            hex_lbl = QLabel(self)
            hex_lbl.setPixmap(QPixmap(f"{assets}/skill_tree_point.png"))
            hex_lbl.move(*self.hex_coords[i])
            hex_lbl.hide()
            self.hex_nodes.append(hex_lbl)

        # --- CENTER BODY SCANNER & EKG ---
        self.body_scanner = BodyProgressWidget(
            f"{assets}/stats_body_hollow.png", 
            f"{assets}/stats_body_full.png", 
            f"{assets}/stats_body_scan.png",
            scale_factor=0.80,
            parent=self
        )
        self.body_scanner.move(112, 40) 

        self.ekg_bg = EKGWidget(f"{assets}/stats_ekg_box.png", parent=self)
        self.ekg_bg.move(125, 290) 

        # --- RIGHT SIDE HARDWARE CHIPS ---
        box_bg = f"{assets}/upgradeDescription_box.png"
        self.info_box = DescriptionBox(box_bg, self)

        self.bay_coordinates = [
            (245, 307), 
            (245, 250), 
            (245, 193), 
            (245, 136), 
            (245, 79)   
        ]

        chip_definitions = ["purge_filter", "overclock", "carbon_fiber", "neural", "optics", "frequency", "k9_chasis", "resonance_emitter", "adrenal", "heatsink"]
        self.chips = {}
        
        for cid in chip_definitions:
            node = SkillNode(cid, f"{assets}/{cid}_norm.png", f"{assets}/{cid}_press.png", self)
            node.hide()
            node.clicked.connect(lambda checked, n=node: self.handle_node_click(n))
            self.chips[cid] = node

        self.conflict_overlay = ConflictOverlay(self)
        self.conflict_overlay.decision_made.connect(self.handle_conflict_decision)
        # Add these to the very end of init_ui
        self.btn_force_hex.raise_()
        self.btn_reset_hex.raise_()

    def paintEvent(self, event):
        if self.bg_pixmap:
            painter = QPainter(self)
            painter.drawPixmap(self.rect(), self.bg_pixmap.scaled(self.size()))

    def update_initial_state(self, state):
        self.update_stats(state)

    def update_xp(self, current, maximum, xp_type): pass

    def update_stats(self, state):
        if not isinstance(state, dict): state = {}
        self.current_state = state 
        
        self.lbl_momentum.setText(f"⚡ MOMENTUM: {state.get('momentum_index', 50)}%")
        self.lbl_relics.setText(f"🛡 RELICS: {sum(state.get('inventory', {}).values())}")
        
        daily_pts = state.get("daily_hex_points", 0)
        
        for i, node in enumerate(self.hex_nodes):
            node.setVisible(i < daily_pts)
            
        if daily_pts >= 7:
            bg_name = "skill_tree_4.png"          
        elif daily_pts >= 4:
            bg_name = "skill_tree_3.png"          
        elif daily_pts >= 1:
            bg_name = "skill_tree_2.png"          
        else:
            bg_name = "skill_tree_default.png"    
            
        assets = os.path.join(self.base_dir, "assets").replace("\\", "/")
        new_bg = QPixmap(f"{assets}/{bg_name}")
        
        if not new_bg.isNull():
            scale_factor = 0.75
            self.skill_tree_bg.setPixmap(new_bg.scaled(
                int(new_bg.width() * scale_factor), 
                int(new_bg.height() * scale_factor), 
                Qt.AspectRatioMode.KeepAspectRatio, 
                Qt.TransformationMode.SmoothTransformation
            ))

        equipped = state.get("equipped_slots", [])
        for cid, node in self.chips.items():
            if cid in equipped:
                idx = equipped.index(cid)
                if idx < len(self.bay_coordinates):
                    node.move(*self.bay_coordinates[idx])
                    node.show()
                    node.update()
            else:
                node.hide()

        day_current = state.get("xp_day_current", 0)
        day_max = state.get("xp_day_max", 100)
        
        integration_pct = int((day_current / day_max) * 100) if day_max > 0 else 0
        integration_pct = min(100, max(0, integration_pct))
        
        self.body_scanner.set_percentage(integration_pct)

    def trigger_conflict(self, chip_id, level):
        self.pending_conflict_chip = chip_id
        self.conflict_overlay.trigger(chip_id, level)

    def handle_conflict_decision(self, decision):
        if decision == 'trash':
            self.pending_conflict_chip = None
            self.replacement_mode_active = False
            print("CHIP TRASHED.")
        elif decision == 'keep':
            self.replacement_mode_active = True
            print("REPLACEMENT MODE ACTIVE. CLICK A CHIP TO SWAP.")

    def handle_node_click(self, node):
        if self.replacement_mode_active and self.pending_conflict_chip:
            self.swap_requested.emit(self.pending_conflict_chip, node.internal_id)
            self.replacement_mode_active = False
            self.pending_conflict_chip = None
            self.info_box.hide()
        else:
            inv = getattr(self, "current_state", {}).get("inventory", {})
            lore = getattr(self, "current_state", {}).get("ai_lore", {})
            level = inv.get(node.internal_id, 0)
            ai_text = lore.get(node.internal_id, "Authenticating neural link...")
            
            title = f"{node.internal_id.upper()} (LVL {level})"
            self.info_box.show_info(title, ai_text, node.x(), node.y())

    def update_message(self, message):
        pass
    
    def test_add_hex(self, *args):
        print("DEBUG: +1 HEX Clicked!") # Verify the click in terminal
        
        current_pts = getattr(self, "current_state", {}).get("daily_hex_points", 0)
        if current_pts < 10:
            if not hasattr(self, "current_state"):
                self.current_state = {}
            self.current_state["daily_hex_points"] = current_pts + 1
            self.update_stats(self.current_state)

    def test_clear_hex(self, *args):
        print("DEBUG: CLR HEX Clicked!")
        
        if hasattr(self, "current_state"):
            self.current_state["daily_hex_points"] = 0
            self.update_stats(self.current_state)
    def mousePressEvent(self, event):
        print(f"TARGET ACQUIRED: X={event.pos().x()} | Y={event.pos().y()}")
        super().mousePressEvent(event)