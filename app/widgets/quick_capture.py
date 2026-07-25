import os
from datetime import datetime
from PyQt6.QtWidgets import (QWidget, QTextEdit, QPushButton, QLabel, QDialog, 
                             QVBoxLayout, QHBoxLayout, QGridLayout, QSlider, QLineEdit)
from PyQt6.QtCore import Qt, QSize, QTimer
from PyQt6.QtGui import QIcon, QFontDatabase, QFont, QPainter, QPixmap
import re

# --- TOP LEVEL IMPORT ---
from core.orchestrator.events import Event

# --- Embedded Markdown Template ---
JOURNAL_TEMPLATE = """<span style="font-size: 1.5em; font-weight: 800; color: white;">## 🧍 Physical</span>
<span style="color: #ffd84d;">### Any pain or discomfort today? Where?</span>
<span style="color: #ffd84d;">### Any sensory triggers today (noise, light, texture, smell)?</span>

<span style="font-size: 1.5em; font-weight: 800; color: white;">## 🧠 Mental / Emotional</span>
<span style="color: #ffd84d;">### Main emotion(s) today (circle or list): calm · anxious · overwhelmed · irritable · content · sad · numb · excited · other:</span>
<span style="color: #ffd84d;">### What's been on my mind most today?</span>
<span style="color: #ffd84d;">### Anything that felt hard today?</span>
<span style="color: #ffd84d;">### Anything that felt good or went well today?</span>
<span style="color: #ffd84d;">## One small thing that would help me feel better today or tomorrow:</span>

<span style="font-size: 1.5em; font-weight: 800; color: white;">## 🔋 Masking / Social Load _(optional — skip if not relevant)_</span>
<span style="color: #ffd84d;">### Did I have to mask or perform today? How much? 1 — 2 — 3 — 4 — 5</span>
<span style="color: #ffd84d;">### Social battery remaining: 1 — 2 — 3 — 4 — 5</span>

<span style="font-size: 1.5em; font-weight: 800; color: white;">## 📝 Open Notes</span>

<span style="font-size: 1.5em; font-weight: 800; color: white;">## 🌱 Tomorrow</span>
<span style="color: #ffd84d;">- One thing I want to carry forward:</span>
<span style="color: #ffd84d;">- One thing I want to let go of:</span>
"""

# --- Custom UI Elements for Quick Scan ---
class ToggleButton(QPushButton):
    def __init__(self, text, parent=None):
        super().__init__(text, parent)
        self.setCheckable(True)
        self.setFixedSize(35, 25)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setStyleSheet("""
            QPushButton {
                background-color: rgba(255, 255, 255, 0.1);
                color: #ffffff;
                border: 1px solid #444;
                border-radius: 4px;
                font-weight: bold;
            }
            QPushButton:checked {
                background-color: rgba(0, 255, 204, 0.3);
                border: 1px solid #00ffcc;
                color: #00ffcc;
            }
        """)

