import os
from datetime import datetime
from PyQt6.QtWidgets import QWidget, QTextEdit, QPushButton, QLabel, QDialog, QVBoxLayout
from PyQt6.QtCore import Qt, QSize, QTimer
from PyQt6.QtGui import QIcon, QFontDatabase, QFont
import random

class BrainDumpExpanded(QDialog):
    """A large, frameless pop-up window for organizing the entire Braindump file."""
    def __init__(self, file_path, assets_dir, font_family, parent=None):
        super().__init__(parent)
        self.file_path = file_path
        
        # Make it a frameless pop-up that sits on top
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.Dialog)
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        
        # TALL AND SKINNY: Adjust these two numbers to perfectly match your background image size!
        self.setFixedSize(400, 800)
        
        self.setStyleSheet(f"""
            BrainDumpExpanded {{
                background-color: transparent;
                border-image: url({assets_dir}/braindump_big_bg.png) 0 0 0 0 stretch stretch;
            }}
        """)
        
        # Internal layout with margins to keep the text off the edges of your background graphic
        layout = QVBoxLayout(self)
        layout.setContentsMargins(40, 40, 40, 30) 
        layout.setSpacing(15)

        # 1. The Large Editor (Transparent to show your custom background)
        self.editor = QTextEdit(self)
        self.editor.setStyleSheet(f"""
            QTextEdit {{
                background: transparent;
                border: none;
                color: #ffffff;
                font-family: {font_family};
                font-size: 15px;
                padding: 0px;
            }}
            /* A subtle matching scrollbar for when the notes get long */
            QScrollBar:vertical {{ 
                background: transparent; 
                width: 8px; 
            }}
            QScrollBar::handle:vertical {{ 
                background: rgba(0, 255, 204, 0.3); 
                border-radius: 4px; 
            }}
        """)
        layout.addWidget(self.editor)

        # 2. Close / Save Graphic Button at the very bottom
        self.close_btn = QPushButton(self)
        self.close_btn.setFixedSize(180, 45) # Adjust these dimensions to match your graphic's aspect ratio
        self.close_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        
        norm_close = f"{assets_dir}/bt_braindump_close_norm.png"
        press_close = f"{assets_dir}/bt_braindump_close_press.png"
        
        self.close_btn.setStyleSheet(f"""
            QPushButton {{
                border-image: url({norm_close}) 0 0 0 0 stretch stretch;
                background: transparent;
            }}
            QPushButton:pressed {{
                border-image: url({press_close}) 0 0 0 0 stretch stretch;
            }}
        """)
        self.close_btn.clicked.connect(self.save_and_close)
        
        # Align center so the image doesn't stretch across the entire layout
        layout.addWidget(self.close_btn, alignment=Qt.AlignmentFlag.AlignCenter)

        self.load_file()

    def load_file(self):
        """Pulls the entire document into the big editor."""
        if os.path.exists(self.file_path):
            with open(self.file_path, "r", encoding="utf-8") as f:
                self.editor.setPlainText(f.read())
                
        # Move cursor to the end
        cursor = self.editor.textCursor()
        cursor.movePosition(cursor.MoveOperation.End)
        self.editor.setTextCursor(cursor)

    def save_and_close(self):
        """Writes the reorganized notes back to disk and closes the view."""
        try:
            with open(self.file_path, "w", encoding="utf-8") as f:
                f.write(self.editor.toPlainText())
        except IOError as e:
            print(f"Save Error: {e}")
        self.accept()


