import os
import datetime
from dateutil.relativedelta import relativedelta
from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QLabel, QScrollArea, 
                             QFrame, QSizePolicy, QSpacerItem, QCheckBox, QPushButton)
from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QFontDatabase

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

from app.widgets.base_panel import BasePanel

# Scopes updated for read/write tasks
SCOPES = [
    'https://www.googleapis.com/auth/calendar.readonly',
    'https://www.googleapis.com/auth/tasks'
]

class TodayPanel(BasePanel):
    def __init__(self, parent=None):
        BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        self.assets_dir = os.path.join(BASE_DIR, "assets").replace("\\", "/")
        self.data_dir = os.path.join(BASE_DIR, "data").replace("\\", "/")
        self.creds_file = os.path.join(self.data_dir, "credentials.json")
        self.token_file = os.path.join(self.data_dir, "token.json")
        
        super().__init__(title=None, bg_image="assets/today_panel_bg.png", parent=parent)
        
        self.creds = None
        # Initialize UI after super() setup to ensure layout exists
        self.init_ui()
        self.authenticate_google()
        self.refresh_data()
        
        # Auto-refreshes every 15 minutes (900000 ms)
        self.refresh_timer = QTimer(self)
        self.refresh_timer.timeout.connect(self.refresh_data)
        self.refresh_timer.start(900000)

    def init_ui(self):
        # Clean up the font path to prevent double slash errors
        font_path = os.path.normpath(os.path.join(self.assets_dir, "Cothrax-Semibold.otf")).replace("\\", "/")
        font_id = QFontDatabase.addApplicationFont(font_path)
        
        if font_id != -1:
            font_family = QFontDatabase.applicationFontFamilies(font_id)[0]
            self.custom_font_family = f"'{font_family}'"
        else:
            self.custom_font_family = "'Courier New'"

        # BasePanel likely assigned a layout already. 
        # super().layout() safely retrieves it without hitting overwritten attributes.
        self.main_layout = super().layout()
        if self.main_layout is None:
            self.main_layout = QVBoxLayout()
            self.setLayout(self.main_layout)

        self.cal_label = QLabel("UPCOMING DIRECTIVES")
        self.cal_label.setStyleSheet(f"color: #00ffcc; font-size: 16px; font-family: {self.custom_font_family}; font-weight: bold; background: transparent;")
        self.main_layout.addWidget(self.cal_label)
        
        self.cal_scroll = self.create_scroll_area()
        self.main_layout.addWidget(self.cal_scroll, stretch=1)
        
        self.task_label = QLabel("ACTIVE TASKS")
        self.task_label.setStyleSheet(f"color: #00ffcc; font-size: 16px; font-family: {self.custom_font_family}; font-weight: bold; margin-top: 10px; background: transparent;")
        self.main_layout.addWidget(self.task_label)
        
        self.task_scroll = self.create_scroll_area()
        self.main_layout.addWidget(self.task_scroll, stretch=1)

        # ADDED: Manual Refresh Button
        self.refresh_btn = QPushButton("FORCE SYNC")
        self.refresh_btn.setStyleSheet(f"""
            QPushButton {{
                color: #00ffcc; 
                background-color: transparent; 
                border: none; 
                font-size: 14px; 
                font-family: {self.custom_font_family}; 
                font-weight: bold; 
                padding: 8px;
                margin-top: 5px;
            }}
            QPushButton:hover {{
                color: #ffffff;
            }}
        """)
        self.refresh_btn.clicked.connect(self.refresh_data)
        self.main_layout.addWidget(self.refresh_btn)

    def create_scroll_area(self):
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        
        # --- STRIPPED SOLID BACKGROUND HERE ---
        scroll.setStyleSheet("""
            QScrollArea { 
                background-color: transparent; 
                border: none; 
            }
            QScrollArea > QWidget > QWidget { 
                background-color: transparent; 
            }
        """)
        
        container = QWidget()
        layout = QVBoxLayout()
        
        # Force items to stack at the top and reduce the spacing between them
        layout.setAlignment(Qt.AlignmentFlag.AlignTop)
        layout.setSpacing(4) 
        layout.setContentsMargins(5, 5, 5, 5)
        
        container.setLayout(layout)
        scroll.setWidget(container)
        return scroll

    def authenticate_google(self):
        if os.path.exists(self.token_file):
            self.creds = Credentials.from_authorized_user_file(self.token_file, SCOPES)
        if not self.creds or not self.creds.valid:
            flow = InstalledAppFlow.from_client_secrets_file(self.creds_file, SCOPES)
            self.creds = flow.run_local_server(port=0)
            with open(self.token_file, 'w') as token:
                token.write(self.creds.to_json())

    def refresh_data(self):
        if not self.creds: return
        self.clear_layout(self.cal_scroll.widget().layout())
        self.clear_layout(self.task_scroll.widget().layout())
        self.fetch_calendar()
        self.fetch_tasks()

    def clear_layout(self, layout):
        while layout.count():
            item = layout.takeAt(0)
            if item.widget(): item.widget().deleteLater()

    def fetch_calendar(self):
        try:
            service = build('calendar', 'v3', credentials=self.creds)
            now = datetime.datetime.now().astimezone()
            end = now + relativedelta(weeks=2)
            events = service.events().list(calendarId='rickrice2nd@gmail.com', timeMin=now.isoformat(), timeMax=end.isoformat(), singleEvents=True, orderBy='startTime').execute().get('items', [])
            
            for event in events:
                start = event['start'].get('dateTime', event['start'].get('date'))
                try:
                    if 'T' in start:
                        dt = datetime.datetime.fromisoformat(start.replace('Z', '+00:00'))
                        date_str = dt.strftime('%b %d, %I:%M %p')
                    else:
                        dt = datetime.datetime.strptime(start, '%Y-%m-%d')
                        date_str = dt.strftime('%b %d')
                except Exception:
                    date_str = start[:10]

                event_title = event.get('summary', 'Event')
                
                chk = QCheckBox(f"{date_str} - {event_title}")
                chk.setStyleSheet("color: #ffffff; padding: 2px; background: transparent;")
                self.cal_scroll.widget().layout().addWidget(chk)
                
        except HttpError as e:
            self.cal_scroll.widget().layout().addWidget(QLabel(f"Cal Error: {e}"))

    def fetch_tasks(self):
        try:
            service = build('tasks', 'v1', credentials=self.creds)
            tasks = service.tasks().list(tasklist='@default').execute().get('items', [])
            
            for task in tasks:
                if task['status'] == 'completed': continue
                chk = QCheckBox(task.get('title', 'Task'))
                chk.setStyleSheet("color: #ffffff; padding: 2px; background: transparent;")
                chk.stateChanged.connect(lambda state, t=task: self.complete_task(t['id'], state))
                self.task_scroll.widget().layout().addWidget(chk)
        except HttpError as e:
            self.task_scroll.widget().layout().addWidget(QLabel(f"Task Error: {e}"))

    def complete_task(self, task_id, state):
        if state == Qt.CheckState.Checked.value:
            service = build('tasks', 'v1', credentials=self.creds)
            service.tasks().patch(tasklist='@default', task=task_id, body={'status': 'completed'}).execute()
            self.refresh_data()