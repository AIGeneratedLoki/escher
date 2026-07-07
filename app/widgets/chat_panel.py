import os
import requests
from PyQt6.QtWidgets import QWidget, QLabel, QTextEdit, QPushButton, QTextBrowser
from PyQt6.QtCore import Qt, pyqtSignal, QThread
from app.widgets.base_panel import BasePanel

# =====================================================================
# 1. OPTIMIZED SPEED WORKER
# =====================================================================
class LLMWorker(QThread):
    response_received = pyqtSignal(str)
    error_occurred = pyqtSignal(str)

    def __init__(self, prompt, model_name="gemma-4-E4B-it-GGUF-Q4_K_M"):
        super().__init__()
        self.prompt = prompt
        self.model_name = model_name
        self.api_url = "http://localhost:13305/v1/chat/completions" 

    def run(self):
        # Merge system rules right into user prompt for GGUF template safety
        full_prompt = f"System Instruction: You are Escher, a desktop HUD assistant. Give extremely short, punchy, and direct answers. No fluff.\n\nUser Question: {self.prompt}"

        payload = {
            "model": self.model_name,
            "messages": [
                {"role": "user", "content": full_prompt}
            ],
            "temperature": 0.2,
            "top_p": 0.9,
            "max_tokens": 100 
        }
        try:
            # Lowered timeout to 15 seconds so you don't have to wait forever to get the punchline
            response = requests.post(self.api_url, json=payload, timeout=15)
            
            if response.status_code == 200:
                data = response.json()
                reply = data["choices"][0]["message"]["content"].strip()
                
                if not reply:
                    reply = "Yeah... I got nothin'."
                    
                self.response_received.emit(reply)
            else:
                self.response_received.emit("Yeah... I got nothin'. (Server Error)")
        except requests.exceptions.Timeout:
            # Catching the timeout specifically to deliver the line
            self.response_received.emit("Yeah... I got nothin'. (Request timed out)")
        except Exception:
            # Catch-all for any other weird network drops
            self.response_received.emit("Yeah... I got nothin'.")


# =====================================================================
# 2. EXPANDED WINDOW (BIG CHAT)
# =====================================================================
class ExpandedChatWindow(QWidget):
    message_sent_signal = pyqtSignal(str)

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
        self.bg_label = QLabel(self)
        self.bg_label.setObjectName("BigChatBG")
        self.bg_label.setGeometry(0, 0, 680, 850)
        
        self.chat_history = QTextBrowser(self)
        self.chat_history.setObjectName("ChatHistoryBig")
        self.chat_history.setGeometry(110, 100, 460, 560)
        
        self.btn_new_chat = QPushButton(self)
        self.btn_new_chat.setObjectName("btnNewChatBig")
        self.btn_new_chat.setGeometry(480, 690, 150, 35) 
        
        self.input_area = QTextEdit(self)
        self.input_area.setObjectName("InputAreaBig")
        self.input_area.setGeometry(110, 750, 360, 70) 
        self.input_area.setPlaceholderText("Enter command or prompt...")
        
        self.btn_send = QPushButton(self)
        self.btn_send.setObjectName("btnSendBig")
        self.btn_send.setGeometry(480, 745, 80, 80) 
        
        self.btn_close = QPushButton(self)
        self.btn_close.setObjectName("btnCloseExpanded")
        self.btn_close.setGeometry(610, 40, 40, 40)
        
        self.btn_close.clicked.connect(self.hide)
        self.btn_send.clicked.connect(self.submit_message)

    def apply_styles(self):
        # Set font sizes larger for clear legibility
        style = f"""
            QLabel#BigChatBG {{ border-image: url('{self.assets_dir}/big_chat_bg.png') 0 0 0 0 stretch stretch; }}
            QTextEdit#InputAreaBig {{ background: transparent; color: #ffffff; border: none; font-family: 'Courier New'; font-size: 15px; }}
            QTextBrowser#ChatHistoryBig {{ background: transparent; border: none; font-family: 'Courier New'; font-size: 16px; color: #ffffff; }}
            QPushButton {{ background: transparent; border: none; }}
            QPushButton#btnNewChatBig {{ border-image: url('{self.assets_dir}/bt_newchat_big_norm.png') 0 0 0 0 stretch stretch; }}
            QPushButton#btnSendBig {{ border-image: url('{self.assets_dir}/bt_bigchat_send_norm.png') 0 0 0 0 stretch stretch; }}
            QPushButton#btnCloseExpanded {{ border-image: url('{self.assets_dir}/bt_bigchat_close_norm.png') 0 0 0 0 stretch stretch; }}
        """
        self.setStyleSheet(style)

    def submit_message(self):
        text = self.input_area.toPlainText().strip()
        if text:
            self.message_sent_signal.emit(text)
            self.input_area.clear()


