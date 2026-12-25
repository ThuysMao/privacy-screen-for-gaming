"""System Tray icon vẽ vector + menu chuột phải đầy đủ cho PrivacyShield."""

from __future__ import annotations

from PyQt6.QtCore import QObject, QPointF, Qt, pyqtSignal
from PyQt6.QtGui import QAction, QColor, QIcon, QPainter, QPainterPath, QPen, QPixmap
from PyQt6.QtWidgets import QMenu, QSystemTrayIcon

from .config import PRESETS, QUICK_OPACITY_LEVELS


def build_shield_icon(state: str = "off") -> QIcon:
    """Tạo icon hình khiên tối giản theo trạng thái (off | on | locked)."""
    palette = {
        "off": ("#334155", "#94a3b8"),
        "on": ("#0f766e", "#5eead4"),
        "locked": ("#b45309", "#fde68a"),
    }
    fill_hex, stroke_hex = palette.get(state, palette["off"])

    pm = QPixmap(64, 64)
    pm.fill(Qt.GlobalColor.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.RenderHint.Antialiasing, True)

    path = QPainterPath()
    path.moveTo(32, 6)
    path.lineTo(54, 15)
    path.lineTo(54, 33)
    path.cubicTo(54, 46, 44, 54, 32, 59)
    path.cubicTo(20, 54, 10, 46, 10, 33)
    path.lineTo(10, 15)
    path.closeSubpath()

    p.setBrush(QColor(fill_hex))
    p.setPen(QPen(QColor(stroke_hex), 4))
    p.drawPath(path)

    # Biểu tượng con mắt cách điệu có gạch chéo nhẹ (chống soi)
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.setPen(QPen(QColor("#ffffff"), 3.2, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
    eye = QPainterPath()
    eye.moveTo(19, 32)
    eye.quadTo(32, 20, 45, 32)
    eye.quadTo(32, 44, 19, 32)
    p.drawPath(eye)

    p.setBrush(QColor("#ffffff"))
    p.drawEllipse(QPointF(32, 32), 4.0, 4.0)

    if state in {"on", "locked"}:
        p.setPen(QPen(QColor(stroke_hex), 3.2, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        p.drawLine(21, 43, 43, 21)

    p.end()
    return QIcon(pm)


class TrayController(QObject):
    """Quản lý biểu tượng System Tray và các thao tác nhanh."""

    toggle_overlay_requested = pyqtSignal()
    toggle_spotlight_requested = pyqtSignal()
    toggle_lock_requested = pyqtSignal()
    toggle_mini_bar_requested = pyqtSignal()
    apply_preset_requested = pyqtSignal(str)
    set_opacity_requested = pyqtSignal(int)
    open_panel_requested = pyqtSignal()
    quit_requested = pyqtSignal()

    def __init__(self, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._tray = QSystemTrayIcon(build_shield_icon("off"), parent)
        self._tray.setToolTip("PrivacyShield — Đang tắt")

        menu = QMenu()
        menu.setStyleSheet(
            """
            QMenu {
                background-color: #151b24;
                border: 1px solid #334155;
                border-radius: 8px;
                padding: 6px;
                color: #e5e7eb;
            }
            QMenu::item { padding: 7px 18px; border-radius: 5px; }
            QMenu::item:selected { background-color: #0f766e; color: #ffffff; }
            QMenu::separator { height: 1px; background: #263042; margin: 5px 8px; }
            """
        )

        self._act_open = QAction("Mở bảng điều khiển PrivacyShield", menu)
        self._act_open.triggered.connect(self.open_panel_requested)
        menu.addAction(self._act_open)

        menu.addSeparator()

        self._act_toggle = QAction("Bật lớp phủ che màn hình", menu)
        self._act_toggle.triggered.connect(self.toggle_overlay_requested)
        menu.addAction(self._act_toggle)

        self._act_spot = QAction("Spotlight theo chuột", menu)
        self._act_spot.setCheckable(True)
        self._act_spot.triggered.connect(self.toggle_spotlight_requested)
        menu.addAction(self._act_spot)

        self._act_lock = QAction("Khóa xuyên chuột (click-through)", menu)
        self._act_lock.setCheckable(True)
        self._act_lock.triggered.connect(self.toggle_lock_requested)
        menu.addAction(self._act_lock)

        opacity_menu = menu.addMenu("Độ đậm nhanh")
        opacity_menu.setStyleSheet(menu.styleSheet())
        for pct in QUICK_OPACITY_LEVELS:
            act_op = QAction(f"{pct}%", opacity_menu)
            act_op.triggered.connect(lambda _checked=False, p=pct: self.set_opacity_requested.emit(p))
            opacity_menu.addAction(act_op)

        preset_menu = menu.addMenu("Preset nhanh")
        preset_menu.setStyleSheet(menu.styleSheet())
        for key, info in PRESETS.items():
            act = QAction(info["label"], preset_menu)
            act.triggered.connect(lambda _checked=False, k=key: self.apply_preset_requested.emit(k))
            preset_menu.addAction(act)

        menu.addSeparator()

        self._act_bar = QAction("Hiện thanh nổi Mini Bar", menu)
        self._act_bar.setCheckable(True)
        self._act_bar.triggered.connect(self.toggle_mini_bar_requested)
        menu.addAction(self._act_bar)

        menu.addSeparator()

        act_quit = QAction("Thoát hoàn toàn", menu)
        act_quit.triggered.connect(self.quit_requested)
        menu.addAction(act_quit)

        self._tray.setContextMenu(menu)
        self._tray.activated.connect(self._on_activated)

    def _on_activated(self, reason: QSystemTrayIcon.ActivationReason) -> None:
        if reason in {
            QSystemTrayIcon.ActivationReason.Trigger,
            QSystemTrayIcon.ActivationReason.DoubleClick,
        }:
            self.open_panel_requested.emit()

    def show(self) -> None:
        if QSystemTrayIcon.isSystemTrayAvailable():
            self._tray.show()

    def notify(self, title: str, message: str, duration_ms: int = 2500) -> None:
        if QSystemTrayIcon.isSystemTrayAvailable():
            self._tray.showMessage(title, message, QSystemTrayIcon.MessageIcon.Information, duration_ms)

    def update_state(
        self,
        overlay_on: bool,
        spotlight_on: bool,
        locked: bool,
        mini_bar_on: bool,
    ) -> None:
        if overlay_on and not locked:
            state, tip = "locked", "PrivacyShield — Đang chỉnh vùng (mở khóa)"
        elif overlay_on:
            state, tip = "on", "PrivacyShield — Đang che màn hình"
        else:
            state, tip = "off", "PrivacyShield — Đang tắt"

        self._tray.setIcon(build_shield_icon(state))
        self._tray.setToolTip(tip)
        self._act_toggle.setText("Tắt lớp phủ che màn hình" if overlay_on else "Bật lớp phủ che màn hình")
        self._act_spot.setChecked(spotlight_on)
        self._act_lock.setChecked(locked)
        self._act_bar.setChecked(mini_bar_on)

    def hide(self) -> None:
        self._tray.hide()
