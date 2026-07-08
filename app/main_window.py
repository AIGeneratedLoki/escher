from PyQt6.QtWidgets import QMainWindow, QWidget, QPushButton, QApplication
from PyQt6.QtCore import Qt, QPropertyAnimation, QEasingCurve, QPoint, QSize
from PyQt6.QtGui import QIcon
import os

from app.widgets.quick_capture import QuickCapturePanel
from app.widgets.habits import HabitsPanel
from app.widgets.today_panel import TodayPanel
from app.widgets.chat_panel import ChatPanel
from app.widgets.focus_panel import FocusPanel
from app.widgets.memory_catch import MemoryCatchPanel
from app.widgets.stats_panel import StatsPanel

from app.rewards.engine import RewardEngine
from app.rewards import config

class EscherHUD(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.Tool)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        
        self.reward_engine = RewardEngine()
        self.panel_width = 1180
        self.panel_height = 890
        self.tab_width = 100
        self.tab_height = 120
        self.is_expanded = False
        
        self.setFixedSize(self.panel_width + self.tab_width, self.panel_height)
        self.container = QWidget(self)
        self.container.setFixedSize(self.panel_width + self.tab_width, self.panel_height)
        
        self.init_ui()
        self.snap_to_screen_edge()

    def init_ui(self):
        self.trigger_tab = QPushButton(self.container)
        self.trigger_tab.setFixedSize(self.tab_width, self.tab_height)
        self.trigger_tab.move(0, 40)
        self.trigger_tab.clicked.connect(self.toggle_panel)
        
        main_canvas = QWidget(self.container)
        main_canvas.setObjectName("MainCanvas")
        main_canvas.setFixedSize(self.panel_width, self.panel_height)
        main_canvas.move(self.tab_width, 0)
        
        # --- Applied Main Background Image with Absolute Path Fix ---
        # Get the absolute directory where this main_window.py file is located
        base_dir = os.path.dirname(os.path.abspath(__file__))
        
        # Assuming main_bg.png is in the same directory as main_window.py.
        # If your images are in a folder like "assets", change the line below to:
        # bg_path = os.path.join(base_dir, "assets", "main_bg.png")
        bg_path = os.path.join(base_dir, "main_bg.png")
        
        # PyQt stylesheets require forward slashes, even on Windows
        bg_path = bg_path.replace("\\", "/")
        
        # Inject the absolute path into the stylesheet using an f-string
        main_canvas.setStyleSheet(f"""
            #MainCanvas {{
                border-image: url("{bg_path}") 0 0 0 0 stretch stretch;
            }}
        """)
        
        self.quick_capture = QuickCapturePanel(parent=main_canvas)
        self.habits = HabitsPanel(parent=main_canvas)
        self.today = TodayPanel(parent=main_canvas)
        self.chat = ChatPanel(parent=main_canvas)
        self.focus = FocusPanel(parent=main_canvas)
        self.memory_catch = MemoryCatchPanel(parent=main_canvas)
        self.stats_board = StatsPanel(parent=main_canvas)
        
        # Panel Positioning
        self.quick_capture.resize(370, 370);   self.quick_capture.move(0, 40)
        self.habits.resize(370, 434);          self.habits.move(0, 436)
        self.today.resize(370, 476);           self.today.move(396, 40)          
        self.chat.resize(370, 328);            self.chat.move(396, 542)
        self.focus.resize(370, 168);           self.focus.move(792, 40)         
        self.memory_catch.resize(370, 168);    self.memory_catch.move(792, 234)    
        self.stats_board.resize(370, 442);     self.stats_board.move(792, 428)

        # Wire rewards
        self.reward_engine.xp_added.connect(self.stats_board.update_xp)
        self.reward_engine.stats_updated.connect(self.stats_board.update_stats)
        self.reward_engine.message_updated.connect(self.stats_board.update_message) 
        self.stats_board.reset_triggered.connect(self.reward_engine.hard_reset)
        self.habits.action_triggered.connect(self.reward_engine.handle_action)
        
        # Explicitly show all panels
        panels = [self.quick_capture, self.habits, self.today, self.chat, 
                  self.focus, self.memory_catch, self.stats_board]
        for panel in panels:
            panel.show()
        
        self.container.show()
        self.trigger_tab.show()
        self.trigger_tab.raise_()
        
        self.animation = QPropertyAnimation(self.container, b"pos")
        self.animation.setDuration(350)
        self.animation.setEasingCurve(QEasingCurve.Type.InOutQuad)

    def snap_to_screen_edge(self):
        screen = QApplication.primaryScreen().geometry()
        self.hidden_x = screen.width() - self.tab_width
        self.expanded_x = screen.width() - (self.panel_width + self.tab_width)
        self.y_pos = int((screen.height() - self.panel_height) / 2)
        self.setGeometry(self.hidden_x, self.y_pos, self.panel_width + self.tab_width, self.panel_height)
        self.container.move(0, 0)

    def toggle_panel(self):
        if self.animation.state() == QPropertyAnimation.State.Running: return
        if self.is_expanded:
            self.animation.setStartValue(QPoint(0, 0))
            self.animation.setEndValue(QPoint(self.panel_width, 0))
            self.animation.finished.connect(self.collapse_window_geometry)
        else:
            self.setGeometry(self.expanded_x, self.y_pos, self.panel_width + self.tab_width, self.panel_height)
            self.animation.setStartValue(QPoint(self.panel_width, 0))
            self.animation.setEndValue(QPoint(0, 0))
        self.animation.start()
        self.is_expanded = not self.is_expanded

    def collapse_window_geometry(self):
        try: self.animation.finished.disconnect()
        except: pass
        if not self.is_expanded:
            self.setGeometry(self.hidden_x, self.y_pos, self.panel_width + self.tab_width, self.panel_height)
            self.container.move(0, 0)