"""Quản lý cấu hình và các cấu hình mẫu (presets) cho PrivacyShield."""

from __future__ import annotations

import json
import os
import sys
from dataclasses import asdict, dataclass, field
from typing import Any


def get_base_dir() -> str:
    """Trả về thư mục chứa file cấu hình (cạnh .exe khi đóng gói)."""
    if getattr(sys, "frozen", False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


CONFIG_PATH = os.path.join(get_base_dir(), "config.json")

OPACITY_MODES: dict[str, str] = {
    "solid": "Phủ đều toàn bộ màn hình",
    "vertical_grad": "Chuyển đậm trên → dưới",
    "horizontal_grad": "Chuyển đậm trái → phải",
    "edge_to_center": "Nhạt giữa, đậm dần ra rìa (kiểu kính chống soi)",
    "center_to_edge": "Đậm giữa, nhạt dần ra rìa",
}

QUICK_OPACITY_LEVELS: list[int] = [20, 35, 50, 65, 80, 92]


@dataclass
class RegionConfig:
    """Một vùng che màn hình tùy chỉnh."""

    id: str = "region_1"
    name: str = "Vùng 1"
    x: int = 200
    y: int = 160
    w: int = 640
    h: int = 380
    opacity: float | None = None  # None = dùng opacity chung (0.0 - 1.0)
    enabled: bool = True

    @classmethod
    def from_dict(cls, data: dict[str, Any], index: int = 1) -> RegionConfig:
        return cls(
            id=str(data.get("id") or f"region_{index}"),
            name=str(data.get("name") or f"Vùng {index}"),
            x=int(data.get("x", 200)),
            y=int(data.get("y", 160)),
            w=max(60, int(data.get("w", 640))),
            h=max(60, int(data.get("h", 380))),
            opacity=(
                None
                if data.get("opacity") is None
                else max(0.0, min(1.0, float(data["opacity"])))
            ),
            enabled=bool(data.get("enabled", True)),
        )


@dataclass
class AppConfig:
    """Toàn bộ cấu hình ứng dụng."""

    version: int = 4

    # Overlay & độ đậm nhạt nâng cao
    overlay_mode: str = "fullscreen"  # fullscreen | region | invert_region
    target_monitor: str = "all"  # all | primary | monitor_0 | monitor_1 ...
    opacity: float = 0.65  # 0.0 - 1.0 (độ đậm chính / điểm đầu / trung tâm)
    opacity_mode: str = "solid"  # solid | vertical_grad | horizontal_grad | edge_to_center | center_to_edge
    opacity_end: float = 0.88  # 0.0 - 1.0 (độ đậm điểm cuối / rìa khi dùng gradient)
    opacity_curve: float = 1.0  # 0.4 - 3.0 (đường cong chuyển sắc / gamma)
    gradient_center: float = 0.5  # 0.15 - 0.85 (vị trí chuyển tiếp giữa 2 đầu)
    gradient_invert: bool = False  # đảo ngược chiều gradient
    opacity_step: int = 5  # 1 | 2 | 5 | 10 (%) bước tăng giảm khi dùng phím tắt / cuộn chuột
    fade_transition: bool = True  # hiệu ứng chuyển mượt khi bật/tắt lớp phủ
    tint_color: str = "#000000"  # hex RGB
    vignette_strength: float = 0.35  # 0.0 - 0.9
    click_through: bool = True  # True = khóa xuyên chuột

    # Họa tiết chống camera (moiré / mesh / scanline / noise)
    pattern_type: str = "diagonal_moire"
    pattern_opacity: float = 0.28  # 0.0 - 0.95
    pattern_spacing: int = 4  # 2 - 20 px
    pattern_color: str = "#1a1a1a"

    # Khe sáng / Spotlight theo chuột
    spotlight_enabled: bool = False
    spotlight_shape: str = "rounded_rect"  # circle | rounded_rect | slit | vertical_slit
    spotlight_w: int = 480
    spotlight_h: int = 220
    spotlight_feather: int = 36

    # Vùng che tùy chỉnh
    regions: list[RegionConfig] = field(
        default_factory=lambda: [
            RegionConfig(id="region_1", name="Vùng 1", x=240, y=140, w=860, h=520)
        ]
    )

    # Phím tắt toàn cầu (Windows RegisterHotKey format)
    hotkey_toggle_overlay: str = "Ctrl+Alt+B"
    hotkey_toggle_lock: str = "Ctrl+Alt+L"
    hotkey_toggle_spotlight: str = "Ctrl+Alt+S"
    hotkey_opacity_up: str = "Ctrl+Alt+Up"
    hotkey_opacity_down: str = "Ctrl+Alt+Down"

    # Hệ thống & giao diện
    auto_enable_on_start: bool = False  # Mặc định KHÔNG tự bật màn đen khi mở app
    start_minimized_to_tray: bool = False
    minimize_to_tray_on_close: bool = True
    show_mini_bar: bool = False
    show_osd_toast: bool = True  # Hiện nhãn nhỏ thoáng qua khi bấm phím tắt
    exclude_ui_from_capture: bool = True
    mini_bar_x: int = -1
    mini_bar_y: int = -1

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, raw: dict[str, Any]) -> AppConfig:
        defaults = cls()
        # Tương thích ngược với config v1 cũ (brightness/contrast/w/h/x/y)
        if "version" not in raw and ("brightness" in raw or "w" in raw):
            defaults.opacity = max(0.0, min(1.0, float(raw.get("brightness", 0.65))))
            c = max(0, min(128, int(raw.get("contrast", 0))))
            defaults.tint_color = f"#{c:02x}{c:02x}{c:02x}"
            defaults.regions = [
                RegionConfig(
                    id="region_1",
                    name="Vùng cũ (DarkOverlay)",
                    x=max(0, int(raw.get("x", 200))),
                    y=max(0, int(raw.get("y", 150))),
                    w=max(60, int(raw.get("w", 800))),
                    h=max(60, int(raw.get("h", 500))),
                )
            ]
            return defaults

        regions_raw = raw.get("regions")
        if isinstance(regions_raw, list) and regions_raw:
            regions = [
                RegionConfig.from_dict(r, i + 1)
                for i, r in enumerate(regions_raw)
                if isinstance(r, dict)
            ]
        else:
            regions = defaults.regions

        valid_modes = {"fullscreen", "region", "invert_region"}
        valid_opacity_modes = set(OPACITY_MODES.keys())
        valid_patterns = {
            "none",
            "scanlines_h",
            "scanlines_v",
            "micro_grid",
            "diagonal_moire",
            "dot_matrix",
            "fine_noise",
        }
        valid_shapes = {"circle", "rounded_rect", "slit", "vertical_slit"}

        overlay_mode = str(raw.get("overlay_mode", defaults.overlay_mode))
        opacity_mode = str(raw.get("opacity_mode", defaults.opacity_mode))
        pattern_type = str(raw.get("pattern_type", defaults.pattern_type))
        spotlight_shape = str(raw.get("spotlight_shape", defaults.spotlight_shape))
        raw_step = int(raw.get("opacity_step", defaults.opacity_step))
        opacity_step = raw_step if raw_step in {1, 2, 5, 10} else 5

        raw_version = int(raw.get("version", 1))
        raw_toggle_hk = str(raw.get("hotkey_toggle_overlay", defaults.hotkey_toggle_overlay))
        # Chuyển mặc định cũ Ctrl+Alt+P -> Ctrl+Alt+B khi nâng cấp từ v1/v2/v3
        if raw_version < 4 and raw_toggle_hk.strip().lower() in {"", "ctrl+alt+p"}:
            raw_toggle_hk = "Ctrl+Alt+B"

        return cls(
            version=4,
            overlay_mode=overlay_mode if overlay_mode in valid_modes else "fullscreen",
            target_monitor=str(raw.get("target_monitor", defaults.target_monitor)),
            opacity=max(0.0, min(1.0, float(raw.get("opacity", defaults.opacity)))),
            opacity_mode=opacity_mode if opacity_mode in valid_opacity_modes else "solid",
            opacity_end=max(0.0, min(1.0, float(raw.get("opacity_end", defaults.opacity_end)))),
            opacity_curve=max(0.4, min(3.0, float(raw.get("opacity_curve", defaults.opacity_curve)))),
            gradient_center=max(
                0.15, min(0.85, float(raw.get("gradient_center", defaults.gradient_center)))
            ),
            gradient_invert=bool(raw.get("gradient_invert", defaults.gradient_invert)),
            opacity_step=opacity_step,
            fade_transition=bool(raw.get("fade_transition", defaults.fade_transition)),
            tint_color=_normalize_hex(raw.get("tint_color"), defaults.tint_color),
            vignette_strength=max(
                0.0, min(0.9, float(raw.get("vignette_strength", defaults.vignette_strength)))
            ),
            click_through=bool(raw.get("click_through", defaults.click_through)),
            pattern_type=pattern_type if pattern_type in valid_patterns else "diagonal_moire",
            pattern_opacity=max(
                0.0, min(0.95, float(raw.get("pattern_opacity", defaults.pattern_opacity)))
            ),
            pattern_spacing=max(2, min(20, int(raw.get("pattern_spacing", defaults.pattern_spacing)))),
            pattern_color=_normalize_hex(raw.get("pattern_color"), defaults.pattern_color),
            spotlight_enabled=bool(raw.get("spotlight_enabled", defaults.spotlight_enabled)),
            spotlight_shape=spotlight_shape if spotlight_shape in valid_shapes else "rounded_rect",
            spotlight_w=max(80, min(1600, int(raw.get("spotlight_w", defaults.spotlight_w)))),
            spotlight_h=max(60, min(1200, int(raw.get("spotlight_h", defaults.spotlight_h)))),
            spotlight_feather=max(
                0, min(120, int(raw.get("spotlight_feather", defaults.spotlight_feather)))
            ),
            regions=regions,
            hotkey_toggle_overlay=raw_toggle_hk,
            hotkey_toggle_lock=str(raw.get("hotkey_toggle_lock", defaults.hotkey_toggle_lock)),
            hotkey_toggle_spotlight=str(
                raw.get("hotkey_toggle_spotlight", defaults.hotkey_toggle_spotlight)
            ),
            hotkey_opacity_up=str(raw.get("hotkey_opacity_up", defaults.hotkey_opacity_up)),
            hotkey_opacity_down=str(raw.get("hotkey_opacity_down", defaults.hotkey_opacity_down)),
            auto_enable_on_start=bool(raw.get("auto_enable_on_start", False)),
            start_minimized_to_tray=bool(raw.get("start_minimized_to_tray", False)),
            minimize_to_tray_on_close=bool(raw.get("minimize_to_tray_on_close", True)),
            show_mini_bar=bool(raw.get("show_mini_bar", False)),
            show_osd_toast=bool(raw.get("show_osd_toast", True)),
            exclude_ui_from_capture=bool(raw.get("exclude_ui_from_capture", True)),
            mini_bar_x=int(raw.get("mini_bar_x", -1)),
            mini_bar_y=int(raw.get("mini_bar_y", -1)),
        )


