# Warm up Ollama gemma4 — keep loaded for 30 minutes
# Runs daily at 7:50 AM via Windows Task Scheduler

$body = '{"model":"gemma4","prompt":"ok","keep_alive":"30m"}'
$body | Out-File -FilePath "$env:TEMP\gemma4_warmup.json" -Encoding ascii

# Warm up gemma4
curl.exe -s -X POST http://localhost:11434/api/generate -d "@$env:TEMP\gemma4_warmup.json" | Out-Null

# Verify
$ps = curl.exe -s http://localhost:11434/api/ps
$loaded = $ps | Select-String -Pattern "gemma4"

if ($loaded) {
    Write-Output "[OK] gemma4 warmed at $(Get-Date -Format 'HH:mm:ss')"
} else {
    Write-Output "[WARN] gemma4 not detected in loaded models"
}

# Clean up
Remove-Item -Force "$env:TEMP\gemma4_warmup.json" -ErrorAction SilentlyContinue