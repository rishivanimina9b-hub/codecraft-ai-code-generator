$ErrorActionPreference = "Stop"

python -m PyInstaller `
  --noconfirm `
  --clean `
  --windowed `
  --onefile `
  --name CodeCraft `
  --add-data "templates;templates" `
  --add-data "static;static" `
  --collect-all webview `
  --collect-all clr_loader `
  desktop_app.py

Write-Host "Desktop build created at dist\CodeCraft.exe"
