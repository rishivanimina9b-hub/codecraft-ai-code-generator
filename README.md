# CodeCraft — AI Code Generator

CodeCraft is a small, beginner-friendly web app for turning a plain-English programming request into source code and a short explanation. Choose a language and difficulty, describe what you want, then copy or download the result.

The app sends prompts to an OpenAI-compatible chat-completions API, including local Ollama models. It displays generated code as text only and **never executes generated code**.

## Requirements

- Python 3.10 or newer
- Either Ollama with a downloaded model, or an API key and model name from a hosted OpenAI-compatible provider
- Internet access to download Ollama and its model, or to call a hosted API

## Run on Windows with PowerShell

Open the `CODE GENERATOR` folder in VS Code, then open its integrated terminal and run:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

If PowerShell blocks activation, either allow it for this terminal with `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass` and activate again, or use the venv interpreter directly:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

## Run as a desktop app

Install the desktop dependencies in the activated environment:

```powershell
python -m pip install -r requirements-desktop.txt
```

With Ollama running and the `qwen2.5-coder:3b` model downloaded, launch the native desktop window:

```powershell
python desktop_app.py
```

To build a standalone Windows executable:

```powershell
.\build_windows.ps1
```

If PowerShell blocks the script, allow it for the current terminal only, then run the build again:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\build_windows.ps1
```

The executable is created at `dist\CodeCraft.exe`. It opens the same interface in a desktop window and defaults to the local Ollama endpoint/model; Ollama and its model must still be installed on the computer. Windows WebView2 is used to display the interface.

### Option A: Run a local model with Ollama (no API key or API charges)

1. Install Ollama for Windows from [ollama.com/download/windows](https://ollama.com/download/windows) and start the Ollama app.
2. In a VS Code PowerShell terminal, download a code model:

   ```powershell
   & "$env:LOCALAPPDATA\Programs\Ollama\ollama.exe" pull qwen2.5-coder:3b
   ```

3. Configure CodeCraft to use Ollama and start the app:

   ```powershell
   $env:CODEGEN_API_BASE_URL = "http://localhost:11434/v1"
   $env:CODEGEN_MODEL = "qwen2.5-coder:3b"
   Remove-Item Env:CODEGEN_API_KEY -ErrorAction SilentlyContinue
   python app.py
   ```

Ollama must remain running while you use CodeCraft. The model download uses disk space, and generation uses your computer's memory and processor. The app allows an empty API key only for a localhost model server. If `ollama` is not recognized in an existing terminal after installation, open a new terminal or use the full executable path shown above.

### Option B: Configure a hosted AI API

Set these environment variables in the same PowerShell terminal **before starting the app**:

```powershell
$env:CODEGEN_API_KEY = "your-api-key"
$env:CODEGEN_MODEL = "your-provider-model-name"
$env:CODEGEN_API_BASE_URL = "https://api.openai.com/v1"
```

Set `CODEGEN_API_KEY`, `CODEGEN_MODEL`, and `CODEGEN_API_BASE_URL` in the same PowerShell terminal before starting the app. `CODEGEN_API_BASE_URL` is the provider's API base URL, normally ending in `/v1`; the app adds `/chat/completions`. If your provider gives you the full chat-completions URL, you may set that instead. The endpoint must use HTTPS in normal use (HTTP is accepted for local development).

Start the app:

```powershell
python app.py
```

Or, if you used the direct venv interpreter setup:

```powershell
.\.venv\Scripts\python.exe app.py
```

Open the local address printed in the terminal (usually `http://127.0.0.1:5000`). Stop the server with `Ctrl+C`.

Do not put hosted API keys in source files or commit them to version control. Never share a key in screenshots, prompts, or source control. If a key is exposed, revoke it with the API provider.

Without a model and API base URL, the app shows an actionable configuration error rather than returning fake code. Hosted providers may charge for API usage; check their pricing and limits. Local Ollama avoids hosted API charges but needs its model downloaded first.

## Use it

1. Describe the program in the prompt box.
2. Select a programming language and optional difficulty.
3. Choose **Generate my code**.
4. Read the explanation, then copy or download the source.
5. Review and test code yourself in a safe environment before using it.

Prompt ideas:

- “Write a Python function that calculates the average of a list of numbers and handles an empty list.”
- “Make a JavaScript program that counts how many vowels are in a sentence.”
- “Create a simple HTML page with a button that changes its background color when clicked.”

## Tests

Run the focused backend and mocked-model tests from the project folder:

```powershell
python -m unittest discover -s tests -v
```

## Limitations

- Generated results depend on the configured model and may be incorrect or incomplete.
- A compatible API must accept the `/chat/completions` request format and return a text response containing JSON fields named `code` and `explanation`.
- API access, rate limits, and possible charges are controlled by your provider.
- This is a learning/demo app, not a production service. It has no user accounts or persistent prompt storage.
