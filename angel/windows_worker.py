"""Launch only the reviewed server worker in a standard, private Windows child."""

import ctypes
import hashlib
import os
import re
import subprocess
import sys
import threading
from contextlib import contextmanager
from pathlib import Path

from .enrollment import Refusal, worker_failure

_LOCK = threading.Lock()
POLICIES = {
    "AllSigned",
    "RemoteSigned",
    "Restricted",
    "Unrestricted",
    "Bypass",
    "Undefined",
    "Default",
}
ENV_KEYS = {
    "SYSTEMROOT",
    "WINDIR",
    "TEMP",
    "TMP",
    "PROGRAMDATA",
    "PROGRAMFILES",
    "COMPUTERNAME",
    "USERPROFILE",
    "SYSTEMDRIVE",
    "LOCALAPPDATA",
    "APPDATA",
    "USERNAME",
    "USERDOMAIN",
    "PUBLIC",
    "ALLUSERSPROFILE",
    "COMMONPROGRAMFILES",
    "COMMONPROGRAMFILES(X86)",
    "COMMONPROGRAMW6432",
    "PROGRAMFILES(X86)",
    "PROGRAMW6432",
    "USERDOMAIN_ROAMINGPROFILE",
    "HOMEDRIVE",
    "HOMEPATH",
    "OS",
    "PATHEXT",
    "PROCESSOR_ARCHITECTURE",
    "NUMBER_OF_PROCESSORS",
    "PROCESSOR_IDENTIFIER",
    "PROCESSOR_LEVEL",
    "PROCESSOR_REVISION",
    "PSEXECUTIONPOLICYPREFERENCE",
}


def child_environment():
    system = Path(os.environ["SystemRoot"]) / "System32"
    home = system / "WindowsPowerShell/v1.0"
    env = {k: v for k, v in os.environ.items() if k.upper() in ENV_KEYS}
    env["COMSPEC"] = str(system / "cmd.exe")
    env["PATH"] = os.pathsep.join(
        map(str, (system, system.parent, system / "Wbem", home))
    )
    env["PSModulePath"] = os.pathsep.join(
        map(
            str,
            (
                home / "Modules",
                Path(os.environ["ProgramFiles"]) / "WindowsPowerShell/Modules",
            ),
        )
    )
    return env


@contextmanager
def native_libraries():
    """Undo PyInstaller's DLL directory for the Windows child, then restore it."""
    if not getattr(sys, "frozen", False) or sys.platform != "win32":
        yield
        return
    with _LOCK:
        kernel = ctypes.WinDLL("kernel32", use_last_error=True)
        setdir = kernel.SetDllDirectoryW
        setdir.argtypes = [ctypes.c_wchar_p]
        setdir.restype = ctypes.c_int
        if not setdir(None):
            raise Refusal("worker.environment", status=ctypes.get_last_error())
        try:
            yield
        finally:
            if not setdir(sys._MEIPASS):
                raise Refusal("worker.environment", status=ctypes.get_last_error())


def native_run(command, **kwargs):
    """Use an OS working directory even when the UI was opened from removable media."""
    with native_libraries():
        return subprocess.run(
            command,
            check=False,
            env=child_environment(),
            cwd=str(Path(os.environ["SystemRoot"]) / "System32"),
            **kwargs,
        )


def read_policy(exe):
    """Read-only policy observation. Never change a policy or execute script text."""
    try:
        proc = native_run(
            [
                str(exe),
                "-NoLogo",
                "-NoProfile",
                "-NonInteractive",
                "-Command",
                "Get-ExecutionPolicy",
            ],
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            timeout=12,
            creationflags=subprocess.CREATE_NO_WINDOW,
        )
        policy = proc.stdout.decode("ascii", errors="ignore").strip()
        return policy if not proc.returncode and policy in POLICIES else "unavailable"
    except (OSError, subprocess.SubprocessError, Refusal):
        return "unavailable"


def diagnostic(proc, exe, script):
    failure = worker_failure(proc)
    failure.location = "UNC" if str(script).startswith("\\\\") else "local"
    failure.phase = (
        "inside-script" if b"ANGEL_" in (proc.stderr or b"") else "before-script-marker"
    )
    failure.process = "WindowsPowerShell"
    data = (
        ((proc.stderr or b"")[:16384] + b"\n" + (proc.stdout or b"")[:4096])
        .replace(b"\x00", b"")
        .decode("ascii", errors="ignore")
    )
    for attr, pattern in [
        ("category", r"CategoryInfo\s*:\s*([A-Za-z]{2,48})\b"),
        ("error_id", r"FullyQualifiedErrorId\s*:\s*([A-Za-z][A-Za-z0-9_.]{1,75})\b"),
    ]:
        m = re.search(pattern, data)
        if m and m[1] in {
            "SecurityError",
            "UnauthorizedAccess",
            "InvalidOperation",
            "InvalidArgument",
            "PermissionDenied",
            "ObjectNotFound",
            "CommandNotFoundException",
            "ResourceUnavailable",
            "InvalidData",
            "ParserError",
            "ParameterBindingValidationException",
            "PSSecurityException",
            "RuntimeException",
            "AccessDenied",
            "ParameterArgumentValidationError",
            "ParameterBindingException",
            "UnexpectedToken",
            "NotSpecified",
            "Modules_ModuleNotFound",
            "CouldNotAutoloadMatchingModule",
            "FileNotFoundException",
            "InvalidFileArgument",
        }:
            setattr(failure, attr, m[1])
    if not failure.line:
        m = re.search(r"Guest\.ps1:(\d{1,4}):\d+", data, re.IGNORECASE)
        if m:
            failure.line = int(m[1])
    if failure.stage in {
        "worker.exit",
        "worker.access",
        "worker.policy",
        "worker.restricted",
        "worker.unsigned",
        "worker.module",
    }:
        failure.policy = read_policy(exe)
        if failure.stage == "worker.policy" and failure.policy == "Restricted":
            failure.stage = "worker.restricted"
    return failure


def verify_worker(script):
    if not script.is_file():
        raise Refusal("worker.file")
    if getattr(sys, "frozen", False):
        from .worker_hash import DIGEST

        try:
            if hashlib.sha256(script.read_bytes()).hexdigest() != DIGEST:
                raise Refusal("worker.integrity")
        except OSError as exc:
            raise Refusal("worker.access", status=exc.winerror) from None