def _normalize_hex(value: Any, fallback: str) -> str:
    if isinstance(value, str):
        s = value.strip()
        if len(s) == 7 and s.startswith("#"):
            try:
                int(s[1:], 16)
                return s.lower()
            except ValueError:
                pass
    return fallback


def load_config(path: str = CONFIG_PATH) -> AppConfig:
    if os.path.exists(path):
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(data, dict):
                return AppConfig.from_dict(data)
        except Exception:
            pass
    return AppConfig()


def save_config(cfg: AppConfig, path: str = CONFIG_PATH) -> None:
    tmp_path = f"{path}.tmp"
    with open(tmp_path, "w", encoding="utf-8") as f:
        json.dump(cfg.to_dict(), f, indent=2, ensure_ascii=False)
    os.replace(tmp_path, path)


# Các Preset 1-click dùng chung cho Control Panel và System Tray
PRESETS: dict[str, dict[str, Any]] = {
    "office_light": {
        "label": "Văn phòng nhẹ",
        "desc": "Làm tối đều 42% kèm lưới mảnh, mắt gần vẫn rõ nét",
        "values": {
            "overlay_mode": "fullscreen",
            "opacity": 0.42,
            "opacity_mode": "solid",
            "opacity_end": 0.60,
            "opacity_curve": 1.0,
            "gradient_invert": False,
            "tint_color": "#0b0d12",
            "vignette_strength": 0.25,
            "pattern_type": "micro_grid",
            "pattern_opacity": 0.20,
            "pattern_spacing": 4,
            "pattern_color": "#1c1c1c",
            "spotlight_enabled": False,
        },
    },
    "anti_camera": {
        "label": "Chống camera mạnh",
        "desc": "Nhạt giữa 40% → đậm rìa 86% + vân moiré chéo + khe đọc ngang",
        "values": {
            "overlay_mode": "fullscreen",
            "opacity": 0.40,
            "opacity_mode": "edge_to_center",
            "opacity_end": 0.86,
            "opacity_curve": 1.25,
            "gradient_center": 0.48,
            "gradient_invert": False,
            "tint_color": "#050608",
            "vignette_strength": 0.45,
            "pattern_type": "diagonal_moire",
            "pattern_opacity": 0.42,
            "pattern_spacing": 4,
            "pattern_color": "#262626",
            "spotlight_enabled": True,
            "spotlight_shape": "slit",
            "spotlight_w": 760,
            "spotlight_h": 150,
            "spotlight_feather": 28,
        },
    },
    "top_shield": {
        "label": "Che nửa trên",
        "desc": "Chuyển đậm từ trên 88% xuống dưới 22% — che tab/URL trước camera cao",
        "values": {
            "overlay_mode": "fullscreen",
            "opacity": 0.88,
            "opacity_mode": "vertical_grad",
            "opacity_end": 0.22,
            "opacity_curve": 1.15,
            "gradient_center": 0.50,
            "gradient_invert": False,
            "tint_color": "#030406",
            "vignette_strength": 0.20,
            "pattern_type": "scanlines_h",
            "pattern_opacity": 0.18,
            "pattern_spacing": 3,
            "pattern_color": "#1c1c1c",
            "spotlight_enabled": False,
        },
    },
    "spotlight_focus": {
        "label": "Spotlight",
        "desc": "Che tối 82%, chỉ mở rõ hộp bo góc mềm quanh chuột",
        "values": {
            "overlay_mode": "fullscreen",
            "opacity": 0.82,
            "opacity_mode": "solid",
            "opacity_curve": 1.0,
            "gradient_invert": False,
            "tint_color": "#000000",
            "vignette_strength": 0.35,
            "pattern_type": "scanlines_h",
            "pattern_opacity": 0.22,
            "pattern_spacing": 3,
            "pattern_color": "#181818",
            "spotlight_enabled": True,
            "spotlight_shape": "rounded_rect",
            "spotlight_w": 460,
            "spotlight_h": 220,
            "spotlight_feather": 38,
        },
    },
    "low_contrast": {
        "label": "Giảm tương phản",
        "desc": "Phủ xám trung tính + hạt nhiễu nhẹ giúp hạ độ gắt trước camera xa",
        "values": {
            "overlay_mode": "fullscreen",
            "opacity": 0.54,
            "opacity_mode": "solid",
            "opacity_curve": 1.0,
            "gradient_invert": False,
            "tint_color": "#55575c",
            "vignette_strength": 0.20,
            "pattern_type": "fine_noise",
            "pattern_opacity": 0.26,
            "pattern_spacing": 3,
            "pattern_color": "#d8d8d8",
            "spotlight_enabled": False,
        },
    },
    "region_shield": {
        "label": "Che vùng riêng",
        "desc": "Chỉ phủ tối khu vực tùy chỉnh (game/chat/trình duyệt nhỏ)",
        "values": {
            "overlay_mode": "region",
            "opacity": 0.68,
            "opacity_mode": "solid",
            "opacity_curve": 1.0,
            "gradient_invert": False,
            "tint_color": "#000000",
            "vignette_strength": 0.15,
            "pattern_type": "micro_grid",
            "pattern_opacity": 0.24,
            "pattern_spacing": 4,
            "pattern_color": "#1e1e1e",
            "spotlight_enabled": False,
        },
    },
}


RECOMMENDED_STEALTH: dict[str, Any] = {
    "overlay_mode": "fullscreen",
    "opacity_mode": "solid",
    "opacity": 0.82,  # trong khoảng khuyến nghị 75%–88%
    "opacity_end": 0.88,
    "opacity_curve": 1.0,
    "gradient_invert": False,
    "tint_color": "#000000",  # Đen tuyền
    "vignette_strength": 0.58,  # trong khoảng khuyến nghị 50%–65%
    "pattern_type": "diagonal_moire",
    "pattern_opacity": 0.28,
    "pattern_spacing": 4,
    "pattern_color": "#000000",
}

TINT_SWATCHES: list[tuple[str, str]] = [
    ("Đen tuyền", "#000000"),
    ("Xám than", "#14161c"),
    ("Xám giảm tương phản", "#55575c"),
    ("Xanh đêm", "#0b1426"),
    ("Hổ phách dịu mắt", "#281709"),
    ("Xanh rêu tối", "#0d1f16"),
]
