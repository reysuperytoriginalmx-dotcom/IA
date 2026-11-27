# ===== VIGILANTE: al abrir AnythingLLM, arranca Ollama si no está activo =====
$ollamaExe = "$env:LOCALAPPDATA\Programs\Ollama\ollama app.exe"

while ($true) {
    $anythingAbierto = Get-Process -Name "AnythingLLM" -ErrorAction SilentlyContinue
    $ollamaActivo    = Get-Process -Name "ollama" -ErrorAction SilentlyContinue

    if ($anythingAbierto -and -not $ollamaActivo) {
        Start-Process -FilePath $ollamaExe -WindowStyle Minimized
    }

    Start-Sleep -Seconds 5
}
