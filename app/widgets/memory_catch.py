import os
import json
from datetime import datetime
from PyQt6.QtWidgets import (QWidget, QLineEdit, QPushButton, QLabel, 
                             QDialog, QVBoxLayout, QGridLayout, QTextEdit)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QIcon, QFontDatabase, QPixmap, QPainter
from app.widgets.recipes_panel import RecipeWindow

# --- TOP LEVEL IMPORT ---
from core.orchestrator.events import Event

class MemoryVaultExpanded(QDialog):
    def __init__(self, vault_file, assets_dir, font_family, current_category, parent=None):
        super().__init__(parent)
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.Dialog)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setFixedSize(400, 600) 
        
        self.bg_label = QLabel(self)
        self.bg_label.setPixmap(QPixmap(f"{assets_dir}/bt_mem_all_bg.png"))
        self.bg_label.setScaledContents(True)
        self.bg_label.setGeometry(0, 0, 400, 600)
        self.bg_label.lower()

        # --- NEW: Action Buttons ---
        self.strike_btn = QPushButton(self)
        self.strike_btn.setGeometry(280, 15, 35, 35) 
        self.strike_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.strike_btn.setStyleSheet(f"""
            QPushButton {{ border-image: url('{assets_dir}/mem_strike_norm.png'); background: transparent; border: none; }}
            QPushButton:pressed {{ border-image: url('{assets_dir}/mem_strike_press.png'); }}
        """)
        self.strike_btn.clicked.connect(self.strike_item)

        self.delete_btn = QPushButton(self)
        self.delete_btn.setGeometry(325, 15, 35, 35) 
        self.delete_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.delete_btn.setStyleSheet(f"""
            QPushButton {{ border-image: url('{assets_dir}/mem_del_norm.png'); background: transparent; border: none; }}
            QPushButton:pressed {{ border-image: url('{assets_dir}/mem_del_press.png'); }}
        """)
        self.delete_btn.clicked.connect(self.delete_item)
        # ---------------------------
        
        layout = QVBoxLayout(self)
        layout.setContentsMargins(35, 45, 35, 25) 
        layout.setSpacing(15)
        
        self.display = QTextEdit(self)
        self.display.setReadOnly(True)
        self.display.setStyleSheet(f"""
            QTextEdit {{
                background: transparent;
                border: none;
                color: #ffffff;
                font-family: {font_family};
                font-size: 13px;
            }}
            QScrollBar:vertical {{ background: transparent; width: 8px; }}
            QScrollBar::handle:vertical {{ background: rgba(0, 255, 204, 0.3); border-radius: 4px; }}
        """)
        layout.addWidget(self.display)
        
        self.done_btn = QPushButton("", self)
        self.done_btn.setFixedSize(140, 40)
        self.done_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.done_btn.setStyleSheet(f"""
            QPushButton {{
                border-image: url('{assets_dir}/bt_mem_all_done_norm.png') 0 0 0 0 stretch stretch;
                background: transparent;
                border: none;
            }}
            QPushButton:pressed {{
                border-image: url('{assets_dir}/bt_mem_all_done_press.png') 0 0 0 0 stretch stretch;
            }}
        """)
        self.done_btn.clicked.connect(self.accept)
        layout.addWidget(self.done_btn, alignment=Qt.AlignmentFlag.AlignCenter)
        
        self.load_vault(vault_file, current_category)

    def load_vault(self, vault_file, category):
        self.vault_file = vault_file 
        self.current_category = category 
        
        if not os.path.exists(vault_file):
            self.display.setHtml("SYSTEM VAULT IS EMPTY.")
            self.rendered_items = []
            return
            
        try:
            with open(vault_file, 'r') as f:
                self.full_vault = json.load(f)
        except Exception:
            self.full_vault = []
        
        display_items = self.full_vault if category == "general" else [v for v in self.full_vault if v.get("category") == category]
        
        # --- NEW: Sort items so completed ones drop to the bottom ---
        active_items = [item for item in display_items if not item.get('struck')]
        struck_items = [item for item in display_items if item.get('struck')]
        self.rendered_items = active_items + struck_items
        
        if not self.rendered_items:
            self.display.setHtml("NO DATA FOUND.")
            return
            
        # --- NEW: Render using HTML for strikethrough support ---
        html = ""
        for item in self.rendered_items:
            cat = item.get('category', '').upper()
            sub = item.get('subject', '')
            pri = item.get('priority', 'low').upper()
            note = item.get('note', '')
            is_struck = item.get('struck', False)
            strike_date = item.get('strike_date', '')
            
            if is_struck:
                html += f"<div style='color: #777777;'>"
                html += f"<s>CATEGORY: {cat}<br>SUBJECT:  {sub}<br>PRIORITY: {pri}"
                if note:
                    html += f"<br>NOTE:<br>  {note}"
                html += f"</s><br><br>[COMPLETED: {strike_date}]</div>"
            else:
                html += f"<div>CATEGORY: {cat}<br>SUBJECT:  {sub}<br>PRIORITY: {pri}"
                if note:
                    html += f"<br>NOTE:<br>  {note}"
                html += "</div>"
                
            html += "<br>-----------------------------------<br><br>"
            
        self.display.setHtml(html)

    # --- NEW: Helper method to find which item your cursor is currently on ---
    def get_selected_item(self):
        if not hasattr(self, 'rendered_items') or not self.rendered_items:
            return None
            
        cursor = self.display.textCursor()
        cursor_pos = cursor.position()
        plain_text = self.display.toPlainText()
        
        # Split the text chunks by our exact divider line
        blocks = plain_text.split("-----------------------------------")
        
        current_len = 0
        for i, block in enumerate(blocks):
            block_end = current_len + len(block) + 35 # 35 is the length of the dashes
            if current_len <= cursor_pos <= block_end:
                if i < len(self.rendered_items):
                    return self.rendered_items[i]
            current_len = block_end
            
        return None

    # --- NEW: Strikethrough Action ---
    def strike_item(self):
        item = self.get_selected_item()
        if not item or item.get('struck'):
            return
            
        for v in self.full_vault:
            if v.get('id') == item.get('id'):
                v['struck'] = True
                v['strike_date'] = datetime.now().strftime("%b %d, %Y - %I:%M %p")
                break
                
        with open(self.vault_file, 'w') as f:
            json.dump(self.full_vault, f, indent=4)
            
        self.load_vault(self.vault_file, self.current_category)

    # --- NEW: Delete Action ---
    def delete_item(self):
        item = self.get_selected_item()
        if not item:
            return
            
        self.full_vault = [v for v in self.full_vault if v.get('id') != item.get('id')]
                
        with open(self.vault_file, 'w') as f:
            json.dump(self.full_vault, f, indent=4)
            
        self.load_vault(self.vault_file, self.current_category)


