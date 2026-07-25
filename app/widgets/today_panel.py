import os
import datetime
import urllib.request
import json
import threading
import calendar
from math import radians, cos, sin
from dateutil.relativedelta import relativedelta
from core.orchestrator.events import Event
from datetime import timezone
from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QLabel, QScrollArea, 
                             QCheckBox, QPushButton, QSizePolicy) # Added QSizePolicy here

import openmeteo_requests
import requests_cache
from retry_requests import retry

from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QLabel, QScrollArea, 
                             QCheckBox, QPushButton)
from PyQt6.QtCore import Qt, QTimer, QRectF, QPointF, QUrl, pyqtSignal
from PyQt6.QtGui import QFontDatabase, QPainter, QPixmap, QColor, QFont, QDesktopServices

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

from app.widgets.base_panel import BasePanel

SCOPES = [
    'https://www.googleapis.com/auth/calendar.readonly',
    'https://www.googleapis.com/auth/tasks'
]

class AngledButton(QPushButton):
    def __init__(self, assets_dir, base_name, angle_degrees, parent=None):
        super().__init__(parent)
        self.angle = angle_degrees
        self.is_pressed = False
        
        norm_path = os.path.join(assets_dir, f"{base_name}_norm.png").replace("\\", "/")
        press_path = os.path.join(assets_dir, f"{base_name}_press.png").replace("\\", "/")
        
        self.norm_pixmap = QPixmap(norm_path)
        self.press_pixmap = QPixmap(press_path)
        
        self.setStyleSheet("background: transparent; border: none;")

    def mousePressEvent(self, event):
        self.is_pressed = True
        self.update()
        super().mousePressEvent(event)

    def mouseReleaseEvent(self, event):
        self.is_pressed = False
        self.update()
        super().mouseReleaseEvent(event)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        
        pixmap = self.press_pixmap if self.is_pressed else self.norm_pixmap
        scaled = pixmap.scaled(self.size(), Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
        
        painter.translate(self.width() / 2, self.height() / 2)
        painter.rotate(self.angle)
        painter.translate(-self.width() / 2, -self.height() / 2)
        
        x = (self.width() - scaled.width()) / 2
        y = (self.height() - scaled.height()) / 2
        painter.drawPixmap(int(x), int(y), scaled)


class CalendarWheelWidget(QWidget):
    def __init__(self, assets_dir, parent=None):
        super().__init__(parent)
        self.assets_dir = assets_dir
        self.wheel_pixmap = QPixmap(os.path.join(self.assets_dir, "today_panel_calwheel.png"))
        self.arrow_pixmap = QPixmap(os.path.join(self.assets_dir, "today_panel_day_arrow.png"))
        self.event_dates = []

    def set_events(self, dates):
        self.event_dates = dates
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)

        IMAGE_OFFSET = 225
        DIRECTION = -1

        now = datetime.datetime.now()
        
        month_index = now.month - 1
        current_day = now.day
        days_in_month = calendar.monthrange(now.year, now.month)[1]
        
        base_angle = month_index * 30.0
        day_progress = (current_day / days_in_month) * 30.0
        total_angle = base_angle + day_progress

        rotation_angle = 45 - ((total_angle * DIRECTION) + IMAGE_OFFSET)

        center = QPointF(self.width() / 2, self.height() / 2)
        scaled_wheel = self.wheel_pixmap.scaled(self.size(), Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)

        painter.save()
        painter.translate(center)
        painter.rotate(rotation_angle)
        wheel_rect = QRectF(-scaled_wheel.width() / 2, -scaled_wheel.height() / 2, scaled_wheel.width(), scaled_wheel.height())
        painter.drawPixmap(wheel_rect.toRect(), scaled_wheel)

        painter.setBrush(QColor(0, 255, 204, 200))
        painter.setPen(Qt.PenStyle.NoPen)
        for evt_date in self.event_dates:
            evt_month_idx = evt_date.month - 1
            evt_days = calendar.monthrange(evt_date.year, evt_date.month)[1]
            dot_angle_on_wheel = (evt_month_idx * 30.0) + ((evt_date.day / evt_days) * 30.0)
            
            calibrated_dot_angle = (dot_angle_on_wheel * DIRECTION) + IMAGE_OFFSET
            
            rad = radians(calibrated_dot_angle - 90)  
            radius = scaled_wheel.width() * 0.35
            dot_x = radius * cos(rad)
            dot_y = radius * sin(rad)
            painter.drawEllipse(QPointF(dot_x, dot_y), 4, 4)
        painter.restore()

        scale_factor = 0.90
        scaled_arrow = self.arrow_pixmap.scaled(
            int(self.arrow_pixmap.width() * scale_factor),
            int(self.arrow_pixmap.height() * scale_factor),
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation
        )
        arrow_x = (self.width() - scaled_arrow.width()) / 2
        arrow_y = (self.height() - scaled_arrow.height()) / 2
        painter.drawPixmap(int(arrow_x), int(arrow_y), scaled_arrow)

        painter.setPen(QColor(255, 255, 255))
        
        font = QFont("Courier New", 24, QFont.Weight.Bold) 
        painter.setFont(font)
        
        text_rect = self.rect()
        x_nudge = -10
        y_nudge = 10  
        text_rect.translate(x_nudge, y_nudge)
        
        painter.drawText(text_rect, Qt.AlignmentFlag.AlignCenter, str(now.day))


