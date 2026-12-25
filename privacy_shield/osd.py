"""OSD Toast nổi gọn, xuyên chuột để phản hồi tức thì khi dùng phím tắt."""

from __future__ import annotations

from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QGuiApplication
from PyQt6.QtWidgets import QFrame, QHBoxLayout, QLabel, QWidget

from .win_utils import set_click_through, set_exclude_from_capture, set_tool_window


class OsdToast(QWidget):
    """Nhãn trạng thái ngắn thoáng qua trên màn hình, hoàn toàn xuyên chuột."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._exclude_capture = True
        self._opacity = 1.0

        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool
            | Qt.WindowType.NoDropShadowWindowHint
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating, True)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)

        outer = QHBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)

        card = QFrame()
        card.setStyleSheet(
            """
            QFrame {
                background-color: rgba(15, 23, 42, 228);
                border: 1px solid #2dd4bf;
                border-radius: 12px;
            }
            QLabel {
                color: #f8fafc;
                font-family: "Segoe UI", sans-serif;
                font-size: 13px;
                font-weight: 700;
                padding: 8px 18px;
                border: none;
                background: transparent;
            }
            """
        )
        cl = QHBoxLayout(card)
        cl.setContentsMargins(0, 0, 0, 0)
        self._label = QLabel("")
        cl.addWidget(self._label)
        outer.addWidget(card)

        self._hold_timer = QTimer(self)
        self._hold_timer.setSingleShot(True)
        self._hold_timer.timeout.connect(self._start_fade)

        self._fade_timer = QTimer(self)
        self._fade_timer.setInterval(20)
        self._fade_timer.timeout.connect(self._tick_fade)

    def showEvent(self, event) -> None:
        super().showEvent(event)
        hwnd = int(self.winId())
        set_tool_window(hwnd)
        set_click_through(hwnd, True)
        set_exclude_from_capture(hwnd, self._exclude_capture)

    def set_exclude_capture(self, excluded: bool) -> None:
        self._exclude_capture = excluded
        if self.isVisible():
            set_exclude_from_capture(int(self.winId()), excluded)

    def show_message(self, text: str, duration_ms: int = 1100) -> None:
        self._hold_timer.stop()
        self._fade_timer.stop()
        self._label.setText(text)
        self.adjustSize()

        scr = QGuiApplication.primaryScreen()
        if scr is not None:
            g = scr.availableGeometry()
            x = g.center().x() - self.width() // 2
            y = g.bottom() - self.height() - 64
            self.move(x, y)

        self._opacity = 1.0
        self.setWindowOpacity(1.0)
        if not self.isVisible():
            self.show()
        self.raise_()
        self._hold_timer.start(max(300, duration_ms))

    def _start_fade(self) -> None:
        self._fade_timer.start()

    def _tick_fade(self) -> None:
        self._opacity -= 0.08
        if self._opacity <= 0.02:
            self._fade_timer.stop()
            self.hide()
            self.setWindowOpacity(1.0)
        else:
            self.setWindowOpacity(self._opacity)

    def shutdown(self) -> None:
        self._hold_timer.stop()
        self._fade_timer.stop()
        self.hide()
        self.close()
