#!/usr/bin/env python3
"""Команда starver-ui — запуск dashboard на localhost."""

from __future__ import annotations

import argparse

from dashboard import run_dashboard


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Запустить Starver Dashboard на localhost.",
    )
    parser.add_argument("--host", default="127.0.0.1", help="Адрес dashboard (по умолчанию: 127.0.0.1)")
    parser.add_argument("--port", type=int, default=7860, help="Порт dashboard (по умолчанию: 7860)")
    args = parser.parse_args()
    run_dashboard(host=args.host, port=args.port)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
