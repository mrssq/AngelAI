# AngelAI 1.0.0 verification

Run on 18 December 2026 on a Windows x64 client. The source and packaged checks below used simulated resources and synthetic prompts. No live directory, network or server changes were made.

| Check | Observed result |
| --- | --- |
| Locked Python environment | uv resolved 32 entries, installed 30 packages and reported no compatibility errors |
| Python tests | 142 passed, 1 skipped, 1 warning. Repeated in a separate Git clone with the same counts |
| Browser suite | 7 passed in Chrome in a fresh clone. Covers Arabic layout, DNS approval, JSON download, input refusal, navigation, company planning and bilingual project credits |
| TypeScript and Vite | Built twice. All six output files had matching SHA-256 values between the two builds |
| PowerShell | Parsed with PowerShell 7.6.9 without syntax errors. The worker digest matched in the clone |
| Dependency checks | npm audit reported zero known issues. pip-audit reported no known vulnerabilities across 30 installed Python packages |
| Ruff | E9, F and B023 checks passed. The full default run reported 48 diagnostics, including 26 regex flag aliases, 14 dictionary style suggestions, 4 broad exception handlers, 3 import order issues and 1 nested conditional |
| Qwen2.5 on CPU | 27 of 27 scripted local planner examples matched. These development examples do not measure generalization |
| Windows demo | Built with PyInstaller. An isolated profile served the UI, denied a missing session, previewed DNS changes and cancelled the plan |
| Full local build | The model and runtime archive passed their pinned hashes. The C# launcher build included a manifest covering 1,050 files |
| Packaged planning | 12 planned cases matched their expected preview or blocked state. English and Arabic company requests each produced a 27-step preview, then cancellation and the expected blocked follow-up |
| Portable browser harness | Completed a simulated DNS change with local Qwen and matched 13 of 13 additional planning cases |

![A completed Qwen simulation showing DNS evidence in the full local build](docs/screenshots/evidence.png)

## Reproduction notes

See [build instructions](docs/BUILD.md). The first staging pass omitted the demonstration guide required by the rehearsal test. Restoring the sanitized seven-request guide fixed that failure. The guest identity integration test remained skipped because it requires separate live authorization. Starlette warned about its test client using httpx.

Direct npm downloads encountered TLS errors on this workstation. The missing lucide-react archive was recovered from an existing local cache and checked against the lockfile SHA-512. Setup then completed with offline npm. The separate checkout used populated caches and fresh dependency directories. Package and source locks remained unchanged. The full model evaluation used verified cached assets. Fresh downloads on a second machine and bit-for-bit executable reproducibility were not tested.

## Final release checks

After the credits update, a fresh checkout using the locked packages from the local caches passed the Python and browser suites above. Two builds of the updated UI produced six matching file hashes. The Windows demo was rebuilt from this checkout and passed the isolated simulation check. PyInstaller warned about the optional `tzdata` import. The application does not directly use named time zones. Vite ignored two Lucide client directives. No tests failed.

The full lab build and Qwen results above are from the earlier verification, before the credits update. These components are excluded from the public demo.

## Boundaries

The source test suite covers provider contracts using mocks. Live cloud and Ollama services were outside this run. No successful end-to-end forest promotion, post-reboot company setup, effective client policy, active lease delivery, restore or production acceptance is claimed. Syntax checks and simulation cannot establish Windows cmdlet compatibility. The Windows builds are unsigned.
