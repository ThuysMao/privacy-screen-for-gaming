"""Quản lý phím tắt toàn cầu trên Windows bằng Win32 RegisterHotKey (ổn định, không kẹt phím)."""

from __future__ import annotations

import ctypes
import sys
from ctypes import wintypes

from PyQt6.QtCore import QAbstractNativeEventFilter, QCoreApplication, QObject, pyqtSignal

IS_WINDOWS = sys.platform == "win32"

WM_HOTKEY = 0x0312
MOD_ALT = 0x0001
MOD_CONTROL = 0x0002
MOD_SHIFT = 0x0004
MOD_WIN = 0x0008
MOD_NOREPEAT = 0x4000

VK_MAP: dict[str, int] = {
    "space": 0x20,
    "tab": 0x09,
    "enter": 0x0D,
    "return": 0x0D,
    "esc": 0x1B,
    "escape": 0x1B,
    "backspace": 0x08,
    "insert": 0x2D,
    "ins": 0x2D,
    "delete": 0x2E,
    "del": 0x2E,
    "home": 0x24,
    "end": 0x23,
    "pageup": 0x21,
    "pgup": 0x21,
    "pagedown": 0x22,
    "pgdn": 0x22,
    "left": 0x25,
    "up": 0x26,
    "right": 0x27,
    "down": 0x28,
    "pause": 0x13,
    "scrolllock": 0x91,
    "printscreen": 0x2C,
    "`": 0xC0,
    "tilde": 0xC0,
    "-": 0xBD,
    "minus": 0xBD,
    "=": 0xBB,
    "equal": 0xBB,
    "[": 0xDB,
    "]": 0xDD,
    "\\": 0xDC,
    ";": 0xBA,
    "'": 0xDE,
    ",": 0xBC,
    ".": 0xBE,
    "/": 0xBF,
    "num+": 0x6B,
    "num-": 0x6D,
}

for _i in range(1, 25):
    VK_MAP[f"f{_i}"] = 0x6F + _i
for _c in "abcdefghijklmnopqrstuvwxyz":
    VK_MAP[_c] = ord(_c.upper())
for _d in "0123456789":
    VK_MAP[_d] = ord(_d)


def parse_hotkey(shortcut: str) -> tuple[int, int] | None:
    """Chuyển chuỗi dạng 'Ctrl+Alt+B' thành (modifiers, vk_code)."""
    if not shortcut or not shortcut.strip():
        return None
    parts = [p.strip().lower() for p in shortcut.split("+") if p.strip()]
    if not parts:
        return None

    mods = 0
    key_token: str | None = None
    for token in parts:
        if token in {"ctrl", "control"}:
            mods |= MOD_CONTROL
        elif token == "alt":
            mods |= MOD_ALT
        elif token == "shift":
            mods |= MOD_SHIFT
        elif token in {"win", "meta", "super"}:
            mods |= MOD_WIN
        else:
            key_token = token

    if key_token is None:
        return None
    vk = VK_MAP.get(key_token)
    if vk is None:
        return None
    return (mods | MOD_NOREPEAT, vk)


def format_qt_key_event(modifiers: int, key: int, text: str = "") -> str | None:
    """Chuyển QKeyEvent thành chuỗi chuẩn dạng 'Ctrl+Alt+B'."""
    from PyQt6.QtCore import Qt

    # Bỏ qua nếu chỉ đang nhấn riêng phím modifier
    modifier_keys = {
        int(Qt.Key.Key_Control),
        int(Qt.Key.Key_Shift),
        int(Qt.Key.Key_Alt),
        int(Qt.Key.Key_AltGr),
        int(Qt.Key.Key_Meta),
    }
    if key in modifier_keys or key == int(Qt.Key.Key_unknown):
        return None

    parts: list[str] = []
    if modifiers & int(Qt.KeyboardModifier.ControlModifier):
        parts.append("Ctrl")
    if modifiers & int(Qt.KeyboardModifier.AltModifier):
        parts.append("Alt")
    if modifiers & int(Qt.KeyboardModifier.ShiftModifier):
        parts.append("Shift")
    if modifiers & int(Qt.KeyboardModifier.MetaModifier):
        parts.append("Win")

    special_map = {
        int(Qt.Key.Key_Space): "Space",
        int(Qt.Key.Key_Tab): "Tab",
        int(Qt.Key.Key_Return): "Enter",
        int(Qt.Key.Key_Enter): "Enter",
        int(Qt.Key.Key_Backspace): "Backspace",
        int(Qt.Key.Key_Insert): "Insert",
        int(Qt.Key.Key_Delete): "Delete",
        int(Qt.Key.Key_Home): "Home",
        int(Qt.Key.Key_End): "End",
        int(Qt.Key.Key_PageUp): "PageUp",
        int(Qt.Key.Key_PageDown): "PageDown",
        int(Qt.Key.Key_Left): "Left",
        int(Qt.Key.Key_Up): "Up",
        int(Qt.Key.Key_Right): "Right",
        int(Qt.Key.Key_Down): "Down",
        int(Qt.Key.Key_Escape): "Esc",
        int(Qt.Key.Key_QuoteLeft): "`",
        int(Qt.Key.Key_Minus): "-",
        int(Qt.Key.Key_Equal): "=",
        int(Qt.Key.Key_BracketLeft): "[",
        int(Qt.Key.Key_BracketRight): "]",
        int(Qt.Key.Key_Backslash): "\\",
        int(Qt.Key.Key_Semicolon): ";",
        int(Qt.Key.Key_Apostrophe): "'",
        int(Qt.Key.Key_Comma): ",",
        int(Qt.Key.Key_Period): ".",
        int(Qt.Key.Key_Slash): "/",
    }

    key_name: str | None = special_map.get(key)
    if key_name is None:
        if int(Qt.Key.Key_F1) <= key <= int(Qt.Key.Key_F24):
            key_name = f"F{key - int(Qt.Key.Key_F1) + 1}"
        elif int(Qt.Key.Key_A) <= key <= int(Qt.Key.Key_Z):
            key_name = chr(key)
        elif int(Qt.Key.Key_0) <= key <= int(Qt.Key.Key_9):
            key_name = chr(key)
        elif text and len(text) == 1 and text.lower() in VK_MAP:
            key_name = text.upper()

    if key_name is None:
        return None

    # Yêu cầu có modifier cho phím thường (trừ F1-F24 để tránh chặn gõ văn bản)
    is_fn = key_name.startswith("F") and key_name[1:].isdigit()
    if not parts and not is_fn:
        return None

    parts.append(key_name)
    return "+".join(parts)


