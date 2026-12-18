"""Build a console-free Windows distribution and copy verified offline assets."""

import os
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

from tools.offline_assets import AI, ARCHIVE, MODEL, ROOT, WEIGHTS, checksum

root = Path(__file__).resolve().parents[1]
build = ROOT / "build"
target = ROOT / "portable"


def main():
    from angel.worker_hash import DIGEST
    if checksum(root / "angel/Guest.ps1") != DIGEST:
        raise SystemExit("Review Guest.ps1 and refresh angel/worker_hash.py before packaging")
    if not (root / "dist/index.html").is_file():
        raise SystemExit("Build UI first")
    if checksum(AI / MODEL) != WEIGHTS or checksum(ROOT / "llama.zip") != ARCHIVE:
        raise SystemExit("Run tools/offline_assets.py")
    subprocess.run(
        [
            sys.executable,
            "-m",
            "PyInstaller",
            "--noconfirm",
            "--windowed",
            "--onedir",
            "--name",
            "AngelAI",
            "--distpath",
            str(target),
            "--workpath",
            str(build),
            "--specpath",
            str(ROOT),
            "--add-data",
            str(root / "dist") + ";dist",
            "--add-data",
            str(root / "angel/Guest.ps1") + ";angel",
            "--collect-submodules",
            "uvicorn",
            "--hidden-import",
            "fastapi",
            "--hidden-import",
            "tkinter",
            "--exclude-module",
            "pytest",
            "--exclude-module",
            "setuptools",
            "--noupx",
            str(root / "launch.py"),
        ],
        cwd=root,
        check=True,
    )
    portable = target / "AngelAI"
    dest = portable / "Offline AI"
    dest.mkdir(exist_ok=True)
    with zipfile.ZipFile(ROOT / "llama.zip") as z:
        for n in z.namelist():
            name = Path(n).name
            if (
                name
                in [
                    "llama-server.exe",
                    "llama-server-impl.dll",
                    "llama-common.dll",
                    "llama.dll",
                    "ggml-base.dll",
                    "ggml.dll",
                    "mtmd.dll",
                    "libomp.dll",
                    "LICENSE-LLVM-OpenMP",
                ]
                or name.startswith("ggml-cpu-")
                and name.endswith(".dll")
            ):
                (dest / name).write_bytes(z.read(n))
    # App-local x64 runtime for llama.cpp on a clean Server installation.
    for name, digest in {
        "msvcp140.dll": "7c26614e1d733892c2deac7e245ce115504b1d80592dd0a01b08e3e5a55f89ca",
        "vcruntime140.dll": "d1f4225df2cd877dbf130d5668a021dce3f94118455ff5ec952061c30afc9ce7",
        "vcruntime140_1.dll": "a7146c08f89fe5b04541ab507cdb59ff7b44534d4ba3c668a426c6450a03434e",
    }.items():
        src = Path(os.environ["SystemRoot"]) / "System32" / name
        if checksum(src) != digest:
            raise RuntimeError("Review the Microsoft x64 runtime version before packaging " + name)
        shutil.copyfile(src, dest / name)
    shutil.copyfile(AI / MODEL, dest / MODEL)
    if checksum(dest / MODEL) != WEIGHTS:
        raise RuntimeError("Weights changed")
    (portable / "Start enrolled guest.cmd").write_text(
        '@echo off\ncd /d "%~dp0"\n".\\AngelAI.exe" --enroll\n', encoding="ascii"
    )
    print("Built", portable)


if __name__ == "__main__":
    main()
