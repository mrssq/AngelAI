"""Local enrollment diagnostics. Never persist CLI text, payloads or raw exceptions."""

import json
import os
import re
import secrets
import socket
from datetime import UTC, datetime
from pathlib import Path

from .catalog import Problem

STAGES = {
    "worker.start": "Windows could not launch the system PowerShell process.",
    "worker.exit": "PowerShell exited before returning inventory. See the local diagnostic record.",
    "worker.argument": "Windows PowerShell rejected the script path or its parameters.",
    "worker.parse": "Windows PowerShell rejected the script syntax.",
    "worker.environment": "Windows could not prepare the native worker environment.",
    "worker.module": "A required PowerShell module could not load.",
    "worker.access": "Windows denied access to the worker or one of its required resources.",
    "worker.unsigned": "The script requires a trusted publisher signature under the active policy.",
    "worker.restricted": "Script execution is restricted by Windows policy. An administrator must review the policy.",
    "worker.integrity": "The packaged PowerShell worker failed its integrity check.",
    "worker.file": "The packaged Guest.ps1 file is missing.",
    "worker.policy": "Windows PowerShell refused the script. Check its signature and applicable policy with the administrator.",
    "worker.timeout": "The guest inventory check timed out.",
    "worker.response": "The worker returned incomplete or invalid inventory.",
    "worker.payload": "The worker could not read the inventory request.",
    "worker.encoding": "PowerShell could not prepare its output stream.",
    "worker.legacy": "The worker is an older version. Check the complete application folder.",
    "cim.os": "Windows could not read Win32_OperatingSystem.",
    "cim.system": "Windows could not read Win32_ComputerSystem.",
    "cim.uuid": "Windows could not read the firmware UUID.",
    "identity.token": "The current Windows security token could not be read.",
    "identity.binding": "The local computer does not match its administrator enrollment.",
    "identity.name": "The computer name does not match the enrollment.",
    "identity.build": "The required Windows build is 26100.",
    "identity.product": "Windows must report Server or Domain Controller.",
    "identity.admin": "The guest process must have an elevated administrator token.",
    "network.query": "Windows could not read the adapter or address inventory.",
    "domain.scope": "The domain controller is outside the permitted lab scope.",
    "restart.query": "Windows could not read the restart indicators.",
    "inventory.features": "Get-WindowsFeature failed in Windows Server Manager.",
    "inventory.zones": "Get-DnsServerZone failed in the guest.",
    "inventory.domain": "Get-ADDomain failed in the guest.",
    "inventory.boot": "Windows did not supply a valid boot time.",
    "inventory.json": "PowerShell could not serialize inventory.",
    "snapshot.format": "Enter the verified snapshot name using 3–64 letters, digits, underscores or hyphens.",
    "request.invalid": "The enrollment data failed validation.",
    "listener.busy": "AngelAI cannot bind the local port 8472. Close any other AngelAI session first.",
    "listener.denied": "Windows denied the local listener on port 8472.",
    "storage.profile": "AngelAI could not open its private data folder.",
    "storage.database": "AngelAI could not open or migrate guest.sqlite. Preserve the database.",
    "ui.start": "The desktop interface failed during startup.",
    "ui.assets": "The packaged browser assets are missing.",
    "enrollment.ready": "Guest inventory and enrollment checks passed.",
}


class Refusal(Problem):
    def __init__(self, stage, *, status=None, line=None, detail=None):
        super().__init__("enrollment")
        self.stage = stage if stage in STAGES else "worker.start"
        self.status = status
        self.line = line
        self.detail = detail


# Parse only closed identifiers from the error stream. Never copy stderr into reports.
def inventory_timeout(error):
    refusal = Refusal("worker.timeout")
    data = (
        (error.stderr or b"")[:16384]
        .replace(b"\0", b"")
        .decode("ascii", errors="ignore")
    )
    phases = re.findall(r"(?m)^ANGEL_PROGRESS\|([a-z.]+)\r?$", data)
    refusal.phase = next(
        (
            phase
            for phase in reversed(phases)
            if phase in STAGES and phase != "enrollment.ready"
        ),
        "before-script-marker",
    )
    return refusal


