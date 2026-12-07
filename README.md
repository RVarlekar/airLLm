# AirLLM Local Chat UI (Windows)

A local-only ChatGPT-style interface for the existing AirLLM 4.0.0 + Qwen3-0.6B CPU setup. Includes a browser UI and an optional desktop wrapper.

## Safety / preservation
- Does not edit `test_airllm.py`.
- Does not delete or move the Hugging Face model cache.
- Uses the existing `.venv` at `R:\PersonalProject\airLLm\.venv`.
- The Flask server binds only to `127.0.0.1` (this PC), not your LAN.
- First model load can take time. CPU generation may be slow and memory-intensive.

## Install
1. Extract/copy the contents of this bundle into `R:\PersonalProject\airLLm`. Merge the `templates` and `static` folders if prompted. Do not overwrite `test_airllm.py`.
2. Open PowerShell:
   ```powershell
   Set-Location R:\PersonalProject\airLLm
   .\.venv\Scripts\python.exe -m pip install -r .\requirements-ui.txt
   ```
3. Browser UI:
   ```powershell
   .\run_web.ps1
   ```
   Open `http://127.0.0.1:7860` if the browser does not open automatically.
4. Desktop UI (optional; pywebview can need Windows WebView2 runtime):
   ```powershell
   .\run_desktop.ps1
   ```

## Optional settings
Set these in the same PowerShell window before launching:
```powershell
$env:AIRLLM_MODEL_ID = "Qwen/Qwen3-0.6B"
$env:AIRLLM_MAX_INPUT_LENGTH = "512"
$env:AIRLLM_MAX_NEW_TOKENS = "160"
$env:AIRLLM_PORT = "7860"
```
If you get memory pressure, close memory-heavy applications and lower input length / output tokens:
```powershell
$env:AIRLLM_MAX_INPUT_LENGTH = "256"
$env:AIRLLM_MAX_NEW_TOKENS = "80"
```

## Notes
- The model is loaded once per app process and generation is serialized, since the model runs on CPU.
- The chat sends recent messages as prompt context; this is lightweight prompt history, not persistent long-term memory.
- Generated answer text is sliced after the input token count to avoid showing the prompt in the response.
- If loading fails, check the terminal for the full traceback. The UI's status can display a short version of the error.
- Stop the server with `Ctrl+C` in PowerShell.
