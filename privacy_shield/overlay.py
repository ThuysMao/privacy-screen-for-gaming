"""Engine quản lý lớp phủ đa màn hình tối ưu dirty-rect, Spotlight 60 FPS, gradient và fade."""

from __future__ import annotations

from PyQt6.QtCore import QObject, QPoint, QRect, QRectF, Qt, QTimer, pyqtSignal
from PyQt6.QtGui import (
    QColor,
    QCursor,
    QGuiApplication,
    QPaintEvent,
    QPainter,
    QPen,
    QPixmap,
    QScreen,
    QWheelEvent,
)
from PyQt6.QtWidgets import QWidget

from .config import AppConfig, RegionConfig
from .patterns import (
    paint_base_privacy_layer,
    punch_spotlight_cutout,
    spotlight_dirty_rect,
)
from .win_utils import set_click_through, set_tool_window

HANDLE_SIZE = 12
MIN_REGION_SIZE = 60


class _FullscreenOverlayWindow(QWidget):
    """Lớp phủ không viền cho 1 màn hình với bộ nhớ đệm nền tĩnh + dirty-rect Spotlight."""

    def __init__(self, screen: QScreen, config: AppConfig) -> None:
        super().__init__(None)
        self._screen = screen
        self._config = config
        self._cursor_local: tuple[float, float] | None = None
        self._base_buffer: QPixmap | None = None
        self._display_buffer: QPixmap | None = None
        self._base_dirty = True
        self._last_spot_rect = QRect()
        self._click_through = True
        self._base_sig: tuple | None = None

        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool
            | Qt.WindowType.NoDropShadowWindowHint
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating, True)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.setGeometry(screen.geometry())

    def showEvent(self, event) -> None:
        super().showEvent(event)
        hwnd = int(self.winId())
        set_tool_window(hwnd)
        set_click_through(hwnd, self._click_through)

    def _compute_base_signature(self, cfg: AppConfig, w: int, h: int) -> tuple:
        geo = self.geometry()
        clear_sig: tuple = ()
        if cfg.overlay_mode == "invert_region":
            clear_sig = tuple(
                (r.x - geo.x(), r.y - geo.y(), r.w, r.h)
                for r in cfg.regions
                if r.enabled
            )
        return (
            w,
            h,
            cfg.overlay_mode,
            round(cfg.opacity, 4),
            cfg.opacity_mode,
            round(cfg.opacity_end, 4),
            round(cfg.opacity_curve, 3),
            round(cfg.gradient_center, 3),
            cfg.gradient_invert,
            cfg.tint_color,
            round(cfg.vignette_strength, 4),
            cfg.pattern_type,
            round(cfg.pattern_opacity, 4),
            cfg.pattern_spacing,
            cfg.pattern_color,
            clear_sig,
        )

    def apply_config(self, config: AppConfig) -> None:
        self._config = config
        geo = self._screen.geometry()
        if self.geometry() != geo:
            self.setGeometry(geo)
            self._base_dirty = True

        sig = self._compute_base_signature(config, max(1, self.width()), max(1, self.height()))
        if sig != self._base_sig:
            self._base_sig = sig
            self._base_dirty = True
            self._ensure_buffers()
            self.update()
        elif config.spotlight_enabled:
            self._refresh_spotlight_region(self._cursor_local, force=True)
        elif not self._last_spot_rect.isEmpty():
            self._refresh_spotlight_region(None, force=True)

    def set_click_through_mode(self, enabled: bool) -> None:
        self._click_through = enabled
        if self.isVisible():
            set_click_through(int(self.winId()), enabled)

    def update_cursor(self, global_pos: QPoint) -> None:
        if not self._config.spotlight_enabled:
            if self._cursor_local is not None or not self._last_spot_rect.isEmpty():
                self._cursor_local = None
                self._refresh_spotlight_region(None, force=True)
            return

        geo = self.geometry()
        lx = float(global_pos.x() - geo.x())
        ly = float(global_pos.y() - geo.y())
        new_pos = (lx, ly)
        if new_pos == self._cursor_local:
            return

        bounds = QRect(0, 0, max(1, self.width()), max(1, self.height()))
        new_rect = spotlight_dirty_rect(
            bounds,
            lx,
            ly,
            self._config.spotlight_shape,
            self._config.spotlight_w,
            self._config.spotlight_h,
            self._config.spotlight_feather,
        )

        # Nếu chuột ở màn hình khác và màn hình này không còn spotlight -> bỏ qua repaint!
        if new_rect.isEmpty() and self._last_spot_rect.isEmpty():
            self._cursor_local = new_pos
            return

        self._cursor_local = new_pos
        self._refresh_spotlight_region(new_pos, precomputed_rect=new_rect)

    def _ensure_buffers(self) -> None:
        w = max(1, self.width())
        h = max(1, self.height())
        if self._base_buffer is None or self._base_buffer.width() != w or self._base_buffer.height() != h:
            self._base_buffer = QPixmap(w, h)
            self._display_buffer = QPixmap(w, h)
            self._base_dirty = True

        if not self._base_dirty:
            return

        cfg = self._config
        self._base_buffer.fill(Qt.GlobalColor.transparent)
        clear_rects: list[QRectF] | None = None
        if cfg.overlay_mode == "invert_region":
            geo = self.geometry()
            clear_rects = [
                QRectF(r.x - geo.x(), r.y - geo.y(), r.w, r.h)
                for r in cfg.regions
                if r.enabled
            ]

        bp = QPainter(self._base_buffer)
        paint_base_privacy_layer(
            bp,
            QRectF(0, 0, w, h),
            opacity=cfg.opacity,
            tint_color=cfg.tint_color,
            vignette_strength=cfg.vignette_strength,
            pattern_type=cfg.pattern_type,
            pattern_opacity=cfg.pattern_opacity,
            pattern_spacing=cfg.pattern_spacing,
            pattern_color=cfg.pattern_color,
            opacity_mode=cfg.opacity_mode,
            opacity_end=cfg.opacity_end,
            opacity_curve=cfg.opacity_curve,
            gradient_center=cfg.gradient_center,
            gradient_invert=cfg.gradient_invert,
            clear_rects=clear_rects,
        )
        bp.end()

        # Sao chép toàn bộ base sang display và khoét spotlight nếu đang bật
        self._display_buffer.fill(Qt.GlobalColor.transparent)
        dp = QPainter(self._display_buffer)
        dp.drawPixmap(0, 0, self._base_buffer)
        self._last_spot_rect = QRect()
        if cfg.spotlight_enabled:
            if self._cursor_local is None:
                gp = QCursor.pos()
                geo = self.geometry()
                self._cursor_local = (float(gp.x() - geo.x()), float(gp.y() - geo.y()))
            bounds = QRect(0, 0, w, h)
            spot_rect = spotlight_dirty_rect(
                bounds,
                self._cursor_local[0],
                self._cursor_local[1],
                cfg.spotlight_shape,
                cfg.spotlight_w,
                cfg.spotlight_h,
                cfg.spotlight_feather,
            )
            if not spot_rect.isEmpty():
                punch_spotlight_cutout(
                    dp,
                    QRectF(0, 0, w, h),
                    self._cursor_local[0],
                    self._cursor_local[1],
                    cfg.spotlight_shape,
                    cfg.spotlight_w,
                    cfg.spotlight_h,
                    cfg.spotlight_feather,
                )
                self._last_spot_rect = spot_rect
        dp.end()
        self._base_dirty = False

    def _refresh_spotlight_region(
        self,
        spot_pos: tuple[float, float] | None,
        precomputed_rect: QRect | None = None,
        force: bool = False,
    ) -> None:
        if self._base_dirty or self._base_buffer is None or self._display_buffer is None:
            self._ensure_buffers()
            self.update()
            return

        w, h = self.width(), self.height()
        bounds = QRect(0, 0, max(1, w), max(1, h))
        cfg = self._config
        if spot_pos is not None:
            new_rect = precomputed_rect or spotlight_dirty_rect(
                bounds,
                spot_pos[0],
                spot_pos[1],
                cfg.spotlight_shape,
                cfg.spotlight_w,
                cfg.spotlight_h,
                cfg.spotlight_feather,
            )
        else:
            new_rect = QRect()

        dirty = self._last_spot_rect.united(new_rect).intersected(bounds)
        if dirty.isEmpty() and not force:
            return
        if dirty.isEmpty():
            return

        # Chỉ sao chép lại và khoét lại đúng vùng dirty rect!
        dp = QPainter(self._display_buffer)
        dp.setClipRect(dirty)
        dp.setCompositionMode(QPainter.CompositionMode.CompositionMode_Source)
        dp.drawPixmap(dirty.topLeft(), self._base_buffer, dirty)
        dp.setCompositionMode(QPainter.CompositionMode.CompositionMode_SourceOver)
        if spot_pos is not None and not new_rect.isEmpty():
            punch_spotlight_cutout(
                dp,
                QRectF(0, 0, w, h),
                spot_pos[0],
                spot_pos[1],
                cfg.spotlight_shape,
                cfg.spotlight_w,
                cfg.spotlight_h,
                cfg.spotlight_feather,
            )
        dp.end()

        self._last_spot_rect = new_rect
        self.update(dirty)

    def paintEvent(self, event: QPaintEvent) -> None:
        if self._base_dirty or self._display_buffer is None:
            self._ensure_buffers()
        if self._display_buffer is None:
            return
        dirty = event.rect()
        painter = QPainter(self)
        painter.drawPixmap(dirty.topLeft(), self._display_buffer, dirty)
        painter.end()


