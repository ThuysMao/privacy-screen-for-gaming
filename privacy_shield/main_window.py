"""Cửa sổ điều khiển chính (Control Panel) cho PrivacyShield."""

from __future__ import annotations

import os
import uuid

from PyQt6.QtCore import QRectF, Qt, QTimer
from PyQt6.QtGui import (
    QColor,
    QFont,
    QGuiApplication,
    QKeyEvent,
    QPaintEvent,
    QPainter,
    QPen,
    QPixmap,
)
from PyQt6.QtWidgets import (
    QApplication,
    QCheckBox,
    QColorDialog,
    QComboBox,
    QFormLayout,
    QFrame,
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QSlider,
    QSpinBox,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from . import __app_name__, __version__
from .config import (
    OPACITY_MODES,
    PRESETS,
    QUICK_OPACITY_LEVELS,
    RECOMMENDED_STEALTH,
    TINT_SWATCHES,
    AppConfig,
    RegionConfig,
    load_config,
    save_config,
)
from .hotkeys import GlobalHotkeyManager, format_qt_key_event
from .mini_bar import FloatingMiniBar
from .osd import OsdToast
from .overlay import OverlayEngine
from .patterns import PATTERN_LABELS, paint_base_privacy_layer, paint_privacy_surface
from .styles import DARK_THEME_QSS
from .tray import TrayController, build_shield_icon
from .win_utils import list_visible_windows, set_exclude_from_capture

SPOTLIGHT_SHAPES: dict[str, str] = {
    "rounded_rect": "Hộp chữ nhật bo góc",
    "circle": "Hình tròn theo chuột",
    "slit": "Khe ngang đọc sách (rất khó soi)",
    "vertical_slit": "Khe dọc",
}


class OpacityRampPreviewWidget(QWidget):
    """Thanh xem trước phân bố độ đậm nhạt (gradient/gamma/vignette) trên nền caro sáng."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setFixedHeight(56)
        self._cfg = AppConfig()

    def set_config(self, cfg: AppConfig) -> None:
        self._cfg = cfg
        self.update()

    def paintEvent(self, _event: QPaintEvent) -> None:
        w, h = self.width(), self.height()
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)

        # Nền sáng có sọc mô phỏng nội dung chữ để thấy rõ phần nào tối / phần nào rõ
        p.fillRect(0, 0, w, h, QColor("#e2e8f0"))
        tile_s = 14
        for y in range(0, h, tile_s):
            for x in range(0, w, tile_s):
                if ((x // tile_s) + (y // tile_s)) % 2 == 0:
                    p.fillRect(x, y, tile_s, tile_s, QColor("#cbd5e1"))

        p.setPen(QColor("#0f172a"))
        p.setFont(QFont("Segoe UI", 8, QFont.Weight.Bold))
        for cx in range(28, w - 12, 86):
            p.drawText(cx, 22, "ABC 123")
            p.drawText(cx, 40, "Nội dung")

        cfg = self._cfg
        pm = QPixmap(w, h)
        pm.fill(Qt.GlobalColor.transparent)
        op = QPainter(pm)
        paint_base_privacy_layer(
            op,
            QRectF(0, 0, w, h),
            opacity=cfg.opacity,
            tint_color=cfg.tint_color,
            vignette_strength=cfg.vignette_strength * 0.85,
            pattern_type=cfg.pattern_type,
            pattern_opacity=cfg.pattern_opacity * 0.65,
            pattern_spacing=cfg.pattern_spacing,
            pattern_color=cfg.pattern_color,
            opacity_mode=cfg.opacity_mode,
            opacity_end=cfg.opacity_end,
            opacity_curve=cfg.opacity_curve,
            gradient_center=cfg.gradient_center,
            gradient_invert=cfg.gradient_invert,
        )
        op.end()
        p.drawPixmap(0, 0, pm)

        p.setPen(QPen(QColor("#475569"), 1.0))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawRoundedRect(QRectF(0.5, 0.5, w - 1.0, h - 1.0), 7, 7)
        p.end()


class PrivacyPreviewWidget(QWidget):
    """Khung xem trước trực tiếp lớp phủ + họa tiết chống camera + Spotlight tương tác."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setMinimumHeight(190)
        self.setMaximumHeight(220)
        self.setMouseTracking(True)
        self._cfg = AppConfig()
        self._cursor: tuple[float, float] | None = None

    def set_config(self, cfg: AppConfig) -> None:
        self._cfg = cfg
        self.update()

    def mouseMoveEvent(self, event) -> None:
        pos = event.position()
        self._cursor = (float(pos.x()), float(pos.y()))
        self.update()

    def leaveEvent(self, _event) -> None:
        self._cursor = None
        self.update()

    def paintEvent(self, _event: QPaintEvent) -> None:
        w, h = self.width(), self.height()
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)

        # Vẽ màn hình mẫu sáng bên dưới để người dùng dễ đánh giá độ che
        p.fillRect(0, 0, w, h, QColor("#f1f5f9"))
        p.fillRect(0, 0, w, 26, QColor("#1e293b"))
        p.setPen(QColor("#e2e8f0"))
        p.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        p.drawText(12, 17, "Mô phỏng màn hình — Di chuột vào đây để thử Spotlight")

        # Các thẻ nội dung mẫu
        p.fillRect(14, 40, int(w * 0.42), h - 54, QColor("#ffffff"))
        p.fillRect(22, 50, int(w * 0.25), 10, QColor("#0284c7"))
        for i in range(6):
            p.fillRect(22, 72 + i * 16, int(w * (0.34 if i % 2 == 0 else 0.26)), 7, QColor("#334155"))

        rx = int(w * 0.47)
        rw = w - rx - 14
        p.fillRect(rx, 40, rw, 56, QColor("#dbeafe"))
        p.setPen(QColor("#1e3a8a"))
        p.setFont(QFont("Segoe UI", 10, QFont.Weight.Bold))
        p.drawText(rx + 12, 66, "Nội dung riêng tư mẫu")
        p.setFont(QFont("Segoe UI", 8))
        p.setPen(QColor("#1e40af"))
        p.drawText(rx + 12, 84, "Kiểm tra độ rõ mắt gần vs camera xa")

        p.fillRect(rx, 108, rw, h - 122, QColor("#0f172a"))
        p.setPen(QColor("#38bdf8"))
        p.setFont(QFont("Consolas", 9))
        p.drawText(rx + 12, 134, "def privacy_check():")
        p.setPen(QColor("#a7f3d0"))
        p.drawText(rx + 20, 152, "return 'Protected'")

        # Vẽ lớp phủ thực tế lên khung xem trước
        cfg = self._cfg
        spot_pos: tuple[float, float] | None = None
        if cfg.spotlight_enabled:
            spot_pos = self._cursor if self._cursor is not None else (w * 0.56, h * 0.55)

        overlay_pm = QPixmap(w, h)
        overlay_pm.fill(Qt.GlobalColor.transparent)
        op = QPainter(overlay_pm)
        # Thu nhỏ kích thước spotlight trong preview (~38% tỷ lệ màn hình)
        scale = 0.36
        paint_privacy_surface(
            op,
            QRectF(0, 0, w, h),
            opacity=cfg.opacity,
            tint_color=cfg.tint_color,
            vignette_strength=cfg.vignette_strength,
            pattern_type=cfg.pattern_type,
            pattern_opacity=cfg.pattern_opacity,
            pattern_spacing=cfg.pattern_spacing,
            pattern_color=cfg.pattern_color,
            spotlight_pos=spot_pos,
            spotlight_shape=cfg.spotlight_shape,
            spotlight_w=max(48.0, cfg.spotlight_w * scale),
            spotlight_h=max(32.0, cfg.spotlight_h * scale),
            spotlight_feather=max(6.0, cfg.spotlight_feather * scale),
            opacity_mode=cfg.opacity_mode,
            opacity_end=cfg.opacity_end,
            opacity_curve=cfg.opacity_curve,
            gradient_center=cfg.gradient_center,
            gradient_invert=cfg.gradient_invert,
        )
        op.end()
        p.drawPixmap(0, 0, overlay_pm)

        p.setPen(QPen(QColor("#334155"), 1.5))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawRoundedRect(QRectF(0.75, 0.75, w - 1.5, h - 1.5), 8, 8)
        p.end()


class HotkeyEdit(QLineEdit):
    """Ô nhập phím tắt toàn cầu — click vào rồi nhấn tổ hợp phím mong muốn."""

    def __init__(self, initial: str = "", parent: QWidget | None = None) -> None:
        super().__init__(initial, parent)
        self.setReadOnly(True)
        self.setPlaceholderText("Nhấn vào đây rồi bấm tổ hợp phím...")
        self.setCursor(Qt.CursorShape.PointingHandCursor)

    def keyPressEvent(self, event: QKeyEvent) -> None:
        key = event.key()
        if key in {Qt.Key.Key_Backspace, Qt.Key.Key_Delete} and not event.modifiers():
            self.setText("")
            return
        formatted = format_qt_key_event(int(event.modifiers().value), key, event.text())
        if formatted:
            self.setText(formatted)
            event.accept()


