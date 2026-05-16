import sys
import time
import os
import subprocess
import warnings

# Suppress PyQt5 SIP deprecation warnings on newer Python versions
warnings.filterwarnings("ignore", category=DeprecationWarning)
import threading
import psutil
from PyQt5.QtWidgets import (QApplication, QSystemTrayIcon, QMenu, QWidget,
                              QVBoxLayout, QHBoxLayout, QLabel, QDesktopWidget,
                              QPushButton, QFrame)
from PyQt5.QtGui import (QIcon, QPixmap, QPainter, QColor, QFont, QPen,
                          QPainterPath, QLinearGradient)
from PyQt5.QtCore import (Qt, QTimer, pyqtSignal, QObject,
                           QPropertyAnimation, QEasingCurve, QPoint, QSize)


class ChargeSignals(QObject):
    """Signals for charging state changes"""
    charge_connected = pyqtSignal()
    charge_disconnected = pyqtSignal()
    battery_low = pyqtSignal(int)
    battery_high = pyqtSignal(int)


def get_battery_info():
    """Get current battery percentage, plugged state, and time remaining."""
    try:
        b = psutil.sensors_battery()
        if b:
            pct = b.percent
            plugged = b.power_plugged
            secs = b.secsleft
            if secs and secs > 0:
                h = secs // 3600
                m = (secs % 3600) // 60
                time_str = f"{h:02d}h {m:02d}m"
            else:
                time_str = None
            return pct, plugged, time_str
    except Exception:
        pass
    return None, None, None


# ---------------------------------------------------------------------------
# Battery Icon Renderer (QPainter-drawn, matching Windows 11 style)
# ---------------------------------------------------------------------------
def draw_battery_pixmap(size, percent, plugged, bolt_color=QColor(0, 100, 210)):
    """Draw a clean battery icon with optional lightning bolt overlay."""
    px = QPixmap(size, size)
    px.fill(Qt.transparent)
    p = QPainter(px)
    p.setRenderHint(QPainter.Antialiasing)

    s = size  # shorthand

    # Dimensions relative to size
    bx, by = int(s * 0.10), int(s * 0.25)
    bw, bh = int(s * 0.65), int(s * 0.50)
    nub_w, nub_h = int(s * 0.08), int(s * 0.22)
    nub_x = bx + bw
    nub_y = by + (bh - nub_h) // 2
    radius = int(s * 0.06)

    # Outline color
    outline_col = QColor(90, 90, 90)

    # Draw battery body outline
    p.setPen(QPen(outline_col, max(2, int(s * 0.04))))
    p.setBrush(Qt.NoBrush)
    body = QPainterPath()
    body.addRoundedRect(bx, by, bw, bh, radius, radius)
    p.drawPath(body)

    # Draw terminal nub
    p.setPen(Qt.NoPen)
    p.setBrush(outline_col)
    nub = QPainterPath()
    nub.addRoundedRect(nub_x, nub_y, nub_w, nub_h, 2, 2)
    p.drawPath(nub)

    # Fill bar
    margin = max(3, int(s * 0.05))
    fill_max_w = bw - margin * 2
    fill_h = bh - margin * 2
    fw = int(fill_max_w * (percent / 100))

    if fw > 0:
        if plugged:
            fill_col = QColor(0, 120, 212)  # Windows blue
        elif percent <= 20:
            fill_col = QColor(196, 43, 28)  # Red
        elif percent <= 50:
            fill_col = QColor(200, 150, 0)  # Amber
        else:
            fill_col = QColor(0, 120, 212)  # Blue
        p.setBrush(fill_col)
        fill = QPainterPath()
        fill.addRoundedRect(bx + margin, by + margin, fw, fill_h,
                            max(1, radius - 1), max(1, radius - 1))
        p.drawPath(fill)

    # Lightning bolt when charging
    if plugged:
        cx = bx + bw * 0.5
        cy = by + bh * 0.5
        bs = bh * 0.55  # bolt scale

        p.setPen(Qt.NoPen)
        p.setBrush(bolt_color)
        bolt = QPainterPath()
        bolt.moveTo(cx + bs * 0.05, cy - bs * 0.50)
        bolt.lineTo(cx - bs * 0.30, cy + bs * 0.05)
        bolt.lineTo(cx - bs * 0.02, cy + bs * 0.05)
        bolt.lineTo(cx - bs * 0.12, cy + bs * 0.50)
        bolt.lineTo(cx + bs * 0.35, cy - bs * 0.10)
        bolt.lineTo(cx + bs * 0.08, cy - bs * 0.10)
        bolt.closeSubpath()
        p.drawPath(bolt)

    p.end()
    return px