class _RegionWindow(QWidget):
    """Cửa sổ vùng che tùy chỉnh — kéo/resize 8 hướng + lăn chuột chỉnh độ đậm khi mở khóa."""

    geometry_changed = pyqtSignal(str, int, int, int, int)
    opacity_scrolled = pyqtSignal(str, float)

    def __init__(
        self,
        region: RegionConfig,
        config: AppConfig,
        editor_only: bool = False,
    ) -> None:
        super().__init__(None)
        self._region = region
        self._config = config
        self._editor_only = editor_only
        self._locked = config.click_through
        self._buffer: QPixmap | None = None
        self._dirty = True
        self._drag_mode: str | None = None
        self._drag_start_global = QPoint()
        self._start_geo = QRect()

        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool
            | Qt.WindowType.NoDropShadowWindowHint
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating, True)
        self.setMouseTracking(True)
        self.setGeometry(region.x, region.y, region.w, region.h)

    def showEvent(self, event) -> None:
        super().showEvent(event)
        hwnd = int(self.winId())
        set_tool_window(hwnd)
        set_click_through(hwnd, self._locked and not self._editor_only)

    def apply_state(
        self,
        region: RegionConfig,
        config: AppConfig,
        editor_only: bool,
        locked: bool,
    ) -> None:
        self._region = region
        self._config = config
        self._editor_only = editor_only
        self._locked = locked
        target = QRect(region.x, region.y, region.w, region.h)
        if self._drag_mode is None and self.geometry() != target:
            self.setGeometry(target)
        if self.isVisible():
            set_click_through(int(self.winId()), locked and not editor_only)
        self._dirty = True
        self.update()

    def _hit_test(self, pos: QPoint) -> str:
        x, y = pos.x(), pos.y()
        w, h = self.width(), self.height()
        m = HANDLE_SIZE
        left, right = x <= m, x >= w - m
        top, bottom = y <= m, y >= h - m
        if top and left:
            return "tl"
        if top and right:
            return "tr"
        if bottom and left:
            return "bl"
        if bottom and right:
            return "br"
        if top:
            return "t"
        if bottom:
            return "b"
        if left:
            return "l"
        if right:
            return "r"
        return "move"

    def _cursor_for_mode(self, mode: str) -> Qt.CursorShape:
        if mode in {"tl", "br"}:
            return Qt.CursorShape.SizeFDiagCursor
        if mode in {"tr", "bl"}:
            return Qt.CursorShape.SizeBDiagCursor
        if mode in {"l", "r"}:
            return Qt.CursorShape.SizeHorCursor
        if mode in {"t", "b"}:
            return Qt.CursorShape.SizeVerCursor
        return Qt.CursorShape.SizeAllCursor

    def wheelEvent(self, event: QWheelEvent) -> None:
        if self._locked or self._editor_only:
            return
        step = self._config.opacity_step / 100.0
        delta = step if event.angleDelta().y() > 0 else -step
        cur = self._region.opacity if self._region.opacity is not None else self._config.opacity
        new_op = round(max(0.0, min(1.0, cur + delta)), 2)
        self._region.opacity = new_op
        self._dirty = True
        self.update()
        self.opacity_scrolled.emit(self._region.id, new_op)
        event.accept()

    def mousePressEvent(self, event) -> None:
        if self._locked and not self._editor_only:
            return
        if event.button() == Qt.MouseButton.LeftButton:
            self._drag_mode = self._hit_test(event.position().toPoint())
            self._drag_start_global = event.globalPosition().toPoint()
            self._start_geo = self.geometry()
            event.accept()

    def mouseMoveEvent(self, event) -> None:
        if self._locked and not self._editor_only:
            return
        if self._drag_mode is None:
            self.setCursor(self._cursor_for_mode(self._hit_test(event.position().toPoint())))
            return

        delta = event.globalPosition().toPoint() - self._drag_start_global
        g = QRect(self._start_geo)
        mode = self._drag_mode

        if mode == "move":
            g.moveTopLeft(self._start_geo.topLeft() + delta)
        else:
            if "l" in mode:
                g.setLeft(min(g.right() - MIN_REGION_SIZE + 1, self._start_geo.left() + delta.x()))
            if "r" in mode:
                g.setRight(max(g.left() + MIN_REGION_SIZE - 1, self._start_geo.right() + delta.x()))
            if "t" in mode:
                g.setTop(min(g.bottom() - MIN_REGION_SIZE + 1, self._start_geo.top() + delta.y()))
            if "b" in mode:
                g.setBottom(max(g.top() + MIN_REGION_SIZE - 1, self._start_geo.bottom() + delta.y()))

        self.setGeometry(g)
        self._dirty = True
        self.update()
        self.geometry_changed.emit(self._region.id, g.x(), g.y(), g.width(), g.height())
        event.accept()

    def mouseReleaseEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton and self._drag_mode is not None:
            self._drag_mode = None
            g = self.geometry()
            self.geometry_changed.emit(self._region.id, g.x(), g.y(), g.width(), g.height())
            event.accept()

    def paintEvent(self, _event: QPaintEvent) -> None:
        w, h = max(1, self.width()), max(1, self.height())
        cfg = self._config
        p = QPainter(self)

        if self._editor_only:
            p.fillRect(0, 0, w, h, QColor(20, 184, 166, 28))
        else:
            if self._dirty or self._buffer is None or self._buffer.width() != w or self._buffer.height() != h:
                self._buffer = QPixmap(w, h)
                self._buffer.fill(Qt.GlobalColor.transparent)
                bp = QPainter(self._buffer)
                eff_opacity = self._region.opacity if self._region.opacity is not None else cfg.opacity
                paint_base_privacy_layer(
                    bp,
                    QRectF(0, 0, w, h),
                    opacity=eff_opacity,
                    tint_color=cfg.tint_color,
                    vignette_strength=cfg.vignette_strength * 0.55,
                    pattern_type=cfg.pattern_type,
                    pattern_opacity=cfg.pattern_opacity,
                    pattern_spacing=cfg.pattern_spacing,
                    pattern_color=cfg.pattern_color,
                    opacity_mode=cfg.opacity_mode,
                    opacity_end=cfg.opacity_end,
                    opacity_curve=cfg.opacity_curve,
                    gradient_center=cfg.gradient_center,
                    gradient_invert=cfg.gradient_invert,
                )
                bp.end()
                self._dirty = False
            p.drawPixmap(0, 0, self._buffer)

        if not self._locked or self._editor_only:
            eff_pct = int(
                round((self._region.opacity if self._region.opacity is not None else cfg.opacity) * 100)
            )
            border_color = QColor("#2dd4bf") if self._editor_only else QColor("#fbbf24")
            p.setPen(QPen(border_color, 2, Qt.PenStyle.DashLine))
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawRect(1, 1, w - 2, h - 2)

            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(border_color)
            s = 8
            for hx, hy in [(0, 0), (w - s, 0), (0, h - s), (w - s, h - s)]:
                p.drawRect(hx, hy, s, s)

            tag = (
                f"{self._region.name} ({w}×{h}) • Đậm {eff_pct}% — Kéo/Resize/Cuộn chuột"
                if not self._editor_only
                else f"Khung sáng: {self._region.name} ({w}×{h}) — Kéo/Resize"
            )
            fm = p.fontMetrics()
            tw = min(w - 16, fm.horizontalAdvance(tag) + 20)
            th = 24
            tx = max(8, (w - tw) // 2)
            p.setBrush(QColor(15, 23, 42, 224))
            p.drawRoundedRect(tx, 10, tw, th, 6, 6)
            p.setPen(border_color)
            p.drawText(QRect(tx + 8, 10, tw - 16, th), Qt.AlignmentFlag.AlignCenter, tag)

        p.end()


class OverlayEngine(QObject):
    """Điều phối tất cả cửa sổ overlay theo cấu hình hiện tại (hỗ trợ fade + hotplug màn hình)."""

    region_moved = pyqtSignal(str, int, int, int, int)
    region_opacity_changed = pyqtSignal(str, float)
    screens_changed = pyqtSignal()

    def __init__(self, config: AppConfig, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._config = config
        self._enabled = False
        self._fade_val = 0.0
        self._fade_target = 0.0
        self._fullscreen_windows: dict[str, _FullscreenOverlayWindow] = {}
        self._region_windows: dict[str, _RegionWindow] = {}

        self._cursor_timer = QTimer(self)
        self._cursor_timer.setInterval(16)
        self._cursor_timer.timeout.connect(self._tick_cursor)

        self._fade_timer = QTimer(self)
        self._fade_timer.setInterval(15)
        self._fade_timer.timeout.connect(self._tick_fade)

        app = QGuiApplication.instance()
        if isinstance(app, QGuiApplication):
            app.screenAdded.connect(self._on_screens_changed)
            app.screenRemoved.connect(self._on_screens_changed)

    def _on_screens_changed(self, *_args) -> None:
        self.screens_changed.emit()
        if self._enabled:
            self.sync(self._config)

    @property
    def enabled(self) -> bool:
        return self._enabled

    def set_enabled(self, enabled: bool) -> None:
        if enabled == self._enabled:
            return
        self._enabled = enabled
        if enabled:
            self._fade_target = 1.0
            if self._config.fade_transition:
                self._fade_val = 0.05
                self.sync(self._config)
                self._apply_windows_opacity(self._fade_val)
                self._fade_timer.start()
            else:
                self._fade_val = 1.0
                self._fade_timer.stop()
                self.sync(self._config)
                self._apply_windows_opacity(1.0)
        else:
            self._fade_target = 0.0
            self._cursor_timer.stop()
            if self._config.fade_transition and (self._fullscreen_windows or self._region_windows):
                self._fade_val = min(1.0, self._fade_val if self._fade_val > 0 else 1.0)
                self._fade_timer.start()
            else:
                self._fade_val = 0.0
                self._fade_timer.stop()
                self._hide_all()

    def toggle(self) -> bool:
        self.set_enabled(not self._enabled)
        return self._enabled

    def _apply_windows_opacity(self, alpha: float) -> None:
        for win in self._fullscreen_windows.values():
            win.setWindowOpacity(alpha)
        for win in self._region_windows.values():
            win.setWindowOpacity(alpha)

    def _tick_fade(self) -> None:
        step = 0.16
        if self._fade_target > self._fade_val:
            self._fade_val = min(1.0, self._fade_val + step)
            self._apply_windows_opacity(self._fade_val)
            if self._fade_val >= 1.0:
                self._fade_timer.stop()
        else:
            self._fade_val = max(0.0, self._fade_val - step)
            self._apply_windows_opacity(self._fade_val)
            if self._fade_val <= 0.0:
                self._fade_timer.stop()
                self._hide_all()
                self._apply_windows_opacity(1.0)

    def _target_screens(self, cfg: AppConfig) -> list[QScreen]:
        screens = QGuiApplication.screens()
        if not screens:
            return []
        if cfg.target_monitor == "primary":
            primary = QGuiApplication.primaryScreen()
            return [primary] if primary is not None else [screens[0]]
        if cfg.target_monitor.startswith("monitor_"):
            try:
                idx = int(cfg.target_monitor.split("_", 1)[1])
                if 0 <= idx < len(screens):
                    return [screens[idx]]
            except ValueError:
                pass
        return screens

    def _screen_key(self, screen: QScreen, idx: int) -> str:
        geo = screen.geometry()
        return f"{screen.name()}_{idx}_{geo.x()}_{geo.y()}"

    def sync(self, config: AppConfig) -> None:
        self._config = config
        if not self._enabled:
            if not self._fade_timer.isActive():
                self._hide_all()
            self._cursor_timer.stop()
            return

        mode = config.overlay_mode
        if mode in {"fullscreen", "invert_region"}:
            screens = self._target_screens(config)
            active_keys: set[str] = set()
            for idx, scr in enumerate(screens):
                key = self._screen_key(scr, idx)
                active_keys.add(key)
                win = self._fullscreen_windows.get(key)
                if win is None:
                    win = _FullscreenOverlayWindow(scr, config)
                    win.setWindowOpacity(self._fade_val if self._fade_timer.isActive() else 1.0)
                    self._fullscreen_windows[key] = win
                win.set_click_through_mode(True)
                win.apply_config(config)
                if not win.isVisible():
                    win.show()

            for key in list(self._fullscreen_windows.keys()):
                if key not in active_keys:
                    old = self._fullscreen_windows.pop(key)
                    old.hide()
                    old.deleteLater()

            if mode == "invert_region" and not config.click_through:
                self._sync_region_windows(config, editor_only=True)
            else:
                self._clear_region_windows()

            if config.spotlight_enabled:
                self._cursor_timer.start()
                self._tick_cursor()
            else:
                self._cursor_timer.stop()
                for win in self._fullscreen_windows.values():
                    win.update_cursor(QPoint(-99999, -99999))
        else:
            self._clear_fullscreen_windows()
            self._cursor_timer.stop()
            self._sync_region_windows(config, editor_only=False)

    def _sync_region_windows(self, config: AppConfig, editor_only: bool) -> None:
        active_ids: set[str] = set()
        for region in config.regions:
            if not region.enabled:
                continue
            active_ids.add(region.id)
            win = self._region_windows.get(region.id)
            if win is None:
                win = _RegionWindow(region, config, editor_only=editor_only)
                win.setWindowOpacity(self._fade_val if self._fade_timer.isActive() else 1.0)
                win.geometry_changed.connect(self._on_region_moved)
                win.opacity_scrolled.connect(self._on_region_opacity_scrolled)
                self._region_windows[region.id] = win
            win.apply_state(region, config, editor_only=editor_only, locked=config.click_through)
            if not win.isVisible():
                win.show()
                win.raise_()

        for rid in list(self._region_windows.keys()):
            if rid not in active_ids:
                old = self._region_windows.pop(rid)
                old.hide()
                old.deleteLater()

    def _on_region_moved(self, rid: str, x: int, y: int, w: int, h: int) -> None:
        for r in self._config.regions:
            if r.id == rid:
                r.x, r.y, r.w, r.h = x, y, w, h
                break
        if self._config.overlay_mode == "invert_region":
            for win in self._fullscreen_windows.values():
                win.apply_config(self._config)
        self.region_moved.emit(rid, x, y, w, h)

    def _on_region_opacity_scrolled(self, rid: str, new_op: float) -> None:
        for r in self._config.regions:
            if r.id == rid:
                r.opacity = new_op
                break
        self.region_opacity_changed.emit(rid, new_op)

    def _tick_cursor(self) -> None:
        if not self._enabled or not self._config.spotlight_enabled:
            return
        pos = QCursor.pos()
        for win in self._fullscreen_windows.values():
            win.update_cursor(pos)

    def _clear_fullscreen_windows(self) -> None:
        for win in self._fullscreen_windows.values():
            win.hide()
            win.deleteLater()
        self._fullscreen_windows.clear()

    def _clear_region_windows(self) -> None:
        for win in self._region_windows.values():
            win.hide()
            win.deleteLater()
        self._region_windows.clear()

    def _hide_all(self) -> None:
        for win in self._fullscreen_windows.values():
            win.hide()
        for win in self._region_windows.values():
            win.hide()

    def raise_editors(self) -> None:
        for win in self._region_windows.values():
            if win.isVisible():
                win.raise_()

    def shutdown(self) -> None:
        self._fade_timer.stop()
        self._cursor_timer.stop()
        self._clear_fullscreen_windows()
        self._clear_region_windows()