class YesNoToggle(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(5)
        self.btn_y = ToggleButton("Y")
        self.btn_n = ToggleButton("N")
        layout.addWidget(self.btn_y)
        layout.addWidget(self.btn_n)

        self.btn_y.clicked.connect(self.set_yes)
        self.btn_n.clicked.connect(self.set_no)
        self.state = None

    def set_yes(self):
        self.btn_y.setChecked(True)
        self.btn_n.setChecked(False)
        self.state = True

    def set_no(self):
        self.btn_n.setChecked(True)
        self.btn_y.setChecked(False)
        self.state = False
        
    def set_value(self, val):
        if val == "Y": self.set_yes()
        elif val == "N": self.set_no()

    def get_value(self):
        if self.state is True: return "Y"
        if self.state is False: return "N"
        return "—"

class QuickScanWidget(QWidget):
    def __init__(self, font_family, parent=None):
        super().__init__(parent)
        self.setStyleSheet(f"""
            QLabel {{ color: #00ffcc; font-family: {font_family}; font-size: 11px; font-weight: bold; }}
            QSlider::groove:horizontal {{ border: 1px solid #444; height: 6px; background: rgba(0, 0, 0, 0.5); border-radius: 3px; }}
            QSlider::handle:horizontal {{ background: #00ffcc; width: 12px; margin: -3px 0; border-radius: 6px; cursor: pointer; }}
            QLineEdit {{ background: rgba(255,255,255,0.1); color: #fff; border: 1px solid #444; border-radius: 3px; font-family: {font_family}; padding-left: 5px; }}
        """)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 10)
        layout.setSpacing(10)

        title = QLabel("⚡ QUICK SCAN")
        title.setStyleSheet("font-size: 14px; color: #ffffff;")
        layout.addWidget(title)

        grid = QGridLayout()
        grid.setVerticalSpacing(15)
        layout.addLayout(grid)

        # Initialize Inputs
        self.sl_energy = QSlider(Qt.Orientation.Horizontal); self.sl_energy.setRange(1, 5); self.sl_energy.setValue(3)
        self.sl_mood = QSlider(Qt.Orientation.Horizontal); self.sl_mood.setRange(1, 5); self.sl_mood.setValue(3)
        self.sl_sensory = QSlider(Qt.Orientation.Horizontal); self.sl_sensory.setRange(1, 5); self.sl_sensory.setValue(3)
        self.sl_sleep_q = QSlider(Qt.Orientation.Horizontal); self.sl_sleep_q.setRange(1, 5); self.sl_sleep_q.setValue(3)

        self.le_sleep_h = QLineEdit()
        self.le_sleep_h.setPlaceholderText("Hrs")
        self.le_sleep_h.setFixedWidth(40)

        self.tgl_sleep = YesNoToggle()
        self.tgl_ate = YesNoToggle()
        self.tgl_meds = YesNoToggle()
        self.tgl_water = YesNoToggle()

        # Layout Grid (Row 0)
        grid.addWidget(QLabel("ENERGY:"), 0, 0)
        grid.addWidget(self.sl_energy, 0, 1)
        grid.addWidget(QLabel("MOOD:"), 0, 2)
        grid.addWidget(self.sl_mood, 0, 3)

        # Row 1
        grid.addWidget(QLabel("SENSORY:"), 1, 0)
        grid.addWidget(self.sl_sensory, 1, 1)
        grid.addWidget(QLabel("SLEEP (HRS):"), 1, 2)
        grid.addWidget(self.le_sleep_h, 1, 3)

        # Row 2
        grid.addWidget(QLabel("SLEEP QUAL:"), 2, 0)
        grid.addWidget(self.sl_sleep_q, 2, 1)
        grid.addWidget(QLabel("SLEPT WELL?"), 2, 2)
        grid.addWidget(self.tgl_sleep, 2, 3)

        # Row 3
        grid.addWidget(QLabel("ATE REGULARLY?"), 3, 0)
        grid.addWidget(self.tgl_ate, 3, 1)
        grid.addWidget(QLabel("TOOK MEDS?"), 3, 2)
        grid.addWidget(self.tgl_meds, 3, 3)

        # Row 4
        grid.addWidget(QLabel("DRANK WATER?"), 4, 0)
        grid.addWidget(self.tgl_water, 4, 1)

    def to_markdown(self):
        hrs = self.le_sleep_h.text() if self.le_sleep_h.text() else "_____"
        return (
            f"## ⚡ Quick Scan\n\n"
            f"Energy level: {self.sl_energy.value()} (1 = depleted, 5 = great)\n\n"
            f"Mood: {self.sl_mood.value()} (1 = low, 5 = good)\n\n"
            f"Sensory load today: {self.sl_sensory.value()} (1 = overwhelmed, 5 = comfortable)\n\n"
            f"Sleep last night: {hrs} hours Quality: {self.sl_sleep_q.value()}\n\n"
            f"Slept well? {self.tgl_sleep.get_value()} "
            f"Ate regularly today? {self.tgl_ate.get_value()} "
            f"Took meds/vitamins? {self.tgl_meds.get_value()} "
            f"Drank enough water? {self.tgl_water.get_value()}\n"
        )

    def load_from_markdown(self, text):
        m = re.search(r'Energy level:\s*(\d)', text)
        if m: self.sl_energy.setValue(int(m.group(1)))

        m = re.search(r'Mood:\s*(\d)', text)
        if m: self.sl_mood.setValue(int(m.group(1)))

        m = re.search(r'Sensory load today:\s*(\d)', text)
        if m: self.sl_sensory.setValue(int(m.group(1)))

        m = re.search(r'Sleep last night:\s*([\d\.]+)\s*hours', text)
        if m: self.le_sleep_h.setText(m.group(1))

        m = re.search(r'hours Quality:\s*(\d)', text)
        if m: self.sl_sleep_q.setValue(int(m.group(1)))

        m = re.search(r'Slept well\?\s*([YN])', text)
        if m: self.tgl_sleep.set_value(m.group(1))

        m = re.search(r'Ate regularly today\?\s*([YN])', text)
        if m: self.tgl_ate.set_value(m.group(1))

        m = re.search(r'Took meds/vitamins\?\s*([YN])', text)
        if m: self.tgl_meds.set_value(m.group(1))

        m = re.search(r'Drank enough water\?\s*([YN])', text)
        if m: self.tgl_water.set_value(m.group(1))