# =====================================================================
# 3. DOCK PANEL (SMALL CHAT)
# =====================================================================
class ChatPanel(BasePanel):
    send_message_signal = pyqtSignal(str)
    
    def __init__(self, parent=None):
        super().__init__(title=None, bg_image="assets/main_chat_bg.png", parent=parent)
        self.base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        self.assets_dir = os.path.join(self.base_dir, "assets").replace("\\", "/")
        
        self.expanded_window = ExpandedChatWindow(self.assets_dir)
        self.expanded_window.message_sent_signal.connect(self.handle_send_request)
        self.expanded_window.btn_new_chat.clicked.connect(self.clear_all_history)
        
        self.init_ui()
        self.apply_styles()
        
        self.update_displays("<p style='color: #00ffcc;'><b>Escher HUD System Initialized...</b></p>")

    def init_ui(self):
        self.chat_history_small = QTextBrowser(self)
        self.chat_history_small.setObjectName("ChatHistorySmall")
        self.chat_history_small.setGeometry(25, 45, 320, 165)
        
        self.btn_new_chat = QPushButton(self)
        self.btn_new_chat.setObjectName("btnNewChat")
        self.btn_new_chat.setGeometry(25, 220, 100, 30) 
        
        self.btn_expand = QPushButton(self)
        self.btn_expand.setObjectName("btnExpand")
        self.btn_expand.setGeometry(285, 220, 55, 30) 
        
        self.input_area = QTextEdit(self)
        self.input_area.setObjectName("InputAreaSmall")
        self.input_area.setGeometry(25, 255, 175, 60) 
        self.input_area.setPlaceholderText("Prompt...")
        
        self.btn_send = QPushButton(self)
        self.btn_send.setObjectName("btnSend")
        self.btn_send.setGeometry(260, 255, 60, 60) 
        
        self.btn_expand.clicked.connect(self.toggle_expanded_state)
        self.btn_send.clicked.connect(self.submit_small_message)
        self.btn_new_chat.clicked.connect(self.clear_all_history)

    def apply_styles(self):
        # Scaled up text sizing to 14px for better display visibility
        style = f"""
            QTextBrowser#ChatHistorySmall {{ background: transparent; border: none; font-family: 'Courier New'; font-size: 14px; color: #ffffff; }}
            QTextEdit#InputAreaSmall {{ background: transparent; color: #ffffff; border: none; font-family: 'Courier New'; font-size: 13px; }}
            QPushButton#btnSend {{ border-image: url('{self.assets_dir}/bt_smallchat_send_norm.png') 0 0 0 0 stretch stretch; }}
            QPushButton#btnExpand {{ border-image: url('{self.assets_dir}/bt_expandchat_norm.png') 0 0 0 0 stretch stretch; }}
            QPushButton#btnNewChat {{ border-image: url('{self.assets_dir}/bt_newchat_small_norm.png') 0 0 0 0 stretch stretch; }}
        """
        self.setStyleSheet(style)

    def submit_small_message(self):
        text = self.input_area.toPlainText().strip()
        if text:
            self.handle_send_request(text)
            self.input_area.clear()

    def handle_send_request(self, text):
        self.update_displays(f"<br><b style='color: #00d2ff;'>User:</b> {text}")
        self.update_displays("<b style='color: #ffff00;'>Escher:</b> Thinking...")
        
        self.worker = LLMWorker(text)
        self.worker.response_received.connect(self.handle_worker_success)
        self.worker.error_occurred.connect(self.handle_worker_error)
        self.worker.start()

    def handle_worker_success(self, reply):
        self.remove_thinking_line()
        self.update_displays(f"<b style='color: #00ffcc;'>Escher:</b> {reply}")

    def handle_worker_error(self, error_msg):
        self.remove_thinking_line()
        self.update_displays(f"<b style='color: #ff3333;'>System Error:</b> {error_msg}")

    def update_displays(self, html_text):
        self.chat_history_small.append(html_text)
        self.expanded_window.chat_history.append(html_text)

    def remove_thinking_line(self):
        for history_widget in [self.chat_history_small, self.expanded_window.chat_history]:
            cursor = history_widget.textCursor()
            cursor.movePosition(cursor.MoveOperation.End)
            cursor.select(cursor.SelectionType.LineUnderCursor)
            cursor.removeSelectedText()
            cursor.deletePreviousChar()

    def clear_all_history(self):
        self.chat_history_small.clear()
        self.expanded_window.chat_history.clear()

    def toggle_expanded_state(self):
        if not self.expanded_window.isVisible():
            self.expanded_window.show()
        else:
            self.expanded_window.raise_()
            self.expanded_window.activateWindow()