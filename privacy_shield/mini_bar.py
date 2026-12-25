"""Thanh điều khiển nổi nhỏ gọn (Floating Mini Bar) với cuộn chuột chỉnh độ đậm nhạt."""

from __future__ import annotations

from PyQt6.QtCore import QPoint, Qt, pyqtSignal
from PyQt6.QtGui import QWheelEvent
from PyQt6.QtWidgets import QFrame, QHBoxLayout, QLabel, QPushButton, QSlider, QWidget

from .win_utils import set_exclude_from_capture, set_tool_window


class FloatingMiniBar(QWidget):
    """Thanh nổi nhỏ gọn cho phép bật/tắt nhanh và lăn chuột chỉnh độ đậm nhạt."""

    toggle_overlay_clicked = pyqtSignal()
    toggle_spotlight_clicked = pyqtSignal()
    toggle_lock_clicked = pyqtSignal()
    open_panel_clicked = pyqtSignal()
    hide_bar_clicked = pyqtSignal()
    opacity_changed = pyqtSignal(int)  # 0..100
    opacity_step_requested = pyqtSignal(int)  # +step / -step
    position_changed = pyqtSignal(int, int)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._drag_offset: QPoint | None = None
        self._exclude_capture = True
        self._step = 5

        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)

        outer = QHBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)

        card = QFrame()
        card.setObjectName("MiniCard")
        card.setStyleSheet(
            """
            QFrame#MiniCard {
                background-color: rgba(15, 23, 42, 234);
                border: 1px solid #334155;
                border-radius: 14px;
            }
            QPushButton {
                background-color: #1e293b;
                border: 1px solid #334155;
                border-radius: 7px;
                padding: 4px 8px;
                font-size: 12px;
                font-weight: 700;
                color: #e2e8f0;
            }
            QPushButton:hover { background-color: #334155; }
            QSlider::groove:horizontal { background: #334155; height: 4px; border-radius: 2px; }
            QSlider::sub-page:horizontal { background: #14b8a6; height: 4px; border-radius: 2px; }
            QSlider::handle:horizontal {
                background: #f8fafc; border: 2px solid #14b8a6;
                width: 12px; height: 12px; margin: -4px 0; border-radius: 6px;
            }
            QLabel { color: #cbd5e1; font-size: 11px; font-weight: 700; }
            """
        )
        row = QHBoxLayout(card)
        row.setContentsMargins(10, 6, 10, 6)
        row.setSpacing(5)

        grip = QLabel("⋮⋮")
        grip.setToolTip("Kéo để di chuyển thanh nổi • Cuộn chuột để tăng/giảm độ đậm")
        grip.setStyleSheet("color: #64748b; padding-right: 2px; font-size: 14px;")
        row.addWidget(grip)

        self._power_btn = QPushButton("BẬT")
        self._power_btn.setToolTip("Bật / Tắt lớp phủ che màn hình")
        self._power_btn.clicked.connect(self.toggle_overlay_clicked)
        row.addWidget(self._power_btn)

        btn_minus = QPushButton("−")
        btn_minus.setFixedWidth(24)
        btn_minus.setToolTip("Giảm độ đậm")
        btn_minus.clicked.connect(lambda: self.opacity_step_requested.emit(-self._step))
        row.addWidget(btn_minus)

        self._slider = QSlider(Qt.Orientation.Horizontal)
        self._slider.setRange(0, 100)
        self._slider.setFixedWidth(96)
        self._slider.setToolTip("Độ đậm lớp phủ (0%–100%) — có thể lăn chuột trực tiếp")
        self._slider.valueChanged.connect(self.opacity_changed)
        row.addWidget(self._slider)

        btn_plus = QPushButton("+")
        btn_plus.setFixedWidth(24)
        btn_plus.setToolTip("Tăng độ đậm")
        btn_plus.clicked.connect(lambda: self.opacity_step_requested.emit(+self._step))
        row.addWidget(btn_plus)

        self._pct_lbl = QLabel("65%")
        self._pct_lbl.setFixedWidth(36)
        self._pct_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        row.addWidget(self._pct_lbl)

        self._spot_btn = QPushButton("◎")
        self._spot_btn.setToolTip("Bật / Tắt Spotlight theo chuột")
        self._spot_btn.setFixedWidth(30)
        self._spot_btn.clicked.connect(self.toggle_spotlight_clicked)
        row.addWidget(self._spot_btn)

        self._lock_btn = QPushButton("🔓")
        self._lock_btn.setToolTip("Khóa / Mở khóa xuyên chuột cho vùng chỉnh sửa")
        self._lock_btn.setFixedWidth(30)
        self._lock_btn.clicked.connect(self.toggle_lock_clicked)
        row.addWidget(self._lock_btn)

        open_btn = QPushButton("⚙")
        open_btn.setToolTip("Mở cửa sổ điều khiển PrivacyShield")
        open_btn.setFixedWidth(30)
        open_btn.clicked.connect(self.open_panel_clicked)
        row.addWidget(open_btn)

        hide_btn = QPushButton("×")
        hide_btn.setToolTip("Ẩn thanh nổi")
        hide_btn.setFixedWidth(26)
        hide_btn.clicked.connect(self.hide_bar_clicked)
        row.addWidget(hide_btn)

        outer.addWidget(card)
        self.adjustSize()

    def showEvent(self, event) -> None:
        super().showEvent(event)
        hwnd = int(self.winId())
        set_tool_window(hwnd)
        set_exclude_from_capture(hwnd, self._exclude_capture)

    def set_exclude_capture(self, excluded: bool) -> None:
        self._exclude_capture = excluded
        if self.isVisible():
            set_exclude_from_capture(int(self.winId()), excluded)

    def update_state(
        self,
        overlay_on: bool,
        opacity_pct: int,
        spotlight_on: bool,
        locked: bool,
        step: int = 5,
    ) -> None:
        self._step = max(1, int(step))
        if overlay_on:
            self._power_btn.setText("TẮT")
            self._power_btn.setStyleSheet(
                "background-color: #991b1b; border: 1px solid #ef4444; color: white; border-radius: 7px; padding: 4px 8px; font-size: 12px; font-weight: 700;"
            )
        else:
            self._power_btn.setText("BẬT")
            self._power_btn.setStyleSheet(
                "background-color: #0f766e; border: 1px solid #14b8a6; color: white; border-radius: 7px; padding: 4px 8px; font-size: 12px; font-weight: 700;"
            )

        self._slider.blockSignals(True)
        self._slider.setValue(max(0, min(100, opacity_pct)))
        self._slider.blockSignals(False)
        self._pct_lbl.setText(f"{opacity_pct}%")

        if spotlight_on:
            self._spot_btn.setStyleSheet(
                "background-color: #134e4a; border: 1px solid #2dd4bf; color: #5eead4; border-radius: 7px; padding: 4px 6px;"
            )
        else:
            self._spot_btn.setStyleSheet("")

        self._lock_btn.setText("🔒" if locked else "🔓")
        if not locked:
            self._lock_btn.setStyleSheet(
                "background-color: #78350f; border: 1px solid #f59e0b; color: #fde68a; border-radius: 7px; padding: 4px 6px;"
            )
        else:
            self._lock_btn.setStyleSheet("")

    def wheelEvent(self, event: QWheelEvent) -> None:
        delta = self._step if event.angleDelta().y() > 0 else -self._step
        self.opacity_step_requested.emit(delta)
        event.accept()

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self._drag_offset = event.globalPosition().toPoint() - self.frameGeometry().topLeft()
            event.accept()

    def mouseMoveEvent(self, event) -> None:
        if self._drag_offset is not None and event.buttons() & Qt.MouseButton.LeftButton:
            pos = event.globalPosition().toPoint() - self._drag_offset
            self.move(pos)
            event.accept()

    def mouseReleaseEvent(self, event) -> None:
        if self._drag_offset is not None:
            self._drag_offset = None
            self.position_changed.emit(self.x(), self.y())
            event.accept()