# --- Expanded Template Window ---
class TemplateExpandedDialog(QDialog):
    def __init__(self, file_path, assets_dir, font_family, parent=None):
        super().__init__(parent)
        self.file_path = file_path
        
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.Dialog)
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setFixedSize(700, 850) 
        
        self.setStyleSheet(f"""
            TemplateExpandedDialog {{
                border-image: url({assets_dir}/quick_capture_big_page_bg.png) 0 0 0 0 stretch stretch;
                background-color: transparent;
            }}
        """)
        
        layout = QVBoxLayout(self)
        layout.setContentsMargins(40, 40, 40, 30) 
        layout.setSpacing(15)

        # Injecting the Custom Quick Scan UI
        self.quick_scan = QuickScanWidget(font_family, self)
        layout.addWidget(self.quick_scan)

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
            QScrollBar:vertical {{ background: transparent; width: 8px; }}
            QScrollBar::handle:vertical {{ background: rgba(0, 255, 204, 0.3); border-radius: 4px; }}
        """)
        layout.addWidget(self.editor)

        self.close_btn = QPushButton(self)
        self.close_btn.setFixedSize(180, 45) 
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
        layout.addWidget(self.close_btn, alignment=Qt.AlignmentFlag.AlignCenter)

        self.load_file()

    def load_file(self):
        if os.path.exists(self.file_path):
            with open(self.file_path, "r", encoding="utf-8") as f:
                content = f.read()

            # Isolate the Quick Scan block to parse into the UI
            qs_match = re.search(r'(## ⚡ Quick Scan.*?)(?=## 🧍 Physical|\Z)', content, re.DOTALL)

            if qs_match:
                qs_text = qs_match.group(1)
                self.quick_scan.load_from_markdown(qs_text)
                # Remove it from the standard text editor so it isn't duplicated visually
                content = content.replace(qs_text, "")

            self.editor.setPlainText(content.strip("\n"))
                
        cursor = self.editor.textCursor()
        cursor.movePosition(cursor.MoveOperation.End)
        self.editor.setTextCursor(cursor)

    def save_and_close(self):
        qs_md = self.quick_scan.to_markdown()
        body = self.editor.toPlainText().strip()

        # Isolate the date at the top of the file so the Quick Scan can be inserted right beneath it
        date_match = re.match(r'^(\d{2}/\d{2}/\d{4})\n*', body)
        if date_match:
            date_str = date_match.group(1)
            body = body[len(date_match.group(0)):].strip()
            final_content = f"{date_str}\n\n{qs_md}\n{body}\n"
        else:
            final_content = f"{qs_md}\n{body}\n"

        try:
            with open(self.file_path, "w", encoding="utf-8") as f:
                f.write(final_content)
        except IOError as e:
            print(f"Save Error: {e}")
        self.accept()


class BrainDumpExpanded(QDialog):
    def __init__(self, file_path, assets_dir, font_family, parent=None):
        super().__init__(parent)
        self.file_path = file_path
        
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.Dialog)
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        
        self.setFixedSize(700, 800)
        
        self.setStyleSheet(f"""
            BrainDumpExpanded {{
                border-image: url({assets_dir}/braindump_big_bg.png) 0 0 0 0 stretch stretch;
                background-color: transparent;
            }}
        """)
        
        layout = QVBoxLayout(self)
        layout.setContentsMargins(40, 40, 40, 30) 
        layout.setSpacing(15)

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
            QScrollBar:vertical {{ background: transparent; width: 8px; }}
            QScrollBar::handle:vertical {{ background: rgba(0, 255, 204, 0.3); border-radius: 4px; }}
        """)
        layout.addWidget(self.editor)

        self.close_btn = QPushButton(self)
        self.close_btn.setFixedSize(180, 45) 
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
        
        layout.addWidget(self.close_btn, alignment=Qt.AlignmentFlag.AlignCenter)

        self.load_file()

    def load_file(self):
        if os.path.exists(self.file_path):
            with open(self.file_path, "r", encoding="utf-8") as f:
                self.editor.setPlainText(f.read())
                
        cursor = self.editor.textCursor()
        cursor.movePosition(cursor.MoveOperation.End)
        self.editor.setTextCursor(cursor)

    def save_and_close(self):
        try:
            with open(self.file_path, "w", encoding="utf-8") as f:
                f.write(self.editor.toPlainText())
        except IOError as e:
            print(f"Save Error: {e}")
        self.accept()


