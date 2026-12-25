"""Bảng màu và stylesheet Qt6 hiện đại cho PrivacyShield."""

import os
import sys


def _asset_url(filename: str) -> str:
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        base = os.path.join(sys._MEIPASS, "privacy_shield", "assets")
    else:
        base = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets")
    return os.path.join(base, filename).replace("\\", "/")


_CHEVRON_DOWN = _asset_url("chevron_down.svg")
_CHEVRON_UP = _asset_url("chevron_up.svg")

DARK_THEME_QSS = ("""
* {
    font-family: "Segoe UI", "Inter", system-ui, sans-serif;
    font-size: 13px;
    color: #e5e7eb;
}

QMainWindow, QWidget#CentralRoot {
    background-color: #0d1117;
}

QWidget#HeaderCard {
    background-color: #151b24;
    border: 1px solid #263042;
    border-radius: 14px;
}

QLabel#AppTitle {
    font-size: 20px;
    font-weight: 700;
    color: #f8fafc;
}

QLabel#AppSubtitle {
    font-size: 12px;
    color: #94a3b8;
}

QLabel#StatusBadgeOff {
    background-color: #1f2937;
    color: #9ca3af;
    border: 1px solid #374151;
    border-radius: 11px;
    padding: 4px 12px;
    font-weight: 600;
    font-size: 12px;
}

QLabel#StatusBadgeOn {
    background-color: #0f3a3a;
    color: #2dd4bf;
    border: 1px solid #14b8a6;
    border-radius: 11px;
    padding: 4px 12px;
    font-weight: 700;
    font-size: 12px;
}

QLabel#StatusBadgeLocked {
    background-color: #3f2b0d;
    color: #fbbf24;
    border: 1px solid #d97706;
    border-radius: 11px;
    padding: 4px 12px;
    font-weight: 700;
    font-size: 12px;
}

QPushButton {
    background-color: #1e2633;
    border: 1px solid #2f3b4f;
    border-radius: 9px;
    padding: 7px 14px;
    font-weight: 600;
    color: #e2e8f0;
}

QPushButton:hover {
    background-color: #283345;
    border-color: #475569;
}

QPushButton:pressed {
    background-color: #17202b;
}

QPushButton:disabled {
    background-color: #141820;
    color: #4b5563;
    border-color: #1f2937;
}

QPushButton#PowerBtnOff {
    background-color: #0f766e;
    border: 1px solid #14b8a6;
    color: #ffffff;
    font-size: 14px;
    font-weight: 700;
    padding: 10px 22px;
    border-radius: 10px;
}

QPushButton#PowerBtnOff:hover {
    background-color: #0d9488;
}

QPushButton#PowerBtnOn {
    background-color: #991b1b;
    border: 1px solid #ef4444;
    color: #ffffff;
    font-size: 14px;
    font-weight: 700;
    padding: 10px 22px;
    border-radius: 10px;
}

QPushButton#PowerBtnOn:hover {
    background-color: #b91c1c;
}

QPushButton#PresetChip {
    background-color: #151b24;
    border: 1px solid #283345;
    border-radius: 9px;
    padding: 6px 12px;
    font-size: 12px;
    font-weight: 600;
    color: #cbd5e1;
}

QPushButton#PresetChip:hover {
    border-color: #14b8a6;
    color: #2dd4bf;
    background-color: #12242a;
}

QPushButton#OpacityChip {
    background-color: #0d1117;
    border: 1px solid #2b3648;
    border-radius: 7px;
    padding: 4px 10px;
    font-size: 12px;
    font-weight: 700;
    color: #cbd5e1;
}

QPushButton#OpacityChip:hover {
    border-color: #2dd4bf;
    color: #5eead4;
    background-color: #102a2a;
}

QPushButton#PrimaryBtn {
    background-color: #0f766e;
    border: 1px solid #14b8a6;
    color: #ffffff;
}

QPushButton#PrimaryBtn:hover {
    background-color: #0d9488;
}

QPushButton#DangerBtn {
    background-color: #450a0a;
    border: 1px solid #b91c1c;
    color: #fca5a5;
}

QPushButton#DangerBtn:hover {
    background-color: #7f1d1d;
}

QTabWidget::pane {
    background-color: #151b24;
    border: 1px solid #263042;
    border-radius: 12px;
    top: -1px;
    padding: 6px;
}

QTabBar::tab {
    background-color: #11161f;
    border: 1px solid #222c3c;
    border-bottom: none;
    border-top-left-radius: 9px;
    border-top-right-radius: 9px;
    padding: 8px 13px;
    margin-right: 4px;
    color: #94a3b8;
    font-weight: 600;
}

QTabBar::tab:selected {
    background-color: #151b24;
    border-color: #263042;
    color: #2dd4bf;
}

QTabBar::tab:hover:!selected {
    background-color: #1a2230;
    color: #e2e8f0;
}

QGroupBox {
    background-color: #11161f;
    border: 1px solid #222c3c;
    border-radius: 10px;
    margin-top: 10px;
    padding: 14px 12px 12px 12px;
    font-weight: 700;
    color: #cbd5e1;
}

QGroupBox::title {
    subcontrol-origin: margin;
    subcontrol-position: top left;
    left: 12px;
    padding: 0 6px;
    color: #93c5fd;
    font-size: 12px;
}

QComboBox, QLineEdit, QSpinBox {
    background-color: #0d1117;
    border: 1px solid #334155;
    border-radius: 7px;
    padding: 6px 10px;
    color: #f1f5f9;
    selection-background-color: #0f766e;
}

QComboBox:hover, QLineEdit:hover, QSpinBox:hover {
    border-color: #475569;
}

QComboBox:focus, QLineEdit:focus, QSpinBox:focus {
    border-color: #14b8a6;
}

QComboBox::drop-down {
    subcontrol-origin: padding;
    subcontrol-position: top right;
    border: none;
    width: 26px;
}

QComboBox::down-arrow {
    image: url("__DOWN__");
    width: 11px;
    height: 11px;
    margin-right: 6px;
}

QSpinBox {
    padding-right: 22px;
}

QSpinBox::up-button {
    subcontrol-origin: border;
    subcontrol-position: top right;
    width: 20px;
    border-left: 1px solid #334155;
    border-top-right-radius: 6px;
    background-color: #151b24;
}

QSpinBox::down-button {
    subcontrol-origin: border;
    subcontrol-position: bottom right;
    width: 20px;
    border-left: 1px solid #334155;
    border-top: 1px solid #263042;
    border-bottom-right-radius: 6px;
    background-color: #151b24;
}

QSpinBox::up-button:hover, QSpinBox::down-button:hover {
    background-color: #243042;
}

QSpinBox::up-arrow {
    image: url("__UP__");
    width: 9px;
    height: 9px;
}

QSpinBox::down-arrow {
    image: url("__DOWN__");
    width: 9px;
    height: 9px;
}

QComboBox QAbstractItemView {
    background-color: #151b24;
    border: 1px solid #334155;
    selection-background-color: #0f766e;
    selection-color: #ffffff;
}

QSlider::groove:horizontal {
    background: #253042;
    height: 6px;
    border-radius: 3px;
}

QSlider::sub-page:horizontal {
    background: #14b8a6;
    height: 6px;
    border-radius: 3px;
}

QSlider::handle:horizontal {
    background: #f8fafc;
    border: 2px solid #14b8a6;
    width: 15px;
    height: 15px;
    margin: -5px 0;
    border-radius: 8px;
}

QSlider::handle:horizontal:hover {
    background: #ccfbf1;
}

QCheckBox {
    spacing: 8px;
    color: #d1d5db;
}

QCheckBox::indicator {
    width: 17px;
    height: 17px;
    border-radius: 5px;
    border: 1px solid #475569;
    background-color: #0d1117;
}

QCheckBox::indicator:checked {
    background-color: #0d9488;
    border-color: #2dd4bf;
}

QListWidget {
    background-color: #0d1117;
    border: 1px solid #283345;
    border-radius: 8px;
    padding: 4px;
}

QListWidget::item {
    padding: 8px 10px;
    border-radius: 6px;
    margin: 2px 0;
}

QListWidget::item:selected {
    background-color: #134e4a;
    color: #5eead4;
}

QListWidget::item:hover:!selected {
    background-color: #1e293b;
}

QScrollArea {
    border: none;
    background-color: transparent;
}

QScrollBar:vertical {
    background: #0d1117;
    width: 8px;
    border-radius: 4px;
}

QScrollBar::handle:vertical {
    background: #334155;
    border-radius: 4px;
    min-height: 24px;
}

QScrollBar::handle:vertical:hover {
    background: #475569;
}

QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
    height: 0;
}

QLabel#MutedHint {
    color: #94a3b8;
    font-size: 12px;
}

QLabel#ValuePill {
    background-color: #0d1117;
    border: 1px solid #283345;
    border-radius: 6px;
    padding: 2px 8px;
    color: #5eead4;
    font-weight: 700;
    min-width: 48px;
}

QFrame#InfoBanner {
    background-color: #102430;
    border: 1px solid #1e4b63;
    border-radius: 9px;
}
""").replace("__DOWN__", _CHEVRON_DOWN).replace("__UP__", _CHEVRON_UP)
