$ErrorActionPreference = "Stop"

Set-Location -LiteralPath $PSScriptRoot
docker compose up -d --build

$publicUrl = $null
for ($attempt = 0; $attempt -lt 20; $attempt++) {
    $logs = docker compose logs tunnel --no-color 2>&1
    $matches = [regex]::Matches(($logs -join "`n"), "https://[a-z0-9-]+\.trycloudflare\.com")
    if ($matches.Count -gt 0) {
        $publicUrl = $matches[$matches.Count - 1].Value
        break
    }
    Start-Sleep -Seconds 2
}

if (-not $publicUrl) {
    throw "Tunnel chưa tạo được link. Chạy: docker compose logs tunnel"
}

Write-Host ""
Write-Host "Link dùng thử công khai:" -ForegroundColor Green
Write-Host $publicUrl -ForegroundColor Cyan
Write-Host ""
Write-Host "Giữ Docker Desktop và máy tính hoạt động để link tiếp tục truy cập được."
