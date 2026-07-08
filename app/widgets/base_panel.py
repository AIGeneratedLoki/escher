import os
from PyQt6.QtWidgets import QFrame, QVBoxLayout, QLabel, QSizePolicy
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QPainter, QPixmap

class BasePanel(QFrame):
    def __init__(self, title=None, bg_image=None, parent=None):
        super().__init__(parent)
        
        # Keep transparency for the frame itself
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setStyleSheet("background-color: transparent; border: none;")
        self.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Preferred)
        
        # Path resolution
        if bg_image:
            base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
            self.bg_image = os.path.join(base_dir, bg_image).replace("\\", "/")
        else:
            self.bg_image = None
            
        self.layout = QVBoxLayout(self)
        self.layout.setContentsMargins(20, 20, 20, 20)
        
        if title:
            self.title_label = QLabel(title.upper())
            self.title_label.setStyleSheet("color: #00d2ff; font-family: 'Courier New'; background: transparent;")
            self.layout.addWidget(self.title_label)

    # --- NEW BULLETPROOF BACKGROUND METHOD ---
    # Using paintEvent forces Qt to draw the image natively, ignoring stylesheet bugs
    def paintEvent(self, event):
        if self.size().width() <= 0 or self.size().height() <= 0:
            return
            
        if self.bg_image and os.path.exists(self.bg_image):
            painter = QPainter(self)
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
            
            pixmap = QPixmap(self.bg_image)
            painter.drawPixmap(self.rect(), pixmap.scaled(
                self.size(), 
                Qt.AspectRatioMode.IgnoreAspectRatio, 
                Qt.TransformationMode.SmoothTransformation
            ))