class TodayPanel(BasePanel):
    weather_data_ready = pyqtSignal(str, int, str, int, int, int, str, int)

    def __init__(self, orchestrator=None, parent=None):
        self.orchestrator = orchestrator # NEW: Save the orchestrator reference
        
        BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        self.assets_dir = os.path.join(BASE_DIR, "assets").replace("\\", "/")
        self.assets_dir = os.path.join(BASE_DIR, "assets").replace("\\", "/")
        self.data_dir = os.path.join(BASE_DIR, "data").replace("\\", "/")
        self.creds_file = os.path.join(self.data_dir, "credentials.json")
        self.token_file = os.path.join(self.data_dir, "token.json")
        
        super().__init__(title=None, bg_image="assets/today_panel_bg.png", parent=parent)
        
        self.creds = None
        self.init_ui()
        
        self.weather_data_ready.connect(self.update_weather_ui)
        
        self.authenticate_google()
        self.refresh_data()
        self.fetch_weather()
        
        self.refresh_timer = QTimer(self)
        self.refresh_timer.timeout.connect(self.refresh_data)
        self.refresh_timer.start(900000)
        
        self.weather_timer = QTimer(self)
        self.weather_timer.timeout.connect(self.fetch_weather)
        self.weather_timer.start(3600000) 

    def paintEvent(self, event):
        if self.size().width() <= 0 or self.size().height() <= 0:
            return
        if self.bg_image and os.path.exists(self.bg_image):
            painter = QPainter(self)
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
            pixmap = QPixmap(self.bg_image)
            target_rect = self.rect().translated(10, -10)
            painter.drawPixmap(target_rect, pixmap.scaled(self.size(), Qt.AspectRatioMode.IgnoreAspectRatio, Qt.TransformationMode.SmoothTransformation))

    def init_ui(self):
        if getattr(self, 'layout', None) is not None:
            QWidget().setLayout(self.layout)

        self.cal_wheel = CalendarWheelWidget(self.assets_dir, self)
        self.cal_wheel.setGeometry(100, 40, 250, 250) 

        self.events_bg = QLabel(self)
        self.events_bg.setPixmap(QPixmap(os.path.join(self.assets_dir, "today_panel_events_box.png")))
        self.events_bg.setScaledContents(True)
        self.events_bg.setGeometry(30, 10, 160, 200)
        
        self.tasks_bg = QLabel(self)
        self.tasks_bg.setPixmap(QPixmap(os.path.join(self.assets_dir, "today_panel_tasks_box.png")))
        self.tasks_bg.setScaledContents(True)
        self.tasks_bg.setGeometry(30, 310, 300, 90)

        self.weather_bg = QLabel(self)
        self.weather_bg.setPixmap(QPixmap(os.path.join(self.assets_dir, "today_panel_weather_widget.png")))
        self.weather_bg.setScaledContents(True)
        self.weather_bg.setGeometry(105, 210, 198, 99)
        
        self.w_icon = QLabel("⏳", self.weather_bg)
        self.w_icon.setStyleSheet("color: white; font-size: 29px; background: transparent;")
        self.w_icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.w_icon.setGeometry(11, 11, 88, 39)

        self.w_temp = QLabel("--°F", self.weather_bg)
        self.w_temp.setStyleSheet("color: white; font-weight: bold; font-size: 17px; background: transparent;")
        self.w_temp.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.w_temp.setGeometry(11, 50, 88, 22)

        self.w_city = QLabel("Mesa, AZ", self.weather_bg)
        self.w_city.setStyleSheet("color: #00ffcc; font-size: 11px; background: transparent;")
        self.w_city.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.w_city.setGeometry(11, 72, 88, 17)
        
        self.w_desc = QLabel("Loading...", self.weather_bg)
        self.w_desc.setStyleSheet("color: #ffffff; font-weight: bold; font-size: 12px; background: transparent;")
        self.w_desc.setGeometry(105, 17, 88, 28)
        self.w_desc.setWordWrap(True)

        self.w_details = QLabel("H:-- L:--\nWind: --", self.weather_bg)
        self.w_details.setStyleSheet("color: #a0a0a0; font-size: 11px; background: transparent;")
        self.w_details.setGeometry(115, 48, 120, 45)

        self.btn_weather = QPushButton(self)
        self.btn_weather.setGeometry(105, 210, 198, 99)
        self.btn_weather.setStyleSheet("background: transparent; border: none;")
        self.btn_weather.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_weather.clicked.connect(self.open_weather)

        self.btn_add_event = AngledButton(self.assets_dir, "bt_today_addevent", 15, self)
        self.btn_add_event.setGeometry(270, 60, 90, 45)
        self.btn_add_event.clicked.connect(self.add_event)
        
        # REMOVED: self.btn_refresh (the code will now run purely on its QTimers for periodic updates)
        self.btn_add_task = self.create_image_button("bt_today_addtask", 25, 280, 70, 25, self.add_task)
        
        self.btn_email = self.create_image_button("bt_today_email", 55, 420, 70, 30, self.open_email)
        self.btn_calendar = self.create_image_button("bt_today_calendar", 150, 420, 70, 30, self.open_calendar)
        self.btn_tasks = self.create_image_button("bt_today_tasks", 240, 420, 70, 30, self.open_tasks)

        self.cal_scroll = self.create_scroll_area()
        self.cal_scroll.setParent(self)
        self.cal_scroll.setGeometry(45, 15, 125, 180)

        self.task_scroll = self.create_scroll_area()
        self.task_scroll.setParent(self)
        self.task_scroll.setGeometry(35, 320, 310, 85)

        self.cal_wheel.lower()
        self.events_bg.raise_()
        self.tasks_bg.raise_()
        self.weather_bg.raise_()
        self.cal_scroll.raise_()
        self.task_scroll.raise_()
        
        self.btn_weather.raise_() 
        self.btn_add_event.raise_()
        # REMOVED: self.btn_refresh.raise_()
        self.btn_add_task.raise_()
        self.btn_email.raise_()
        self.btn_calendar.raise_()
        self.btn_tasks.raise_()

    def create_image_button(self, base_name, x, y, w, h, callback):
        btn = QPushButton(self)
        norm_path = os.path.join(self.assets_dir, f"{base_name}_norm.png").replace("\\", "/")
        press_path = os.path.join(self.assets_dir, f"{base_name}_press.png").replace("\\", "/")
        btn.setStyleSheet(f"QPushButton {{ border-image: url({norm_path}); background: transparent; border: none; }} QPushButton:pressed {{ border-image: url({press_path}); }}")
        btn.setGeometry(x, y, w, h)
        btn.clicked.connect(callback)
        return btn

    def create_scroll_area(self):
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet("QScrollArea { background-color: transparent; border: none; } QScrollArea > QWidget > QWidget { background-color: transparent; } QCheckBox { background-color: transparent; } QScrollBar:horizontal { height: 0px; } QScrollBar:vertical { width: 0px; }")
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.viewport().setAutoFillBackground(False)
        scroll.viewport().setStyleSheet("background: transparent;")
        container = QWidget()
        container.setStyleSheet("background-color: transparent;")
        layout = QVBoxLayout()
        layout.setAlignment(Qt.AlignmentFlag.AlignTop)
        layout.setSpacing(4)
        layout.setContentsMargins(0, 0, 0, 0)
        container.setLayout(layout)
        scroll.setWidget(container)
        return scroll

    def open_email(self): QDesktopServices.openUrl(QUrl("https://mail.google.com/"))
    def open_calendar(self): QDesktopServices.openUrl(QUrl("https://calendar.google.com/"))
    def open_tasks(self): QDesktopServices.openUrl(QUrl("https://tasksboard.com/"))
    def add_event(self): QDesktopServices.openUrl(QUrl("https://calendar.google.com/calendar/u/0/r/eventedit"))
    def add_task(self): QDesktopServices.openUrl(QUrl("https://tasksboard.com/"))
    def open_weather(self): QDesktopServices.openUrl(QUrl("https://www.accuweather.com/en/us/mesa/85203/weather-forecast/331799"))

    def fetch_weather(self):
        def do_fetch():
            try:
                cache_path = os.path.join(self.data_dir, "weather_cache")
                cache_session = requests_cache.CachedSession(cache_path, expire_after=3600)
                retry_session = retry(cache_session, retries=5, backoff_factor=0.2)
                openmeteo = openmeteo_requests.Client(session=retry_session)

                url = "https://api.open-meteo.com/v1/forecast"
                params = {
                    "latitude": 33.424564,
                    "longitude": -111.833267,
                    "current": ["temperature_2m", "wind_speed_10m", "wind_direction_10m", "weather_code"],
                    "daily": ["temperature_2m_max", "temperature_2m_min", "precipitation_probability_max"],
                    "temperature_unit": "fahrenheit",
                    "windspeed_unit": "mph",
                    "timezone": "America/Phoenix",
                    "forecast_days": 1
                }
                
                responses = openmeteo.weather_api(url, params=params)
                response = responses[0]

                current = response.Current()
                temp = int(round(current.Variables(0).Value()))
                wind = int(round(current.Variables(1).Value()))
                wind_deg = int(current.Variables(2).Value())
                code = int(current.Variables(3).Value())

                daily = response.Daily()
                high = int(round(daily.Variables(0).ValuesAsNumpy()[0]))
                low = int(round(daily.Variables(1).ValuesAsNumpy()[0]))
                rain = int(round(daily.Variables(2).ValuesAsNumpy()[0]))

                compass_dirs = ["N", "NNE", "NE", "ENE", "E", "ESE", "SE", "SSE", "S", "SSW", "SW", "WSW", "W", "WNW", "NW", "NNW"]
                wind_dir = compass_dirs[int((wind_deg / 22.5) + 0.5) % 16]

                weather_map = {
                    0: ("☀️", "Clear Sky"), 1: ("🌤️", "Mostly Clear"), 2: ("⛅", "Partly Cloudy"), 3: ("☁️", "Overcast"),
                    45: ("🌫️", "Fog"), 48: ("🌫️", "Rime Fog"), 51: ("🌧️", "Light Drizzle"), 53: ("🌧️", "Drizzle"), 55: ("🌧️", "Heavy Drizzle"),
                    61: ("🌧️", "Light Rain"), 63: ("🌧️", "Rain"), 65: ("🌧️", "Heavy Rain"), 71: ("🌨️", "Light Snow"), 73: ("🌨️", "Snow"), 75: ("🌨️", "Heavy Snow"), 95: ("⛈️", "Thunderstorm")
                }
                icon, desc = weather_map.get(code, ("☁️", "Unknown"))
                
                self.weather_data_ready.emit(icon, temp, desc, high, low, wind, wind_dir, rain)
                
            except Exception as e:
                print(f"Weather fetch failed: {e}")
                
        threading.Thread(target=do_fetch, daemon=True).start()

    def update_weather_ui(self, icon, temp, desc, high, low, wind, wind_dir, rain):
        self.w_icon.setText(icon)
        self.w_temp.setText(f"{temp}°F")
        self.w_desc.setText(desc)
        self.w_details.setText(f"H:{high}° L:{low}°  Rain: {rain}%\nWind: {wind} mph {wind_dir}")

    def authenticate_google(self):
        if os.path.exists(self.token_file):
            self.creds = Credentials.from_authorized_user_file(self.token_file, SCOPES)
        if not self.creds or not self.creds.valid:
            if self.creds and self.creds.expired and self.creds.refresh_token: self.creds.refresh(Request())
            else:
                flow = InstalledAppFlow.from_client_secrets_file(self.creds_file, SCOPES)
                self.creds = flow.run_local_server(port=0, access_type='offline', prompt='consent')
            with open(self.token_file, 'w') as token_file: token_file.write(self.creds.to_json())

    def refresh_data(self):
        if not self.creds: return
        self.clear_layout(self.cal_scroll.widget().layout())
        self.clear_layout(self.task_scroll.widget().layout())
        self.fetch_calendar()
        self.fetch_tasks()
        self.cal_wheel.update() 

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
            event_dates_for_wheel = []
            
            self.cached_events_text = ""  
            
            for event in events:
                start = event['start'].get('dateTime', event['start'].get('date'))
                try:
                    if 'T' in start:
                        dt = datetime.datetime.fromisoformat(start.replace('Z', '+00:00'))
                        date_str = dt.strftime('%b %d')
                    else:
                        dt = datetime.datetime.strptime(start, '%Y-%m-%d')
                        date_str = dt.strftime('%b %d')
                    event_dates_for_wheel.append(dt)
                except Exception: date_str = start[:10]
                
                event_title = event.get('summary', 'Event')
                self.cached_events_text += f"- {event_title} on {date_str}\n" 
                
                event_text = f"{date_str} -<br>{event_title}"
                lbl = QLabel(event_text)
                lbl.setTextFormat(Qt.TextFormat.RichText)
                lbl.setStyleSheet("color: #ffffff; padding: 2px; padding-left: 5px; background: transparent; font-size: 11px;")
                lbl.setWordWrap(True)
                lbl.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.MinimumExpanding) 
                self.cal_scroll.widget().layout().addWidget(lbl)
            
            # This is now outside the loop
            self.cal_wheel.set_events(event_dates_for_wheel)
            
        except HttpError as e: 
            self.cal_scroll.widget().layout().addWidget(QLabel(f"Cal Error: {e}"))
            
    def fetch_tasks(self):
        try:
            service = build('tasks', 'v1', credentials=self.creds)
            tasks = service.tasks().list(tasklist='@default').execute().get('items', [])
            
            active_count = 0
            for task in tasks:
                if task['status'] == 'completed': continue
                active_count += 1
                chk = QCheckBox(task.get('title', 'Task'))
                chk.setStyleSheet("color: #ffffff; padding: 2px; background: transparent; font-size: 11px;")
                
                # Modified to pass the entire task object instead of just the ID
                chk.stateChanged.connect(lambda state, t=task: self.complete_task(t, state))
                self.task_scroll.widget().layout().addWidget(chk)
                
            # NEW: Sync the open task count to the Orchestrator
            if self.orchestrator:
                now_str = datetime.datetime.now(timezone.utc).isoformat()
                evt = Event(app="today", type="tasks.sync", ts=now_str, user_id="rick", payload={"open_count": active_count}, context={})
                self.orchestrator.bus.publish(evt)
                
        except HttpError as e: 
            self.task_scroll.widget().layout().addWidget(QLabel(f"Task Error: {e}"))

    def complete_task(self, task, state):
        if state == Qt.CheckState.Checked.value:
            service = build('tasks', 'v1', credentials=self.creds)
            # Use task['id'] for the API call
            service.tasks().patch(tasklist='@default', task=task['id'], body={'status': 'completed'}).execute()
            
            # NEW: Emit the completion event with the task title
            if self.orchestrator:
                now_str = datetime.datetime.now(timezone.utc).isoformat()
                task_title = task.get('title', 'Unknown Task')
                evt = Event(app="today", type="task.completed", ts=now_str, user_id="rick", payload={"task_title": task_title}, context={})
                self.orchestrator.bus.publish(evt)
                
            self.refresh_data()
    
    # --- ADD THIS SNIPPET ---
        if self.orchestrator:
            event = Event(
                app="today",
                type="task.completed",
                user_id="rick",
                payload={
                    "task_title": task.get("title", ""),
                    "impact_tier": task.get("impact", 2), # 1=High, 2=Med, 3=Low
                    "is_focus_locked": task.get("is_focus_locked", False),
                    "rollover_days": task.get("rollover_days", 0)
                },  
                context={"panel": "today"}
            )   
            self.orchestrator.handle_event(event)   