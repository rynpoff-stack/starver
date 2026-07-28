#!/usr/bin/env python3
"""
Перенаправляет запросы со старой версии приложения на новую.

CLI-команды:
  serve  — запустить сервер перенаправления
  check  — проверить, куда уйдёт запрос

Dashboard:
  starver-ui
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Iterable

from redirect_core import (
    AppRoute,
    RedirectService,
    SERVICE,
    load_routes_from_config,
    parse_listen_from_old,
    parse_route_pair,
)


def build_routes(args: argparse.Namespace) -> tuple[list[AppRoute], dict]:
    routes: list[AppRoute] = []
    listen: dict = {}

    if args.config:
        routes, listen = load_routes_from_config(Path(args.config))

    for pair in args.route or []:
        old, new = parse_route_pair(pair)
        routes.append(
            AppRoute(
                old=old,
                new=new,
                mode=args.mode,
                permanent=not args.temporary,
            )
        )

    if args.old and args.new:
        routes.append(
            AppRoute(
                old=args.old,
                new=args.new,
                mode=args.mode,
                permanent=not args.temporary,
            )
        )

    if not routes:
        return [], listen

    if args.mode or args.temporary:
        for route in routes:
            if args.mode:
                route.mode = args.mode
            if args.temporary:
                route.permanent = False

    return routes, listen


def cmd_check(routes: list[AppRoute], urls: Iterable[str], as_json: bool) -> int:
    route = routes[0]
    results = [route.explain(url) for url in urls]
    if as_json:
        print(json.dumps(results, ensure_ascii=False, indent=2))
    else:
        for item in results:
            print(f"Запрос:  {item['input']}")
            print(f"Старое:  {item['old_app']}")
            print(f"Новое:   {item['new_app']}")
            if item["mode"] == "redirect":
                print(f"Действие: HTTP {item['status']} перенаправление")
            else:
                print("Действие: прокси (клиент не меняет адрес)")
            print(f"Итог:    {item['output']}")
            print()
    return 0


def cmd_serve(
    routes: list[AppRoute],
    host: str | None,
    port: int | None,
    listen: dict,
    service: RedirectService | None = None,
) -> int:
    route = routes[0]
    listen_host = host or listen.get("host") or "127.0.0.1"
    listen_port = port or listen.get("port")

    if listen_port is None:
        _, listen_port = parse_listen_from_old(route.old, listen_host, 8080)

    svc = service or SERVICE

    print("=" * 50)
    print("  Перенаправление версий приложения")
    print("=" * 50)
    print(f"  Слушаем (старый адрес):  http://{listen_host}:{listen_port}")
    print(f"  Старое приложение:       {route.normalized_old()}")
    print(f"  Новое приложение:        {route.normalized_new()}")
    print(f"  Режим:                   {route.mode}")
    if route.mode == "redirect":
        print(f"  HTTP-код:                {'301' if route.permanent else '302'}")
    else:
        print("  Клиент шлёт на старый адрес, ответ приходит от нового приложения")
    print("=" * 50)
    print("  Ctrl+C — остановка")
    print()

    try:
        svc.start(route, listen_host, listen_port)
        while True:
            import time
            time.sleep(1)
    except KeyboardInterrupt:
        print("\nОстановка.")
    except RuntimeError as exc:
        print(f"Ошибка: {exc}", file=sys.stderr)
        return 1
    finally:
        svc.stop()
    return 0


def build_parser() -> argparse.ArgumentParser:
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("-c", "--config", help="JSON-файл с настройками.")
    common.add_argument(
        "-r",
        "--route",
        action="append",
        metavar="OLD->NEW",
        help="Маршрут: http://127.0.0.1:8080->http://127.0.0.1:9000",
    )
    common.add_argument("--old", help="URL старого приложения.")
    common.add_argument("--new", help="URL нового приложения.")
    common.add_argument(
        "--mode",
        choices=["proxy", "redirect"],
        default="proxy",
        help="proxy — тихо переслать на новое; redirect — HTTP 301/302.",
    )
    common.add_argument(
        "--temporary",
        action="store_true",
        help="Для redirect: HTTP 302 вместо 301.",
    )

    parser = argparse.ArgumentParser(
        description="Переводит запросы со старой версии приложения на новую.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "Примеры:\n"
            "  python version_redirect.py serve --old http://127.0.0.1:8080 --new http://127.0.0.1:9000 --port 8080\n"
            "  python version_redirect.py check --old http://127.0.0.1:8080 --new http://127.0.0.1:9000 /api/users?id=1\n"
            "  starver-ui"
        ),
    )

    subparsers = parser.add_subparsers(dest="command", required=True)

    check_parser = subparsers.add_parser("check", help="Показать, куда уйдёт запрос.", parents=[common])
    check_parser.add_argument("urls", nargs="+", help="Путь или URL запроса.")
    check_parser.add_argument("--json", action="store_true")

    serve_parser = subparsers.add_parser("serve", help="Запустить сервер на старом адресе.", parents=[common])
    serve_parser.add_argument("--host", default=None, help="IP для прослушивания.")
    serve_parser.add_argument("--port", type=int, default=None, help="Порт для прослушивания.")

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    routes, listen = build_routes(args)

    if not routes:
        parser.error("Укажите --old и --new, --route или --config.")

    if args.command == "check":
        return cmd_check(routes, args.urls, args.json)
    if args.command == "serve":
        return cmd_serve(routes, args.host, args.port, listen)
    parser.error(f"Неизвестная команда: {args.command}")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