class _WinHotkeyEventFilter(QAbstractNativeEventFilter):
    def __init__(self, manager: GlobalHotkeyManager) -> None:
        super().__init__()
        self._manager = manager

    def nativeEventFilter(self, event_type: bytes, message: int):
        if event_type == b"windows_generic_MSG":
            try:
                msg = wintypes.MSG.from_address(int(message))
                if msg.message == WM_HOTKEY:
                    self._manager._on_wm_hotkey(int(msg.wParam))
                    return True, 0
            except Exception:
                pass
        return False, 0


class GlobalHotkeyManager(QObject):
    """Đăng ký & lắng nghe nhiều phím tắt toàn cầu Windows thông qua event loop Qt6."""

    hotkey_triggered = pyqtSignal(str)  # action_name

    def __init__(self, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._id_to_action: dict[int, str] = {}
        self._next_id = 100
        self._filter = _WinHotkeyEventFilter(self) if IS_WINDOWS else None
        self._installed = False
        if self._filter is not None:
            app = QCoreApplication.instance()
            if app is not None:
                app.installNativeEventFilter(self._filter)
                self._installed = True

    def register_all(self, bindings: dict[str, str]) -> dict[str, str]:
        """Đăng ký lại toàn bộ hotkey. Trả về dict {action: error_message} nếu có xung đột."""
        self.unregister_all()
        errors: dict[str, str] = {}
        if not IS_WINDOWS:
            return errors

        user32 = ctypes.WinDLL("user32", use_last_error=True)
        user32.RegisterHotKey.argtypes = [wintypes.HWND, ctypes.c_int, wintypes.UINT, wintypes.UINT]
        user32.RegisterHotKey.restype = wintypes.BOOL
        for action, shortcut in bindings.items():
            if not shortcut or not shortcut.strip():
                continue
            parsed = parse_hotkey(shortcut)
            if parsed is None:
                errors[action] = f"Phím tắt không hợp lệ: {shortcut}"
                continue
            mods, vk = parsed
            hk_id = self._next_id
            self._next_id += 1
            ctypes.set_last_error(0)
            ok = user32.RegisterHotKey(None, hk_id, mods, vk)
            if ok:
                self._id_to_action[hk_id] = action
            else:
                err_code = ctypes.get_last_error()
                if err_code == 1409:
                    errors[action] = f"Tổ hợp {shortcut} đang bị ứng dụng khác sử dụng"
                else:
                    errors[action] = f"Không đăng ký được {shortcut} (mã lỗi Windows: {err_code})"
        return errors

    def unregister_all(self) -> None:
        if not IS_WINDOWS:
            self._id_to_action.clear()
            return
        user32 = ctypes.WinDLL("user32", use_last_error=True)
        user32.UnregisterHotKey.argtypes = [wintypes.HWND, ctypes.c_int]
        user32.UnregisterHotKey.restype = wintypes.BOOL
        for hk_id in list(self._id_to_action.keys()):
            try:
                user32.UnregisterHotKey(None, hk_id)
            except Exception:
                pass
        self._id_to_action.clear()

    def _on_wm_hotkey(self, hk_id: int) -> None:
        action = self._id_to_action.get(hk_id)
        if action:
            self.hotkey_triggered.emit(action)

    def cleanup(self) -> None:
        self.unregister_all()
        if self._installed and self._filter is not None:
            app = QCoreApplication.instance()
            if app is not None:
                app.removeNativeEventFilter(self._filter)
            self._installed = False
