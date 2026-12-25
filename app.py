#!/usr/bin/env python3
"""Entry point chính của PrivacyShield — mở ứng dụng điều khiển (không tự bật màn đen)."""

from __future__ import annotations

import sys

from PyQt6.QtGui import QFont
from PyQt6.QtNetwork import QLocalServer, QLocalSocket
from PyQt6.QtWidgets import QApplication

from privacy_shield import __app_name__
from privacy_shield.config import load_config
from privacy_shield.main_window import MainWindow
from privacy_shield.win_utils import enable_dpi_awareness

INSTANCE_SERVER_NAME = "PrivacyShield_SingleInstance_v3"


def _notify_existing_instance() -> bool:
    """Nếu đã có 1 tiến trình PrivacyShield đang chạy, báo nó hiện cửa sổ lên rồi trả về True."""
    sock = QLocalSocket()
    sock.connectToServer(INSTANCE_SERVER_NAME)
    if sock.waitForConnected(250):
        sock.write(b"SHOW\n")
        sock.waitForBytesWritten(250)
        sock.disconnectFromServer()
        return True
    return False


def main() -> int:
    enable_dpi_awareness()
    app = QApplication(sys.argv)
    app.setApplicationName(__app_name__)
    app.setQuitOnLastWindowClosed(False)
    app.setFont(QFont("Segoe UI", 10))

    # Ngăn mở song song nhiều bản gây tranh chấp phím tắt toàn cầu (Ctrl+Alt+B)
    if _notify_existing_instance():
        return 0

    server = QLocalServer()
    QLocalServer.removeServer(INSTANCE_SERVER_NAME)
    server.listen(INSTANCE_SERVER_NAME)

    cfg = load_config()
    win = MainWindow()

    def _on_new_conn() -> None:
        conn = server.nextPendingConnection()
        if conn is not None:
            conn.waitForReadyRead(100)
            conn.disconnectFromServer()
            win.restore_panel()

    server.newConnection.connect(_on_new_conn)

    if not cfg.start_minimized_to_tray:
        win.show()

    try:
        return app.exec()
    finally:
        server.close()
        QLocalServer.removeServer(INSTANCE_SERVER_NAME)


if __name__ == "__main__":
    raise SystemExit(main())
