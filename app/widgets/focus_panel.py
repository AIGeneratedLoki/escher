import os
from PyQt6.QtWidgets import (QWidget, QLabel, QPushButton, QGraphicsColorizeEffect, QApplication)
from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QPixmap, QColor, QImage

class FocusNotification(QWidget):
    """The pop-up notification bubble requiring 3 clicks to dismiss."""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.Tool | Qt.WindowType.WindowStaysOnTopHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setFixedSize(300, 150) 
        
        self.base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        self.assets_dir = os.path.join(self.base_dir, "assets").replace("\\", "/")
        
        self.on_dismiss_callback = None
        
        # Background
        self.bg_label = QLabel(self)
        self.bg_label.setFixedSize(self.width(), self.height())
        self.bg_label.setStyleSheet(f"border-image: url({self.assets_dir}/Notification_bubble.png) 0 0 0 0 stretch stretch;")
        
        # === NOTIFICATION DIGITS ===
        self.digit_m = self.create_digit_label(30, 30, 60, 90)
        
        self.colon = QLabel(self)
        self.colon.setFixedSize(20, 90)
        self.colon.move(100, 30)
        self.colon.setScaledContents(True)
        
        self.digit_s_tens = self.create_digit_label(130, 30, 60, 90)
        self.digit_s_ones = self.create_digit_label(200, 30, 60, 90)
        
        # Tracking Dots (3 clicks to dismiss)
        self.clicks_required = 3
        self.dots = []
        
        # --- ADJUST DOT POSITION HERE ---
        start_x = self.width() - 88  
        start_y = self.height() - 22 
        spacing = 18 
        # --------------------------------
        
        for i in range(3):
            dot = QLabel(self)
            dot.setStyleSheet(f"border-image: url({self.assets_dir}/notification_dismiss.png) 0 0 0 0 stretch stretch;")
            dot.setFixedSize(15, 15)
            dot.move(start_x + (i * spacing), start_y)
            self.dots.append(dot)
            
    def create_digit_label(self, x, y, w, h):
        lbl = QLabel(self)
        lbl.setFixedSize(w, h)
        lbl.move(x, y)
        lbl.setScaledContents(True)
        lbl.setStyleSheet("background: transparent;")
        return lbl

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.clicks_required -= 1
            if self.clicks_required >= 0:
                self.dots[self.clicks_required].hide() 
                
            if self.clicks_required <= 0:
                self.hide()
                if self.on_dismiss_callback:
                    self.on_dismiss_callback()
                
    def trigger_notification(self):
        """Resets the clicks and moves the widget to the bottom right of the screen."""
        self.clicks_required = 3
        for dot in self.dots:
            dot.show()
            
        # Move to Bottom Right (with 20px padding from the edge)
        screen_geo = QApplication.primaryScreen().availableGeometry()
        x = screen_geo.width() - self.width() - 20
        y = screen_geo.height() - self.height() - 20
        self.move(x, y)
        
        self.show()
        self.raise_()

    def update_time(self, total_seconds):
        """Updates the internal clock of the notification bubble safely applying colors."""
        if not self.isVisible():
            return
            
        mins = total_seconds // 60
        secs = total_seconds % 60
        mins = min(mins, 9) 
        
        s_str = f"{secs:02d}"
        
        # Determine Color
        color = QColor(255, 255, 255) # Default White (2:00)
        if total_seconds <= 30:
            color = QColor(255, 0, 0) # Red (0:30)
        elif total_seconds <= 60:
            color = QColor(255, 255, 0) # Yellow (1:00)
            
        self.set_colored_asset(self.digit_m, f"Digital_{mins}.png", color)
        self.set_colored_asset(self.digit_s_tens, f"Digital_{s_str[0]}.png", color)
        self.set_colored_asset(self.digit_s_ones, f"Digital_{s_str[1]}.png", color)
        self.set_colored_asset(self.colon, "Time_tik_on.png", color)

    def update_overtime(self, overtime_seconds, is_visible):
        """Handles the red flashing count-up when the timer hits zero."""
        if not self.isVisible():
            self.show()
            
        mins = overtime_seconds // 60
        secs = overtime_seconds % 60
        mins = min(mins, 9) 
        
        s_str = f"{secs:02d}"
        color = QColor(255, 0, 0) # Overtime is always Red
        
        self.set_colored_asset(self.digit_m, f"Digital_{mins}.png", color)
        self.set_colored_asset(self.digit_s_tens, f"Digital_{s_str[0]}.png", color)
        self.set_colored_asset(self.digit_s_ones, f"Digital_{s_str[1]}.png", color)
        self.set_colored_asset(self.colon, "Time_tik_on.png", color)
        
        # Toggle visibility to create the flash effect
        for w in [self.digit_m, self.digit_s_tens, self.digit_s_ones, self.colon]:
            w.setVisible(is_visible)

    def restore_visibility(self):
        """Ensures all digits are visible if reset mid-flash."""
        for w in [self.digit_m, self.digit_s_tens, self.digit_s_ones, self.colon]:
            w.setVisible(True)

    def set_colored_asset(self, label, asset_name, color):
        """Replaces only the bright white pixels with the target color."""
        path = os.path.join(self.base_dir, "assets", asset_name)
        
        if color == QColor(255, 255, 255):
            label.setPixmap(QPixmap(path))
            return
            
        image = QImage(path).convertToFormat(QImage.Format.Format_ARGB32)
        
        for y in range(image.height()):
            for x in range(image.width()):
                pixel = image.pixelColor(x, y)
                if pixel.lightness() > 150:
                    image.setPixelColor(x, y, QColor(color.red(), color.green(), color.blue(), pixel.alpha()))
                    
        label.setPixmap(QPixmap.fromImage(image))


