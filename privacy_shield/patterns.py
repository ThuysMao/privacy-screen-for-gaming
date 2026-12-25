"""Bộ sinh họa tiết chống camera, chuyển sắc độ đậm nhạt (gradient/gamma) và Spotlight dirty-rect."""

from __future__ import annotations

import math
import random

from PyQt6.QtCore import QPointF, QRect, QRectF, Qt
from PyQt6.QtGui import (
    QBrush,
    QColor,
    QImage,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPen,
    QPixmap,
    QRadialGradient,
)

PATTERN_LABELS: dict[str, str] = {
    "none": "Không dùng (chỉ màu phẳng)",
    "diagonal_moire": "Vân moiré chéo (khuyến nghị chống camera)",
    "micro_grid": "Lưới caro siêu mảnh (kiểu miếng dán)",
    "scanlines_h": "Đường sọc ngang mảnh",
    "scanlines_v": "Đường sọc dọc mảnh",
    "dot_matrix": "Ma trận chấm xen kẽ",
    "fine_noise": "Hạt nhiễu tĩnh nhẹ (vỡ nét camera xa)",
}

# Cache pixmap tile để tránh vẽ lại mỗi frame
_TILE_CACHE: dict[tuple[str, int, str, int], QPixmap] = {}


def get_pattern_tile(
    pattern_type: str,
    spacing: int,
    color_hex: str,
    opacity_255: int,
) -> QPixmap | None:
    """Trả về QPixmap tile lặp lại cho họa tiết chống camera."""
    if pattern_type == "none" or opacity_255 <= 0:
        return None

    spacing = max(2, min(20, int(spacing)))
    opacity_255 = max(0, min(255, int(opacity_255)))
    key = (pattern_type, spacing, color_hex.lower(), opacity_255)
    cached = _TILE_CACHE.get(key)
    if cached is not None:
        return cached

    if len(_TILE_CACHE) > 64:
        _TILE_CACHE.clear()

    color = QColor(color_hex)
    if not color.isValid():
        color = QColor("#1a1a1a")
    color.setAlpha(opacity_255)

    if pattern_type == "fine_noise":
        tile = _build_noise_tile(color, spacing)
    else:
        tile = _build_vector_tile(pattern_type, spacing, color)

    _TILE_CACHE[key] = tile
    return tile


