import os
from PyQt6.QtWidgets import QTextEdit, QPushButton, QWidget, QLabel
from PyQt6.QtCore import Qt, pyqtSignal
from app.widgets.base_panel import BasePanel

class ExpandedChatWindow(QWidget):
    def __init__(self, assets_dir):
        super().__init__()
        self.assets_dir = assets_dir
        
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.Window)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_QuitOnClose, False)
        
        self.setFixedSize(680, 850) 
        
        self.init_ui()
        self.apply_styles()
        self.center_window()

    def center_window(self):
        frame_geo = self.frameGeometry()
        screen_center = self.screen().availableGeometry().center()
        frame_geo.moveCenter(screen_center)
        self.move(frame_geo.topLeft())

    def init_ui(self):
        # Only the absolute necessary components are initialized here
        self.bg_label = QLabel(self)
        self.bg_label.setObjectName("BigChatBG")
        self.bg_label.setGeometry(0, 0, 680, 850)
        
        # Explicitly NO TreeView or other containers initialized here
        
        self.btn_new_chat = QPushButton(self)
        self.btn_new_chat.setObjectName("btnNewChatBig")
        self.btn_new_chat.setGeometry(480, 690, 150, 35) 
        
        self.input_area = QTextEdit(self)
        self.input_area.setObjectName("InputAreaBig")
        self.input_area.setGeometry(110, 750, 360, 70) 
        
        self.btn_send = QPushButton(self)
        self.btn_send.setObjectName("btnSendBig")
        self.btn_send.setGeometry(480, 745, 80, 80) 
        
        self.btn_close = QPushButton(self)
        self.btn_close.setObjectName("btnCloseExpanded")
        self.btn_close.setGeometry(610, 40, 40, 40)
        self.btn_close.clicked.connect(self.hide)

    def apply_styles(self):
        style = f"""
            QLabel#BigChatBG {{ border-image: url('{self.assets_dir}/big_chat_bg.png') 0 0 0 0 stretch stretch; }}
            QTextEdit#InputAreaBig {{ background: transparent; color: #ffffff; border: none; font-family: 'Courier New'; }}
            QPushButton {{ background: transparent; border: none; }}
            QPushButton#btnNewChatBig {{ border-image: url('{self.assets_dir}/bt_newchat_big_norm.png') 0 0 0 0 stretch stretch; }}
            QPushButton#btnSendBig {{ border-image: url('{self.assets_dir}/bt_bigchat_send_norm.png') 0 0 0 0 stretch stretch; }}
            QPushButton#btnCloseExpanded {{ border-image: url('{self.assets_dir}/bt_bigchat_close_norm.png') 0 0 0 0 stretch stretch; }}
        """
        self.setStyleSheet(style)


class ChatPanel(BasePanel):
    send_message_signal = pyqtSignal(str)
    
    def __init__(self, parent=None):
        super().__init__(title=None, bg_image="assets/main_chat_bg.png", parent=parent)
        self.base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        self.assets_dir = os.path.join(self.base_dir, "assets").replace("\\", "/")
        self.init_ui()
        self.apply_styles()

    def init_ui(self):
        self.btn_new_chat = QPushButton(self)
        self.btn_new_chat.setObjectName("btnNewChat")
        self.btn_new_chat.setGeometry(25, 220, 100, 30) 
        
        self.btn_expand = QPushButton(self)
        self.btn_expand.setObjectName("btnExpand")
        self.btn_expand.setGeometry(285, 220, 55, 30) 
        
        self.input_area = QTextEdit(self)
        self.input_area.setGeometry(25, 255, 175, 60) 
        
        self.btn_send = QPushButton(self)
        self.btn_send.setObjectName("btnSend")
        self.btn_send.setGeometry(260, 255, 60, 60) 
        
        self.btn_expand.clicked.connect(self.toggle_expanded_state)
        self.btn_send.clicked.connect(lambda: self.send_message_signal.emit(self.input_area.toPlainText()))

    def apply_styles(self):
        style = f"""
            QPushButton#btnSend {{ border-image: url('{self.assets_dir}/bt_smallchat_send_norm.png') 0 0 0 0 stretch stretch; }}
            QPushButton#btnExpand {{ border-image: url('{self.assets_dir}/bt_expandchat_norm.png') 0 0 0 0 stretch stretch; }}
            QPushButton#btnNewChat {{ border-image: url('{self.assets_dir}/bt_newchat_small_norm.png') 0 0 0 0 stretch stretch; }}
        """
        self.setStyleSheet(style)

    def toggle_expanded_state(self):
        if not hasattr(self, 'expanded_window') or not self.expanded_window.isVisible():
            self.expanded_window = ExpandedChatWindow(self.assets_dir)
            self.expanded_window.show()
        else:
            self.expanded_window.raise_()
            self.expanded_window.activateWindow()