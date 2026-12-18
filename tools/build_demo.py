"""Build a weight-free, simulation-only Windows client folder in a fresh directory."""

import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main():
    if sys.platform != "win32" or sys.getwindowsversion().product_type != 1:
        raise SystemExit("Build on a Windows client")
    if not (ROOT / "dist/index.html").is_file():
        raise SystemExit("Run npm ci and npm run build first")
    dest = ROOT / ".local/demo"
    dest.mkdir(parents=True, exist_ok=False)
    subprocess.run(
        [
            sys.executable,
            "-m",
            "PyInstaller",
            "--windowed",
            "--onedir",
            "--name",
            "AngelAI-Demo",
            "--distpath",
            str(dest),
            "--workpath",
            str(dest / "work"),
            "--specpath",
            str(dest),
            "--paths",
            str(ROOT),
            "--add-data",
            str(ROOT / "dist") + ";dist",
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
            "tools/demo_entry.py",
        ],
        cwd=ROOT,
        check=True,
    )
    folder = dest / "AngelAI-Demo"
    # Windows and the installed Visual C++ runtime supply these libraries.
    for item in (folder / "_internal").iterdir():
        if (
            item.name.lower().startswith(("api-ms-win-", "vcruntime", "ucrtbase."))
            and item.suffix.lower() == ".dll"
        ):
            item.unlink()
    shutil.copytree(ROOT / "docs/LICENSES", folder / "docs/LICENSES")
    for name in ["THIRD_PARTY.md", "RESEARCH.md", "DEMO.md", "COMPARISON.csv"]:
        shutil.copyfile(ROOT / "docs" / name, folder / "docs" / name)
    for name in ["LICENSE", "SECURITY.md", "DEMO-START.txt"]:
        if (ROOT / name).exists():
            shutil.copyfile(ROOT / name, folder / name)
    for p in folder.rglob("*"):
        if p.is_file() and p.suffix.lower() in {
            ".ps1",
            ".gguf",
            ".sqlite",
            ".env",
            ".log",
        }:
            raise RuntimeError(f"Unexpected payload: {p.name}")
    print(folder)


if __name__ == "__main__":
    main()
