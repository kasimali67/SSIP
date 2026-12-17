"""Report whether the demo ports are in use, without any process or port cmdlets.

Usage, from the repo root:
    backend/.venv/Scripts/python -I backend/scripts/ports.py
"""
from __future__ import annotations

import socket
import sys

sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[union-attr]

PORTS = (8000, 3000)


def in_use(port: int) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.settimeout(1.0)
        return sock.connect_ex(("127.0.0.1", port)) == 0


def main() -> int:
    for port in PORTS:
        print(f"port {port}: {'in use' if in_use(port) else 'free'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
