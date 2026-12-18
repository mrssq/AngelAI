# Contributing to AngelAI

Use a synthetic example to describe the proposed change and its effect on both English and Arabic workflows. Discuss new privileged operations before implementing them. For security concerns follow [private reporting](SECURITY.md).

1. Create a focused branch from `main` and follow the [Windows build guide](docs/BUILD.md).
2. Reproduce the issue in simulation. Add or update regression tests alongside the change.
3. Keep model output separate from execution. Preserve strict schemas, explicit approval, target binding, fresh inspection and restart handling. Do not introduce arbitrary commands.
4. Run the Python suite, focused lint checks, UI build and browser suite. Include the commands, results and skipped checks in the pull request.
5. Review `git diff --cached` and the list of staged files. Exclude real employee data, credentials, session fragments, enrollment records, logs, model assets and generated media.

For worker changes, request independent review of the PowerShell diff before updating `angel/worker_hash.py`. Preserve the exact worker bytes across checkouts. Never exercise live writes as part of routine development or continuous integration.

Update the relevant examples and third-party notices when behavior or dependencies change. Use synthetic screenshots and retain the academic credits.