class QuickCapturePanel(QWidget):
    def __init__(self, parent=None, orchestrator=None):
        super().__init__(parent)
        self.orchestrator = orchestrator
        
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setStyleSheet("background-color: transparent;")
        
        self.journal_vault_dir = r"C:\Users\rickr\Documents\Obsidian Vault\Journal"
        self.braindump_dir = r"C:\Users\rickr\Desktop\BrainDump notes"
        self.braindump_file = os.path.join(self.braindump_dir, "braindump.txt")
        
        BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        self.assets_dir = os.path.join(BASE_DIR, "assets").replace("\\", "/")
        
        self.bg_image_path = os.path.join(self.assets_dir, "quick_capture_bg.png")
        
        os.makedirs(self.journal_vault_dir, exist_ok=True)
        os.makedirs(self.braindump_dir, exist_ok=True)
        
        self.current_mode = "journal"  
        self.active_date = datetime.now().date() 
        
        self.hidden_template_content = ""
        
        self.save_timer = QTimer(self)
        self.save_timer.setSingleShot(True)
        self.save_timer.timeout.connect(self.commit_to_disk)

        self.rollover_timer = QTimer(self)
        self.rollover_timer.timeout.connect(self.check_day_rollover)
        self.rollover_timer.start(60000)
        
        self.init_ui()
        self.load_current_state()

    def paintEvent(self, event):
        if os.path.exists(self.bg_image_path):
            painter = QPainter(self)
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
            pixmap = QPixmap(self.bg_image_path)
            painter.drawPixmap(self.rect(), pixmap.scaled(self.size(), Qt.AspectRatioMode.IgnoreAspectRatio, Qt.TransformationMode.SmoothTransformation))

    def init_ui(self):
        self.setFixedSize(370, 370)
        
        font_path = os.path.join(self.assets_dir, "Conthrax-Semibold.otf")
        font_id = QFontDatabase.addApplicationFont(font_path)
        
        if font_id != -1:
            font_family = QFontDatabase.applicationFontFamilies(font_id)[0]
            self.custom_font_family = f"'{font_family}'"
        else:
            print("Warning: Could not load Conthrax-Semibold.otf. Falling back to Courier New.")
            self.custom_font_family = "'Courier New'"
        
        self.editor = QTextEdit(self)
        self.editor.setGeometry(20, 40, 330, 260)
        self.editor.textChanged.connect(self.trigger_save_timer)
        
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
        self.prompt_btn.clicked.connect(self.open_template_view)
        self.prompt_btn.setStyleSheet("QPushButton { border: none; background: transparent; }")

        self.expand_btn = QPushButton(self)
        self.expand_btn.setGeometry(310, 312, 40, 32) 
        self.expand_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.expand_btn.clicked.connect(self.open_big_braindump)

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
        off_expand = f"{self.assets_dir}/bt_braindump_big_off.png" 
        
        if self.current_mode == "journal":
            self.set_element_icon(self.toggle_btn, "quick_toggle_J.png")
            self.set_element_icon(self.prompt_btn, "bt_prompt_on.png")
            self.set_element_icon(self.mode_watermark, "JOURNAL_ICON.png")
            
            self.prompt_btn.setEnabled(True)
            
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
                    full_content = f.read()
                
                # Hide the template from the small window
                separator = "## ⚡ Quick Scan"
                if separator in full_content:
                    parts = full_content.split(separator, 1)
                    content = parts[0].strip()
                    self.hidden_template_content = "\n\n" + separator + parts[1] 
                else:
                    content = full_content.strip()
                    self.hidden_template_content = ""

                if not content.startswith(today_display):
                    content = f"{today_display}\n\n{content}"
                
                self.editor.setPlainText(content + "\n\n")
            else: 
                self.hidden_template_content = ""
                self.editor.setPlainText(f"{today_display}\n\n")
                
        else: 
            self.set_element_icon(self.toggle_btn, "quick_toggle_BD.png")
            self.set_element_icon(self.prompt_btn, "bt_prompt_off.png")
            self.set_element_icon(self.mode_watermark, "BRAINDUMP_ICON.png")
            
            self.prompt_btn.setEnabled(False)
            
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
        
        # Pull text prior to saving for XP evaluation
        raw_text = self.editor.toPlainText().strip()
        word_count = len(raw_text.split())
        
        try:
            if self.current_mode == "journal":
                # Safely stitch the quick notes and hidden template back together
                final_content = raw_text + self.hidden_template_content
                
                with open(os.path.join(self.journal_vault_dir, f"{today_iso}.md"), "w", encoding="utf-8") as f: 
                    f.write(final_content)
            else:
                with open(self.braindump_file, "w", encoding="utf-8") as f: 
                    f.write(raw_text)
                    
            # --- ORCHESTRATOR XP FIRING ---
            if self.orchestrator and word_count > 0:
                current_hour = datetime.now().hour
                is_night_owl = current_hour >= 23 or current_hour < 5
                
                event = Event(
                    app="quick_capture",
                    type="journal.created",
                    user_id="rick",
                    payload={
                        "word_count": word_count,
                        "is_night_owl": is_night_owl,
                        "mode": self.current_mode
                    },
                    context={"panel": "journal"}
                )
                self.orchestrator.handle_event(event)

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

    def open_template_view(self):
        if self.current_mode != "journal": return
        
        self.commit_to_disk()
        
        today_iso = self.active_date.strftime("%Y-%m-%d")
        journal_file = os.path.join(self.journal_vault_dir, f"{today_iso}.md")

        with open(journal_file, "r", encoding="utf-8") as f:
            content = f.read()

        if "## 🧍 Physical" not in content:
            # Injecting the empty stub for the UI to latch onto, plus the rest of the template
            content += f"\n\n## ⚡ Quick Scan\n\n{JOURNAL_TEMPLATE}\n"
            with open(journal_file, "w", encoding="utf-8") as f:
                f.write(content)

        dialog = TemplateExpandedDialog(journal_file, self.assets_dir, self.custom_font_family, self)
        dialog.exec()
        
        self.load_current_state()

    def open_big_braindump(self):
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