class MemoryNoteDialog(QDialog):
    def __init__(self, assets_dir, font_family, category, subject, parent=None):
        super().__init__(parent)
        self.assets_dir = assets_dir
        self.current_priority = "low"
        self.priorities = ["low", "med", "high"]
        
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.Dialog)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setFixedSize(350, 250) 
        
        self.bg_label = QLabel(self)
        self.bg_label.setPixmap(QPixmap(f"{self.assets_dir}/bt_memnote_bg.png"))
        self.bg_label.setScaledContents(True)
        self.bg_label.setGeometry(0, 0, 350, 250)
        self.bg_label.lower()

        self.done_btn = QPushButton("", self) 
        self.done_btn.setGeometry(25, 5, 80, 30)
        self.done_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.done_btn.setStyleSheet(f"""
            QPushButton {{
                border-image: url('{self.assets_dir}/bt_memnote_done-norm.png') 0 0 0 0 stretch stretch;
                background: transparent; border: none;
            }}
            QPushButton:pressed {{
                border-image: url('{self.assets_dir}/bt_memnote_done-press.png') 0 0 0 0 stretch stretch;
            }}
        """)
        self.done_btn.clicked.connect(self.accept)

        self.header_lbl = QLabel(self)
        self.header_lbl.setGeometry(35, 50, 240, 60)
        self.header_lbl.setStyleSheet(f"color: #ffffff; font-family: {font_family}; font-size: 11px; background: transparent;")
        cat_text = category.upper() if category else "GENERAL"
        sub_text = subject.upper() if subject else "..."
        self.header_lbl.setText(f"CATEGORY: {cat_text}\nSUBJECT:  {sub_text}\nNOTE:")

        self.priority_btn = QPushButton(self)
        self.priority_btn.setGeometry(280, 60, 40, 25)
        self.priority_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.priority_btn.clicked.connect(self.cycle_priority)
        self.update_priority_icon()
        self.priority_btn.setStyleSheet("QPushButton { border: none; background: transparent; }")
        
        self.editor = QTextEdit(self)
        self.editor.setGeometry(35, 115, 280, 100)
        self.editor.setStyleSheet(f"background: transparent; border: none; color: #ffffff; font-family: {font_family}; font-size: 13px;")
        self.editor.setPlaceholderText("Enter extended memory notes here...")
        
    def cycle_priority(self):
        idx = (self.priorities.index(self.current_priority) + 1) % 3
        self.current_priority = self.priorities[idx]
        self.update_priority_icon()
        
    def update_priority_icon(self):
        path = os.path.join(self.assets_dir, f"mem_priority_{self.current_priority}.png")
        if os.path.exists(path):
            self.priority_btn.setIcon(QIcon(path))
            self.priority_btn.setIconSize(self.priority_btn.size())

    def get_note_data(self):
        return {"note": self.editor.toPlainText().strip(), "priority": self.current_priority}


