import argparse
import ctypes
import os
import secrets
import socket
import sys
import threading
import webbrowser
from pathlib import Path

import uvicorn

from angel.adapters import Enrollment, Guest, Simulator
from angel.api import create_app
from angel.catalog import Problem
from angel.engine import Engine
from angel.enrollment import Refusal, report, reserve

ROOT = Path(__file__).resolve().parent


def server_launch():
    return (
        getattr(sys, "frozen", False)
        and sys.platform == "win32"
        and sys.getwindowsversion().product_type in (2, 3)
    )


def main():
    parser = argparse.ArgumentParser(
        description="Start AngelAI in simulation or in an enrolled Windows Server lab guest"
    )
    parser.add_argument(
        "--guest",
        type=Path,
        help="Path to operator enrollment inside the approved guest",
    )
    parser.add_argument(
        "--enroll",
        action="store_true",
        help="Interactive enrollment inside the dedicated VM",
    )
    parser.add_argument("--no-browser", action="store_true")
    parser.add_argument(
        "--ui-test", action="store_true", help="Temporary browser-test simulation"
    )
    args = parser.parse_args()
    if server_launch() and not (args.guest or args.ui_test):
        # A server launch must pass real enrollment, never silently simulate.
        if not args.enroll:
            sys.argv.append("--enroll")
        if not ctypes.windll.shell32.IsUserAnAdmin():
            start = ctypes.windll.shell32.ShellExecuteW
            start.restype = ctypes.c_void_p
            result = start(
                None,
                "runas",
                sys.executable,
                "--enroll",
                str(Path(sys.executable).parent),
                1,
            )
            if not result or result <= 32:
                raise Refusal("identity.admin")
            return
        args.enroll = True
    if args.ui_test and (args.guest or args.enroll):
        parser.error("UI tests require simulation")
    if not (ROOT / "dist/index.html").is_file():
        if args.enroll or args.guest:
            raise Refusal("ui.assets")
        parser.error("Run npm ci and npm run build first.")
    if args.enroll:
        from angel.desktop import confirm_lab

        enrollment = confirm_lab()
    port = 8473 if args.ui_test else 8472
    with socket.socket() as sock:
        reserve(sock, port)
        try:
            folder = (
                Path(os.environ["LOCALAPPDATA"]) / "AngelAI"
                if getattr(sys, "frozen", False)
                else ROOT / ".local"
            )
            folder.mkdir(exist_ok=True)
        except (KeyError, OSError) as error:
            raise Refusal("storage.profile") from error
        path = folder / (
            "ui-" + secrets.token_hex(6) + ".sqlite"
            if args.ui_test
            else "guest.sqlite"
            if args.guest or args.enroll
            else "simulation.sqlite"
        )
        try:
            from angel.desktop import start_inventory

            load_guest = (
                start_inventory
                if getattr(sys, "frozen", False) and args.enroll and not args.no_browser
                else Guest
            )
            adapter = (
                load_guest(
                    enrollment
                    if args.enroll
                    else Enrollment.model_validate_json(args.guest.read_bytes())
                )
                if args.guest or args.enroll
                else Simulator(path)
            )
        except Refusal:
            raise
        except (Problem, OSError, ValueError) as error:
            if args.enroll or args.guest:
                raise Refusal("request.invalid") from error
            raise
        try:
            engine = Engine(path, adapter)
        except Exception as error:
            if args.enroll or args.guest:
                raise Refusal("storage.database") from error
            raise
        if not adapter.simulated:
            report(Refusal("enrollment.ready"))
        key = (
            os.environ.pop("ANGEL_TEST_SESSION")
            if args.ui_test
            else secrets.token_urlsafe(32)
        )
        app = create_app(engine, key, port)
        url = f"http://127.0.0.1:{port}/#" + key
        server = uvicorn.Server(
            uvicorn.Config(app, access_log=False, log_level="warning", log_config=None)
        )
        if getattr(sys, "frozen", False) and not args.ui_test and not args.no_browser:
            from angel.desktop import control

            return control(server, sock, url, engine)
        if not args.ui_test:
            print(
                "Simulation only."
                if adapter.simulated
                else "ENROLLED GUEST " + adapter.target,
                flush=True,
            )
            print("Private launch link for this session only\n" + url, flush=True)
        if not args.no_browser:
            threading.Timer(1, webbrowser.open, args=(url,)).start()
        server.run(sockets=[sock])


if __name__ == "__main__":
    try:
        main()
    except (Exception, SystemExit) as error:
        if isinstance(error, SystemExit) and error.code == 0:
            raise
        live = "--enroll" in sys.argv or "--guest" in sys.argv
        if live:
            failure = (
                error
                if isinstance(error, Refusal)
                else Refusal(
                    "request.invalid"
                    if isinstance(error, (ValueError, SystemExit))
                    else "ui.start"
                )
            )
            message = "Guest startup stopped.\n" + report(failure)
        else:
            message = "Startup failed. Close an existing instance and check the application files."
        if not getattr(sys, "frozen", False):
            if live:
                raise SystemExit(message) from None
            raise
        if "--ui-test" not in sys.argv and "--no-browser" not in sys.argv:
            ctypes.windll.user32.MessageBoxW(None, message, "AngelAI", 16)
        raise SystemExit(1)
