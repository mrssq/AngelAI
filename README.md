# AngelAI

**AI-Powered Windows Server and Active Directory Administration Platform.**

AngelAI turns an English or Arabic request into a Windows Server administration plan. You can inspect prerequisites, see which resources already exist, approve individual plans and review the evidence afterward. A local simulator lets students practice the workflow without changing a server.

[Quick start](#quick-start) · [Architecture](docs/ARCHITECTURE.md) · [Bilingual examples](docs/MANUAL.md) · [Test results](TEST_REPORT.md) · [Security](SECURITY.md)

![AngelAI assistant in simulation mode with Local rules selected](docs/screenshots/assistant.png)

## What the project demonstrates

The academic question is how to give an operator control over a natural-language administration request. AngelAI separates intent classification from parameter validation and execution. Models can suggest an intent. The application builds steps from a fixed catalog and asks for approval before applying a plan.

| Area | Supported workflows |
| --- | --- |
| Active Directory | Plan a new lab forest, organizational units, disabled users, security groups and a department roster |
| Network services | DNS zones and A records, private IPv4 scopes, role dependencies and network inspection |
| Policy and file services | Group Policy objects, a screen-lock baseline, folder read rules and encrypted read-only SMB shares |
| Server health | Role inventory, IIS checks, Defender and firewall status, machine certificates and backup status |
| Operator review | English and Arabic layouts, missing-field questions, previews, cancellation, activity history and JSON reports |

**For authorized labs only.** A company plan on a live server can activate DHCP, link policy and change directory services. Read the [security policy](SECURITY.md) and [server guide](docs/SERVER.md) before considering any live work. The public demo runs in simulation. Full live deployment remains unverified.

## Quick start

Use a Windows x64 client with a browser, CPython 3.11 x64 including Tcl/Tk, [uv](https://docs.astral.sh/uv/), Node.js 22.14 and npm 10. Open PowerShell in a private, writable checkout. Run these commands as a regular user.

~~~powershell
.\Setup.cmd
& '.\Start AngelAI.cmd'
~~~

Setup installs the locked Python environment and builds the web UI if `dist/index.html` is missing. Keep the console open. The browser should show **Simulation** and **Local rules**. No model, cloud key, administrator privileges or domain connection is required. Stop the source launcher with Ctrl+C.

For a packaged Windows client demo, download the Windows x64 archive and checksum file from [the v1.0.0 release](https://github.com/mrssq/AngelAI/releases/tag/v1.0.0). Verify the archive, extract the complete folder and follow [the demo instructions](DEMO-START.txt). The executable depends on the accompanying runtime files.

### Try a DNS change

1. Enter `Create DNS zone campus.test`. Inspect the DNS role prerequisite and the zone name.
2. Confirm the Simulation badge. Enter `SIMULATE` if prompted and select **Approve simulation**.
3. Open **Activity History** and expand the evidence. Repeat the request to see the existing-state check.
4. Change the language to Arabic and try `افحص الشبكة`. You can cancel the preview before approval.

Try the [seven-request walkthrough](docs/DEMO.md) or choose **Company setup** for a larger plan. Synthetic examples use private ranges because the validator accepts only private IPv4 for these tasks.

| Review before approval | Arabic mobile view |
| --- | --- |
| ![Simulated company plan with role prerequisites and a fictional domain](docs/screenshots/plan.png) | <img src="docs/screenshots/arabic-mobile.png" width="218" alt="Arabic right-to-left mobile assistant in light mode"> |

## How it works

~~~mermaid
flowchart LR
    UI["React · English / العربية"] --> API["FastAPI on loopback"]
    API --> P["Parse and validate"]
    P <--> AI["Optional classifier"]
    P --> E["Inspect and preview"]
    E --> A{"Operator approval"}
    A -->|Simulation| S["SQLite simulator"]
    A -->|Enrolled lab| W["Local PowerShell worker"]
    S --> H["Evidence and history"]
    W --> H
    H --> UI
~~~

The backend uses Python, Pydantic, FastAPI, Uvicorn and SQLite. React, TypeScript and Vite power the interface. The server build uses Windows PowerShell, a C# launcher and PyInstaller. See [component boundaries and API](docs/ARCHITECTURE.md).

## Configuration

Local rules works offline. Optional planners include Qwen2.5 via llama.cpp, local Ollama, OpenAI and Gemini. See [configuration](config.example.md) and [.env.example](.env.example). The launcher reads environment variables directly. Never pass passwords, API keys, employee lists or real network details in a prompt.

Source sessions store simulation state in `.local/simulation.sqlite`. Keep the private launch URL, local state and exported reports out of Git. Only one session can occupy the loopback port.

## Development

~~~powershell
.\.venv\Scripts\python.exe -m pytest -q -rs
npm.cmd run build
npm.cmd test
~~~

Browser tests require Google Chrome. See [build and verification](docs/BUILD.md) for the locked installation, executable builds and optional model checks. See [troubleshooting](docs/TROUBLESHOOTING.md) if startup fails.

## Academic credits

**Hebron University — Faculty of Information Technology**

Wadee Firas Al-Arja created AngelAI and is its sole software developer.

| Role | Name |
| --- | --- |
| Project creator and lead developer | Wadee Firas Al-Arja |
| Academic team members | Saber Thawabteh and Jawad Fawara |
| Supervisor | Eng. Ibrahim Al-Sharif |

[Contributing](CONTRIBUTING.md) · [Changelog](CHANGELOG.md) · [Third-party notices](docs/THIRD_PARTY.md)

## License

Copyright © 2026 Wadee Firas Al-Arja. The original AngelAI code owned by Wadee Firas Al-Arja is available under the [MIT License](LICENSE). [Third-party components](docs/THIRD_PARTY.md) retain their own licenses.
