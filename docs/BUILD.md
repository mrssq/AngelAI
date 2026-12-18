# Build and verification

Use a fresh Windows x64 client checkout. The tested toolchain was CPython 3.11.16 x64 with Tcl/Tk, uv 0.12.7, Node.js 22.14.0 and npm 10.9.2. Have Python 3.11 installed before setup. Use Google Chrome for Playwright. Keep the checkout private and free of local data.

## Source

`Setup.cmd` installs Python dependencies from `uv.lock` and builds the browser application on first use. The manual equivalent for a clean build follows.

~~~powershell
uv sync --locked --python 3.11 --no-python-downloads
npm.cmd ci --no-audit --no-fund
npm.cmd run build
.\.venv\Scripts\python.exe launch.py
~~~

Stop the launcher with Ctrl+C. After editing the UI always rerun the build. Only the compiled `dist` directory is served. For a cached rebuild with populated caches, pass `--offline` to both uv sync and npm ci. Use the correct cache paths if setup populated `.local\uv` and `.local\npm`.

## Checks without a server

Keep `ANGEL_AUTHORIZED_READ_TEST` unset. Tests use temporary state. The browser suite reserves port 8473 and writes screenshots under `.local`.

~~~powershell
uv pip check
.\.venv\Scripts\python.exe -m pytest -q -rs
.\.venv\Scripts\ruff.exe check --select E9,F,B023 angel launch.py tools tests
npm.cmd run build
npm.cmd test
~~~

The optional guest test reads an enrolled server. Never set its environment variable on a workstation or shared runner. The test requires separate authorization and a private enrollment file.

## Windows client demo

Build without administrator privileges on a Windows client. A system Microsoft Visual C++ v14 x64 runtime is required. The builder expects a new output directory and takes the UI from `dist`. If rebuilding, move your old `.local\demo` aside first.

~~~powershell
.\.venv\Scripts\python.exe -m tools.build_demo
.\.venv\Scripts\python.exe -m tools.smoke_demo ".local\demo\AngelAI-Demo\AngelAI-Demo.exe"
~~~

Distribute the entire `AngelAI-Demo` folder only after reviewing the notices and license. The client entry point rejects guest switches and Windows Server. Its build omits `Guest.ps1`, model weights and llama.cpp. The smoke test uses an isolated profile and stops after cancelling a synthetic DNS preview.

## Optional local Qwen evaluation

These steps download pinned assets if absent, including a model of approximately 1.12 GB. Review [upstream terms](RESEARCH.md) and the constants in `tools/offline_assets.py`. Use the official files and verify SHA-256. Leave the assets under ignored `.local`. Run these commands from the checkout root.

~~~powershell
.\.venv\Scripts\python.exe -m tools.offline_assets
.\.venv\Scripts\python.exe -X utf8 -m tools.model_eval
~~~

Inspect `.local/v1/evidence/model.json` for individual outcomes. A successful process exit alone does not establish correctness.

## Separate full build for authorized labs

This optional build includes the worker and large model. Use a clean build directory. The script requires specific reviewed Microsoft runtime hashes. A mismatch requires review of the runtime and distribution rights. Keep the checks enabled.

~~~powershell
.\.venv\Scripts\python.exe -m tools.build_windows
node tools/portable_check.cjs .local/v1/portable/AngelAI
~~~

The portable check uses a client, Chrome and port 8473. Inspect `.local/v1/evidence/portable.json` for case results. Follow [the server build guide](SERVER.md) to build the C# launcher using the .NET Framework x64 compiler. On a Windows client, test the packaged planner without approving changes.

~~~powershell
.\.venv\Scripts\python.exe -X utf8 -m tools.server_planning_test .local/server-media .local/planning-results
~~~

Keep full media private. The executable is unsigned. The server build can request elevation and live enrollment on Windows Server. Read [SECURITY.md](../SECURITY.md) before handling it.
