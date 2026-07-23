import sys
import os
import signal
from PyQt6.QtWidgets import QApplication
from PyQt6.QtGui import QFontDatabase, QFont
from app.main_window import EscherHUD 
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

if __name__ == "__main__":
    app = QApplication(sys.argv)
    
    # Locate the assets directory relative to this script
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))
    ASSETS_DIR = os.path.join(BASE_DIR, "assets").replace("\\", "/")
    
    # --- GLOBAL FONT FIX ---
    font_path = os.path.join(ASSETS_DIR, "Conthrax-Semibold.otf").replace("\\", "/")
    font_id = QFontDatabase.addApplicationFont(font_path)
    
    if font_id != -1:
        font_family = QFontDatabase.applicationFontFamilies(font_id)[0]
        global_font = QFont(font_family, 11)
        app.setFont(global_font)
        print(f"SUCCESS: Global app font set to {font_family}")
    else:
        print(f"ERROR: Could not load Conthrax globally from {font_path}.")
    # -----------------------
    
    # Inject absolute paths into your QSS string using f-strings
    app.setStyleSheet(f"""
        QWidget#MainCanvas {{
            background-color: transparent;
            border: none;
        }}
        
        StyledPanel#ContentPanel {{
            border-image: url({ASSETS_DIR}/chat_bg.png) 12 12 12 12 repeat stretch;
            border-top: none;
            border-bottom-left-radius: 6px;
            border-bottom-right-radius: 6px;
        }}

        QWidget#headerBar {{
            background-color: rgba(16, 20, 28, 0.95);
            border-top: 2px solid #00ffcc;
            border-left: 2px solid #00ffcc;
            border-right: 2px solid #00ffcc;
            border-top-left-radius: 8px;
            border-top-right-radius: 8px;
        }}
        
        QPushButton#btnMinimize {{
            border: none;
            background: transparent;
            border-image: url({ASSETS_DIR}/btn_min_normal.png);
        }}
        QPushButton#btnMinimize:pressed {{
            border-image: url({ASSETS_DIR}/btn_min_pressed.png);
        }}
        
        QPushButton#btnClose {{
            border: none;
            background: transparent;
            border-image: url({ASSETS_DIR}/btn_close_normal.png);
        }}
        QPushButton#btnClose:pressed {{
            border-image: url({ASSETS_DIR}/btn_close_pressed.png);
        }}
    """)
    
    window = EscherHUD()
    window.show()
    
    # --- ENABLE CTRL+C INTERRUPT ---
    signal.signal(signal.SIGINT, signal.SIG_DFL)
    
    sys.exit(app.exec())