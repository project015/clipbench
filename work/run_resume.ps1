# run_resume.ps1 — เปิด Claude Code แบบ headless ทำงานต่อจาก work/PROGRESS.md
# เรียกจาก Task Scheduler: clipbench_resume_1225 1245 1315 1345 1415 (Wake the computer = เปิด)
# ใช้: powershell -NoProfile -ExecutionPolicy Bypass -File work\run_resume.ps1 [-Prompt "..."] [-Tag test]
param(
  [string]$Prompt = "อ่าน work/PROGRESS.md แล้วทำงานต่อจากที่ค้างตาม work/TASK.md จนโควตาหมดหรือถึง 15:00 ถ้ามีอีก instance ทำอยู่แล้ว (ดู work/LOCK) ให้จบทันที",
  [string]$Tag = "resume",
  [int]$StaleMinutes = 20
)
$ErrorActionPreference = "Continue"
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$OutputEncoding = [System.Text.Encoding]::UTF8
$repo = "C:\Users\ponra\clipbench-repo"
Set-Location $repo
$logDir = Join-Path $repo "work\logs"
New-Item -ItemType Directory -Force $logDir | Out-Null
$stamp = Get-Date -Format "yyyyMMdd_HHmmss"
$log = Join-Path $logDir "$Tag`_$stamp.log"
$runs = Join-Path $logDir "runs.txt"
function Write-Log($m) { "$(Get-Date -Format 'HH:mm:ss') $m" | Out-File -Append -Encoding utf8 $log }
function Write-Run($what, $why) { "$(Get-Date -Format 'yyyy-MM-dd HH:mm:ss') | $Tag | $what | $why" | Out-File -Append -Encoding utf8 $runs }

if ($Tag -ne "test" -and (Get-Date).Hour -ge 15) { Write-Run "ข้าม" "เลย 15:00 แล้ว"; exit 0 }

# --- LOCK: กันรันซ้อน · ในไฟล์มีเวลา · ตัวที่ถือ LOCK อัปเดตทุก 5 นาที · เก่ากว่า 20 นาที = ค้าง ลบแล้วทำต่อ ---
$lock = Join-Path $repo "work\LOCK"
if (Test-Path $lock) {
  $txt = (Get-Content $lock -Raw -ErrorAction SilentlyContinue)
  $age = ((Get-Date) - (Get-Item $lock).LastWriteTime).TotalMinutes
  if ($age -lt $StaleMinutes) { Write-Run "ข้าม" ("มีอีก instance ถือ LOCK (อายุ {0:N0} นาที): {1}" -f $age, ($txt -replace "\s+", " ")); exit 0 }
  Remove-Item $lock -Force
  Write-Log ("LOCK ค้าง (อายุ {0:N0} นาที) ลบทิ้งแล้ว" -f $age)
}
function Set-Lock { "kind=headless pid=$PID tag=$Tag started=$stamp heartbeat=$(Get-Date -Format s)" | Out-File -Encoding utf8 $lock }
Set-Lock
Write-Run "เริ่ม" "ถือ LOCK pid=$PID"

# heartbeat: อัปเดต LOCK ทุก 5 นาทีระหว่าง claude ทำงาน
$hb = Start-Job -ArgumentList $lock, $PID, $Tag, $stamp -ScriptBlock {
  param($lock, $ownerPid, $tag, $stamp)
  while ($true) {
    Start-Sleep -Seconds 300
    $cur = Get-Content $lock -Raw -ErrorAction SilentlyContinue
    if ($cur -notmatch "pid=$ownerPid\b") { break }
    "kind=headless pid=$ownerPid tag=$tag started=$stamp heartbeat=$(Get-Date -Format s)" | Out-File -Encoding utf8 $lock
  }
}

$why = ""
try {
  # สิทธิ์: แก้ไฟล์อัตโนมัติ (acceptEdits) + อนุญาตเครื่องมือที่ต้องใช้ → ไม่ค้างรอคนกด
  & claude -p $Prompt `
    --permission-mode acceptEdits `
    --allowedTools "Bash" "PowerShell" "Edit" "Write" "Read" "Glob" "Grep" "Agent" "WebFetch" "WebSearch" "TodoWrite" `
    --output-format text 2>&1 | ForEach-Object { "$_" } | Out-File -Append -Encoding utf8 $log
  $code = $LASTEXITCODE
  $out = Get-Content $log -Raw -Encoding utf8
  if ($code -eq 0) { $why = "claude จบปกติ exit=0" }
  elseif ($out -match "(?i)hit your .*limit|usage limit|limit reached|rate limit|out of (usage|credits)") { $why = "โควตายังไม่รีเซ็ต/หมด (exit=$code) รอรอบถัดไป" }
  elseif ($out -match "(?i)not logged in|invalid api key|authentication_error|please run /login") { $why = "ล็อกอินมีปัญหา (exit=$code)" }
  else { $why = "claude จบ exit=$code" }
} catch {
  $why = "error: $_"
} finally {
  Stop-Job $hb -ErrorAction SilentlyContinue; Remove-Job $hb -Force -ErrorAction SilentlyContinue
  $cur = Get-Content $lock -Raw -ErrorAction SilentlyContinue
  if ($cur -match "pid=$PID\b") { Remove-Item $lock -Force }
  Write-Run "จบ" "$why · log=$(Split-Path $log -Leaf)"
}
