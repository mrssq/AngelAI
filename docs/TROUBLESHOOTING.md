# Troubleshooting

| Symptom | Check and next step |
| --- | --- |
| Setup cannot locate Python | Run `uv python find 3.11`. Install x64 Python 3.11 with Tcl/Tk and ensure uv is on PATH. Setup disables automatic interpreter downloads. |
| npm fails during download | Verify network connectivity, the system clock, registry and trusted certificate chain. Retry on an approved network or use a verified npm cache with `npm.cmd ci --offline`. Preserve lockfile integrity checks and TLS verification. |
| UI is missing or outdated | Run `npm.cmd ci` and `npm.cmd run build` from the project root. Restart the launcher. Setup skips an existing `dist/index.html`. |
| Browser opens without access | Use the private link from the current launcher session. A plain bookmark lacks the launch capability. Close old tabs and avoid copying the link into support requests. |
| Address in use | Close your previous session. Source and demo use port 8472. Browser and packaged checks use 8473 and must run sequentially. |
| Provider unavailable | Select Local rules. For local Qwen verify both runtime and weight hashes. For Ollama check the installed model and local service. For cloud planners check the process environment without printing keys. |
| Missing field or ambiguous task | Use a short supported name, a two-label lab domain and one request at a time. Start a new conversation to clear inherited context. |
| Approval refused | Check mode, target and exact confirmation. Inspect a new preview after expiration, restart, changed state or a different actor. |
| Guest policy or integrity refusal | Stop and review the approved build, file digest, local enrollment and organization policy. Never disable controls or copy a modified worker into an installed build. |
| Server operation stops partway | Preserve the database and inspect the actual state. Follow the [recovery procedure](SERVER.md) before any retry. Completed changes can persist. |
| Demo fails to start | Extract the full directory. Confirm Windows client x64, the Visual C++ runtime and local software policy. The demo rejects guest switches. A source checkout is another supported entry point. |

Share a minimal fictional reproduction and sanitized error code. Keep diagnostics, exports and screenshots of live systems private.