# ---------------------------------------------------------------------------
# Windows 11-Style Notification Popup
# ---------------------------------------------------------------------------
class ModernNotification(QWidget):
    """Clean Windows 11-style notification toast."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowFlags(
            Qt.FramelessWindowHint |
            Qt.WindowStaysOnTopHint |
            Qt.Tool |
            Qt.WindowDoesNotAcceptFocus
        )
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.setFixedSize(420, 150)

        self._build_ui()
        self._build_animations()

    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        self.container = QWidget()
        self.container.setObjectName("toast")

        main_layout = QVBoxLayout(self.container)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # ---- Top: icon + text row ----
        top = QHBoxLayout()
        top.setContentsMargins(20, 18, 20, 14)
        top.setSpacing(16)

        # Battery icon (drawn via QPainter)
        self.icon_lbl = QLabel()
        self.icon_lbl.setFixedSize(52, 52)
        self.icon_lbl.setAlignment(Qt.AlignCenter)

        # Text column
        text_col = QVBoxLayout()
        text_col.setSpacing(3)

        self.title_lbl = QLabel("Charging Connected")
        self.title_lbl.setObjectName("tt")

        self.subtitle_lbl = QLabel("85% Remaining")
        self.subtitle_lbl.setObjectName("ts")
        self.subtitle_lbl.setWordWrap(True)

        text_col.addWidget(self.title_lbl)
        text_col.addWidget(self.subtitle_lbl)

        top.addWidget(self.icon_lbl)
        top.addLayout(text_col)
        top.addStretch()

        # ---- Separator line ----
        sep = QFrame()
        sep.setObjectName("sep")
        sep.setFrameShape(QFrame.HLine)
        sep.setFixedHeight(1)

        # ---- Bottom: action buttons ----
        bottom = QHBoxLayout()
        bottom.setContentsMargins(20, 10, 20, 12)
        bottom.setSpacing(12)
        bottom.addStretch()

        self.settings_btn = QPushButton("⚙  Open Battery Settings")
        self.settings_btn.setObjectName("ab")
        self.settings_btn.setCursor(Qt.PointingHandCursor)
        self.settings_btn.setFlat(True)
        self.settings_btn.clicked.connect(self._open_battery_settings)

        self.dismiss_btn = QPushButton("Dismiss")
        self.dismiss_btn.setObjectName("db")
        self.dismiss_btn.setCursor(Qt.PointingHandCursor)
        self.dismiss_btn.setFlat(True)
        self.dismiss_btn.clicked.connect(self.dismiss)

        bottom.addWidget(self.settings_btn)
        bottom.addWidget(self.dismiss_btn)

        main_layout.addLayout(top)
        main_layout.addWidget(sep)
        main_layout.addLayout(bottom)
        root.addWidget(self.container)

        # Apply stylesheet
        self._apply_style()

    def _apply_style(self):
        self.container.setStyleSheet("""
            #toast {
                background: #FAFAFA;
                border: 1px solid #D4D4D4;
                border-radius: 10px;
            }
            #tt {
                color: #1A1A1A;
                font-size: 16px;
                font-weight: 600;
                font-family: 'Segoe UI Variable Display', 'Segoe UI', sans-serif;
            }
            #ts {
                color: #6B6B6B;
                font-size: 13px;
                font-family: 'Segoe UI', sans-serif;
            }
            #sep {
                background: #E0E0E0;
                border: none;
                margin-left: 16px;
                margin-right: 16px;
            }
            #ab {
                color: #0067C0;
                font-size: 13px;
                font-weight: 600;
                font-family: 'Segoe UI', sans-serif;
                border: none;
                padding: 4px 8px;
                border-radius: 4px;
                background: transparent;
            }
            #ab:hover {
                background: #E8F0FE;
            }
            #db {
                color: #1A1A1A;
                font-size: 13px;
                font-weight: 600;
                font-family: 'Segoe UI', sans-serif;
                border: none;
                padding: 4px 12px;
                border-radius: 4px;
                background: transparent;
            }
            #db:hover {
                background: #EBEBEB;
            }
        """)

    def _build_animations(self):
        self.slide_anim = QPropertyAnimation(self, b"pos")
        self.slide_anim.setDuration(350)
        self.slide_anim.setEasingCurve(QEasingCurve.OutCubic)

        self.fade_in_anim = QPropertyAnimation(self, b"windowOpacity")
        self.fade_in_anim.setDuration(250)
        self.fade_in_anim.setStartValue(0.0)
        self.fade_in_anim.setEndValue(1.0)
        self.fade_in_anim.setEasingCurve(QEasingCurve.OutCubic)

        self.fade_out_anim = QPropertyAnimation(self, b"windowOpacity")
        self.fade_out_anim.setDuration(400)
        self.fade_out_anim.setStartValue(1.0)
        self.fade_out_anim.setEndValue(0.0)
        self.fade_out_anim.setEasingCurve(QEasingCurve.InCubic)
        self.fade_out_anim.finished.connect(self.hide)

        self.auto_timer = QTimer()
        self.auto_timer.setSingleShot(True)
        self.auto_timer.timeout.connect(self.dismiss)

    def show_notification(self, title, subtitle, percent, plugged,
                          time_str=None, duration=5000):
        """Show the notification with battery info."""
        self.auto_timer.stop()
        self.fade_out_anim.stop()

        # Set icon
        bolt_col = QColor(0, 100, 210) if plugged else QColor(90, 90, 90)
        icon_px = draw_battery_pixmap(52, percent, plugged, bolt_col)
        self.icon_lbl.setPixmap(icon_px)

        # Set text
        self.title_lbl.setText(title)
        sub = f"{percent}% Remaining"
        if time_str:
            if plugged:
                sub += f"  •  ({time_str} until full)"
            else:
                sub += f"  •  ({time_str} remaining)"
        self.subtitle_lbl.setText(sub)

        # Position bottom-right
        screen = QDesktopWidget().availableGeometry()
        target_x = screen.right() - self.width() - 16
        target_y = screen.bottom() - self.height() - 16
        start_x = screen.right() + 10

        self.move(start_x, target_y)
        self.setWindowOpacity(0.0)
        self.show()
        self.raise_()

        self.slide_anim.setStartValue(QPoint(start_x, target_y))
        self.slide_anim.setEndValue(QPoint(target_x, target_y))
        self.slide_anim.start()
        self.fade_in_anim.start()
        self.auto_timer.start(duration)

    def dismiss(self):
        self.auto_timer.stop()
        self.fade_out_anim.start()

    @staticmethod
    def _open_battery_settings():
        """Open Windows Battery Settings page."""
        try:
            subprocess.Popen(["cmd", "/c", "start",
                              "ms-settings:batterysaver"], shell=True)
        except Exception:
            pass


# ---------------------------------------------------------------------------
# Background Monitor Thread
# ---------------------------------------------------------------------------
class ChargingMonitor(threading.Thread):
    """Polls battery state every 1 second for near-instant detection."""

    def __init__(self, signals):
        super().__init__()
        self.daemon = True
        self.signals = signals
        self.running = True
        self.prev_plugged = None
        self.prev_battery = None

    def run(self):
        while self.running:
            try:
                battery = psutil.sensors_battery()
                if battery:
                    plugged = battery.power_plugged
                    percent = battery.percent

                    if self.prev_plugged is None:
                        self.prev_plugged = plugged
                    elif plugged != self.prev_plugged:
                        if plugged:
                            self.signals.charge_connected.emit()
                        else:
                            self.signals.charge_disconnected.emit()
                        self.prev_plugged = plugged

                    if self.prev_battery is None:
                        self.prev_battery = percent
                    else:
                        if percent <= 20 and self.prev_battery > 20:
                            self.signals.battery_low.emit(percent)
                        if percent >= 80 and self.prev_battery < 80 and plugged:
                            self.signals.battery_high.emit(percent)
                        self.prev_battery = percent

                time.sleep(1)

            except Exception as e:
                print(f"Monitor error: {e}")
                time.sleep(3)

    def stop(self):
        self.running = False


# ---------------------------------------------------------------------------
# Main Application
# ---------------------------------------------------------------------------
class ChargingNotifier(QWidget):
    """System-tray app with Windows 11-style notifications."""

    def __init__(self):
        super().__init__()
        self.signals = ChargeSignals()
        self.notification = ModernNotification()

        self.signals.charge_connected.connect(self.on_connected)
        self.signals.charge_disconnected.connect(self.on_disconnected)
        self.signals.battery_low.connect(self.on_low)
        self.signals.battery_high.connect(self.on_high)

        self.monitor = ChargingMonitor(self.signals)
        self.monitor.start()

        self.notifications_enabled = True
        self._setup_tray()
        self.hide()

    # -- Tray ----------------------------------------------------------------
    def _setup_tray(self):
        self.tray_icon = QSystemTrayIcon(self)
        menu = QMenu()
        menu.setStyleSheet("""
            QMenu {
                background-color: #FFFFFF;
                border: 1px solid #D4D4D4;
                border-radius: 8px; padding: 8px 4px;
                font-family: 'Segoe UI'; font-size: 13px;
            }
            QMenu::item {
                color: #1A1A1A;
                padding: 8px 24px 8px 14px;
                border-radius: 5px; margin: 2px 5px;
            }
            QMenu::item:selected {
                background-color: #F0F0F0; color: #0067C0;
            }
            QMenu::item:disabled { color: #A0A0A0; }
            QMenu::separator {
                height: 1px; background: #E5E5E5;
                margin: 4px 14px;
            }
        """)

        self.status_action = menu.addAction("🔋  Battery: --")
        self.status_action.setEnabled(False)
        menu.addSeparator()
        self.notify_action = menu.addAction("🔔  Notifications ON")
        self.notify_action.triggered.connect(self._toggle_notif)
        menu.addSeparator()
        menu.addAction("✕  Exit").triggered.connect(self._exit)

        self.tray_icon.setContextMenu(menu)

        # Set icon BEFORE showing to avoid "No Icon set" warning
        self._refresh_tray()
        self.tray_icon.show()

        self.update_timer = QTimer()
        self.update_timer.timeout.connect(self._refresh_tray)
        self.update_timer.start(3000)

    def _refresh_tray(self):
        try:
            pct, plugged, _ = get_battery_info()
            if pct is not None:
                if plugged:
                    txt = f"⚡  Battery: {pct}% — Charging"
                else:
                    txt = f"🔋  Battery: {pct}% — On Battery"
                self.status_action.setText(txt)
                self.tray_icon.setToolTip(
                    f"Battery: {pct}% {'(Charging)' if plugged else '(Discharging)'}")

                icon_px = draw_battery_pixmap(64, pct, plugged)
                self.tray_icon.setIcon(QIcon(icon_px))
        except Exception as e:
            print(f"Tray error: {e}")

    # -- Notification handlers -----------------------------------------------
    def on_connected(self):
        if self.notifications_enabled:
            pct, plugged, t = get_battery_info()
            self.notification.show_notification(
                "Charging Connected",
                None, pct or 0, True, t, 5000)

    def on_disconnected(self):
        if self.notifications_enabled:
            pct, plugged, t = get_battery_info()
            self.notification.show_notification(
                "Charger Disconnected",
                None, pct or 0, False, t, 5000)

    def on_low(self, pct):
        if self.notifications_enabled:
            _, _, t = get_battery_info()
            self.notification.show_notification(
                "Battery Low",
                None, pct, False, t, 7000)

    def on_high(self, pct):
        if self.notifications_enabled:
            _, _, t = get_battery_info()
            self.notification.show_notification(
                "Battery Charged",
                None, pct, True, t, 5000)

    def _toggle_notif(self):
        self.notifications_enabled = not self.notifications_enabled
        pct, plugged, t = get_battery_info()
        if self.notifications_enabled:
            self.notify_action.setText("🔔  Notifications ON")
            self.notification.show_notification(
                "Notifications Enabled", None,
                pct or 0, plugged or False, t, 2500)
        else:
            self.notify_action.setText("🔕  Notifications OFF")
            self.notification.show_notification(
                "Notifications Disabled", None,
                pct or 0, plugged or False, t, 2500)

    def _exit(self):
        self.monitor.stop()
        self.update_timer.stop()
        self.tray_icon.hide()
        QApplication.quit()


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("Charging Notifier")
    app.setQuitOnLastWindowClosed(False)
    notifier = ChargingNotifier()
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
