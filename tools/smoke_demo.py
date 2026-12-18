"""Probe a fresh demo build on a Windows client without submitting changes."""

import json
import os
import secrets
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path


def main():
    exe = Path(sys.argv[1]).resolve(strict=True)
    if (
        sys.platform != "win32"
        or sys.getwindowsversion().product_type != 1
        or not __debug__
    ):
        raise SystemExit("Requires a Windows client with assertions enabled")
    key = secrets.token_hex(32)
    origin = "http://127.0.0.1:8473"
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))

    def call(path, payload=None, auth=True):
        headers = {"Content-Type": "application/json"}
        if auth:
            headers["Authorization"] = "Bearer " + key
        req = urllib.request.Request(
            origin + path,
            headers=headers,
            data=json.dumps(payload).encode() if payload is not None else None,
        )
        with opener.open(req, timeout=5) as res:
            return res.read()

    with tempfile.TemporaryDirectory() as state:
        env = {
            k: v
            for k, v in os.environ.items()
            if k.upper()
            in {
                "SYSTEMROOT",
                "WINDIR",
                "SYSTEMDRIVE",
                "PROGRAMFILES",
                "USERPROFILE",
                "COMPUTERNAME",
                "USERNAME",
                "PROGRAMDATA",
            }
        }
        env.update(
            ANGEL_TEST_SESSION=key,
            LOCALAPPDATA=state,
            TEMP=state,
            TMP=state,
            PATH=os.environ["SystemRoot"] + r"\System32",
        )
        process = subprocess.Popen(
            [str(exe), "--ui-test", "--no-browser"], env=env, cwd=state
        )
        try:
            for _ in range(120):
                assert process.poll() is None, "Demo exited before startup"
                try:
                    initial = json.loads(call("/api/state"))
                    break
                except urllib.error.HTTPError:
                    raise
                except OSError:
                    time.sleep(0.25)
            else:
                raise RuntimeError("Demo startup timed out")
            assert initial["simulated"] and initial["defaultProvider"] == "local"
            assert (
                not initial["history"]
                and not initial["providers"]["offline"]["configured"]
            )
            assert b"AngelAI" in call("/", auth=False)
            try:
                call("/api/state", auth=False)
            except urllib.error.HTTPError as error:
                assert error.code == 403
            else:
                raise AssertionError("Missing session was accepted")
            preview = json.loads(
                call(
                    "/api/plans",
                    {
                        "text": "Create DNS zone demo.test",
                        "conversation": "smoke",
                        "provider": "local",
                    },
                )
            )
            assert preview["simulated"] and preview["status"] == "preview"
            assert [s["kind"] for s in preview["steps"]] == ["role", "zone"]
            call("/api/plans/" + preview["id"] + "/cancel", {})
            assert json.loads(call("/api/state"))["history"][0]["status"] == "cancelled"
            print(
                "Demo passed: simulation, UI, session enforcement, DNS preview and cancellation."
            )
        finally:
            if process.poll() is None:
                process.terminate()
            process.wait(timeout=10)


if __name__ == "__main__":
    main()