class QuickCapturePanel(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        
        self.journal_vault_dir = r"C:\Users\rickr\Documents\Obsidian Vault\Journal"
        self.braindump_dir = r"C:\Users\rickr\Desktop\BrainDump notes"
        self.braindump_file = os.path.join(self.braindump_dir, "braindump.txt")
        
        BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        self.assets_dir = os.path.join(BASE_DIR, "assets").replace("\\", "/")
        
        # FORCING TRANSPARENT BACKGROUND BEHIND THE BORDER IMAGE
        self.setStyleSheet(f"""
            QuickCapturePanel {{
                background-color: transparent;
                border-image: url({self.assets_dir}/quick_capture_bg.png) 0 0 0 0 stretch stretch;
            }}
        """)
        
        os.makedirs(self.journal_vault_dir, exist_ok=True)
        os.makedirs(self.braindump_dir, exist_ok=True)
        
        self.current_mode = "journal"  
        self.active_date = datetime.now().date() 
        self.prompts = [
            "What is on your mind right now?",
            "What are you avoiding working on today?",
            "Write down three things you can hear or see right now.",
            "What is the most important task for the next hour?",
            "Dump your current frustrations completely unfiltered.",
            "What went right yesterday that you want to repeat today?"
        ]
        
        self.save_timer = QTimer(self)
        self.save_timer.setSingleShot(True)
        self.save_timer.timeout.connect(self.commit_to_disk)

        self.rollover_timer = QTimer(self)
        self.rollover_timer.timeout.connect(self.check_day_rollover)
        self.rollover_timer.start(60000)
        
        self.init_ui()
        self.load_current_state()

    def init_ui(self):
        self.setFixedSize(370, 370)
        
        font_path = os.path.join(self.assets_dir, "Cothrax-Semibold.otf")
        font_id = QFontDatabase.addApplicationFont(font_path)
        
        if font_id != -1:
            font_family = QFontDatabase.applicationFontFamilies(font_id)[0]
            self.custom_font_family = f"'{font_family}'"
        else:
            print("Warning: Could not load Cothrax-Semibold.otf. Falling back to Courier New.")
            self.custom_font_family = "'Courier New'"
        
        self.editor = QTextEdit(self)
        self.editor.setGeometry(20, 40, 330, 260)
        self.editor.textChanged.connect(self.trigger_save_timer)
        
        # STRIPPED SOLID BACKGROUND AND BORDER - Let the graphic do the work
        self.editor.setStyleSheet(f"""
            QTextEdit {{
                background-color: transparent; 
                border: none; 
                color: #ffffff; 
                font-family: {self.custom_font_family}; 
                font-size: 13px; 
                padding: 8px;
            }}
        """)
        
        self.mode_watermark = QLabel(self)
        self.mode_watermark.setGeometry(265, 195, 75, 75)
        self.mode_watermark.setScaledContents(True)
        self.mode_watermark.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        
        self.toggle_btn = QPushButton(self)
        self.toggle_btn.setGeometry(20, 315, 45, 25)
        self.toggle_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.toggle_btn.clicked.connect(self.swap_operational_mode)
        self.toggle_btn.setStyleSheet("QPushButton { border: none; background: transparent; }")
        
        self.prompt_btn = QPushButton(self)
        self.prompt_btn.setGeometry(110, 312, 100, 32)
        self.prompt_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.prompt_btn.clicked.connect(self.inject_writing_seed)
        self.prompt_btn.setStyleSheet("QPushButton { border: none; background: transparent; }")

        # --- Big Braindump Button initialized here ---
        self.expand_btn = QPushButton(self)
        self.expand_btn.setGeometry(310, 312, 40, 32) 
        self.expand_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.expand_btn.clicked.connect(self.open_big_braindump)
        # Stylesheet is dynamically set in load_current_state()

        # Layer Stack Enforcement
        self.editor.raise_()
        self.mode_watermark.raise_()
        self.toggle_btn.raise_()
        self.prompt_btn.raise_()
        self.expand_btn.raise_()

    def load_current_state(self):
        today_iso = self.active_date.strftime("%Y-%m-%d")
        today_display = self.active_date.strftime("%m/%d/%Y")
        
        self.editor.blockSignals(True) 
        
        norm_expand = f"{self.assets_dir}/bt_braindump_big_norm.png"
        press_expand = f"{self.assets_dir}/bt_braindump_big_press.png"
        off_expand = f"{self.assets_dir}/bt_braindump_big_off.png" # Make sure this file exists!
        
        if self.current_mode == "journal":
            self.set_element_icon(self.toggle_btn, "quick_toggle_J.png")
            self.set_element_icon(self.prompt_btn, "bt_prompt_on.png")
            self.set_element_icon(self.mode_watermark, "JOURNAL_ICON.png")
            
            self.prompt_btn.setEnabled(True)
            
            # Disable and grey out the braindump expand button
            self.expand_btn.setEnabled(False)
            self.expand_btn.setStyleSheet(f"""
                QPushButton {{
                    border-image: url({off_expand}) 0 0 0 0 stretch stretch;
                    background: transparent;
                }}
            """)
            
            target_file = os.path.join(self.journal_vault_dir, f"{today_iso}.md")
            if os.path.exists(target_file):
                with open(target_file, "r", encoding="utf-8") as f: 
                    content = f.read()
                if not content.startswith(today_display):
                    content = f"{today_display}\n\n{content}"
                self.editor.setPlainText(content)
            else: 
                self.editor.setPlainText(f"{today_display}\n\n")
                
        else: # Braindump Mode
            self.set_element_icon(self.toggle_btn, "quick_toggle_BD.png")
            self.set_element_icon(self.prompt_btn, "bt_prompt_off.png")
            self.set_element_icon(self.mode_watermark, "BRAINDUMP_ICON.png")
            
            self.prompt_btn.setEnabled(False)
            
            # Enable and illuminate the braindump expand button
            self.expand_btn.setEnabled(True)
            self.expand_btn.setStyleSheet(f"""
                QPushButton {{
                    border-image: url({norm_expand}) 0 0 0 0 stretch stretch;
                    background: transparent;
                }}
                QPushButton:pressed {{
                    border-image: url({press_expand}) 0 0 0 0 stretch stretch;
                }}
            """)
            
            if os.path.exists(self.braindump_file):
                with open(self.braindump_file, "r", encoding="utf-8") as f: 
                    content = f.read()
                
                if today_display not in content:
                    if content.strip():
                        content += f"\n\n{today_display}\n\n"
                    else:
                        content = f"{today_display}\n\n"
                self.editor.setPlainText(content)
            else: 
                self.editor.setPlainText(f"{today_display}\n\n")

        cursor = self.editor.textCursor()
        cursor.movePosition(cursor.MoveOperation.End)
        self.editor.setTextCursor(cursor)
        self.editor.blockSignals(False)

    def trigger_save_timer(self):
        self.save_timer.start(1000) 

    def commit_to_disk(self):
        today_iso = self.active_date.strftime("%Y-%m-%d")
        payload = self.editor.toPlainText()
        try:
            if self.current_mode == "journal":
                with open(os.path.join(self.journal_vault_dir, f"{today_iso}.md"), "w", encoding="utf-8") as f: 
                    f.write(payload)
            else:
                with open(self.braindump_file, "w", encoding="utf-8") as f: 
                    f.write(payload)
        except IOError as e:
            print(f"Save Error: {e}")

    def check_day_rollover(self):
        actual_current_date = datetime.now().date()
        if actual_current_date > self.active_date:
            self.commit_to_disk()
            self.active_date = actual_current_date
            self.load_current_state()

    def swap_operational_mode(self):
        self.current_mode = "braindump" if self.current_mode == "journal" else "journal"
        self.load_current_state()

    def inject_writing_seed(self):
        if self.current_mode != "journal": return
        seed = random.choice(self.prompts)
        self.editor.setPlainText(f"{self.editor.toPlainText()}\n\n// PROMPT: {seed}\n")
        cursor = self.editor.textCursor()
        cursor.movePosition(cursor.MoveOperation.End)
        self.editor.setTextCursor(cursor)
        self.editor.setFocus()

    def open_big_braindump(self):
        """Forces a disk save, opens the big editor window, and reloads on close."""
        self.commit_to_disk()
        
        dialog = BrainDumpExpanded(self.braindump_file, self.assets_dir, self.custom_font_family, self)
        dialog.exec()
        
        self.load_current_state()

    def set_element_icon(self, target_widget, filename):
        path = os.path.join(self.assets_dir, filename)
        if os.path.exists(path):
            if isinstance(target_widget, QPushButton):
                target_widget.setIcon(QIcon(path))
                target_widget.setIconSize(target_widget.size())
            elif isinstance(target_widget, QLabel):
                target_widget.setPixmap(QIcon(path).pixmap(target_widget.size()))