"""Stage the signed-in lab launcher with a pinned file list. Windows x64 only."""

import hashlib
import os
import shutil
import subprocess
import sys
from pathlib import Path


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def media(build, ai, output):
    files = output / "Server Files"
    if files.exists():
        raise FileExistsError("Choose an empty output directory")
    shutil.copytree(build, files)
    if not (files / "Offline AI").exists():
        shutil.copytree(ai, files / "Offline AI")
    from angel.offline import SHA, WEIGHT
    from angel.worker_hash import DIGEST

    manifest = output / "server.sha256"
    entries = {
        p.relative_to(files).as_posix(): digest(p)
        for p in sorted(files.rglob("*"))
        if p.is_file()
    }
    if (
        entries["_internal/angel/Guest.ps1"] != DIGEST
        or entries["Offline AI/" + WEIGHT] != SHA
    ):
        raise RuntimeError("Unexpected worker or model. Deployment stopped.")
    manifest.write_text(
        "".join(
            entries[n] + "  " + n + "\n"
            for n in sorted(entries, key=lambda name: (name != "AngelAI.exe", name))
        ),
        encoding="utf8",
    )
    target = output / "AngelAI Server.exe"
    compiler = (
        Path(os.environ["SystemRoot"]) / "Microsoft.NET/Framework64/v4.0.30319/csc.exe"
    )
    subprocess.run(
        [
            str(compiler),
            "/nologo",
            "/target:winexe",
            "/platform:x64",
            "/reference:System.Management.dll",
            "/reference:System.Windows.Forms.dll",
            "/win32manifest:" + str(Path("tools/Server.manifest").resolve()),
            "/resource:" + str(manifest) + ",payload.sha256",
            "/out:" + str(target),
            str(Path("tools/Server.cs").resolve()),
        ],
        check=True,
    )
    print("Pinned", len(entries), "files", digest(target), flush=True)


if __name__ == "__main__":
    media(*(Path(arg).resolve() for arg in sys.argv[1:]))
