"""No generic command or target parameter. Simulation never starts a subprocess."""

import json
import os
import subprocess
from pathlib import Path

from pydantic import Field

from .catalog import READ, Problem, Step, Strict
from .enrollment import Refusal
from .migrations import upgrade
from .storage import connect
from .windows_worker import diagnostic, native_run, verify_worker


def local_id():
    import winreg

    with winreg.OpenKey(
        winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\Cryptography"
    ) as k:
        return winreg.QueryValueEx(k, "MachineGuid")[0].lower()


def local_binding(uid, name):
    import hashlib

    return hashlib.sha256((uid.lower() + "/" + name.upper()).encode()).hexdigest()


def ensure_enrolled(e):
    import winreg

    if (
        not e.authorized
        or e.computer.upper() != os.environ["COMPUTERNAME"].upper()
        or e.uuid.lower() != local_id()
    ):
        raise Refusal("identity.binding")
    with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\AngelAI") as k:
        if winreg.QueryValueEx(k, "Enrollment")[0] != local_binding(e.uuid, e.computer):
            raise Refusal("identity.binding")


SCRIPT = Path(__file__).resolve().parent / "Guest.ps1"


class Enrollment(Strict):
    uuid: str
    computer: str = Field(pattern=r"^[a-zA-Z0-9-]{1,15}$")
    snapshot: str | None = Field(default=None, pattern=r"^[A-Za-z0-9_-]{3,64}$")
    authorized: bool


class Simulator:
    simulated = True
    target = "Windows Server 2025"
    identity = "simulation"
    actor = "local-demo"

    def __init__(self, path):
        self.path = path
        upgrade(path, True)

    def facts(self):
        with connect(self.path) as db:
            entries = {
                k: json.loads(v) for k, v in db.execute("select * from resources")
            }
        return {
            "server": self.target,
            "build": "simulation",
            "roles": [v["role"] for k, v in entries.items() if k.startswith("role/")],
            "domain": next(
                (v["domain"] for k, v in entries.items() if k.startswith("forest/")),
                None,
            ),
            "zones": [
                v["domain"]
                for k, v in entries.items()
                if k.startswith(("zone/", "forest/"))
            ],
            "restart": False,
        }

    def inspect(self, s):
        f = self.facts()
        if s.kind in READ:
            if s.kind == "inventory":
                return f
            if s.kind == "directory":
                return {"domain": f["domain"]}
            if s.kind == "firewall":
                return {
                    "enabled": self.inspect(Step(kind="enable_firewall"))["present"]
                }
            return {"source": "simulation", "observations": []}
        if s.kind == "zone" and s.args["domain"] in f["zones"]:
            return {"present": True}
        if s.kind == "forest" and f["domain"] and s.args["domain"] != f["domain"]:
            raise Problem("conflict")
        with connect(self.path) as db:
            item = db.execute(
                "select value from resources where id=?", (s.key(),)
            ).fetchone()
            if item and json.loads(item[0]) != s.args:
                raise Problem("conflict")
            if s.kind == "scope" and not item:
                for row in db.execute(
                    "select value from resources where id like 'scope/%'"
                ):
                    if (
                        json.loads(row[0])["start"].rsplit(".", 1)[0]
                        == s.args["start"].rsplit(".", 1)[0]
                    ):
                        raise Problem("conflict")
        return {"present": bool(item)}

    def apply(self, s):
        if s.kind in READ:
            raise Problem("unsupported")
        with connect(self.path) as db:
            db.execute(
                "insert into resources values(?,?)", (s.key(), json.dumps(s.args))
            )
        return False


class Guest:
    simulated = False

    def __init__(self, enrollment: Enrollment):
        if (
            os.name != "nt"
            or not enrollment.authorized
            or enrollment.computer.upper() == "REPLACE-ME"
        ):
            raise Problem("enrollment")
        ensure_enrolled(enrollment)
        self.enrollment = enrollment
        self.identity = local_binding(enrollment.uuid, enrollment.computer)
        self.target = enrollment.computer
        self.initial = self._call("inspect", Step(kind="inventory"), enrolling=True)
        self.actor = self.initial["operator"]

    def _call(self, mode, s, *, enrolling=False):
        verify_worker(SCRIPT)
        checked = Step.model_validate(s.model_dump())
        payload = {
            "binding": self.identity,
            "mode": mode,
            "step": checked.model_dump(),
            "computer": self.target,
        }
        exe = (
            Path(os.environ["SystemRoot"])
            / "System32/WindowsPowerShell/v1.0/powershell.exe"
        )
        interactive = mode == "apply" and s.kind == "forest"
        # Domain passes strict validation and the guest script checks it again.
        flags = ["-NoProfile", "-NoLogo"] + ([] if interactive else ["-NonInteractive"])
        command = [
            str(exe),
            *flags,
            "-File",
            str(SCRIPT),
            "-Payload",
            json.dumps(payload, separators=(",", ":")).encode().hex(),
        ]
        try:
            proc = native_run(
                command,
                creationflags=subprocess.CREATE_NEW_CONSOLE
                if interactive
                else subprocess.CREATE_NO_WINDOW,
                **(
                    {}
                    if interactive
                    else dict(
                        stdin=subprocess.DEVNULL,
                        stdout=subprocess.PIPE,
                        stderr=subprocess.PIPE,
                    )
                ),
                timeout=1800
                if mode == "apply"
                else (600 if s.kind == "inventory" else 180),
            )
            if proc.returncode:
                if interactive:
                    raise Problem("promotion_failed")
                if enrolling:
                    raise diagnostic(proc, exe, SCRIPT)
                raise Problem(
                    {3: "enrollment", 4: "conflict", 5: "prerequisite"}.get(
                        proc.returncode, "guest"
                    )
                )
            if interactive:
                return {"restart": True}
            try:
                out = json.loads(proc.stdout.decode("utf-8-sig"))
            except (UnicodeError, ValueError):
                if enrolling:
                    raise Refusal("worker.response") from None
                raise
            if enrolling and not (
                isinstance(out, dict)
                and isinstance(out.get("operator"), str)
                and out["operator"].strip()
                and isinstance(out.get("server"), str)
                and out["server"].upper() == self.target.upper()
                and out.get("build") == "26100"
                and isinstance(out.get("roles"), list)
                and isinstance(out.get("zones"), list)
                and isinstance(out.get("restart"), bool)
                and "domain" in out
                and out.get("boot")
            ):
                raise Refusal("worker.response")
            if not isinstance(out, dict) or not out:
                raise Problem("guest")
            return out
        except subprocess.TimeoutExpired as error:
            if enrolling:
                from .enrollment import inventory_timeout

                raise inventory_timeout(error) from None
            raise Problem("interrupted") from None
        except (ValueError, OSError) as error:
            if enrolling:
                raise Refusal(
                    "worker.start", status=getattr(error, "winerror", None)
                ) from None
            raise Problem("guest") from None

    def facts(self):
        return self._call("inspect", Step(kind="inventory"))

    def inspect(self, s):
        return self._call("inspect", s)

    def apply(self, s):
        return self._call("apply", s)["restart"]
