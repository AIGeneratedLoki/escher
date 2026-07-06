from PySide6.QtWidgets import QLabel, QPushButton
from PySide6.QtCore import Qt
from app.widgets.base_panel import BasePanel

class RegulationPanel(BasePanel):
    def __init__(self, parent=None):
        super().__init__("OVERWHELM SUPPORT", parent)

        # Status indicator matching reference screen
        self.status_lbl = QLabel("CURRENT STATE: ● SYSTEM OPERATIONAL")
        self.status_lbl.setStyleSheet("""
            QLabel {
                font-family: 'Courier New', monospace;
                font-size: 12px;
                color: #55ff99;
                margin-bottom: 10px;
                background: transparent;
            }
        """)
        self.layout.addWidget(self.status_lbl)

        # High-priority tactical action button
        self.reset_btn = QPushButton("GROUND & RESET")
        self.reset_btn.setStyleSheet("""
            QPushButton {
                background-color: rgba(0, 85, 170, 0.3);
                color: #00d2ff;
                border: 2px solid #1a5ab5;
                font-family: 'Courier New', monospace;
                font-weight: bold;
                font-size: 13px;
                padding: 10px;
            }
            QPushButton:hover {
                background-color: rgba(0, 210, 255, 0.4);
                color: #ffffff;
                border: 2px solid #00d2ff;
            }
        """)
        self.layout.addWidget(self.reset_btn)