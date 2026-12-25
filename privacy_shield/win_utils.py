"""Các tiện ích Windows API hỗ trợ click-through, Display Affinity và liệt kê cửa sổ."""

from __future__ import annotations

import ctypes
import sys
from ctypes import wintypes
from dataclasses import dataclass

IS_WINDOWS = sys.platform == "win32"

# Window Extended Styles
GWL_EXSTYLE = -20
WS_EX_LAYERED = 0x00080000
WS_EX_TRANSPARENT = 0x00000020
WS_EX_TOOLWINDOW = 0x00000080
WS_EX_NOACTIVATE = 0x08000000

# Display Affinity (Windows 10 2004+ hỗ trợ WDA_EXCLUDEFROMCAPTURE = 0x11)
WDA_NONE = 0x00000000
WDA_MONITOR = 0x00000001
WDA_EXCLUDEFROMCAPTURE = 0x00000011

# DWMWA_EXTENDED_FRAME_BOUNDS = 9
DWMWA_EXTENDED_FRAME_BOUNDS = 9

# SetWindowPos flags
SWP_NOSIZE = 0x0001
SWP_NOMOVE = 0x0002
SWP_NOZORDER = 0x0004
SWP_NOACTIVATE = 0x0010
SWP_FRAMECHANGED = 0x0020
HWND_TOPMOST = -1

# Key state / Virtual keys
if IS_WINDOWS:
    user32 = ctypes.windll.user32
    dwmapi = ctypes.windll.dwmapi
else:
    user32 = None
    dwmapi = None


@dataclass
class WindowInfo:
    """Thông tin một cửa sổ ứng dụng đang mở."""

    hwnd: int
    title: str
    x: int
    y: int
    w: int
    h: int


def set_click_through(hwnd: int, enabled: bool) -> bool:
    """Bật/tắt chế độ chuột xuyên thấu (click-through) cho cửa sổ."""
    if not IS_WINDOWS or not hwnd:
        return False
    try:
        style = user32.GetWindowLongW(hwnd, GWL_EXSTYLE)
        if enabled:
            new_style = style | WS_EX_LAYERED | WS_EX_TRANSPARENT | WS_EX_NOACTIVATE
        else:
            new_style = (style | WS_EX_LAYERED) & ~WS_EX_TRANSPARENT & ~WS_EX_NOACTIVATE
        user32.SetWindowLongW(hwnd, GWL_EXSTYLE, new_style)
        user32.SetWindowPos(
            hwnd,
            HWND_TOPMOST,
            0,
            0,
            0,
            0,
            SWP_NOMOVE | SWP_NOSIZE | SWP_NOACTIVATE | SWP_FRAMECHANGED,
        )
        return True
    except Exception:
        return False


def set_tool_window(hwnd: int) -> None:
    """Ẩn cửa sổ khỏi Alt+Tab và Taskbar."""
    if not IS_WINDOWS or not hwnd:
        return
    try:
        style = user32.GetWindowLongW(hwnd, GWL_EXSTYLE)
        user32.SetWindowLongW(hwnd, GWL_EXSTYLE, style | WS_EX_TOOLWINDOW)
    except Exception:
        pass


def set_exclude_from_capture(hwnd: int, excluded: bool) -> bool:
    """Ẩn cửa sổ khỏi phần mềm chụp màn hình / quay video (chỉ dành cho UI điều khiển)."""
    if not IS_WINDOWS or not hwnd:
        return False
    try:
        affinity = WDA_EXCLUDEFROMCAPTURE if excluded else WDA_NONE
        ok = user32.SetWindowDisplayAffinity(hwnd, affinity)
        if not ok and excluded:
            # Fallback cho Windows cũ không hỗ trợ 0x11
            ok = user32.SetWindowDisplayAffinity(hwnd, WDA_MONITOR)
        return bool(ok)
    except Exception:
        return False


def list_visible_windows(exclude_pid: int | None = None) -> list[WindowInfo]:
    """Liệt kê các cửa sổ ứng dụng đang hiển thị để người dùng chọn vùng che nhanh."""
    if not IS_WINDOWS:
        return []

    results: list[WindowInfo] = []
    EnumWindowsProc = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)

    def callback(hwnd: int, _lparam: int) -> bool:
        try:
            if not user32.IsWindowVisible(hwnd) or user32.IsIconic(hwnd):
                return True
            if exclude_pid is not None:
                pid = wintypes.DWORD(0)
                user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
                if pid.value == exclude_pid:
                    return True
            length = user32.GetWindowTextLengthW(hwnd)
            if length <= 0:
                return True
            buf = ctypes.create_unicode_buffer(length + 1)
            user32.GetWindowTextW(hwnd, buf, length + 1)
            title = buf.value.strip()
            if not title or title in {"Program Manager", "Settings", "Windows Input Experience"}:
                return True

            rect = wintypes.RECT()
            hr = dwmapi.DwmGetWindowAttribute(
                hwnd,
                DWMWA_EXTENDED_FRAME_BOUNDS,
                ctypes.byref(rect),
                ctypes.sizeof(rect),
            )
            if hr != 0:
                user32.GetWindowRect(hwnd, ctypes.byref(rect))
            w = rect.right - rect.left
            h = rect.bottom - rect.top
            if w < 100 or h < 80:
                return True
            results.append(WindowInfo(hwnd=int(hwnd), title=title, x=rect.left, y=rect.top, w=w, h=h))
        except Exception:
            pass
        return True

    user32.EnumWindows(EnumWindowsProc(callback), 0)
    results.sort(key=lambda item: item.title.lower())
    return results


def enable_dpi_awareness() -> None:
    """Bật Per-Monitor V2 DPI awareness để tọa độ đa màn hình chuẩn xác."""
    if not IS_WINDOWS:
        return
    try:
        # DPI_AWARENESS_CONTEXT_PER_MONITOR_AWARE_V2 = -4
        user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))
    except Exception:
        try:
            ctypes.windll.shcore.SetProcessDpiAwareness(2)
        except Exception:
            pass
