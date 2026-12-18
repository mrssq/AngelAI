# Planner configuration

Select a provider in Settings or the assistant. Start with **Local rules** for a self-contained simulation. Source builds use it by default. A full frozen build can default to Qwen when its assets are available. The UI can remember a provider choice.

| Planner | Configuration |
| --- | --- |
| Local rules | No key or model required |
| Qwen Offline | Follow the optional [model installation](docs/BUILD.md). Source looks in `.local/v1/ai`. The full executable uses a sibling `Offline AI` directory. |
| Ollama | Start a compatible service on `127.0.0.1:11434`. Set `ANGEL_OLLAMA_MODEL` for an installed model. |
| OpenAI | Supply `OPENAI_API_KEY` to the process and optionally set `ANGEL_OPENAI_MODEL`. |
| Gemini | Supply `GEMINI_API_KEY` to the process and optionally set `ANGEL_GEMINI_MODEL`. |

[.env.example](.env.example) lists the model defaults. The program does not read dotenv files. For example, to select an already installed Ollama model in the current PowerShell session, run the following before choosing Ollama in the UI.

~~~powershell
$env:ANGEL_OLLAMA_MODEL = 'qwen3:0.6b'
& '.\Start AngelAI.cmd'
~~~

Use an approved credential manager to inject keys. Provider requests can leave the computer. Local rules and Qwen do not require a cloud key. External service availability, access and cost depend on the provider. Model disagreement can stop a request. Review the wording and select a planner explicitly.

The disabled enrollment example is a schema reference. It cannot grant access by itself. Live use requires [local administrator enrollment](docs/SERVER.md) in an authorized lab.