class FocusPanel(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent=parent)
        self.setFixedSize(370, 168)
        
        self.base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        self.assets_dir = os.path.join(self.base_dir, "assets").replace("\\", "/")
        
        # === BACKGROUND SETUP ===
        self.bg_label = QLabel(self)
        self.bg_label.setFixedSize(370, 168)
        self.bg_label.move(0, 0)
        self.bg_label.setScaledContents(True)
        
        path1 = os.path.join(self.base_dir, "assets", "focus_panel_bg.png")
        path2 = os.path.join(self.base_dir, "assets", "focus_timer_bg.png")
        
        if os.path.exists(path1):
            self.bg_label.setPixmap(QPixmap(path1))
        elif os.path.exists(path2):
            self.bg_label.setPixmap(QPixmap(path2))
            
        self.bg_label.lower()
        
        # Timer States
        self.total_seconds = 0
        self.preselected_minutes = 0  
        self.is_running = False
        self.colon_state = True
        
        # Overtime States
        self.is_overtime = False
        self.overtime_seconds = 0
        self.flash_state = True
        
        # Core Timer logic
        self.timer = QTimer(self)
        self.timer.setInterval(1000) 
        self.timer.timeout.connect(self.tick)
        
        self.notification = FocusNotification()
        self.notification.on_dismiss_callback = self.handle_notification_dismissed
        
        self.init_ui()
        self.update_display()
        self.update_preselected_display()
        
    def init_ui(self):
        # === DIGIT BACKGROUND BOX ===
        self.digit_bg = QLabel(self)
        self.digit_bg.setGeometry(12, 15, 235, 130)
        self.digit_bg.setStyleSheet("background-color: rgba(0, 0, 0, 230); border-radius: 8px;")
        
        # === MAIN DIGIT LABELS ===
        self.digit_min_tens = self.create_digit_label(25, 25, 45, 80)
        self.digit_min_ones = self.create_digit_label(75, 25, 45, 80)
        
        self.colon = QLabel(self)
        self.colon.setFixedSize(20, 80)
        self.colon.move(125, 25)
        self.colon.setScaledContents(True)
        
        self.digit_sec_tens = self.create_digit_label(150, 25, 45, 80)
        self.digit_sec_ones = self.create_digit_label(200, 25, 45, 80)

        # === PRESELECTED TIME LABELS ===
        self.preselect_tens = self.create_digit_label(30, 110, 15, 25)
        self.preselect_ones = self.create_digit_label(48, 110, 15, 25)
        
        self.preselect_m = QLabel("M", self)
        self.preselect_m.setStyleSheet("color: white; font-family: 'Segoe UI', Arial, sans-serif; font-size: 14px; font-weight: bold; background: transparent;")
        self.preselect_m.move(66, 115)

        # === CONTROLS ===
        self.btn_play_pause = self.create_button("bt_play.png", "bt_play.png", 260, 20)
        self.btn_play_pause.clicked.connect(self.toggle_play)
        
        self.btn_reset = self.create_button("Bt_reset_norm.png", "Bt_reset_press.png", 260, 90)
        self.btn_reset.clicked.connect(self.reset_timer)
        
        self.btn_5m = self.create_button("bt_5min_norm.png", "bt_5min_press.png", 310, 10, size=(50, 35))
        self.btn_5m.clicked.connect(lambda: self.add_time(5))
        
        self.btn_15m = self.create_button("bt_15min_norm.png", "bt_15min_press.png", 310, 50, size=(50, 35))
        self.btn_15m.clicked.connect(lambda: self.add_time(15))
        
        self.btn_30m = self.create_button("bt_30min_norm.png", "bt_30min_press.png", 310, 90, size=(50, 35))
        self.btn_30m.clicked.connect(lambda: self.add_time(30))
        
        self.btn_60m = self.create_button("Bt_60min_norm.png", "Bt_60min_press.png", 310, 130, size=(50, 35))
        self.btn_60m.clicked.connect(lambda: self.add_time(60))

    def create_digit_label(self, x, y, w, h):
        lbl = QLabel(self)
        lbl.setFixedSize(w, h)
        lbl.move(x, y)
        lbl.setScaledContents(True)
        lbl.setStyleSheet("background: transparent;")
        return lbl
        
    def create_button(self, norm_asset, press_asset, x, y, size=(40, 40)):
        btn = QPushButton(self)
        btn.setFixedSize(size[0], size[1])
        btn.move(x, y)
        btn.setStyleSheet(f"""
            QPushButton {{
                border-image: url({self.assets_dir}/{norm_asset}) 0 0 0 0 stretch stretch;
                background-color: transparent;
                border: none;
            }}
            QPushButton:pressed {{
                border-image: url({self.assets_dir}/{press_asset}) 0 0 0 0 stretch stretch;
            }}
        """)
        return btn

    def add_time(self, minutes):
        # If clicked during overtime, reset back to normal counting
        if self.is_overtime:
            self.is_overtime = False
            self.overtime_seconds = 0
            self.total_seconds = (minutes * 60)
            self.preselected_minutes = minutes
            self.restore_all_visibility()
        else:
            self.total_seconds += (minutes * 60)
            self.preselected_minutes += minutes 
            
        self.update_preselected_display()
        self.update_display()

    def toggle_play(self):
        if self.total_seconds <= 0 and not self.is_overtime:
            return
            
        if self.is_running:
            self.timer.stop()
            self.is_running = False
            self.update_play_button_asset("bt_play.png")
            self.colon_state = True 
            
            if self.is_overtime:
                self.update_overtime_display(True)
                self.notification.update_overtime(self.overtime_seconds, True)
            else:
                self.update_display()
        else:
            self.timer.start()
            self.is_running = True
            self.update_play_button_asset("Bt_pause.png")
            
            if not self.is_overtime:
                self.update_display()

    def update_play_button_asset(self, asset_name):
        self.btn_play_pause.setStyleSheet(f"""
            QPushButton {{
                border-image: url({self.assets_dir}/{asset_name}) 0 0 0 0 stretch stretch;
                background-color: transparent;
                border: none;
            }}
        """)

    def handle_notification_dismissed(self):
        """If dismissed while in overtime mode, reset the whole timer."""
        if self.is_overtime:
            self.reset_timer()

    def reset_timer(self):
        self.timer.stop()
        self.total_seconds = 0
        self.preselected_minutes = 0
        self.is_running = False
        self.is_overtime = False
        self.overtime_seconds = 0
        self.colon_state = True
        
        self.restore_all_visibility()
        
        self.update_play_button_asset("bt_play.png")
        self.update_preselected_display()
        self.update_display()
        self.notification.hide() 
        
    def restore_all_visibility(self):
        for w in [self.digit_min_tens, self.digit_min_ones, self.digit_sec_tens, self.digit_sec_ones, self.colon]:
            w.setVisible(True)
        self.notification.restore_visibility()

    def tick(self):
        if not self.is_overtime:
            if self.total_seconds > 0:
                self.total_seconds -= 1
                self.colon_state = not self.colon_state 
                
                if self.total_seconds in [120, 60, 30]: 
                    self.notification.trigger_notification()
                    
                self.notification.update_time(self.total_seconds)
                self.update_display()
                
            if self.total_seconds == 0:
                # Timer just hit 0, trigger overtime transition
                self.is_overtime = True
                self.overtime_seconds = 0
                self.flash_state = True
                self.notification.trigger_notification()
                
                self.update_overtime_display(self.flash_state)
                self.notification.update_overtime(self.overtime_seconds, self.flash_state)
        else:
            # Actively ticking up in overtime mode
            self.overtime_seconds += 1
            self.flash_state = not self.flash_state 
            
            self.update_overtime_display(self.flash_state)
            self.notification.update_overtime(self.overtime_seconds, self.flash_state)

    def update_preselected_display(self):
        mins = min(self.preselected_minutes, 99)
        m_str = f"{mins:02d}"
        
        self.set_digit(self.preselect_tens, m_str[0])
        self.set_digit(self.preselect_ones, m_str[1])
        
        if self.preselected_minutes == 0:
            self.preselect_tens.setGraphicsEffect(self.get_dark_effect())
            self.preselect_ones.setGraphicsEffect(self.get_dark_effect())
            self.preselect_m.setStyleSheet("color: rgb(50,50,50); font-family: 'Segoe UI', Arial, sans-serif; font-size: 14px; font-weight: bold; background: transparent;")
        else:
            self.preselect_tens.setGraphicsEffect(None)
            self.preselect_ones.setGraphicsEffect(None)
            self.preselect_m.setStyleSheet("color: white; font-family: 'Segoe UI', Arial, sans-serif; font-size: 14px; font-weight: bold; background: transparent;")

    def get_dark_effect(self):
        effect = QGraphicsColorizeEffect(self)
        effect.setColor(QColor(50, 50, 50))
        effect.setStrength(1.0)
        return effect

    def update_display(self):
        mins = self.total_seconds // 60
        secs = self.total_seconds % 60
        mins = min(mins, 99)
        
        m_str = f"{mins:02d}"
        s_str = f"{secs:02d}"
        
        self.set_digit(self.digit_min_tens, m_str[0])
        self.set_digit(self.digit_min_ones, m_str[1])
        self.set_digit(self.digit_sec_tens, s_str[0])
        self.set_digit(self.digit_sec_ones, s_str[1])
        
        colon_asset = "Time_tik_on.png" if self.colon_state else "time_tik_off.png"
        self.colon.setPixmap(QPixmap(os.path.join(self.base_dir, "assets", colon_asset)))
        
        # Clear out any red tint if recovering from overtime
        color = QColor(255, 255, 255) 
        self.apply_color(self.digit_min_tens, color)
        self.apply_color(self.digit_min_ones, color)
        self.apply_color(self.digit_sec_tens, color)
        self.apply_color(self.digit_sec_ones, color)
        self.apply_color(self.colon, color)

    def update_overtime_display(self, is_visible):
        """Displays the counting up time during overtime, formatted in Red."""
        mins = self.overtime_seconds // 60
        secs = self.overtime_seconds % 60
        mins = min(mins, 99)
        
        m_str = f"{mins:02d}"
        s_str = f"{secs:02d}"
        
        self.set_digit(self.digit_min_tens, m_str[0])
        self.set_digit(self.digit_min_ones, m_str[1])
        self.set_digit(self.digit_sec_tens, s_str[0])
        self.set_digit(self.digit_sec_ones, s_str[1])
        
        self.colon.setPixmap(QPixmap(os.path.join(self.base_dir, "assets", "Time_tik_on.png")))
        
        color = QColor(255, 0, 0) # Red
        self.apply_color(self.digit_min_tens, color)
        self.apply_color(self.digit_min_ones, color)
        self.apply_color(self.digit_sec_tens, color)
        self.apply_color(self.digit_sec_ones, color)
        self.apply_color(self.colon, color)
        
        # Toggle visibility
        for w in [self.digit_min_tens, self.digit_min_ones, self.digit_sec_tens, self.digit_sec_ones, self.colon]:
            w.setVisible(is_visible)

    def set_digit(self, label, digit_char):
        asset_name = f"Digital_{digit_char}.png"
        label.setPixmap(QPixmap(os.path.join(self.base_dir, "assets", asset_name)))

    def apply_color(self, widget, qcolor):
        if qcolor == QColor(255, 255, 255):
            widget.setGraphicsEffect(None)
            return
            
        effect = QGraphicsColorizeEffect(self)
        effect.setColor(qcolor)
        effect.setStrength(1.0)
        widget.setGraphicsEffect(effect)