def _build_vector_tile(pattern_type: str, spacing: int, color: QColor) -> QPixmap:
    size = max(16, spacing * 4)
    pm = QPixmap(size, size)
    pm.fill(Qt.GlobalColor.transparent)

    p = QPainter(pm)
    p.setRenderHint(QPainter.RenderHint.Antialiasing, False)
    pen = QPen(color)
    pen.setWidth(1)
    p.setPen(pen)

    if pattern_type == "scanlines_h":
        for y in range(0, size, spacing):
            p.drawLine(0, y, size, y)
    elif pattern_type == "scanlines_v":
        for x in range(0, size, spacing):
            p.drawLine(x, 0, x, size)
    elif pattern_type == "micro_grid":
        for i in range(0, size, spacing):
            p.drawLine(0, i, size, i)
            p.drawLine(i, 0, i, size)
    elif pattern_type == "diagonal_moire":
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        pen.setWidthF(1.0)
        p.setPen(pen)
        for d in range(-size, size * 2, spacing):
            p.drawLine(d, 0, d + size, size)
        soft_color = QColor(color)
        soft_color.setAlpha(int(color.alpha() * 0.72))
        pen2 = QPen(soft_color)
        pen2.setWidthF(1.0)
        p.setPen(pen2)
        for d in range(-size, size * 2, spacing):
            p.drawLine(d + size, 0, d, size)
    elif pattern_type == "dot_matrix":
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QBrush(color))
        dot_r = max(1.0, min(2.2, spacing * 0.25))
        row_idx = 0
        for y in range(0, size, spacing):
            offset = (spacing // 2) if (row_idx % 2 == 1) else 0
            for x in range(offset, size, spacing):
                p.drawEllipse(QPointF(x + 0.5, y + 0.5), dot_r, dot_r)
            row_idx += 1

    p.end()
    return pm


def _build_noise_tile(color: QColor, grain: int) -> QPixmap:
    cell = 1 if grain <= 4 else 2
    base_size = 192
    grid_w = base_size // cell
    grid_h = base_size // cell

    r, g, b, max_a = color.red(), color.green(), color.blue(), color.alpha()
    rng = random.Random(20261225 + grain * 31)
    buf = bytearray(grid_w * grid_h * 4)

    for i in range(grid_w * grid_h):
        v = rng.getrandbits(8)
        if v > 115:
            alpha = (max_a * (v - 115)) // 140
            idx = i * 4
            buf[idx] = r
            buf[idx + 1] = g
            buf[idx + 2] = b
            buf[idx + 3] = alpha

    img = QImage(bytes(buf), grid_w, grid_h, grid_w * 4, QImage.Format.Format_RGBA8888)
    pm = QPixmap.fromImage(img.copy())
    if cell > 1:
        pm = pm.scaled(
            base_size,
            base_size,
            Qt.AspectRatioMode.IgnoreAspectRatio,
            Qt.TransformationMode.FastTransformation,
        )
    return pm


def sample_opacity_curve(t: float, curve: float, center: float) -> float:
    """Tính hệ số chuyển sắc [0..1] có hỗ trợ lệch tâm và đường cong gamma mượt."""
    t = max(0.0, min(1.0, t))
    center = max(0.15, min(0.85, center))
    curve = max(0.4, min(3.0, curve))

    # Ánh xạ lệch tâm: t == center -> u == 0.5
    if t <= center:
        u = 0.5 * (t / center)
    else:
        u = 0.5 + 0.5 * ((t - center) / (1.0 - center))
    return math.pow(max(0.0, min(1.0, u)), curve)


def _fill_density_base(
    painter: QPainter,
    rect: QRectF,
    tint_color: str,
    opacity: float,
    opacity_mode: str = "solid",
    opacity_end: float = 0.88,
    opacity_curve: float = 1.0,
    gradient_center: float = 0.5,
    gradient_invert: bool = False,
) -> None:
    """Vẽ lớp nền độ đậm nhạt theo chế độ solid / linear gradient / radial gradient."""
    base = QColor(tint_color)
    if not base.isValid():
        base = QColor("#000000")

    a_start = max(0.0, min(1.0, opacity))
    a_end = max(0.0, min(1.0, opacity_end))
    if gradient_invert and opacity_mode != "solid":
        a_start, a_end = a_end, a_start

    def color_at(alpha_01: float) -> QColor:
        c = QColor(base)
        c.setAlpha(max(0, min(255, int(round(alpha_01 * 255)))))
        return c

    if opacity_mode == "solid":
        painter.fillRect(rect, color_at(a_start))
        return

    steps = 12
    if opacity_mode == "vertical_grad":
        grad = QLinearGradient(0.0, rect.top(), 0.0, rect.bottom())
        for i in range(steps + 1):
            t = i / steps
            w = sample_opacity_curve(t, opacity_curve, gradient_center)
            grad.setColorAt(t, color_at(a_start + (a_end - a_start) * w))
        painter.fillRect(rect, QBrush(grad))
    elif opacity_mode == "horizontal_grad":
        grad = QLinearGradient(rect.left(), 0.0, rect.right(), 0.0)
        for i in range(steps + 1):
            t = i / steps
            w = sample_opacity_curve(t, opacity_curve, gradient_center)
            grad.setColorAt(t, color_at(a_start + (a_end - a_start) * w))
        painter.fillRect(rect, QBrush(grad))
    elif opacity_mode in {"edge_to_center", "center_to_edge"}:
        cx, cy = rect.center().x(), rect.center().y()
        outer_r = max(1.0, math.hypot(rect.width(), rect.height()) * 0.56)
        grad = QRadialGradient(QPointF(cx, cy), outer_r)
        inner_a, outer_a = (a_start, a_end) if opacity_mode == "edge_to_center" else (a_end, a_start)
        for i in range(steps + 1):
            t = i / steps
            w = sample_opacity_curve(t, opacity_curve, gradient_center)
            grad.setColorAt(t, color_at(inner_a + (outer_a - inner_a) * w))
        painter.fillRect(rect, QBrush(grad))
    else:
        painter.fillRect(rect, color_at(a_start))


def spotlight_dirty_rect(
    bounds: QRect,
    cx: float,
    cy: float,
    shape: str,
    width: float,
    height: float,
    feather: float,
) -> QRect:
    """Tính đúng vùng hình chữ nhật nhỏ bị ảnh hưởng bởi Spotlight để repaint tối ưu."""
    pad = int(math.ceil(max(0.0, feather))) + 14
    if shape == "circle":
        r = int(math.ceil(max(30.0, width / 2.0))) + pad
        raw = QRect(int(cx) - r, int(cy) - r, r * 2, r * 2)
    elif shape == "slit":
        hh = int(math.ceil(max(20.0, height / 2.0))) + pad
        raw = QRect(bounds.left(), int(cy) - hh, bounds.width(), hh * 2)
    elif shape == "vertical_slit":
        hw = int(math.ceil(max(20.0, width / 2.0))) + pad
        raw = QRect(int(cx) - hw, bounds.top(), hw * 2, bounds.height())
    else:  # rounded_rect
        hw = int(math.ceil(max(30.0, width / 2.0))) + pad
        hh = int(math.ceil(max(25.0, height / 2.0))) + pad
        raw = QRect(int(cx) - hw, int(cy) - hh, hw * 2, hh * 2)
    return raw.intersected(bounds)


def punch_spotlight_cutout(
    painter: QPainter,
    rect: QRectF,
    cx: float,
    cy: float,
    shape: str,
    width: float,
    height: float,
    feather: float,
) -> None:
    """Khoét vùng sáng mượt (feather) khỏi layer overlay bằng CompositionMode_DestinationOut."""
    painter.save()
    painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_DestinationOut)
    painter.setPen(Qt.PenStyle.NoPen)

    f = max(0.0, float(feather))

    if shape == "circle":
        radius = max(30.0, width / 2.0)
        outer_r = radius + f
        grad = QRadialGradient(QPointF(cx, cy), outer_r)
        inner_stop = max(0.0, min(0.99, (radius - f * 0.15) / outer_r)) if outer_r > 0 else 0.0
        grad.setColorAt(0.0, QColor(0, 0, 0, 255))
        grad.setColorAt(inner_stop, QColor(0, 0, 0, 255))
        grad.setColorAt(1.0, QColor(0, 0, 0, 0))
        painter.setBrush(QBrush(grad))
        painter.drawEllipse(QPointF(cx, cy), outer_r, outer_r)

    elif shape == "slit":
        half_h = max(20.0, height / 2.0)
        top = cy - half_h - f
        bottom = cy + half_h + f
        total_h = max(1.0, bottom - top)
        grad = QLinearGradient(0.0, top, 0.0, bottom)
        if f <= 1:
            grad.setColorAt(0.0, QColor(0, 0, 0, 255))
            grad.setColorAt(1.0, QColor(0, 0, 0, 255))
        else:
            s1 = max(0.0, min(0.49, f / total_h))
            grad.setColorAt(0.0, QColor(0, 0, 0, 0))
            grad.setColorAt(s1, QColor(0, 0, 0, 255))
            grad.setColorAt(1.0 - s1, QColor(0, 0, 0, 255))
            grad.setColorAt(1.0, QColor(0, 0, 0, 0))
        painter.setBrush(QBrush(grad))
        painter.drawRect(QRectF(rect.left(), top, rect.width(), total_h))

    elif shape == "vertical_slit":
        half_w = max(20.0, width / 2.0)
        left = cx - half_w - f
        right = cx + half_w + f
        total_w = max(1.0, right - left)
        grad = QLinearGradient(left, 0.0, right, 0.0)
        if f <= 1:
            grad.setColorAt(0.0, QColor(0, 0, 0, 255))
            grad.setColorAt(1.0, QColor(0, 0, 0, 255))
        else:
            s1 = max(0.0, min(0.49, f / total_w))
            grad.setColorAt(0.0, QColor(0, 0, 0, 0))
            grad.setColorAt(s1, QColor(0, 0, 0, 255))
            grad.setColorAt(1.0 - s1, QColor(0, 0, 0, 255))
            grad.setColorAt(1.0, QColor(0, 0, 0, 0))
        painter.setBrush(QBrush(grad))
        painter.drawRect(QRectF(left, rect.top(), total_w, rect.height()))

    else:  # rounded_rect
        hw = max(30.0, width / 2.0)
        hh = max(25.0, height / 2.0)
        radius = min(22.0, hw * 0.3, hh * 0.35)
        if f <= 2:
            path = QPainterPath()
            path.addRoundedRect(QRectF(cx - hw, cy - hh, hw * 2, hh * 2), radius, radius)
            painter.setBrush(QColor(0, 0, 0, 255))
            painter.drawPath(path)
        else:
            steps = 8
            for i in range(steps, 0, -1):
                t = i / steps
                expand = f * t
                step_alpha = max(14, min(150, int(255 * (1.0 - t * 0.72) / (steps * 0.40))))
                painter.setBrush(QColor(0, 0, 0, step_alpha))
                path = QPainterPath()
                path.addRoundedRect(
                    QRectF(cx - hw - expand, cy - hh - expand, (hw + expand) * 2, (hh + expand) * 2),
                    radius + expand * 0.6,
                    radius + expand * 0.6,
                )
                painter.drawPath(path)
            core = QPainterPath()
            core.addRoundedRect(QRectF(cx - hw, cy - hh, hw * 2, hh * 2), radius, radius)
            painter.setBrush(QColor(0, 0, 0, 255))
            painter.drawPath(core)

    painter.restore()


