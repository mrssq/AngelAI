"""Reproduce notices from installed, locked packages."""

import json
from importlib import metadata
from pathlib import Path

root = Path(__file__).resolve().parents[1]
out = root / "docs" / "LICENSES"
out.mkdir(exist_ok=True)
lines = []
for name in [
    "react",
    "react-dom",
    "lucide-react",
    "scheduler",
    "@fontsource-variable/inter",
    "@fontsource-variable/noto-sans-arabic",
]:
    folder = root / "node_modules" / name
    info = json.loads((folder / "package.json").read_text(encoding="utf8"))
    dest = name.replace("/", "-").strip("@") + ".txt"
    (out / dest).write_bytes((folder / "LICENSE").read_bytes())
    lines.append(f"| {name} | {info['version']} | [License](LICENSES/{dest}) |")
for dist in metadata.distributions():
    name = dist.metadata["Name"]
    files = [
        p
        for p in dist.files or []
        if p.name.upper().startswith(("LICENSE", "COPYING")) and ".dist-info" in str(p)
    ]
    if not files:
        continue
    dest = name + ".txt"
    (out / dest).write_bytes(
        b"\n\n".join(Path(dist.locate_file(p)).read_bytes() for p in files)
    )
    lines.append(f"| {name} | {dist.version} | [License](LICENSES/{dest}) |")
(root / "docs" / "THIRD_PARTY.md").write_text(
    """# Third-party notices

The UI uses React, React DOM, Scheduler, Lucide and locally served Inter and Noto Sans Arabic fonts. See package-lock.json for build tools and uv.lock for Python packages. The table also includes development dependencies. Regenerate it with the locked environment using tools/notices.py.

The Windows client demo includes [CPython](LICENSES/CPython.txt), [OpenSSL](LICENSES/OpenSSL-3.txt), [libffi](LICENSES/libffi.txt), [Tcl](LICENSES/Tcl-8.6.txt) and [Tk](LICENSES/Tk.txt). The Visual C++ runtime is a system prerequisite. The demo and source archive omit model weights. Separate full builds use Qwen2.5, llama.cpp and LLVM OpenMP. Review and supply the applicable upstream notices before redistributing any full build. See [component review](RESEARCH.md).

| Component | Installed version | License text |
|---|---|---|
"""
    + "\n".join(sorted(lines))
    + "\n",
    encoding="utf8",
)
