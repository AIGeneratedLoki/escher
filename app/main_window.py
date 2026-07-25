import os
from PyQt6.QtCore import Qt, QSize, QUrl, QTimer, QPropertyAnimation, QEasingCurve, QPoint
from PyQt6.QtWidgets import (QWidget, QMainWindow, QPushButton, 
                             QSystemTrayIcon, QMenu, QApplication)
from PyQt6.QtGui import QAction, QIcon, QPainter, QImage, QColor
from PyQt6.QtMultimedia import QMediaPlayer, QVideoSink

from app.widgets.quick_capture import QuickCapturePanel
from app.widgets.habits import HabitsPanel
from app.widgets.today_panel import TodayPanel
from app.widgets.chat_panel import ChatPanel
from app.widgets.focus_panel import FocusPanel
from app.widgets.memory_catch import MemoryCatchPanel
from app.widgets.stats_panel import StatsPanel

from app.rewards.engine import RewardEngine
from app.rewards import config

# --- NEW: Import the Orchestrator ---
from core.orchestrator.main import AssistantOrchestrator

class MainCanvasWidget(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        
        self.current_frame = None
        
        # 1. Setup Media Player and Video Sink (NOT QVideoWidget)
        self.media_player = QMediaPlayer()
        self.video_sink = QVideoSink()
        self.media_player.setVideoOutput(self.video_sink)
        
        # 2. Connect the sink so we know when a new frame is ready
        self.video_sink.videoFrameChanged.connect(self.process_frame)
        
        # 3. Load and Play
        video_path = "assets/main_bg_vid.mp4" 
        self.media_player.setSource(QUrl.fromLocalFile(video_path))
        self.media_player.setLoops(QMediaPlayer.Loops.Infinite)
        self.media_player.play()

    def process_frame(self, frame):
        """Extracts the image from the video frame and triggers a repaint."""
        if frame.isValid():
            self.current_frame = frame.toImage()
            self.update() # Triggers paintEvent

    def paintEvent(self, event):
        """Draws the current video frame exactly like a static image background."""
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        
        # 1. Draw your solid base color first so the desktop doesn't bleed through
        painter.fillRect(self.rect(), QColor(35, 38, 30, 255))
        
        if self.current_frame and not self.current_frame.isNull():
            # 2. Set the painter opacity to 75%
            painter.setOpacity(0.75)
            
            # 3. Draw the video frame on top of the base color
            painter.drawImage(self.rect(), self.current_frame)
            
            # 4. Reset opacity back to 1.0 just as a safe cleanup practice
            painter.setOpacity(0.75)


class EscherHUD(QMainWindow):
    def __init__(self):
        super().__init__()
        
        # --- NEW: Tell Windows this is a standalone app ---
        import ctypes
        try:
            myappid = 'rick.escher.hud.1.0'
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(myappid)
        except Exception:
            pass
        # --------------------------------------------------

        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.Window)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        
        self.reward_engine = RewardEngine()
        
        # --- NEW: Initialize the Orchestrator ---
        db_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "events.sqlite")
        os.makedirs(os.path.dirname(db_path), exist_ok=True) 
        self.orchestrator = AssistantOrchestrator(db_path=db_path)
        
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
        
        project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        icon_path = os.path.join(project_root, "assets", "escher_icon.png")
        
        # --- NEW: System Tray Integration ---
        self.tray_icon = QSystemTrayIcon(self)
        tray_icon_path = os.path.join(project_root, "assets", "escher_systray_icon.png")
        
        if os.path.exists(tray_icon_path):
            self.tray_icon.setIcon(QIcon(tray_icon_path))
        else:
            print(f"Debug: Systray icon not found at {tray_icon_path}")

        # Create the right-click menu
        tray_menu = QMenu()

        # Add a 'Toggle HUD' option
        toggle_action = QAction("Toggle HUD", self)
        toggle_action.triggered.connect(self.toggle_panel)
        tray_menu.addAction(toggle_action)
        
        # Add a separator line
        tray_menu.addSeparator()

        # Add a 'Quit' option
        quit_action = QAction("Quit Escher", self)
        quit_action.triggered.connect(self.close) 
        tray_menu.addAction(quit_action)

        # Attach the menu and show the icon
        self.tray_icon.setContextMenu(tray_menu)
        self.tray_icon.show()
        # ------------------------------------

        # Allow left-clicking the tray icon to toggle the HUD
        def tray_icon_clicked(reason):
            if reason == QSystemTrayIcon.ActivationReason.Trigger:
                self.toggle_panel()
                
        self.tray_icon.activated.connect(tray_icon_clicked)

        if os.path.exists(icon_path):
            self.trigger_tab.setIcon(QIcon(icon_path))
            self.trigger_tab.setIconSize(QSize(84, 84))
            
            # --- NEW: Apply the icon to the Taskbar globally ---
            self.setWindowIcon(QIcon(icon_path))
            
        else:
            print(f"Debug: Icon not found at {icon_path}")
            
        self.trigger_tab.clicked.connect(self.toggle_panel)
        
        main_canvas = MainCanvasWidget(self.container)
        main_canvas.setObjectName("MainCanvas")
        main_canvas.setFixedSize(self.panel_width, self.panel_height)
        main_canvas.move(self.tab_width, 0)
        
        # 1. Instantiate ALL panels first (Back to standard parenting)
        self.quick_capture = QuickCapturePanel(parent=main_canvas)
        
        self.habits = HabitsPanel(parent=main_canvas, orchestrator=self.orchestrator)
        
        self.today = TodayPanel(orchestrator=self.orchestrator, parent=main_canvas)
        self.focus = FocusPanel(parent=main_canvas)
        self.memory_catch = MemoryCatchPanel(parent=main_canvas) 
        self.stats_board = StatsPanel(parent=main_canvas, orchestrator=self.orchestrator)        
        # 2. NOW pass the fully constructed panels into the chat
        self.chat = ChatPanel(
            parent=main_canvas, 
            today_panel=self.today,
            habits_panel=self.habits,
            memory_panel=self.memory_catch
        ) 
        
        def handle_chat_delivery(user_id, message):
            self.chat.update_displays(f"<br><b style='color: #ffaa00;'>Escher:</b> {message}")
            
        self.orchestrator.delivery.send_to_chat = handle_chat_delivery
        self.orchestrator.delivery.send_to_toast = handle_chat_delivery 
        
        self.heartbeat_timer = QTimer(self)
        self.heartbeat_timer.timeout.connect(lambda: self.orchestrator.run_periodic_checks(user_id="rick"))
        self.heartbeat_timer.start(60000) 

        # 3. POSITION THEM
        self.quick_capture.resize(370, 370);   self.quick_capture.move(0, 40)
        self.habits.resize(370, 434);          self.habits.move(0, 436)
        self.today.resize(370, 476);           self.today.move(396, 40)          
        self.chat.resize(370, 328);            self.chat.move(396, 542)
        self.focus.resize(370, 168);           self.focus.move(792, 40)         
        self.memory_catch.resize(370, 168);    self.memory_catch.move(792, 234)    
        self.stats_board.resize(370, 442);     self.stats_board.move(792, 428)

        # Signal Connections
        self.reward_engine.xp_added.connect(self.stats_board.update_xp)
        self.reward_engine.stats_updated.connect(self.stats_board.update_stats)
        self.reward_engine.message_updated.connect(self.stats_board.update_message) 
        self.stats_board.reset_triggered.connect(self.reward_engine.hard_reset)
        self.stats_board.test_loot_triggered.connect(self.reward_engine.roll_loot)
        self.habits.action_triggered.connect(self.reward_engine.handle_action)
        
        self.stats_board.update_initial_state(self.reward_engine.state)
        
        # Show all panels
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

        # --- HIGH VISIBILITY TEST BUTTON FOR FINALIZE PANEL ---
        from app.widgets.finalize_panel import FinalizePanel
        self.finalize_panel = FinalizePanel(parent=main_canvas, today_panel=self.today)
        self.finalize_panel.move(10, 10) 
        self.finalize_panel.hide()

        self.btn_test_finalize = QPushButton("TEST", self.container)
        self.btn_test_finalize.setFixedSize(60, 30)
        self.btn_test_finalize.move(20, 140) # Positioned right below the Escher trigger tab
        self.btn_test_finalize.setStyleSheet("background-color: #ff00ff; color: white; font-weight: bold; border-radius: 5px;")
        self.btn_test_finalize.setCursor(Qt.CursorShape.PointingHandCursor)
        
        # Toggle visibility
        self.btn_test_finalize.clicked.connect(
            lambda: self.finalize_panel.setVisible(not self.finalize_panel.isVisible())
        )
        self.btn_test_finalize.raise_()
        self.btn_test_finalize.show()
        # ------------------------------------------------------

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
