# selftest-stdio.ps1 — 把一行一条 JSON 的请求管道喂给 divination-mcp.py，
# 断言响应的每一行都含 "result"，且连通 initialize / tools/list / tools/call。
#
# 用法（在仓库根目录）：
#   pwsh -NoProfile -File mcp/selftest-stdio.ps1
# 退出码：0 = 全部断言通过；1 = 有失败。
param(
    [string]$Python = $(if ($env:DIVINATION_PYTHON) { $env:DIVINATION_PYTHON } else { "python" })
)
$ErrorActionPreference = "Stop"
$scriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$root = Split-Path -Parent $scriptDir

$requests = @(
    '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2024-11-05"}}'
    '{"jsonrpc":"2.0","method":"notifications/initialized"}'
    '{"jsonrpc":"2.0","id":2,"method":"tools/list"}'
    '{"jsonrpc":"2.0","id":3,"method":"tools/call","params":{"name":"lenormand_draw","arguments":{"seed":"stdio-selftest|1|2026-12-18","n":2}}}'
)
$raw = $requests -join "`n"
$responses = $raw | & $Python (Join-Path $scriptDir "divination-mcp.py") 2>&1
$exit = $LASTEXITCODE
if ($exit -ne 0) {
    Write-Host "FAIL: server exit=$exit"
    Write-Host ($responses -join "`n")
    exit 1
}
if (-not $responses) { Write-Host "FAIL: 没有响应"; exit 1 }
$lines = @($responses | Where-Object { $_ -is [string] -and $_.Trim() -ne "" })
$fail = 0
$ids = @()
foreach ($line in $lines) {
    if ($line -notmatch '"result"') {
        Write-Host "FAIL: 该行不含 result: $line"
        $fail++
        continue
    }
    $obj = $line | ConvertFrom-Json
    $ids += $obj.id
    if ($obj.id -eq 2) {
        $names = $obj.result.tools | ForEach-Object { $_.name }
        $want = 'liuyao_paipan','tarot_draw','lenormand_draw','liuren_sanzhuan'
        if ((($names -join ',') -ne ($want -join ','))) {
            Write-Host "FAIL: tools/list 名不符: $($names -join ',')"
            $fail++
        }
    }
    if ($obj.id -eq 3) {
        $payload = $obj.result.content[0].text | ConvertFrom-Json
        if (-not $payload.ok) { Write-Host "FAIL: lenormand_draw 返回 ok=false"; $fail++ }
    }
}
if ($lines.Count -ne 3) { Write-Host "FAIL: 期望 3 行响应（initialize + tools/list + tools/call），实际 $($lines.Count)"; $fail++ }
foreach ($need in 1,2,3) { if ($ids -notcontains $need) { Write-Host "FAIL: 缺 id=$need 的响应"; $fail++ } }
if ($fail -eq 0) {
    Write-Host "STDIO SELFTEST PASS: 3/3 响应含 result，tools/list 4 个工具，tools/call ok"
    exit 0
}
Write-Host "STDIO SELFTEST FAIL: $fail 项"
exit 1
