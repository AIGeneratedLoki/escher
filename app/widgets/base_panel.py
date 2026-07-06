from PyQt6.QtWidgets import QFrame, QVBoxLayout, QLabel, QSizePolicy
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QPainter, QPixmap

class BasePanel(QFrame):
    def __init__(self, title=None, bg_image=None, parent=None):
        super().__init__(parent)
        
        # Ensure the background layers can render transparently
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setStyleSheet("background: transparent; border: none;")
        
        self.bg_image = bg_image
        self.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Preferred)
        self.layout = QVBoxLayout(self)
        self.layout.setContentsMargins(20, 20, 20, 20)
        
        if title:
            self.title_label = QLabel(title.upper())
            self.title_label.setStyleSheet("color: #00d2ff; font-family: 'Courier New';")
            self.layout.addWidget(self.title_label)

    def paintEvent(self, event):
        if self.size().width() <= 0 or self.size().height() <= 0:
            return
            
        if self.bg_image:
            painter = QPainter(self)
            pixmap = QPixmap(self.bg_image)
            painter.drawPixmap(self.rect(), pixmap.scaled(self.size(), Qt.AspectRatioMode.IgnoreAspectRatio))