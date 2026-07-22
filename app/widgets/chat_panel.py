import os
import json
import requests
from datetime import datetime
from googleapiclient.discovery import build
from PyQt6.QtWidgets import QWidget, QLabel, QTextEdit, QPushButton, QTextBrowser
from PyQt6.QtCore import Qt, pyqtSignal, QThread
from PyQt6.QtGui import QPainter, QPixmap
from app.widgets.base_panel import BasePanel

# =====================================================================
# 1. OPTIMIZED SPEED WORKER (LEMONADE COMPATIBLE W/ TOOLS)
# =====================================================================
class LLMWorker(QThread):
    response_received = pyqtSignal(str)
    error_occurred = pyqtSignal(str)
    tool_requested = pyqtSignal(str, dict)

    def __init__(self, prompt, model_name="Qwen3.5-4B-GGUF", app_context=""): 
        super().__init__()
        self.prompt = prompt
        self.model_name = model_name 
        self.app_context = app_context 
        self.api_url = "http://localhost:13305/api/v1/chat/completions"

    def run(self):
        headers = {
            "Authorization": "Bearer lemonade",
            "Content-Type": "application/json"
        }
        
        available_tools = [
            {
                "type": "function",
                "function": {
                    "name": "add_to_calendar",
                    "description": "Add a new event to the calendar.",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "event_name": {"type": "string", "description": "The title of the event"},
                            "date": {"type": "string", "description": "The date and time (e.g., 'tomorrow at 9 AM')"}
                        },
                        "required": ["event_name", "date"]
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "add_to_tasks",
                    "description": "Add a new item to the task list.",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "task_name": {"type": "string", "description": "The description of the task"}
                        },
                        "required": ["task_name"]
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "mark_habit",
                    "description": "Mark a daily routine habit as complete or incomplete.",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "habit_name": {"type": "string", "description": "The name of the habit (e.g., 'Brush teeth', 'Feed Loki')"},
                            "status": {"type": "boolean", "description": "True to mark complete, false to mark incomplete"}
                        },
                        "required": ["habit_name", "status"]
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "add_memory",
                    "description": "Save a thought, idea, or note to the memory vault.",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "category": {
                                "type": "string", 
                                "enum": ["general", "events", "movies", "tv", "games", "hoidays", "books", "podcasts", "food", "music"],
                                "description": "The category to file the memory under."
                            },
                            "subject": {"type": "string", "description": "The main topic or subject of the memory."},
                            "note": {"type": "string", "description": "Optional extended details or context."},
                            "priority": {"type": "string", "enum": ["low", "med", "high"]}
                        },
                        "required": ["category", "subject"]
                    }
                }
            }
        ]
        
        payload = {
            "model": self.model_name,
            "messages": [
                {
                    "role": "system", 
                    "content": f"You are Escher, a fast HUD assistant. You have access to tools to manage calendars, tasks, daily habits, and memory vaults.\n\n{self.app_context}\n\nUse your tools when requested. Output raw answers only."
                },
                {
                    "role": "user", 
                    "content": self.prompt
                }
            ],
            "temperature": 0.1,
            "max_tokens": 512,
            "tools": available_tools,       
            "tool_choice": "auto"           
        }
        
        try:
            response = requests.post(self.api_url, json=payload, headers=headers, timeout=60)
            
            if response.status_code == 200:
                data = response.json()
                message_data = data.get("choices", [{}])[0].get("message", {})
                
                if "tool_calls" in message_data and message_data["tool_calls"]:
                    tool_call = message_data["tool_calls"][0]
                    func_name = tool_call["function"]["name"]
                    raw_args = tool_call["function"]["arguments"]
                    
                    func_args = json.loads(raw_args) if isinstance(raw_args, str) else raw_args
                    self.tool_requested.emit(func_name, func_args)
                    return
                
                content = message_data.get("content", "").strip()
                reasoning = message_data.get("reasoning_content", "").strip()
                
                if content: reply = content
                elif reasoning: reply = reasoning
                else: reply = "Yeah... I got nothin'. (Model returned blank)"
                    
                self.response_received.emit(reply)
            else:
                self.response_received.emit(f"Server Error ({response.status_code})")
        except Exception as e:
            self.response_received.emit(f"Connection Failed: {str(e)}")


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
# 3. DOCK PANEL (SMALL CHAT W/ LIVE GOOGLE SYNCHRONIZATION)
# =====================================================================
class ChatPanel(BasePanel):
    send_message_signal = pyqtSignal(str)
    
    def __init__(self, parent=None, today_panel=None, habits_panel=None, memory_panel=None): 
        super().__init__(title=None, bg_image="assets/main_chat_bg.png", parent=parent)
        self.base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        self.assets_dir = os.path.join(self.base_dir, "assets").replace("\\", "/")
        
        self.today_panel = today_panel
        self.habits_panel = habits_panel
        self.memory_panel = memory_panel
        
        self.expanded_window = ExpandedChatWindow(self.assets_dir)
        self.expanded_window.message_sent_signal.connect(self.handle_send_request)
        self.expanded_window.btn_new_chat.clicked.connect(self.clear_all_history)
        
        self.init_ui()
        self.apply_styles()
        
        self.update_displays("<p style='color: #00ffcc;'><b>Escher HUD System Initialized...</b></p>")

    def paintEvent(self, event):
        if self.size().width() <= 0 or self.size().height() <= 0: return
        if self.bg_image and os.path.exists(self.bg_image):
            painter = QPainter(self)
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
            pixmap = QPixmap(self.bg_image)
            painter.drawPixmap(self.rect(), pixmap.scaled(self.size(), Qt.AspectRatioMode.IgnoreAspectRatio, Qt.TransformationMode.SmoothTransformation))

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
        # 1. Update UI with the exact text you typed
        self.update_displays(f"<br><b style='color: #00d2ff;'>User:</b> {text}")
        self.update_displays("<b style='color: #ffff00;'>Escher:</b> Thinking...")
        
        # 2. Slash Tag Interceptor
        llm_prompt = text
        lower_text = text.lower()
        
        if lower_text.startswith("habits/"):
            action = text[7:].strip()
            # Force the AI to use the tool, skipping normal conversation
            llm_prompt = f"SYSTEM DIRECTIVE: Execute the 'mark_habit' tool for: '{action}'. Output the tool call immediately without conversational text."
            
        elif lower_text.startswith("vault/"):
            parts = text.split("/", 2)
            if len(parts) == 3:
                cat = parts[1].strip()
                note = parts[2].strip()
                # Force the memory vault tool and tell it to auto-generate a subject
                llm_prompt = f"SYSTEM DIRECTIVE: Execute the 'add_memory' tool to save this note: '{note}' under the category '{cat}'. Create a brief 2-word subject. Output the tool call immediately."
            else:
                # If you just typed "vault/ something" without a category, put it in general
                note = text[6:].strip()
                llm_prompt = f"SYSTEM DIRECTIVE: Execute the 'add_memory' tool to save this note: '{note}' under the category 'general'. Create a brief 2-word subject. Output the tool call immediately."

        # 3. Build the Live App Context
        app_context = "CURRENT APP STATE:\n"
        
        if self.habits_panel:
            app_context += "Daily Habits:\n"
            for h_name, h_state in self.habits_panel.current_state.items():
                status = "Complete" if h_state else "Incomplete"
                app_context += f"- {h_name}: {status}\n"
                
        if self.memory_panel:
            app_context += "\nMemory Vault Categories available: general, events, movies, tv, games, holidays, books, podcasts, food, music.\n"
            
            # --- NEW: Inject the actual vault data so Escher can read it to you ---
            try:
                import json
                with open(self.memory_panel.vault_file, 'r') as f:
                    vault_data = json.load(f)
                    if vault_data:
                        app_context += "\nCurrent Memory Vault Contents:\n"
                        for item in vault_data:
                            cat = item.get('category', 'general').upper()
                            sub = item.get('subject', '')
                            note = item.get('note', '')
                            app_context += f"- [{cat}] {sub} (Notes: {note})\n"
            except Exception:
                pass

        # Inject the calendar vision
        if self.today_panel and hasattr(self.today_panel, 'cached_events_text'):
            app_context += f"\nUpcoming Calendar Events:\n{self.today_panel.cached_events_text}\n"

        # 4. Pass the modified prompt and the live context to the worker
        self.worker = LLMWorker(llm_prompt, app_context=app_context)
        self.worker.response_received.connect(self.handle_worker_success)
        self.worker.error_occurred.connect(self.handle_worker_error)
        self.worker.tool_requested.connect(self.execute_system_tool)
        self.worker.start()

    def handle_worker_success(self, reply):
        self.remove_thinking_line()
        self.update_displays(f"<b style='color: #00ffcc;'>Escher:</b> {reply}")

    def handle_worker_error(self, error_msg):
        self.remove_thinking_line()
        self.update_displays(f"<b style='color: #ff3333;'>System Error:</b> {error_msg}")

    # =====================================================================
    # LIVE SYSTEM TOOL ROUTER
    # =====================================================================
    def execute_system_tool(self, func_name, func_args):
        self.remove_thinking_line()
        
        try:
            if func_name == "add_to_tasks":
                if not self.today_panel or not self.today_panel.creds: return
                task_title = func_args.get("task_name")
                self.update_displays(f"<b style='color: #ffaa00;'>System:</b> Syncing '{task_title}' to tasks...")
                service = build('tasks', 'v1', credentials=self.today_panel.creds)
                service.tasks().insert(tasklist='@default', body={'title': task_title}).execute()
                self.today_panel.refresh_data()
                self.update_displays("<b style='color: #00ffcc;'>Escher:</b> Task added successfully.")
                
            elif func_name == "add_to_calendar":
                if not self.today_panel or not self.today_panel.creds: return
                event_title = func_args.get("event_name")
                event_date = func_args.get("date")
                self.update_displays(f"<b style='color: #ffaa00;'>System:</b> Scheduling '{event_title}'...")
                service = build('calendar', 'v3', credentials=self.today_panel.creds)
                service.events().quickAdd(calendarId='rickrice2nd@gmail.com', text=f"{event_title} on {event_date}").execute()
                self.today_panel.refresh_data()
                self.update_displays(f"<b style='color: #00ffcc;'>Escher:</b> Scheduled successfully for {event_date}.")
                
            elif func_name == "mark_habit":
                if not self.habits_panel: return
                habit_name = func_args.get("habit_name", "")
                status = func_args.get("status", True)
                
                self.update_displays(f"<b style='color: #ffaa00;'>System:</b> Updating habit...")
                
                # Fuzzy match the habit name since the AI might not get it exact
                target_habit = None
                for stored_habit in self.habits_panel.current_state.keys():
                    if habit_name.lower() in stored_habit.lower():
                        target_habit = stored_habit
                        break
                        
                if target_habit:
                    # Update state using your panel's built-in callback[cite: 4]
                    self.habits_panel.on_habit_toggled(target_habit, status)
                    
                    # Refresh the active tab visually[cite: 4]
                    active_tab = 0
                    if self.habits_panel.btn_day.isChecked(): active_tab = 1
                    elif self.habits_panel.btn_pm.isChecked(): active_tab = 2
                    self.habits_panel.switch_tab(active_tab)
                    
                    msg = "completed" if status else "incomplete"
                    self.update_displays(f"<b style='color: #00ffcc;'>Escher:</b> '{target_habit}' marked as {msg}.")
                else:
                    self.update_displays(f"<b style='color: #ff3333;'>Escher:</b> Could not find a habit matching '{habit_name}'.")

            elif func_name == "add_memory":
                if not self.memory_panel: return
                category = func_args.get("category", "general")
                subject = func_args.get("subject", "Memory Capture")
                note = func_args.get("note", "")
                priority = func_args.get("priority", "low")
                
                self.update_displays(f"<b style='color: #ffaa00;'>System:</b> Vaulting to {category.upper()}...")
                
                mem = {
                    "id": datetime.now().strftime("%Y%m%d%H%M%S"), 
                    "category": category, 
                    "subject": subject, 
                    "note": note, 
                    "priority": priority
                }
                
                # Append directly to the JSON vault[cite: 5]
                try:
                    with open(self.memory_panel.vault_file, 'r+') as f:
                        vault = json.load(f)
                        vault.append(mem)
                        f.seek(0)
                        json.dump(vault, f, indent=4)
                except:
                    with open(self.memory_panel.vault_file, 'w') as f: 
                        json.dump([mem], f)
                        
                self.update_displays("<b style='color: #00ffcc;'>Escher:</b> Memory securely vaulted.")

        except Exception as e:
            self.update_displays(f"<b style='color: #ff3333;'>API Failure:</b> Could not process tool action. {str(e)}")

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