def worker_failure(proc):
    err = (
        ((proc.stderr or b"")[:16384] + b"\n" + (proc.stdout or b"")[:4096])
        .replace(b"\0", b"")
        .decode("ascii", errors="ignore")
    )
    marker = re.search(r"(?m)^ANGEL_STAGE\|([a-z.]+)\|(\d{1,5})\|([a-z]+)\r?$", err)
    if marker and marker[1] in STAGES and marker[1] not in {"enrollment.ready"}:
        detail = (
            marker[3]
            if marker[3]
            in {"query", "missing", "denied", "mismatch", "runtime", "policy"}
            else None
        )
        return Refusal(
            marker[1], status=proc.returncode, line=int(marker[2]), detail=detail
        )
    compact = re.sub(r"\s+", "", err).lower()
    groups = (
        ("worker.restricted", ("runningscriptsisdisabled",)),
        (
            "worker.unsigned",
            ("isnotdigitallysigned", "notsigned", "untrustedpublisher"),
        ),
        (
            "worker.policy",
            (
                "pssecurityexception",
                "authorizationmanagercheckfailed",
                "about_execution_policies",
                "securityerror:",
            ),
        ),
        ("worker.access", ("unauthorizedaccess", "accessisdenied", "accessdenied")),
        (
            "worker.argument",
            (
                "parameterbinding",
                "parameterargument",
                "invalidargument",
                "invalidfileargument",
                "filedoesnotexist",
                "cannotvalidateargument",
            ),
        ),
        (
            "worker.parse",
            (
                "parsererror",
                "parseexception",
                "unexpectedtoken",
                "missingendcurlybrace",
            ),
        ),
        (
            "worker.module",
            (
                "commandnotfound",
                "couldnotautoloadmatchingmodule",
                "modules_modulenotfound",
                "couldnotloadfileorassembly",
            ),
        ),
    )
    for stage, indicators in groups:
        if any(word in compact for word in indicators):
            return Refusal(stage, status=proc.returncode)
    if proc.returncode in {3, 4, 5, 6}:
        return Refusal("worker.legacy", status=proc.returncode)
    return Refusal("worker.exit", status=proc.returncode)


def reserve(sock, port):
    try:
        if os.name == "nt":
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        sock.bind(("127.0.0.1", port))
        sock.listen()
    except OSError as error:
        code = getattr(error, "winerror", None) or error.errno
        raise Refusal(
            "listener.denied" if code in {10013, 13} else "listener.busy", status=code
        ) from error


def report(error):
    # Allow-listed text only, even on a validation error containing the user's input.
    if not isinstance(error, Refusal):
        error = Refusal("request.invalid")
    item = {
        "utc": datetime.now(UTC).isoformat(timespec="seconds"),
        "attempt": secrets.token_hex(5),
        "stage": error.stage,
        "result": "accepted" if error.stage == "enrollment.ready" else "refused",
        "message": STAGES[error.stage],
    }
    if error.detail:
        item["reason"] = error.detail
    for key in (
        "policy",
        "category",
        "error_id",
        "location",
        "phase",
        "script_zone",
        "process",
    ):
        value = getattr(error, key, None)
        if value:
            item[key] = value
    for key, value in [("exit", error.status), ("worker_line", error.line)]:
        if type(value) is int:
            item[key] = value
    explanation = f"[{error.stage}] {item['message']}"
    if error.detail:
        explanation += f" ({error.detail})"
    for key in (
        "policy",
        "category",
        "error_id",
        "location",
        "phase",
        "script_zone",
        "process",
    ):
        if key in item:
            explanation += f"\n{key} = {item[key]}"
    if error.line:
        explanation += f"\nGuest.ps1 line {error.line}"
    if error.status is not None:
        explanation += f"\nCode {error.status}"
    try:
        folder = Path(os.environ["LOCALAPPDATA"]) / "AngelAI"
        folder.mkdir(exist_ok=True)
        path = folder / "enrollment.jsonl"
        with path.open("a", encoding="utf8") as stream:
            stream.write(json.dumps(item, ensure_ascii=True) + "\n")
        explanation += "\n\nDetails in %LOCALAPPDATA%\\AngelAI\\enrollment.jsonl"
    except (KeyError, OSError):
        explanation += "\nThe local log could not be written."
    return explanation
