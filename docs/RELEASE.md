# AngelAI v1.0.0

AngelAI is an academic Windows Server administration platform from Hebron University. Describe a task in English or Arabic, review the generated steps, rehearse changes in simulation and inspect the resulting evidence.

Wadee Firas Al-Arja is the project creator and lead developer. Saber Thawabteh and Jawad Fawara are academic team members. Eng. Ibrahim Al-Sharif supervised the project.

## Highlights

- Local planning with optional Qwen2.5 inference and external classifier integrations.
- An approval workflow for Active Directory, DNS, DHCP, policy and file services.
- A bilingual browser interface with JSON exports and a Windows x64 client demonstration.

## Which package to use

- **Source** includes the application, test suite, build tools, documentation and dependency locks. Start with [the quick start](../README.md#quick-start).
- **Windows x64 demo** is a simulation-only folder. Verify the archive checksum, extract it completely and open `AngelAI-Demo.exe` as a standard Windows client user. See [demo prerequisites](../DEMO-START.txt).

Compare the result below with the matching entry in `SHA256SUMS.txt` before extracting the demo.

~~~powershell
Get-FileHash .\AngelAI-v1.0.0-Windows-x64-Demo.zip -Algorithm SHA256
~~~

The original code is released under the [MIT License](../LICENSE). See [third-party notices](THIRD_PARTY.md) for bundled dependencies.

The demo is unsigned and omits the administrative worker and model weights. The full server installer and live environment data are excluded from this release. Review [test coverage](../TEST_REPORT.md) and [security limitations](../SECURITY.md) before any authorized lab evaluation.
