from PyQt6.QtWidgets import QDialog, QVBoxLayout, QLabel
from PyQt6.QtCore import Qt

class NotificationWidget(QDialog):
    def __init__(self, message, parent=None):
        super().__init__(parent)
        
        # These flags ensure it stays above all other apps 
        # while remaining frameless and transparent.
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint | 
            Qt.WindowType.WindowStaysOnTopHint |
            Qt.WindowType.Tool 
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setFixedSize(300, 100)
        
        # Simple layout for the notification text
        layout = QVBoxLayout(self)
        self.label = QLabel(message)
        self.label.setStyleSheet("color: #00ffcc; font-weight: bold; background: rgba(16, 20, 28, 0.9); padding: 10px; border-radius: 5px;")
        layout.addWidget(self.label)