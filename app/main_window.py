from PyQt6.QtWidgets import QMainWindow, QWidget, QPushButton, QApplication
from PyQt6.QtCore import Qt, QPropertyAnimation, QEasingCurve, QPoint, QSize
from PyQt6.QtGui import QIcon, QPainter, QPixmap, QColor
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

class MainCanvasWidget(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setStyleSheet("background-color: transparent;")
        
        base_dir = os.path.dirname(os.path.abspath(__file__))
        
        paths_to_check = [
            os.path.join(base_dir, "assets", "main_bg.png"),
            os.path.join(base_dir, "main_bg.png"),
            os.path.join(os.path.dirname(base_dir), "assets", "main_bg.png")
        ]
        
        self.bg_path = None
        for p in paths_to_check:
            if os.path.exists(p):
                self.bg_path = p
                break

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        
        x_offset = -30
        y_offset = 9
        
        if self.bg_path:
            pixmap = QPixmap(self.bg_path)
            target_width = self.width() + abs(x_offset)
            target_height = self.height() + abs(y_offset)
            painter.drawPixmap(x_offset, y_offset, target_width, target_height, pixmap)
        else:
            painter.fillRect(self.rect(), QColor(35, 38, 43, 255)) 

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
        
        # Icon loading logic
        project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        icon_path = os.path.join(project_root, "assets", "escher_icon.png")
        
        if os.path.exists(icon_path):
            self.trigger_tab.setIcon(QIcon(icon_path))
            # Increased icon size to 84x84
            self.trigger_tab.setIconSize(QSize(84, 84))
        else:
            print(f"Debug: Icon not found at {icon_path}")
            
        self.trigger_tab.clicked.connect(self.toggle_panel)
        
        main_canvas = MainCanvasWidget(self.container)
        main_canvas.setObjectName("MainCanvas")
        main_canvas.setFixedSize(self.panel_width, self.panel_height)
        main_canvas.move(self.tab_width, 0)
        
        self.quick_capture = QuickCapturePanel(parent=main_canvas)
        self.habits = HabitsPanel(parent=main_canvas)
        self.today = TodayPanel(parent=main_canvas)
        self.chat = ChatPanel(parent=main_canvas)
        self.focus = FocusPanel(parent=main_canvas)
        self.memory_catch = MemoryCatchPanel(parent=main_canvas)
        self.stats_board = StatsPanel(parent=main_canvas)
        
        self.quick_capture.resize(370, 370);   self.quick_capture.move(0, 40)
        self.habits.resize(370, 434);          self.habits.move(0, 436)
        self.today.resize(370, 476);           self.today.move(396, 40)          
        self.chat.resize(370, 328);            self.chat.move(396, 542)
        self.focus.resize(370, 168);           self.focus.move(792, 40)         
        self.memory_catch.resize(370, 168);    self.memory_catch.move(792, 234)    
        self.stats_board.resize(370, 442);     self.stats_board.move(792, 428)

        self.reward_engine.xp_added.connect(self.stats_board.update_xp)
        self.reward_engine.stats_updated.connect(self.stats_board.update_stats)
        self.reward_engine.message_updated.connect(self.stats_board.update_message) 
        self.stats_board.reset_triggered.connect(self.reward_engine.hard_reset)
        self.stats_board.test_loot_triggered.connect(self.reward_engine.roll_loot)
        self.habits.action_triggered.connect(self.reward_engine.handle_action)
        
        self.stats_board.update_initial_state(self.reward_engine.state)
        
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

    def closeEvent(self, event):
        import os
        os._exit(0)