class MainWindow(QMainWindow):
    """Ứng dụng điều khiển chính của PrivacyShield."""

    def __init__(self) -> None:
        super().__init__()
        self._config = load_config()
        self._quitting = False
        self._loading_ui = False
        self._selected_region_id: str | None = (
            self._config.regions[0].id if self._config.regions else None
        )

        # Bộ điều khiển lõi
        self._overlay = OverlayEngine(self._config, self)
        self._overlay.region_moved.connect(self._on_region_dragged)
        self._overlay.region_opacity_changed.connect(self._on_region_opacity_scrolled)
        self._overlay.screens_changed.connect(self._populate_monitors)

        self._osd = OsdToast()
        self._osd.set_exclude_capture(self._config.exclude_ui_from_capture)

        self._hotkeys = GlobalHotkeyManager(self)
        self._hotkeys.hotkey_triggered.connect(self._on_hotkey_action)

        self._mini_bar = FloatingMiniBar()
        self._mini_bar.toggle_overlay_clicked.connect(self.toggle_overlay)
        self._mini_bar.toggle_spotlight_clicked.connect(self.toggle_spotlight)
        self._mini_bar.toggle_lock_clicked.connect(self.toggle_lock)
        self._mini_bar.open_panel_clicked.connect(self.restore_panel)
        self._mini_bar.hide_bar_clicked.connect(lambda: self._set_mini_bar_visible(False))
        self._mini_bar.opacity_changed.connect(self._on_mini_bar_opacity)
        self._mini_bar.opacity_step_requested.connect(lambda d: self.adjust_opacity(d / 100.0))
        self._mini_bar.position_changed.connect(self._on_mini_bar_moved)

        self._tray = TrayController(self)
        self._tray.toggle_overlay_requested.connect(self.toggle_overlay)
        self._tray.toggle_spotlight_requested.connect(self.toggle_spotlight)
        self._tray.toggle_lock_requested.connect(self.toggle_lock)
        self._tray.toggle_mini_bar_requested.connect(
            lambda: self._set_mini_bar_visible(not self._config.show_mini_bar)
        )
        self._tray.apply_preset_requested.connect(self.apply_preset)
        self._tray.set_opacity_requested.connect(self.set_opacity_percent)
        self._tray.open_panel_requested.connect(self.restore_panel)
        self._tray.quit_requested.connect(self.quit_app)

        # Debounce lưu config để kéo slider mượt
        self._save_timer = QTimer(self)
        self._save_timer.setSingleShot(True)
        self._save_timer.setInterval(250)
        self._save_timer.timeout.connect(lambda: save_config(self._config))

        self.setWindowTitle(f"{__app_name__} v{__version__} — Điều khiển che màn hình chống soi")
        self.setWindowIcon(build_shield_icon("off"))
        self.resize(960, 760)
        self.setMinimumSize(880, 640)
        self.setStyleSheet(DARK_THEME_QSS)

        self._build_ui()
        self._load_config_into_ui()
        self._register_hotkeys(show_dialog=False)
        self._tray.show()

        # Thiết lập vị trí Mini Bar nếu cần
        self._position_mini_bar()
        if self._config.show_mini_bar:
            self._mini_bar.show()

        # Mặc định KHÔNG tự bật lớp phủ khi mở app trừ khi người dùng bật option đó
        if self._config.auto_enable_on_start:
            self._overlay.set_enabled(True)

        self._refresh_status_ui()

    def showEvent(self, event) -> None:
        super().showEvent(event)
        set_exclude_from_capture(int(self.winId()), self._config.exclude_ui_from_capture)

    # ── UI Construction ──────────────────────────────────────────────────────

    def _build_ui(self) -> None:
        central = QWidget()
        central.setObjectName("CentralRoot")
        self.setCentralWidget(central)

        root = QVBoxLayout(central)
        root.setContentsMargins(16, 14, 16, 14)
        root.setSpacing(12)

        # 1. Header Card
        header = QWidget()
        header.setObjectName("HeaderCard")
        hl = QHBoxLayout(header)
        hl.setContentsMargins(18, 14, 18, 14)
        hl.setSpacing(14)

        title_col = QVBoxLayout()
        title_col.setSpacing(3)
        title_row = QHBoxLayout()
        title_row.setSpacing(10)
        app_title = QLabel(f"🛡 {__app_name__}")
        app_title.setObjectName("AppTitle")
        self._status_badge = QLabel("● ĐANG TẮT")
        self._status_badge.setObjectName("StatusBadgeOff")
        title_row.addWidget(app_title)
        title_row.addWidget(self._status_badge)
        title_row.addStretch()
        sub = QLabel(
            "Bảng điều khiển riêng — mở app không tự che màn hình. Nhấn nút hoặc phím tắt để kích hoạt."
        )
        sub.setObjectName("AppSubtitle")
        sub.setWordWrap(True)
        title_col.addLayout(title_row)
        title_col.addWidget(sub)
        hl.addLayout(title_col, 1)

        self._power_btn = QPushButton("BẬT LỚP PHỦ")
        self._power_btn.setObjectName("PowerBtnOff")
        self._power_btn.setMinimumWidth(165)
        self._power_btn.clicked.connect(self.toggle_overlay)
        hl.addWidget(self._power_btn)

        root.addWidget(header)

        # 2. Preset Strip
        preset_row = QHBoxLayout()
        preset_row.setSpacing(8)
        lbl_p = QLabel("Preset nhanh:")
        lbl_p.setObjectName("MutedHint")
        preset_row.addWidget(lbl_p)
        for key, info in PRESETS.items():
            btn = QPushButton(info["label"])
            btn.setObjectName("PresetChip")
            btn.setToolTip(info["desc"])
            btn.clicked.connect(lambda _checked=False, k=key: self.apply_preset(k))
            preset_row.addWidget(btn)
        preset_row.addStretch()
        root.addLayout(preset_row)

        # 3. Tabs
        tabs = QTabWidget()
        tabs.addTab(self._build_tab_overlay(), "Lớp phủ && Màn hình")
        tabs.addTab(self._build_tab_camera(), "Chống camera && Spotlight")
        tabs.addTab(self._build_tab_regions(), "Vùng tùy chỉnh")
        tabs.addTab(self._build_tab_system(), "Phím tắt && Hệ thống")
        root.addWidget(tabs, 1)

        # 4. Bottom Footer Status
        foot = QHBoxLayout()
        self._foot_hotkeys = QLabel("")
        self._foot_hotkeys.setObjectName("MutedHint")
        foot.addWidget(self._foot_hotkeys, 1)

        btn_bar = QPushButton("Hiện/Ẩn thanh nổi")
        btn_bar.clicked.connect(lambda: self._set_mini_bar_visible(not self._config.show_mini_bar))
        foot.addWidget(btn_bar)

        btn_tray = QPushButton("Thu xuống khay")
        btn_tray.clicked.connect(self.hide)
        foot.addWidget(btn_tray)
        root.addLayout(foot)

    def _wrap_scroll(self, content: QWidget) -> QScrollArea:
        sa = QScrollArea()
        sa.setWidgetResizable(True)
        sa.setWidget(content)
        return sa

    def _build_tab_overlay(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(12)

        # Mode & Monitor
        grp_mode = QGroupBox("Chế độ hiển thị && Màn hình mục tiêu")
        form_m = QFormLayout(grp_mode)
        form_m.setSpacing(10)

        self._cmb_mode = QComboBox()
        self._cmb_mode.addItem("Phủ toàn màn hình (kèm Spotlight nếu bật)", "fullscreen")
        self._cmb_mode.addItem("Chỉ che các vùng tùy chỉnh (kéo & thay đổi kích thước)", "region")
        self._cmb_mode.addItem("Che toàn bộ TRỪ khung sáng cố định (invert mask)", "invert_region")
        self._cmb_mode.currentIndexChanged.connect(self._on_overlay_controls_changed)
        form_m.addRow("Chế độ che:", self._cmb_mode)

        self._cmb_monitor = QComboBox()
        self._populate_monitors()
        self._cmb_monitor.currentIndexChanged.connect(self._on_overlay_controls_changed)
        form_m.addRow("Áp dụng cho:", self._cmb_monitor)
        layout.addWidget(grp_mode)

        # Opacity, Gradient, Gamma, Vignette, Color
        grp_look = QGroupBox("Độ đậm nhạt, Chuyển sắc (Gradient) && Tông màu")
        grid = QGridLayout(grp_look)
        grid.setSpacing(9)

        grid.addWidget(QLabel("Kiểu phủ đậm nhạt:"), 0, 0)
        self._cmb_op_mode = QComboBox()
        for k, v in OPACITY_MODES.items():
            self._cmb_op_mode.addItem(v, k)
        self._cmb_op_mode.currentIndexChanged.connect(self._on_overlay_controls_changed)
        grid.addWidget(self._cmb_op_mode, 0, 1, 1, 2)

        self._lbl_op_start_title = QLabel("Độ đậm chính:")
        grid.addWidget(self._lbl_op_start_title, 1, 0)
        op_wrap = QWidget()
        op_wl = QHBoxLayout(op_wrap)
        op_wl.setContentsMargins(0, 0, 0, 0)
        op_wl.setSpacing(6)
        btn_op_dec = QPushButton("−")
        btn_op_dec.setFixedSize(28, 28)
        btn_op_dec.setStyleSheet("padding: 0; font-size: 15px; font-weight: 700;")
        btn_op_dec.setToolTip("Giảm độ đậm theo bước đã chọn")
        btn_op_dec.clicked.connect(lambda: self.adjust_opacity(-self._config.opacity_step / 100.0))
        self._sld_opacity = QSlider(Qt.Orientation.Horizontal)
        self._sld_opacity.setRange(0, 100)
        self._sld_opacity.valueChanged.connect(self._on_overlay_controls_changed)
        btn_op_inc = QPushButton("+")
        btn_op_inc.setFixedSize(28, 28)
        btn_op_inc.setStyleSheet("padding: 0; font-size: 15px; font-weight: 700;")
        btn_op_inc.setToolTip("Tăng độ đậm theo bước đã chọn")
        btn_op_inc.clicked.connect(lambda: self.adjust_opacity(+self._config.opacity_step / 100.0))
        op_wl.addWidget(btn_op_dec)
        op_wl.addWidget(self._sld_opacity, 1)
        op_wl.addWidget(btn_op_inc)
        self._lbl_opacity = QLabel("65%")
        self._lbl_opacity.setObjectName("ValuePill")
        self._lbl_opacity.setAlignment(Qt.AlignmentFlag.AlignCenter)
        grid.addWidget(op_wrap, 1, 1)
        grid.addWidget(self._lbl_opacity, 1, 2)

        # Quick opacity level chips
        grid.addWidget(QLabel("Mức độ nhanh:"), 2, 0)
        qc_wrap = QWidget()
        qc_l = QHBoxLayout(qc_wrap)
        qc_l.setContentsMargins(0, 0, 0, 0)
        qc_l.setSpacing(6)
        for pct in QUICK_OPACITY_LEVELS:
            cb = QPushButton(f"{pct}%")
            cb.setObjectName("OpacityChip")
            cb.clicked.connect(lambda _c=False, p=pct: self.set_opacity_percent(p))
            qc_l.addWidget(cb)
        qc_l.addStretch()
        lbl_step = QLabel("Bước:")
        lbl_step.setObjectName("MutedHint")
        qc_l.addWidget(lbl_step)
        self._cmb_op_step = QComboBox()
        for st in (1, 2, 5, 10):
            self._cmb_op_step.addItem(f"±{st}%", st)
        self._cmb_op_step.setFixedWidth(74)
        self._cmb_op_step.currentIndexChanged.connect(self._on_overlay_controls_changed)
        qc_l.addWidget(self._cmb_op_step)
        grid.addWidget(qc_wrap, 2, 1, 1, 2)

        # Gradient secondary endpoint + curve + center
        self._lbl_op_end_title = QLabel("Độ đậm cuối / rìa:")
        grid.addWidget(self._lbl_op_end_title, 3, 0)
        self._sld_op_end = QSlider(Qt.Orientation.Horizontal)
        self._sld_op_end.setRange(0, 100)
        self._lbl_op_end = QLabel("88%")
        self._lbl_op_end.setObjectName("ValuePill")
        self._lbl_op_end.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._sld_op_end.valueChanged.connect(self._on_overlay_controls_changed)
        grid.addWidget(self._sld_op_end, 3, 1)
        grid.addWidget(self._lbl_op_end, 3, 2)

        grid.addWidget(QLabel("Đường cong (Gamma):"), 4, 0)
        self._sld_op_curve = QSlider(Qt.Orientation.Horizontal)
        self._sld_op_curve.setRange(40, 300)  # 0.40 .. 3.00
        self._lbl_op_curve = QLabel("1.00")
        self._lbl_op_curve.setObjectName("ValuePill")
        self._lbl_op_curve.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._sld_op_curve.valueChanged.connect(self._on_overlay_controls_changed)
        grid.addWidget(self._sld_op_curve, 4, 1)
        grid.addWidget(self._lbl_op_curve, 4, 2)

        grid.addWidget(QLabel("Vị trí chuyển sắc:"), 5, 0)
        ctr_wrap = QWidget()
        ctr_l = QHBoxLayout(ctr_wrap)
        ctr_l.setContentsMargins(0, 0, 0, 0)
        ctr_l.setSpacing(10)
        self._sld_grad_center = QSlider(Qt.Orientation.Horizontal)
        self._sld_grad_center.setRange(15, 85)
        self._sld_grad_center.valueChanged.connect(self._on_overlay_controls_changed)
        self._chk_grad_invert = QCheckBox("Đảo chiều")
        self._chk_grad_invert.stateChanged.connect(self._on_overlay_controls_changed)
        ctr_l.addWidget(self._sld_grad_center, 1)
        ctr_l.addWidget(self._chk_grad_invert)
        self._lbl_grad_center = QLabel("50%")
        self._lbl_grad_center.setObjectName("ValuePill")
        self._lbl_grad_center.setAlignment(Qt.AlignmentFlag.AlignCenter)
        grid.addWidget(ctr_wrap, 5, 1)
        grid.addWidget(self._lbl_grad_center, 5, 2)

        grid.addWidget(QLabel("Xem nhanh phân bố:"), 6, 0)
        self._ramp_preview = OpacityRampPreviewWidget()
        grid.addWidget(self._ramp_preview, 6, 1, 1, 2)

        grid.addWidget(QLabel("Làm tối 4 góc (Vignette):"), 7, 0)
        self._sld_vignette = QSlider(Qt.Orientation.Horizontal)
        self._sld_vignette.setRange(0, 90)
        self._lbl_vignette = QLabel("35%")
        self._lbl_vignette.setObjectName("ValuePill")
        self._lbl_vignette.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._sld_vignette.valueChanged.connect(self._on_overlay_controls_changed)
        grid.addWidget(self._sld_vignette, 7, 1)
        grid.addWidget(self._lbl_vignette, 7, 2)

        grid.addWidget(QLabel("Tông màu phủ:"), 8, 0)
        swatch_wrap = QWidget()
        sw_l = QHBoxLayout(swatch_wrap)
        sw_l.setContentsMargins(0, 0, 0, 0)
        sw_l.setSpacing(6)
        self._tint_preview = QLabel("   ")
        self._tint_preview.setFixedSize(28, 24)
        self._tint_preview.setStyleSheet("border: 1px solid #64748b; border-radius: 5px; background: #000000;")
        sw_l.addWidget(self._tint_preview)
        for name, hex_c in TINT_SWATCHES:
            b = QPushButton()
            b.setFixedSize(26, 24)
            b.setToolTip(f"{name} ({hex_c})")
            b.setStyleSheet(
                f"background-color: {hex_c}; border: 1px solid #64748b; border-radius: 5px; padding: 0;"
            )
            b.clicked.connect(lambda _c=False, hx=hex_c: self._set_tint_color(hx))
            sw_l.addWidget(b)
        btn_pick_tint = QPushButton("Chọn màu…")
        btn_pick_tint.clicked.connect(self._pick_tint_color)
        sw_l.addWidget(btn_pick_tint)
        sw_l.addStretch()
        grid.addWidget(swatch_wrap, 8, 1, 1, 2)

        layout.addWidget(grp_look)

        # Interaction / Lock
        grp_act = QGroupBox("Thao tác chuột && Tiện ích nhanh")
        act_l = QHBoxLayout(grp_act)
        act_l.setSpacing(12)

        self._chk_lock = QCheckBox("Khóa xuyên chuột (click-through) — thao tác bình thường bên dưới")
        self._chk_lock.stateChanged.connect(self._on_lock_checkbox_changed)
        act_l.addWidget(self._chk_lock, 1)

        self._btn_toggle_lock = QPushButton("Mở khóa kéo/chỉnh vùng")
        self._btn_toggle_lock.clicked.connect(self.toggle_lock)
        act_l.addWidget(self._btn_toggle_lock)
        layout.addWidget(grp_act)

        banner = QFrame()
        banner.setObjectName("InfoBanner")
        bl = QHBoxLayout(banner)
        bl.setContentsMargins(12, 10, 12, 10)
        bl.setSpacing(12)
        tip = QLabel(
            "💡 Gợi ý thực tế: Hạ độ sáng vật lý màn hình (10–25%), bật Dark Mode và dùng "
            "tông Đen tuyền (#000000) độ đậm 75%–88% (gợi ý 82%) + Vignette 50%–65% (gợi ý 58%) "
            "thay vì #55575c 65%. Lớp phủ chỉ giảm độ lộ — muốn chắn góc xiên chắc chắn nên kết hợp miếng dán vật lý."
        )
        tip.setWordWrap(True)
        tip.setStyleSheet("color: #bae6fd; font-size: 12px;")
        bl.addWidget(tip, 1)

        btn_apply_tip = QPushButton("Áp dụng gợi ý")
        btn_apply_tip.setObjectName("PrimaryBtn")
        btn_apply_tip.setToolTip(
            "Áp dụng nhanh: Đen tuyền #000000 • Độ đậm 82% (75–88%) • Vignette 58% (50–65%) • Moiré đen mảnh"
        )
        btn_apply_tip.clicked.connect(self.apply_recommended_stealth)
        bl.addWidget(btn_apply_tip)
        layout.addWidget(banner)

        layout.addStretch()
        return self._wrap_scroll(page)

    def _build_tab_camera(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(10)

        # Live Preview
        grp_prev = QGroupBox("Xem trước trực tiếp (Live Preview)")
        pv_l = QVBoxLayout(grp_prev)
        self._preview = PrivacyPreviewWidget()
        pv_l.addWidget(self._preview)
        layout.addWidget(grp_prev)

        # Patterns
        grp_pat = QGroupBox("Họa tiết chống camera (Moiré / Lưới / Hạt nhiễu)")
        pg = QGridLayout(grp_pat)
        pg.setSpacing(10)

        pg.addWidget(QLabel("Loại họa tiết:"), 0, 0)
        self._cmb_pattern = QComboBox()
        for key, label in PATTERN_LABELS.items():
            self._cmb_pattern.addItem(label, key)
        self._cmb_pattern.currentIndexChanged.connect(self._on_camera_controls_changed)
        pg.addWidget(self._cmb_pattern, 0, 1, 1, 2)

        pg.addWidget(QLabel("Cường độ họa tiết:"), 1, 0)
        self._sld_pat_op = QSlider(Qt.Orientation.Horizontal)
        self._sld_pat_op.setRange(0, 95)
        self._lbl_pat_op = QLabel("28%")
        self._lbl_pat_op.setObjectName("ValuePill")
        self._lbl_pat_op.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._sld_pat_op.valueChanged.connect(self._on_camera_controls_changed)
        pg.addWidget(self._sld_pat_op, 1, 1)
        pg.addWidget(self._lbl_pat_op, 1, 2)

        pg.addWidget(QLabel("Khoảng cách lưới (px):"), 2, 0)
        self._sld_pat_sp = QSlider(Qt.Orientation.Horizontal)
        self._sld_pat_sp.setRange(2, 16)
        self._lbl_pat_sp = QLabel("4 px")
        self._lbl_pat_sp.setObjectName("ValuePill")
        self._lbl_pat_sp.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._sld_pat_sp.valueChanged.connect(self._on_camera_controls_changed)
        pg.addWidget(self._sld_pat_sp, 2, 1)
        pg.addWidget(self._lbl_pat_sp, 2, 2)

        pg.addWidget(QLabel("Màu họa tiết:"), 3, 0)
        pc_wrap = QWidget()
        pc_l = QHBoxLayout(pc_wrap)
        pc_l.setContentsMargins(0, 0, 0, 0)
        self._pat_color_preview = QLabel("  ")
        self._pat_color_preview.setFixedSize(26, 22)
        self._pat_color_preview.setStyleSheet("border: 1px solid #64748b; border-radius: 4px; background: #1a1a1a;")
        pc_l.addWidget(self._pat_color_preview)
        for lbl_c, hx in [("Đen", "#050505"), ("Xám đậm", "#262626"), ("Xám sáng", "#9ca3af"), ("Trắng mờ", "#e5e7eb"), ("Xanh lá", "#0f3d2e")]:
            b = QPushButton(lbl_c)
            b.clicked.connect(lambda _c=False, col=hx: self._set_pattern_color(col))
            pc_l.addWidget(b)
        btn_pat_col = QPushButton("Tùy chọn…")
        btn_pat_col.clicked.connect(self._pick_pattern_color)
        pc_l.addWidget(btn_pat_col)
        pc_l.addStretch()
        pg.addWidget(pc_wrap, 3, 1, 1, 2)

        layout.addWidget(grp_pat)

        # Spotlight
        grp_sp = QGroupBox("Khe sáng / Spotlight theo chuột (chỉ dùng ở chế độ toàn màn hình)")
        sg = QGridLayout(grp_sp)
        sg.setSpacing(10)

        self._chk_spotlight = QCheckBox("Bật Spotlight đi theo con trỏ chuột (60 FPS)")
        self._chk_spotlight.stateChanged.connect(self._on_camera_controls_changed)
        sg.addWidget(self._chk_spotlight, 0, 0, 1, 3)

        sg.addWidget(QLabel("Hình dạng vùng sáng:"), 1, 0)
        self._cmb_spot_shape = QComboBox()
        for k, v in SPOTLIGHT_SHAPES.items():
            self._cmb_spot_shape.addItem(v, k)
        self._cmb_spot_shape.currentIndexChanged.connect(self._on_camera_controls_changed)
        sg.addWidget(self._cmb_spot_shape, 1, 1, 1, 2)

        sg.addWidget(QLabel("Chiều rộng / Đường kính:"), 2, 0)
        self._sld_spot_w = QSlider(Qt.Orientation.Horizontal)
        self._sld_spot_w.setRange(100, 1400)
        self._lbl_spot_w = QLabel("480 px")
        self._lbl_spot_w.setObjectName("ValuePill")
        self._lbl_spot_w.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._sld_spot_w.valueChanged.connect(self._on_camera_controls_changed)
        sg.addWidget(self._sld_spot_w, 2, 1)
        sg.addWidget(self._lbl_spot_w, 2, 2)

        sg.addWidget(QLabel("Chiều cao khe sáng:"), 3, 0)
        self._sld_spot_h = QSlider(Qt.Orientation.Horizontal)
        self._sld_spot_h.setRange(60, 900)
        self._lbl_spot_h = QLabel("220 px")
        self._lbl_spot_h.setObjectName("ValuePill")
        self._lbl_spot_h.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._sld_spot_h.valueChanged.connect(self._on_camera_controls_changed)
        sg.addWidget(self._sld_spot_h, 3, 1)
        sg.addWidget(self._lbl_spot_h, 3, 2)

        sg.addWidget(QLabel("Độ mềm viền (Feather):"), 4, 0)
        self._sld_spot_f = QSlider(Qt.Orientation.Horizontal)
        self._sld_spot_f.setRange(0, 100)
        self._lbl_spot_f = QLabel("36 px")
        self._lbl_spot_f.setObjectName("ValuePill")
        self._lbl_spot_f.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._sld_spot_f.valueChanged.connect(self._on_camera_controls_changed)
        sg.addWidget(self._sld_spot_f, 4, 1)
        sg.addWidget(self._lbl_spot_f, 4, 2)

        layout.addWidget(grp_sp)
        layout.addStretch()
        return self._wrap_scroll(page)

    def _build_tab_regions(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(12)

        info = QLabel(
            "Dùng cho chế độ 'Chỉ che các vùng tùy chỉnh' hoặc 'Che toàn bộ TRỪ khung sáng cố định'. "
            "Khi mở khóa chuột, bạn có thể kéo thả & resize trực tiếp trên màn hình."
        )
        info.setWordWrap(True)
        info.setObjectName("MutedHint")
        layout.addWidget(info)

        top = QHBoxLayout()
        top.setSpacing(12)

        left_col = QVBoxLayout()
        self._region_list = QListWidget()
        self._region_list.currentRowChanged.connect(self._on_region_selected)
        left_col.addWidget(self._region_list, 1)

        btn_row = QHBoxLayout()
        btn_add = QPushButton("+ Thêm vùng")
        btn_add.setObjectName("PrimaryBtn")
        btn_add.clicked.connect(self._add_region)
        btn_del = QPushButton("Xóa")
        btn_del.setObjectName("DangerBtn")
        btn_del.clicked.connect(self._delete_region)
        btn_edit_screen = QPushButton("Chỉnh trên màn hình")
        btn_edit_screen.clicked.connect(self._start_region_editing_on_screen)
        btn_row.addWidget(btn_add)
        btn_row.addWidget(btn_del)
        btn_row.addWidget(btn_edit_screen)
        left_col.addLayout(btn_row)
        top.addLayout(left_col, 1)

        grp_det = QGroupBox("Thông số vùng đang chọn")
        form = QFormLayout(grp_det)
        form.setSpacing(9)

        self._edt_reg_name = QLineEdit()
        self._edt_reg_name.textEdited.connect(self._on_region_field_changed)
        form.addRow("Tên vùng:", self._edt_reg_name)

        self._chk_reg_enabled = QCheckBox("Bật vùng này")
        self._chk_reg_enabled.stateChanged.connect(self._on_region_field_changed)
        form.addRow("", self._chk_reg_enabled)

        self._spn_reg_x = QSpinBox()
        self._spn_reg_x.setRange(-4000, 8000)
        self._spn_reg_y = QSpinBox()
        self._spn_reg_y.setRange(-4000, 8000)
        self._spn_reg_w = QSpinBox()
        self._spn_reg_w.setRange(60, 8000)
        self._spn_reg_h = QSpinBox()
        self._spn_reg_h.setRange(60, 6000)
        for sp in (self._spn_reg_x, self._spn_reg_y, self._spn_reg_w, self._spn_reg_h):
            sp.valueChanged.connect(self._on_region_field_changed)
        pos_row = QHBoxLayout()
        pos_row.addWidget(QLabel("X:"))
        pos_row.addWidget(self._spn_reg_x)
        pos_row.addWidget(QLabel("Y:"))
        pos_row.addWidget(self._spn_reg_y)
        form.addRow("Vị trí:", pos_row)

        sz_row = QHBoxLayout()
        sz_row.addWidget(QLabel("R:"))
        sz_row.addWidget(self._spn_reg_w)
        sz_row.addWidget(QLabel("C:"))
        sz_row.addWidget(self._spn_reg_h)
        form.addRow("Kích thước:", sz_row)

        self._chk_reg_custom_op = QCheckBox("Dùng độ đậm riêng cho vùng này")
        self._chk_reg_custom_op.stateChanged.connect(self._on_region_field_changed)
        form.addRow("", self._chk_reg_custom_op)

        op_row = QHBoxLayout()
        self._sld_reg_op = QSlider(Qt.Orientation.Horizontal)
        self._sld_reg_op.setRange(0, 100)
        self._lbl_reg_op = QLabel("65%")
        self._lbl_reg_op.setObjectName("ValuePill")
        self._sld_reg_op.valueChanged.connect(self._on_region_field_changed)
        op_row.addWidget(self._sld_reg_op, 1)
        op_row.addWidget(self._lbl_reg_op)
        form.addRow("Độ đậm riêng:", op_row)

        top.addWidget(grp_det, 1)
        layout.addLayout(top, 1)

        # Bắt vùng theo cửa sổ ứng dụng đang mở
        grp_win = QGroupBox("Lấy nhanh khung hình theo cửa sổ đang mở")
        wl = QHBoxLayout(grp_win)
        self._cmb_windows = QComboBox()
        wl.addWidget(self._cmb_windows, 1)
        btn_refresh_w = QPushButton("Làm mới danh sách")
        btn_refresh_w.clicked.connect(self._refresh_window_list)
        btn_snap_w = QPushButton("Áp dụng vào vùng đang chọn")
        btn_snap_w.setObjectName("PrimaryBtn")
        btn_snap_w.clicked.connect(self._snap_region_to_window)
        wl.addWidget(btn_refresh_w)
        wl.addWidget(btn_snap_w)
        layout.addWidget(grp_win)
        self._refresh_window_list()

        return self._wrap_scroll(page)

    def _build_tab_system(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(12)

        grp_hk = QGroupBox("Phím tắt toàn cầu (hoạt động cả khi đang dùng app khác hoặc đã khóa chuột)")
        form_hk = QFormLayout(grp_hk)
        form_hk.setSpacing(9)

        self._hk_toggle = HotkeyEdit()
        self._hk_lock = HotkeyEdit()
        self._hk_spot = HotkeyEdit()
        self._hk_up = HotkeyEdit()
        self._hk_down = HotkeyEdit()

        form_hk.addRow("Bật / Tắt lớp phủ:", self._hk_toggle)
        form_hk.addRow("Khóa / Mở xuyên chuột:", self._hk_lock)
        form_hk.addRow("Bật / Tắt Spotlight:", self._hk_spot)
        form_hk.addRow("Tăng độ đậm (theo bước):", self._hk_up)
        form_hk.addRow("Giảm độ đậm (theo bước):", self._hk_down)

        hk_btns = QHBoxLayout()
        btn_apply_hk = QPushButton("Áp dụng phím tắt")
        btn_apply_hk.setObjectName("PrimaryBtn")
        btn_apply_hk.clicked.connect(self._apply_hotkeys_from_ui)
        btn_reset_hk = QPushButton("Khôi phục phím mặc định")
        btn_reset_hk.clicked.connect(self._reset_hotkeys_default)
        hk_btns.addWidget(btn_apply_hk)
        hk_btns.addWidget(btn_reset_hk)
        hk_btns.addStretch()
        form_hk.addRow("", hk_btns)

        self._lbl_hk_status = QLabel("Click vào ô và nhấn tổ hợp phím mới (vd: Ctrl+Alt+B, F9). Backspace để xóa.")
        self._lbl_hk_status.setObjectName("MutedHint")
        self._lbl_hk_status.setWordWrap(True)
        form_hk.addRow("", self._lbl_hk_status)
        layout.addWidget(grp_hk)

        grp_sys = QGroupBox("Hành vi ứng dụng && Bảo mật giao diện")
        sl = QVBoxLayout(grp_sys)
        sl.setSpacing(9)

        self._chk_auto_on = QCheckBox("Tự bật lớp phủ ngay khi khởi động app (mặc định TẮT)")
        self._chk_start_tray = QCheckBox("Khởi động ẩn xuống khay hệ thống (System Tray)")
        self._chk_close_tray = QCheckBox("Thu gọn xuống khay hệ thống khi bấm nút X (không thoát hẳn)")
        self._chk_show_bar = QCheckBox("Hiển thị thanh điều khiển nổi nhỏ gọn (Floating Mini Bar)")
        self._chk_fade = QCheckBox("Chuyển mượt (Fade) khi bật / tắt lớp phủ để đỡ chói mắt")
        self._chk_osd = QCheckBox("Hiện thông báo nhỏ (OSD) thoáng qua khi dùng phím tắt")
        self._chk_exclude_ui = QCheckBox(
            "Ẩn cửa sổ điều khiển, Mini Bar & OSD khỏi ảnh chụp / chia sẻ màn hình (WDA_EXCLUDEFROMCAPTURE)"
        )
        for cb in (
            self._chk_auto_on,
            self._chk_start_tray,
            self._chk_close_tray,
            self._chk_show_bar,
            self._chk_fade,
            self._chk_osd,
            self._chk_exclude_ui,
        ):
            cb.stateChanged.connect(self._on_system_controls_changed)
            sl.addWidget(cb)

        note = QLabel(
            "Lưu ý: Tuỳ chọn WDA_EXCLUDEFROMCAPTURE chỉ áp dụng cho bảng điều khiển và thanh nổi Mini Bar "
            "(để không bị lộ công cụ khi share/chụp màn hình). Lớp phủ che tối vẫn hiển thị bình thường."
        )
        note.setWordWrap(True)
        note.setObjectName("MutedHint")
        sl.addWidget(note)
        layout.addWidget(grp_sys)

        btm = QHBoxLayout()
        btn_reset_all = QPushButton("Khôi phục toàn bộ mặc định")
        btn_reset_all.setObjectName("DangerBtn")
        btn_reset_all.clicked.connect(self._reset_all_defaults)
        btm.addWidget(btn_reset_all)
        btm.addStretch()
        btn_quit = QPushButton("Thoát hẳn PrivacyShield")
        btn_quit.clicked.connect(self.quit_app)
        btm.addWidget(btn_quit)
        layout.addLayout(btm)

        layout.addStretch()
        return self._wrap_scroll(page)

    # ── Load / Sync UI ───────────────────────────────────────────────────────

    def _populate_monitors(self) -> None:
        self._cmb_monitor.blockSignals(True)
        self._cmb_monitor.clear()
        self._cmb_monitor.addItem("Tất cả màn hình (đa màn hình)", "all")
        self._cmb_monitor.addItem("Chỉ màn hình chính", "primary")
        for idx, scr in enumerate(QGuiApplication.screens()):
            g = scr.geometry()
            self._cmb_monitor.addItem(
                f"Màn hình {idx + 1}: {scr.name()} ({g.width()}×{g.height()})",
                f"monitor_{idx}",
            )
        self._cmb_monitor.blockSignals(False)

    def _select_combo_data(self, combo: QComboBox, value: str) -> None:
        idx = combo.findData(value)
        combo.setCurrentIndex(idx if idx >= 0 else 0)

    def _load_config_into_ui(self) -> None:
        self._loading_ui = True
        cfg = self._config

        self._select_combo_data(self._cmb_mode, cfg.overlay_mode)
        self._select_combo_data(self._cmb_monitor, cfg.target_monitor)
        self._select_combo_data(self._cmb_op_mode, cfg.opacity_mode)
        self._select_combo_data(self._cmb_op_step, cfg.opacity_step)
        self._sld_opacity.setValue(int(round(cfg.opacity * 100)))
        self._lbl_opacity.setText(f"{int(round(cfg.opacity * 100))}%")
        self._sld_op_end.setValue(int(round(cfg.opacity_end * 100)))
        self._lbl_op_end.setText(f"{int(round(cfg.opacity_end * 100))}%")
        self._sld_op_curve.setValue(int(round(cfg.opacity_curve * 100)))
        self._lbl_op_curve.setText(f"{cfg.opacity_curve:.2f}")
        self._sld_grad_center.setValue(int(round(cfg.gradient_center * 100)))
        self._lbl_grad_center.setText(f"{int(round(cfg.gradient_center * 100))}%")
        self._chk_grad_invert.setChecked(cfg.gradient_invert)
        self._update_density_control_states()
        self._sld_vignette.setValue(int(round(cfg.vignette_strength * 100)))
        self._lbl_vignette.setText(f"{int(round(cfg.vignette_strength * 100))}%")
        self._tint_preview.setStyleSheet(
            f"border: 1px solid #64748b; border-radius: 5px; background: {cfg.tint_color};"
        )
        self._chk_lock.setChecked(cfg.click_through)

        self._select_combo_data(self._cmb_pattern, cfg.pattern_type)
        self._sld_pat_op.setValue(int(round(cfg.pattern_opacity * 100)))
        self._lbl_pat_op.setText(f"{int(round(cfg.pattern_opacity * 100))}%")
        self._sld_pat_sp.setValue(cfg.pattern_spacing)
        self._lbl_pat_sp.setText(f"{cfg.pattern_spacing} px")
        self._pat_color_preview.setStyleSheet(
            f"border: 1px solid #64748b; border-radius: 4px; background: {cfg.pattern_color};"
        )

        self._chk_spotlight.setChecked(cfg.spotlight_enabled)
        self._select_combo_data(self._cmb_spot_shape, cfg.spotlight_shape)
        self._sld_spot_w.setValue(cfg.spotlight_w)
        self._lbl_spot_w.setText(f"{cfg.spotlight_w} px")
        self._sld_spot_h.setValue(cfg.spotlight_h)
        self._lbl_spot_h.setText(f"{cfg.spotlight_h} px")
        self._sld_spot_f.setValue(cfg.spotlight_feather)
        self._lbl_spot_f.setText(f"{cfg.spotlight_feather} px")
        self._update_spotlight_slider_states()

        self._reload_region_list()

        self._hk_toggle.setText(cfg.hotkey_toggle_overlay)
        self._hk_lock.setText(cfg.hotkey_toggle_lock)
        self._hk_spot.setText(cfg.hotkey_toggle_spotlight)
        self._hk_up.setText(cfg.hotkey_opacity_up)
        self._hk_down.setText(cfg.hotkey_opacity_down)

        self._chk_auto_on.setChecked(cfg.auto_enable_on_start)
        self._chk_start_tray.setChecked(cfg.start_minimized_to_tray)
        self._chk_close_tray.setChecked(cfg.minimize_to_tray_on_close)
        self._chk_show_bar.setChecked(cfg.show_mini_bar)
        self._chk_fade.setChecked(cfg.fade_transition)
        self._chk_osd.setChecked(cfg.show_osd_toast)
        self._chk_exclude_ui.setChecked(cfg.exclude_ui_from_capture)

        self._ramp_preview.set_config(cfg)
        self._preview.set_config(cfg)
        self._loading_ui = False
        self._update_footer_hotkeys()

    def _update_density_control_states(self) -> None:
        mode = str(self._cmb_op_mode.currentData() or "solid")
        is_grad = mode != "solid"
        self._sld_op_end.setEnabled(is_grad)
        self._sld_op_curve.setEnabled(is_grad)
        self._sld_grad_center.setEnabled(is_grad)
        self._chk_grad_invert.setEnabled(is_grad)
        if mode == "solid":
            self._lbl_op_start_title.setText("Độ đậm lớp phủ:")
            self._lbl_op_end_title.setText("Độ đậm cuối / rìa:")
        elif mode == "vertical_grad":
            self._lbl_op_start_title.setText("Độ đậm phía trên:")
            self._lbl_op_end_title.setText("Độ đậm phía dưới:")
        elif mode == "horizontal_grad":
            self._lbl_op_start_title.setText("Độ đậm bên trái:")
            self._lbl_op_end_title.setText("Độ đậm bên phải:")
        elif mode == "edge_to_center":
            self._lbl_op_start_title.setText("Độ đậm ở giữa:")
            self._lbl_op_end_title.setText("Độ đậm ở rìa:")
        else:
            self._lbl_op_start_title.setText("Độ đậm ở rìa:")
            self._lbl_op_end_title.setText("Độ đậm ở giữa:")

    def _update_spotlight_slider_states(self) -> None:
        shape = self._cmb_spot_shape.currentData()
        self._sld_spot_w.setEnabled(shape != "slit")
        self._sld_spot_h.setEnabled(shape not in {"circle", "vertical_slit"})

    def _update_footer_hotkeys(self) -> None:
        c = self._config
        self._foot_hotkeys.setText(
            f"Phím tắt: Bật/Tắt {c.hotkey_toggle_overlay or '—'}  •  "
            f"Khóa {c.hotkey_toggle_lock or '—'}  •  "
            f"Spotlight {c.hotkey_toggle_spotlight or '—'}  •  "
            f"Độ đậm {c.hotkey_opacity_up or '—'} / {c.hotkey_opacity_down or '—'}"
        )

    def _refresh_status_ui(self) -> None:
        ov = self._overlay.enabled
        locked = self._config.click_through
        pct = int(round(self._config.opacity * 100))

        if ov and not locked and self._config.overlay_mode in {"region", "invert_region"}:
            self._status_badge.setText("● ĐANG CHỈNH VÙNG")
            self._status_badge.setObjectName("StatusBadgeLocked")
            icon_state = "locked"
        elif ov:
            self._status_badge.setText(f"● ĐANG CHE ({pct}%)")
            self._status_badge.setObjectName("StatusBadgeOn")
            icon_state = "on"
        else:
            self._status_badge.setText("● ĐANG TẮT")
            self._status_badge.setObjectName("StatusBadgeOff")
            icon_state = "off"
        # Refresh style selector khi đổi objectName
        self._status_badge.style().unpolish(self._status_badge)
        self._status_badge.style().polish(self._status_badge)

        if ov:
            self._power_btn.setText("TẮT LỚP PHỦ")
            self._power_btn.setObjectName("PowerBtnOn")
        else:
            self._power_btn.setText("BẬT LỚP PHỦ")
            self._power_btn.setObjectName("PowerBtnOff")
        self._power_btn.style().unpolish(self._power_btn)
        self._power_btn.style().polish(self._power_btn)

        self._btn_toggle_lock.setText("Mở khóa kéo/chỉnh vùng" if locked else "Khóa xuyên chuột lại")
        self.setWindowIcon(build_shield_icon(icon_state))

        self._mini_bar.update_state(
            ov, pct, self._config.spotlight_enabled, locked, step=self._config.opacity_step
        )
        self._tray.update_state(ov, self._config.spotlight_enabled, locked, self._config.show_mini_bar)
        self._ramp_preview.set_config(self._config)
        self._preview.set_config(self._config)

    def _show_osd(self, text: str) -> None:
        if self._config.show_osd_toast:
            self._osd.show_message(text)

    def _schedule_save(self) -> None:
        self._save_timer.start()

    # ── Actions ──────────────────────────────────────────────────────────────

    def toggle_overlay(self) -> None:
        enabled = self._overlay.toggle()
        self._refresh_status_ui()
        self._show_osd("🛡 Lớp phủ: ĐANG BẬT" if enabled else "○ Lớp phủ: ĐÃ TẮT")

    def toggle_spotlight(self) -> None:
        self._config.spotlight_enabled = not self._config.spotlight_enabled
        self._loading_ui = True
        self._chk_spotlight.setChecked(self._config.spotlight_enabled)
        self._loading_ui = False
        self._overlay.sync(self._config)
        self._schedule_save()
        self._refresh_status_ui()
        self._show_osd("◎ Spotlight: BẬT" if self._config.spotlight_enabled else "◎ Spotlight: TẮT")

    def toggle_lock(self) -> None:
        self._config.click_through = not self._config.click_through
        self._loading_ui = True
        self._chk_lock.setChecked(self._config.click_through)
        self._loading_ui = False
        self._overlay.sync(self._config)
        self._schedule_save()
        self._refresh_status_ui()
        self._show_osd("🔒 Đã khóa xuyên chuột" if self._config.click_through else "🔓 Đã mở khóa chỉnh vùng")

    def set_opacity_percent(self, pct: int, notify_osd: bool = True) -> None:
        pct = max(0, min(100, int(pct)))
        self._config.opacity = pct / 100.0
        self._loading_ui = True
        self._sld_opacity.setValue(pct)
        self._lbl_opacity.setText(f"{pct}%")
        self._loading_ui = False
        self._overlay.sync(self._config)
        self._schedule_save()
        self._refresh_status_ui()
        if notify_osd:
            self._show_osd(f"Độ đậm lớp phủ: {pct}%")

    def adjust_opacity(self, delta: float) -> None:
        new_val = max(0.0, min(1.0, self._config.opacity + delta))
        self.set_opacity_percent(int(round(new_val * 100)), notify_osd=True)

    def apply_preset(self, key: str) -> None:
        info = PRESETS.get(key)
        if not info:
            return
        vals = info["values"]
        for field_name, val in vals.items():
            setattr(self._config, field_name, val)
        self._load_config_into_ui()
        self._overlay.sync(self._config)
        self._schedule_save()
        self._refresh_status_ui()
        self._tray.notify(__app_name__, f"Đã áp dụng preset: {info['label']}", 1800)

    def apply_recommended_stealth(self) -> None:
        """Áp dụng cấu hình gợi ý: Đen tuyền #000000 (82%) + Vignette 58% + moiré đen mảnh."""
        for field_name, val in RECOMMENDED_STEALTH.items():
            setattr(self._config, field_name, val)
        self._load_config_into_ui()
        self._overlay.sync(self._config)
        save_config(self._config)
        self._refresh_status_ui()
        self._show_osd("Đã áp dụng gợi ý: #000000 • 82% • Vignette 58%")
        self._tray.notify(
            __app_name__,
            "Đã áp dụng gợi ý: Đen tuyền #000000 • 82% • Vignette 58%",
            2000,
        )

    def _set_mini_bar_visible(self, visible: bool) -> None:
        self._config.show_mini_bar = visible
        self._loading_ui = True
        self._chk_show_bar.setChecked(visible)
        self._loading_ui = False
        if visible:
            self._position_mini_bar()
            self._mini_bar.set_exclude_capture(self._config.exclude_ui_from_capture)
            self._mini_bar.show()
            self._mini_bar.raise_()
        else:
            self._mini_bar.hide()
        self._schedule_save()
        self._refresh_status_ui()

    def _position_mini_bar(self) -> None:
        if self._config.mini_bar_x >= 0 and self._config.mini_bar_y >= 0:
            self._mini_bar.move(self._config.mini_bar_x, self._config.mini_bar_y)
            return
        scr = QGuiApplication.primaryScreen()
        if scr:
            g = scr.availableGeometry()
            x = g.right() - self._mini_bar.sizeHint().width() - 24
            y = g.bottom() - self._mini_bar.sizeHint().height() - 24
            self._mini_bar.move(x, y)

    def _on_mini_bar_moved(self, x: int, y: int) -> None:
        self._config.mini_bar_x = x
        self._config.mini_bar_y = y
        self._schedule_save()

    def _on_mini_bar_opacity(self, pct: int) -> None:
        self.set_opacity_percent(pct, notify_osd=False)

    def restore_panel(self) -> None:
        self.showNormal()
        self.raise_()
        self.activateWindow()

    # ── Control Handlers ─────────────────────────────────────────────────────

    def _on_overlay_controls_changed(self) -> None:
        if self._loading_ui:
            return
        self._config.overlay_mode = str(self._cmb_mode.currentData())
        self._config.target_monitor = str(self._cmb_monitor.currentData())
        self._config.opacity_mode = str(self._cmb_op_mode.currentData())
        self._config.opacity_step = int(self._cmb_op_step.currentData() or 5)

        op_pct = self._sld_opacity.value()
        end_pct = self._sld_op_end.value()
        curve_val = self._sld_op_curve.value() / 100.0
        ctr_pct = self._sld_grad_center.value()
        vig_pct = self._sld_vignette.value()

        self._config.opacity = op_pct / 100.0
        self._config.opacity_end = end_pct / 100.0
        self._config.opacity_curve = curve_val
        self._config.gradient_center = ctr_pct / 100.0
        self._config.gradient_invert = self._chk_grad_invert.isChecked()
        self._config.vignette_strength = vig_pct / 100.0

        self._lbl_opacity.setText(f"{op_pct}%")
        self._lbl_op_end.setText(f"{end_pct}%")
        self._lbl_op_curve.setText(f"{curve_val:.2f}")
        self._lbl_grad_center.setText(f"{ctr_pct}%")
        self._lbl_vignette.setText(f"{vig_pct}%")
        self._update_density_control_states()

        self._overlay.sync(self._config)
        self._schedule_save()
        self._refresh_status_ui()

    def _on_lock_checkbox_changed(self) -> None:
        if self._loading_ui:
            return
        self._config.click_through = self._chk_lock.isChecked()
        self._overlay.sync(self._config)
        self._schedule_save()
        self._refresh_status_ui()

    def _set_tint_color(self, hex_color: str) -> None:
        self._config.tint_color = hex_color.lower()
        self._tint_preview.setStyleSheet(
            f"border: 1px solid #64748b; border-radius: 5px; background: {self._config.tint_color};"
        )
        self._overlay.sync(self._config)
        self._schedule_save()
        self._refresh_status_ui()

    def _pick_tint_color(self) -> None:
        col = QColorDialog.getColor(QColor(self._config.tint_color), self, "Chọn tông màu lớp phủ")
        if col.isValid():
            self._set_tint_color(col.name())

    def _on_camera_controls_changed(self) -> None:
        if self._loading_ui:
            return
        self._config.pattern_type = str(self._cmb_pattern.currentData())
        pat_op = self._sld_pat_op.value()
        pat_sp = self._sld_pat_sp.value()
        self._config.pattern_opacity = pat_op / 100.0
        self._config.pattern_spacing = pat_sp
        self._lbl_pat_op.setText(f"{pat_op}%")
        self._lbl_pat_sp.setText(f"{pat_sp} px")

        self._config.spotlight_enabled = self._chk_spotlight.isChecked()
        self._config.spotlight_shape = str(self._cmb_spot_shape.currentData())
        self._config.spotlight_w = self._sld_spot_w.value()
        self._config.spotlight_h = self._sld_spot_h.value()
        self._config.spotlight_feather = self._sld_spot_f.value()
        self._lbl_spot_w.setText(f"{self._config.spotlight_w} px")
        self._lbl_spot_h.setText(f"{self._config.spotlight_h} px")
        self._lbl_spot_f.setText(f"{self._config.spotlight_feather} px")
        self._update_spotlight_slider_states()

        self._overlay.sync(self._config)
        self._schedule_save()
        self._refresh_status_ui()

    def _set_pattern_color(self, hex_color: str) -> None:
        self._config.pattern_color = hex_color.lower()
        self._pat_color_preview.setStyleSheet(
            f"border: 1px solid #64748b; border-radius: 4px; background: {self._config.pattern_color};"
        )
        self._overlay.sync(self._config)
        self._schedule_save()
        self._refresh_status_ui()

    def _pick_pattern_color(self) -> None:
        col = QColorDialog.getColor(QColor(self._config.pattern_color), self, "Chọn màu họa tiết chống camera")
        if col.isValid():
            self._set_pattern_color(col.name())

    # ── Regions Management ───────────────────────────────────────────────────

    def _reload_region_list(self) -> None:
        self._region_list.blockSignals(True)
        self._region_list.clear()
        sel_row = 0
        for idx, r in enumerate(self._config.regions):
            status = "✓" if r.enabled else "○"
            item = QListWidgetItem(f"{status}  {r.name}  ({r.w}×{r.h} @ {r.x},{r.y})")
            item.setData(Qt.ItemDataRole.UserRole, r.id)
            self._region_list.addItem(item)
            if r.id == self._selected_region_id:
                sel_row = idx
        self._region_list.blockSignals(False)
        if self._config.regions:
            self._region_list.setCurrentRow(sel_row)
            self._populate_region_fields(self._config.regions[sel_row])

    def _current_region(self) -> RegionConfig | None:
        for r in self._config.regions:
            if r.id == self._selected_region_id:
                return r
        return None

    def _populate_region_fields(self, r: RegionConfig | None) -> None:
        prev_loading = self._loading_ui
        self._loading_ui = True
        if r is None:
            self._edt_reg_name.setText("")
            self._loading_ui = prev_loading
            return
        self._edt_reg_name.setText(r.name)
        self._chk_reg_enabled.setChecked(r.enabled)
        self._spn_reg_x.setValue(r.x)
        self._spn_reg_y.setValue(r.y)
        self._spn_reg_w.setValue(r.w)
        self._spn_reg_h.setValue(r.h)
        has_custom = r.opacity is not None
        self._chk_reg_custom_op.setChecked(has_custom)
        op_pct = int(round((r.opacity if has_custom else self._config.opacity) * 100))
        self._sld_reg_op.setValue(op_pct)
        self._sld_reg_op.setEnabled(has_custom)
        self._lbl_reg_op.setText(f"{op_pct}%")
        self._loading_ui = prev_loading

    def _on_region_selected(self, row: int) -> None:
        item = self._region_list.item(row)
        if item is None:
            return
        self._selected_region_id = str(item.data(Qt.ItemDataRole.UserRole))
        self._populate_region_fields(self._current_region())

    def _on_region_field_changed(self) -> None:
        if self._loading_ui:
            return
        r = self._current_region()
        if r is None:
            return
        r.name = self._edt_reg_name.text().strip() or "Vùng"
        r.enabled = self._chk_reg_enabled.isChecked()
        r.x = self._spn_reg_x.value()
        r.y = self._spn_reg_y.value()
        r.w = self._spn_reg_w.value()
        r.h = self._spn_reg_h.value()
        if self._chk_reg_custom_op.isChecked():
            r.opacity = self._sld_reg_op.value() / 100.0
            self._sld_reg_op.setEnabled(True)
        else:
            r.opacity = None
            self._sld_reg_op.setEnabled(False)
        self._lbl_reg_op.setText(f"{self._sld_reg_op.value()}%")
        # Cập nhật text trong list không mất focus
        row = self._region_list.currentRow()
        if row >= 0:
            status = "✓" if r.enabled else "○"
            self._region_list.item(row).setText(f"{status}  {r.name}  ({r.w}×{r.h} @ {r.x},{r.y})")
        self._overlay.sync(self._config)
        self._schedule_save()

    def _on_region_dragged(self, rid: str, x: int, y: int, w: int, h: int) -> None:
        for idx, r in enumerate(self._config.regions):
            if r.id == rid:
                r.x, r.y, r.w, r.h = x, y, w, h
                item = self._region_list.item(idx)
                if item:
                    status = "✓" if r.enabled else "○"
                    item.setText(f"{status}  {r.name}  ({r.w}×{r.h} @ {r.x},{r.y})")
                if rid == self._selected_region_id:
                    self._populate_region_fields(r)
                break
        self._schedule_save()

    def _on_region_opacity_scrolled(self, rid: str, new_op: float) -> None:
        for r in self._config.regions:
            if r.id == rid:
                r.opacity = new_op
                if rid == self._selected_region_id:
                    self._populate_region_fields(r)
                self._show_osd(f"{r.name}: đậm {int(round(new_op * 100))}%")
                break
        self._schedule_save()

    def _add_region(self) -> None:
        idx = len(self._config.regions) + 1
        new_r = RegionConfig(
            id=f"reg_{uuid.uuid4().hex[:6]}",
            name=f"Vùng {idx}",
            x=180 + (idx % 5) * 40,
            y=120 + (idx % 5) * 40,
            w=520,
            h=340,
        )
        self._config.regions.append(new_r)
        self._selected_region_id = new_r.id
        self._reload_region_list()
        self._overlay.sync(self._config)
        self._schedule_save()

    def _delete_region(self) -> None:
        if len(self._config.regions) <= 1:
            QMessageBox.information(self, __app_name__, "Cần giữ lại ít nhất 1 vùng cấu hình.")
            return
        self._config.regions = [r for r in self._config.regions if r.id != self._selected_region_id]
        self._selected_region_id = self._config.regions[0].id
        self._reload_region_list()
        self._overlay.sync(self._config)
        self._schedule_save()

    def _start_region_editing_on_screen(self) -> None:
        if self._config.overlay_mode == "fullscreen":
            self._config.overlay_mode = "region"
            self._select_combo_data(self._cmb_mode, "region")
        self._config.click_through = False
        self._loading_ui = True
        self._chk_lock.setChecked(False)
        self._loading_ui = False
        self._overlay.set_enabled(True)
        self._overlay.raise_editors()
        self._schedule_save()
        self._refresh_status_ui()

    def _refresh_window_list(self) -> None:
        self._cmb_windows.clear()
        windows = list_visible_windows(exclude_pid=os.getpid())
        for w in windows:
            short = w.title if len(w.title) <= 58 else w.title[:55] + "…"
            self._cmb_windows.addItem(f"{short}  [{w.w}×{w.h}]", (w.x, w.y, w.w, w.h, w.title))
        if not windows:
            self._cmb_windows.addItem("(Không tìm thấy cửa sổ nào)", None)

    def _snap_region_to_window(self) -> None:
        data = self._cmb_windows.currentData()
        r = self._current_region()
        if not data or r is None:
            return
        x, y, w, h, title = data
        r.x, r.y, r.w, r.h = x, y, max(60, w), max(60, h)
        r.name = title[:24]
        self._reload_region_list()
        self._overlay.sync(self._config)
        self._schedule_save()

    # ── Hotkeys & System ─────────────────────────────────────────────────────

    def _register_hotkeys(self, show_dialog: bool = False) -> None:
        bindings = {
            "toggle_overlay": self._config.hotkey_toggle_overlay,
            "toggle_lock": self._config.hotkey_toggle_lock,
            "toggle_spotlight": self._config.hotkey_toggle_spotlight,
            "opacity_up": self._config.hotkey_opacity_up,
            "opacity_down": self._config.hotkey_opacity_down,
        }
        errors = self._hotkeys.register_all(bindings)
        self._update_footer_hotkeys()
        if errors:
            msg = " • ".join(errors.values())
            self._lbl_hk_status.setText(f"⚠ {msg}")
            self._lbl_hk_status.setStyleSheet("color: #fbbf24; font-size: 12px;")
            # Nếu phím bật/tắt đang bị chiếm dụng (thường do 1 bản PrivacyShield cũ còn chạy ở khay)
            if "toggle_overlay" in errors:
                err_txt = errors["toggle_overlay"]
                if "ứng dụng khác" in err_txt:
                    self._foot_hotkeys.setText(
                        f"⚠ {self._config.hotkey_toggle_overlay} đang bị bản cũ giữ — thoát bản kia ở khay hệ thống."
                    )
                else:
                    self._foot_hotkeys.setText(f"⚠ {err_txt}")
                self._foot_hotkeys.setStyleSheet("color: #fbbf24; font-size: 12px;")
            if show_dialog:
                QMessageBox.warning(self, "Xung đột phím tắt", "\n".join(errors.values()))
        else:
            self._lbl_hk_status.setText("✓ Đã đăng ký toàn bộ phím tắt toàn cầu thành công.")
            self._lbl_hk_status.setStyleSheet("color: #5eead4; font-size: 12px;")
            self._foot_hotkeys.setStyleSheet("")
            self._foot_hotkeys.setObjectName("MutedHint")
            self._foot_hotkeys.style().unpolish(self._foot_hotkeys)
            self._foot_hotkeys.style().polish(self._foot_hotkeys)

    def _apply_hotkeys_from_ui(self) -> None:
        self._config.hotkey_toggle_overlay = self._hk_toggle.text().strip()
        self._config.hotkey_toggle_lock = self._hk_lock.text().strip()
        self._config.hotkey_toggle_spotlight = self._hk_spot.text().strip()
        self._config.hotkey_opacity_up = self._hk_up.text().strip()
        self._config.hotkey_opacity_down = self._hk_down.text().strip()
        self._register_hotkeys(show_dialog=True)
        save_config(self._config)

    def _reset_hotkeys_default(self) -> None:
        d = AppConfig()
        self._hk_toggle.setText(d.hotkey_toggle_overlay)
        self._hk_lock.setText(d.hotkey_toggle_lock)
        self._hk_spot.setText(d.hotkey_toggle_spotlight)
        self._hk_up.setText(d.hotkey_opacity_up)
        self._hk_down.setText(d.hotkey_opacity_down)
        self._apply_hotkeys_from_ui()

    def _on_hotkey_action(self, action: str) -> None:
        if action == "toggle_overlay":
            self.toggle_overlay()
        elif action == "toggle_lock":
            self.toggle_lock()
        elif action == "toggle_spotlight":
            self.toggle_spotlight()
        elif action == "opacity_up":
            self.adjust_opacity(+self._config.opacity_step / 100.0)
        elif action == "opacity_down":
            self.adjust_opacity(-self._config.opacity_step / 100.0)

    def _on_system_controls_changed(self) -> None:
        if self._loading_ui:
            return
        self._config.auto_enable_on_start = self._chk_auto_on.isChecked()
        self._config.start_minimized_to_tray = self._chk_start_tray.isChecked()
        self._config.minimize_to_tray_on_close = self._chk_close_tray.isChecked()
        self._config.fade_transition = self._chk_fade.isChecked()
        self._config.show_osd_toast = self._chk_osd.isChecked()
        show_bar = self._chk_show_bar.isChecked()
        if show_bar != self._config.show_mini_bar:
            self._set_mini_bar_visible(show_bar)
        self._config.exclude_ui_from_capture = self._chk_exclude_ui.isChecked()
        set_exclude_from_capture(int(self.winId()), self._config.exclude_ui_from_capture)
        self._mini_bar.set_exclude_capture(self._config.exclude_ui_from_capture)
        self._osd.set_exclude_capture(self._config.exclude_ui_from_capture)
        self._schedule_save()

    def _reset_all_defaults(self) -> None:
        ans = QMessageBox.question(
            self,
            __app_name__,
            "Khôi phục toàn bộ cấu hình về mặc định ban đầu?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if ans != QMessageBox.StandardButton.Yes:
            return
        self._config = AppConfig()
        self._selected_region_id = self._config.regions[0].id
        self._load_config_into_ui()
        self._register_hotkeys(show_dialog=False)
        self._overlay.sync(self._config)
        save_config(self._config)
        self._refresh_status_ui()

    # ── Lifecycle ────────────────────────────────────────────────────────────

    def closeEvent(self, event) -> None:
        if not self._quitting and self._config.minimize_to_tray_on_close:
            event.ignore()
            self.hide()
            self._tray.notify(
                __app_name__,
                f"Đã thu gọn xuống khay hệ thống. Nhấn {self._config.hotkey_toggle_overlay} để bật/tắt nhanh.",
                2000,
            )
            return
        self._cleanup()
        event.accept()

    def quit_app(self) -> None:
        self._quitting = True
        self._cleanup()
        QApplication.quit()

    def _cleanup(self) -> None:
        save_config(self._config)
        self._hotkeys.cleanup()
        self._overlay.shutdown()
        self._osd.shutdown()
        self._mini_bar.hide()
        self._mini_bar.close()
        self._tray.hide()