def paint_base_privacy_layer(
    painter: QPainter,
    rect: QRectF,
    opacity: float,
    tint_color: str,
    vignette_strength: float,
    pattern_type: str,
    pattern_opacity: float,
    pattern_spacing: int,
    pattern_color: str,
    opacity_mode: str = "solid",
    opacity_end: float = 0.88,
    opacity_curve: float = 1.0,
    gradient_center: float = 0.5,
    gradient_invert: bool = False,
    clear_rects: list[QRectF] | None = None,
) -> None:
    """Vẽ lớp nền tĩnh (gradient/độ đậm + họa tiết + vignette + clear_rects) để cache."""
    # 1. Nền độ đậm / chuyển sắc
    _fill_density_base(
        painter,
        rect,
        tint_color=tint_color,
        opacity=opacity,
        opacity_mode=opacity_mode,
        opacity_end=opacity_end,
        opacity_curve=opacity_curve,
        gradient_center=gradient_center,
        gradient_invert=gradient_invert,
    )

    # 2. Họa tiết chống camera
    if pattern_type != "none" and pattern_opacity > 0:
        tile = get_pattern_tile(
            pattern_type,
            pattern_spacing,
            pattern_color,
            int(max(0.0, min(1.0, pattern_opacity)) * 255),
        )
        if tile is not None:
            painter.fillRect(rect, QBrush(tile))

    # 3. Vignette tối 4 góc
    if vignette_strength > 0.01:
        cx, cy = rect.center().x(), rect.center().y()
        outer_r = max(rect.width(), rect.height()) * 0.72
        grad = QRadialGradient(QPointF(cx, cy), outer_r)
        grad.setColorAt(0.0, QColor(0, 0, 0, 0))
        grad.setColorAt(0.42, QColor(0, 0, 0, int(vignette_strength * 45)))
        grad.setColorAt(1.0, QColor(0, 0, 0, int(min(0.96, vignette_strength) * 245)))
        painter.fillRect(rect, QBrush(grad))

    # 4. Khoét vùng cố định (invert_region)
    if clear_rects:
        painter.save()
        painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_DestinationOut)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(0, 0, 0, 255))
        for cr in clear_rects:
            painter.drawRoundedRect(cr, 8, 8)
        painter.restore()


