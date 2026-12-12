# Nói chuyện với bot liền mạch.
#
#   .\scripts\talk.ps1                 # một phiên với cấu hình trong .env (quay video, đánh giá 25 câu)
#   .\scripts\talk.ps1 -Preset vad06   # một phiên với một preset tuning
#   .\scripts\talk.ps1 -Tuning         # lần lượt mọi preset tuning, cuối cùng in bảng tổng hợp
#
# Mỗi phiên: bot tự khởi động, trình duyệt tự mở; bấm Connect và nói; xong bấm Disconnect là bot
# tự dừng. Hội thoại + latency được in ra và lưu vào logs/ (không commit).
param(
    [string]$Preset = "env",
    [switch]$Tuning,
    [int]$Port = 7860
)

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
$agent = Join-Path $root ".venv\Scripts\voice-agent.exe"
if (-not (Test-Path $agent)) {
    Write-Host "Chưa cài môi trường. Chạy: py -3.12 -m venv .venv; .\.venv\Scripts\python.exe -m pip install -e "".[dev]"""
    exit 1
}
[Console]::OutputEncoding = [Text.Encoding]::UTF8
Push-Location $root
try {
    if (-not $Tuning) {
        & $agent talk --preset $Preset --port $Port --auto-stop
        exit $LASTEXITCODE
    }
    $presets = @("baseline", "vad06", "tokens150", "nothink", "qwen36")
    Write-Host "Tuning: $($presets -join ', '). Mỗi preset hỏi cùng 5 câu trong ARCHITECTURE.md mục 4."
    foreach ($p in $presets) {
        Write-Host ""
        $answer = Read-Host "Bắt đầu preset '$p'? [Enter = bắt đầu, s = bỏ qua, q = dừng]"
        if ($answer -eq "q") { break }
        if ($answer -eq "s") { continue }
        & $agent talk --preset $p --port $Port --auto-stop
    }
    Write-Host ""
    Write-Host "Tổng hợp theo preset (điền vào ARCHITECTURE.md mục 4):"
    & $agent talk --report
}
finally {
    Pop-Location
}