class MemoryCatchPanel(QWidget):
    def __init__(self, parent=None, orchestrator=None):
        super().__init__(parent)
        self.orchestrator = orchestrator
        self.setObjectName("MemoryCatchPanel") 
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setFixedSize(370, 168)
        
        BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        self.assets_dir = os.path.join(BASE_DIR, "assets").replace("\\", "/")
        self.vault_file = os.path.join(BASE_DIR, "data", "memory_catch.json")
        
        self.setStyleSheet("background-color: transparent;")
        
        self.bg_image_path = os.path.join(self.assets_dir, "memory_catch_bg.png")
        
        self.selected_category = "general"
        self.extended_note = ""
        self.current_priority = "low"
        self.init_ui()

    def paintEvent(self, event):
        if os.path.exists(self.bg_image_path):
            painter = QPainter(self)
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
            pixmap = QPixmap(self.bg_image_path)
            painter.drawPixmap(self.rect(), pixmap.scaled(self.size(), Qt.AspectRatioMode.IgnoreAspectRatio, Qt.TransformationMode.SmoothTransformation))

    def init_ui(self):
        font_path = os.path.join(self.assets_dir, "Conthrax-Semibold.otf")
        if os.path.exists(font_path):
            font_id = QFontDatabase.addApplicationFont(font_path)
            self.custom_font = f"'{QFontDatabase.applicationFontFamilies(font_id)[0]}'" if font_id != -1 else "'Arial'"
        else:
            self.custom_font = "'Arial'"
        
        self.input_bg = QLabel(self)
        self.input_bg.setGeometry(12, 16, 260, 32)
        self.input_bg.setPixmap(QPixmap(f"{self.assets_dir}/mem_text_input_box.png"))
        self.input_bg.setStyleSheet("background: transparent;")
        
        self.subject_input = QLineEdit(self)
        self.subject_input.setGeometry(20, 17, 180, 30)
        self.subject_input.setStyleSheet(f"background: transparent; border: none; color: #00ffcc; font-family: {self.custom_font}; font-size: 11px;")
        self.subject_input.setPlaceholderText("Capture memory...")
        
        self.note_trigger = QPushButton(self)
        self.note_trigger.setGeometry(208, 19, 24, 24) 
        self.note_trigger.setStyleSheet(f"border-image: url('{self.assets_dir}/bt_mem_note.png'); border: none; background: transparent;")
        self.note_trigger.clicked.connect(self.open_note_dialog)

        self.send_btn = QPushButton(self)
        self.send_btn.setGeometry(240, 18, 28, 28)
        self.send_btn.setStyleSheet(f"border-image: url('{self.assets_dir}/bt_mem_send_norm.png'); background: transparent; border: none;")
        self.send_btn.clicked.connect(self.save_memory)
        
        self.view_all_btn = QPushButton("", self)
        self.view_all_btn.setGeometry(282, 16, 75, 32)
        self.view_all_btn.setStyleSheet(f"border-image: url('{self.assets_dir}/bt_mem_all_norm.png'); background: transparent; border: none;")
        self.view_all_btn.clicked.connect(self.open_view_all)

        self.grid_container = QWidget(self)
        self.grid_container.setGeometry(14, 60, 342, 90)
        self.grid_container.setStyleSheet("background: transparent;")
        grid_layout = QGridLayout(self.grid_container)
        grid_layout.setSpacing(4)
        
        cats = [("general", "bt_mem_general"), ("events", "bt_mem_events"), ("movies", "bt_mem_movies"), 
        ("tv", "bt_mem_tv"), ("games", "bt_mem_games"), ("hoidays", "bt_mem_hoidays"), 
        ("books", "bt_mem_books"), ("podcasts", "bt_mem_podcasts"), ("food", "bt_mem_food"), ("music", "bt_mem_music")]
        
        self.category_btns = {}
        for i, (cat_id, base_name) in enumerate(cats):
            btn = QPushButton()
            btn.setFixedSize(65, 40)
            btn.setCheckable(True)
            norm = f"{self.assets_dir}/{base_name}_norm.png"
            press = f"{self.assets_dir}/bt_mem_holidays_press.png" if cat_id == "hoidays" else f"{self.assets_dir}/{base_name}_press.png"
            btn.setStyleSheet(f"QPushButton {{ border-image: url('{norm}'); background: transparent; border: none; }} QPushButton:pressed, QPushButton:checked {{ border-image: url('{press}'); }}")
            btn.clicked.connect(lambda checked, c=cat_id: self.select_category(c))
            self.category_btns[cat_id] = btn
            grid_layout.addWidget(btn, *divmod(i, 5))
            
    def select_category(self, cat_id):
        if cat_id == "food":
            # 1. Grab the top-level main window
            main_window = self.window()
            
            # 2. Create the dark overlay
            dimmer = QWidget(main_window)
            dimmer.setGeometry(main_window.rect())
            # rgba controls the color and opacity (0,0,0 is black, 180 is the opacity level out of 255)
            dimmer.setStyleSheet("background-color: rgba(0, 0, 0, 180); border-radius: 8px;") 
            dimmer.show()
            
            # 3. Launch the recipe window
            data_dir = os.path.join(os.path.dirname(self.assets_dir), "data").replace("\\", "/")
            recipe_dialog = RecipeWindow(self.assets_dir, data_dir, self.custom_font, self)
            recipe_dialog.exec() # The code literally pauses here until you close the recipe window
            
            # 4. Destroy the dimmer the exact millisecond the dialog closes
            dimmer.deleteLater()
            
            self.category_btns["food"].setChecked(False)
            return

        self.selected_category = cat_id
        for cid, btn in self.category_btns.items(): 
            btn.setChecked(cid == cat_id)

    def open_note_dialog(self):
        dialog = MemoryNoteDialog(self.assets_dir, self.custom_font, self.selected_category, self.subject_input.text(), self)
        dialog.editor.setPlainText(self.extended_note)
        if dialog.exec():
            data = dialog.get_note_data()
            self.extended_note = data["note"]
            self.current_priority = data["priority"]
            
    def open_view_all(self):
        MemoryVaultExpanded(self.vault_file, self.assets_dir, self.custom_font, self.selected_category, self).exec()

    def save_memory(self):
        if not self.subject_input.text().strip(): return
        mem = {"id": datetime.now().strftime("%Y%m%d%H%M%S"), "category": self.selected_category, 
               "subject": self.subject_input.text().strip(), "note": self.extended_note, "priority": self.current_priority}
        try:
            with open(self.vault_file, 'r+') as f:
                vault = json.load(f)
                vault.append(mem)
                f.seek(0); json.dump(vault, f, indent=4)
        except:
            with open(self.vault_file, 'w') as f: json.dump([mem], f)
            
        # --- ORCHESTRATOR XP FIRING ---
        if hasattr(self, 'orchestrator') and self.orchestrator:
            event = Event(
                app="vault",
                type="item.created",
                user_id="rick",
                payload={
                    "is_cross_linked": False,
                    "category": self.selected_category
                },
                context={"panel": "memory_catch"}
            )
            self.orchestrator.handle_event(event)
            
        self.subject_input.clear(); self.extended_note = ""