def paint_privacy_surface(
    painter: QPainter,
    rect: QRectF,
    opacity: float,
    tint_color: str,
    vignette_strength: float,
    pattern_type: str,
    pattern_opacity: float,
    pattern_spacing: int,
    pattern_color: str,
    spotlight_pos: tuple[float, float] | None = None,
    spotlight_shape: str = "rounded_rect",
    spotlight_w: float = 480,
    spotlight_h: float = 220,
    spotlight_feather: float = 36,
    clear_rects: list[QRectF] | None = None,
    opacity_mode: str = "solid",
    opacity_end: float = 0.88,
    opacity_curve: float = 1.0,
    gradient_center: float = 0.5,
    gradient_invert: bool = False,
) -> None:
    """Vẽ đầy đủ cả lớp nền tĩnh + Spotlight (dùng cho Preview / render một lần)."""
    paint_base_privacy_layer(
        painter,
        rect,
        opacity=opacity,
        tint_color=tint_color,
        vignette_strength=vignette_strength,
        pattern_type=pattern_type,
        pattern_opacity=pattern_opacity,
        pattern_spacing=pattern_spacing,
        pattern_color=pattern_color,
        opacity_mode=opacity_mode,
        opacity_end=opacity_end,
        opacity_curve=opacity_curve,
        gradient_center=gradient_center,
        gradient_invert=gradient_invert,
        clear_rects=clear_rects,
    )
    if spotlight_pos is not None:
        punch_spotlight_cutout(
            painter,
            rect,
            spotlight_pos[0],
            spotlight_pos[1],
            spotlight_shape,
            spotlight_w,
            spotlight_h,
            spotlight_feather,
        )
