import os
from PyQt6.QtWidgets import QTextEdit, QPushButton, QTreeView, QWidget, QLabel
from PyQt6.QtCore import Qt, pyqtSignal
from app.widgets.base_panel import BasePanel

class ExpandedChatWindow(QWidget):
    def __init__(self, assets_dir):
        super().__init__()
        self.assets_dir = assets_dir
        
        # Make it a floating, borderless window with a transparent background
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.Window)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        
        # NARROWER AND TALLER (More Rectangle)
        self.setFixedSize(680, 850) 
        
        self.init_ui()
        self.apply_styles()

    def init_ui(self):
        # 1. Background Graphic
        self.bg_label = QLabel(self)
        self.bg_label.setObjectName("BigChatBG")
        self.bg_label.setGeometry(0, 0, 680, 850)
        
        # 2. History Sidebar (Left side)
        self.history_tree = QTreeView(self)
        self.history_tree.setGeometry(40, 85, 110, 550) 
        
        # Collapse History Button
        self.btn_history_toggle = QPushButton(self)
        self.btn_history_toggle.setObjectName("btnHistoryToggle")
        self.btn_history_toggle.setGeometry(120, 660, 40, 40)
        
        # 3. Main Chat Display
        self.chat_display = QWidget(self)
        self.chat_display.setStyleSheet("background: transparent;")
        self.chat_display.setGeometry(180, 85, 460, 550)
        
        # 4. New Chat Button (Shifted left to account for narrower width)
        self.btn_new_chat = QPushButton(self)
        self.btn_new_chat.setObjectName("btnNewChatBig")
        self.btn_new_chat.setGeometry(490, 650, 150, 35)
        
        # 5. Bottom Input Area
        self.input_container = QWidget(self)
        self.input_container.setObjectName("InputContainerBig")
        self.input_container.setGeometry(180, 710, 460, 100)
        
        # Transparent Text Edit
        self.input_area = QTextEdit(self.input_container)
        self.input_area.setGeometry(15, 10, 335, 80) 
        self.input_area.setPlaceholderText("THIS IS WHERE I TYPE A PROMPT\nI WANT AT LEAST 4 LINES VISIBLE")
        
        # Massive Send Button
        self.btn_send = QPushButton(self.input_container)
        self.btn_send.setObjectName("btnSendBig")
        self.btn_send.setGeometry(360, 10, 85, 80)
        
        # 6. Close Button 
        self.btn_close = QPushButton("X", self)
        self.btn_close.setObjectName("btnCloseExpanded")
        self.btn_close.setGeometry(620, 35, 30, 30)
        self.btn_close.clicked.connect(self.close)

    def apply_styles(self):
        style = f"""
            QLabel#BigChatBG {{
                border-image: url('{self.assets_dir}/big_chat_bg.png') 0 0 0 0 stretch stretch;
            }}
            
            QWidget#InputContainerBig {{
                background: transparent;
                /* Temporarily removed the dark background so you can align with the native art */
            }}
            
            QTextEdit {{
                background: transparent;
                color: #ffffff;
                border: none;
                font-family: 'Courier New';
                font-size: 14px;
                padding: 4px;
            }}
            
            QPushButton {{ 
                background: transparent; 
                border: none; 
            }}
            
            /* Temporary red borders to align with your asset */
            QPushButton#btnHistoryToggle {{ border: 1px solid red; }}
            QPushButton#btnNewChatBig {{ border: 1px solid red; }}
            QPushButton#btnSendBig {{ border: 1px solid red; }}
            
            QPushButton#btnCloseExpanded {{
                color: #ffffff;
                font-weight: bold;
                background: rgba(255, 0, 0, 0.5);
                border-radius: 4px;
            }}
            QPushButton#btnCloseExpanded:hover {{
                background: rgba(255, 0, 0, 0.8);
            }}
        """
        self.setStyleSheet(style)


class ChatPanel(BasePanel):
    send_message_signal = pyqtSignal(str)
    
    def __init__(self, parent=None):
        super().__init__(title=None, bg_image="assets/main_chat_bg.png", parent=parent)
        self.is_expanded = False
        self.layout.setContentsMargins(0, 0, 0, 0)
        self.base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        self.assets_dir = os.path.join(self.base_dir, "assets").replace("\\", "/")
        
        self.init_ui()
        self.apply_styles()

    def init_ui(self):
        self.chat_display = QWidget(self) 
        self.chat_display.setStyleSheet("background: transparent;")
        self.chat_display.setGeometry(25, 25, 315, 190) 
        
        self.btn_new_chat = QPushButton(self)
        self.btn_new_chat.setGeometry(25, 220, 100, 30) 
        
        self.btn_expand = QPushButton(self)
        self.btn_expand.setGeometry(285, 220, 55, 30) 
        
        self.input_area = QTextEdit(self)
        self.input_area.setGeometry(25, 255, 190, 60) 
        self.input_area.setPlaceholderText("Ready for input...")
        
        self.btn_send = QPushButton(self)
        self.btn_send.setGeometry(220, 255, 120, 60) 
        
        self.history_tree = QTreeView(self)
        self.history_tree.hide() 
        
        self.btn_expand.clicked.connect(self.toggle_expanded_state)
        self.btn_send.clicked.connect(lambda: self.send_message_signal.emit(self.input_area.toPlainText()))

    def apply_styles(self):
        style = f"""
            QTextEdit {{
                background: rgba(15, 15, 30, 0.7);
                color: #ffffff;
                border: 1px solid #4a668f;
                font-family: 'Courier New';
                border-radius: 6px;
                padding: 6px;
            }}
            QPushButton {{ background: transparent; border: none; }}
            QPushButton#btnSend {{ border-image: url('{self.assets_dir}/bt_smallchat_send_norm.png') 0 0 0 0 stretch stretch; }}
            QPushButton#btnSend:pressed {{ border-image: url('{self.assets_dir}/bt_smallchat_send_press.png') 0 0 0 0 stretch stretch; }}
            QPushButton#btnExpand {{ border-image: url('{self.assets_dir}/bt_expandchat_norm.png') 0 0 0 0 stretch stretch; }}
            QPushButton#btnExpand:pressed {{ border-image: url('{self.assets_dir}/bt_expandchat_press.png') 0 0 0 0 stretch stretch; }}
            QPushButton#btnNewChat {{ border-image: url('{self.assets_dir}/bt_newchat_small_norm.png') 0 0 0 0 stretch stretch; }}
            QPushButton#btnNewChat:pressed {{ border-image: url('{self.assets_dir}/bt_newchat_small_press.png') 0 0 0 0 stretch stretch; }}
        """
        self.setStyleSheet(style)
        
        self.btn_send.setObjectName("btnSend")
        self.btn_expand.setObjectName("btnExpand")
        self.btn_new_chat.setObjectName("btnNewChat")

    def toggle_expanded_state(self):
        if not hasattr(self, 'expanded_window') or not self.expanded_window.isVisible():
            self.expanded_window = ExpandedChatWindow(self.assets_dir)
            self.expanded_window.show()
        else:
            self.expanded_window.raise_()
            self.expanded_window.activateWindow()