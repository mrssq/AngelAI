# Third-party notices

The UI uses React, React DOM, Scheduler, Lucide and locally served Inter and Noto Sans Arabic fonts. See package-lock.json for build tools and uv.lock for Python packages. The table also includes development dependencies. Regenerate it with the locked environment using tools/notices.py.

The Windows client demo includes [CPython](LICENSES/CPython.txt), [OpenSSL](LICENSES/OpenSSL-3.txt), [libffi](LICENSES/libffi.txt), [Tcl](LICENSES/Tcl-8.6.txt) and [Tk](LICENSES/Tk.txt). The Visual C++ runtime is a system prerequisite.

Keep the license directory with the Windows demo. It covers [Vite's module preload helper](LICENSES/vite.txt), the [Expat parser](LICENSES/Expat.txt) and [libmpdec](LICENSES/libmpdec.txt). The latter two notices come from the CPython 3.11.16 [Expat distribution](https://github.com/python/cpython/blob/v3.11.16/Modules/expat/COPYING) and [decimal sources](https://github.com/python/cpython/blob/v3.11.16/Modules/_decimal/libmpdec/mpdecimal.c). [SQLite](https://www.sqlite.org/copyright.html) is in the public domain. The [PyInstaller bootloader exception](https://pyinstaller.org/en/stable/license.html) covers packaging the application. The unmodified [certifi 2026.11.20 source distribution](https://pypi.org/project/certifi/2026.11.20/#files) is available under [MPL 2.0](https://www.mozilla.org/MPL/2.0/). The public CA bundle is included as plain text in the demo.

The UI uses unmodified font files under the SIL Open Font License. Lucide includes icons derived from Feather. Both sets of icon notices are in the Lucide license below.

The demo and source archive omit model weights. Separate full builds use Qwen2.5, llama.cpp and LLVM OpenMP. Review and supply the applicable upstream notices before redistributing any full build. See [component review](RESEARCH.md).

| Component | Installed version | License text |
|---|---|---|
| @fontsource-variable/inter | 5.3.2 | [License](LICENSES/fontsource-variable-inter.txt) |
| @fontsource-variable/noto-sans-arabic | 5.3.1 | [License](LICENSES/fontsource-variable-noto-sans-arabic.txt) |
| Pygments | 2.21.0 | [License](LICENSES/Pygments.txt) |
| altgraph | 0.17.5 | [License](LICENSES/altgraph.txt) |
| annotated-doc | 0.0.7 | [License](LICENSES/annotated-doc.txt) |
| annotated-types | 0.8.0 | [License](LICENSES/annotated-types.txt) |
| anyio | 4.16.0 | [License](LICENSES/anyio.txt) |
| certifi | 2026.11.20 | [License](LICENSES/certifi.txt) |
| click | 8.5.1 | [License](LICENSES/click.txt) |
| colorama | 0.4.6 | [License](LICENSES/colorama.txt) |
| fastapi | 0.168.0 | [License](LICENSES/fastapi.txt) |
| h11 | 0.16.0 | [License](LICENSES/h11.txt) |
| httpcore | 1.0.9 | [License](LICENSES/httpcore.txt) |
| httpx | 0.29.0 | [License](LICENSES/httpx.txt) |
| idna | 3.22 | [License](LICENSES/idna.txt) |
| iniconfig | 2.3.1 | [License](LICENSES/iniconfig.txt) |
| lucide-react | 1.91.0 | [License](LICENSES/lucide-react.txt) |
| opentelemetry-api | 1.46.1 | [License](LICENSES/opentelemetry-api.txt) |
| packaging | 26.4 | [License](LICENSES/packaging.txt) |
| pefile | 2024.8.26 | [License](LICENSES/pefile.txt) |
| pluggy | 1.7.0 | [License](LICENSES/pluggy.txt) |
| pydantic | 2.14.4 | [License](LICENSES/pydantic.txt) |
| pydantic_core | 2.50.5 | [License](LICENSES/pydantic_core.txt) |
| pyinstaller | 6.22.3 | [License](LICENSES/pyinstaller.txt) |
| pyinstaller-hooks-contrib | 2026.11 | [License](LICENSES/pyinstaller-hooks-contrib.txt) |
| pytest | 9.2.0 | [License](LICENSES/pytest.txt) |
| pywin32-ctypes | 0.2.3 | [License](LICENSES/pywin32-ctypes.txt) |
| react | 19.3.1 | [License](LICENSES/react.txt) |
| react-dom | 19.3.1 | [License](LICENSES/react-dom.txt) |
| ruff | 0.17.7 | [License](LICENSES/ruff.txt) |
| scheduler | 0.28.0 | [License](LICENSES/scheduler.txt) |
| setuptools | 84.2.1 | [License](LICENSES/setuptools.txt) |
| starlette | 1.10.0 | [License](LICENSES/starlette.txt) |
| typing-inspection | 0.4.5 | [License](LICENSES/typing-inspection.txt) |
| typing_extensions | 4.16.0 | [License](LICENSES/typing_extensions.txt) |
| uvicorn | 0.56.0 | [License](LICENSES/uvicorn.txt) |
