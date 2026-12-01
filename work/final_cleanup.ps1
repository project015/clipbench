# final_cleanup.ps1 — 15:05 · ไม่ใช้ claude (ไม่กินโทเคน) · กันกรณีโควตาหมดก่อนส่งงานสุดท้าย
# ลบ task clipbench_* ทั้งหมด (รวมตัวเอง) แล้ว commit + push work/
$repo = "C:\Users\ponra\clipbench-repo"; Set-Location $repo
$runs = Join-Path $repo "work\logs\runs.txt"
function Write-Run($w, $y) { "$(Get-Date -Format 'yyyy-MM-dd HH:mm:ss') | final_cleanup | $w | $y" | Out-File -Append -Encoding utf8 $runs }
Write-Run "เริ่ม" "ลบ task + commit/push"
$lock = Join-Path $repo "work\LOCK"
if (Test-Path $lock) { $age = ((Get-Date) - (Get-Item $lock).LastWriteTime).TotalMinutes; if ($age -lt 20) { Write-Run "หมายเหตุ" ("ยังมี instance ถือ LOCK (อายุ {0:N0} นาที) — ไม่ฆ่า แต่ลบ task" -f $age) } }
Get-ScheduledTask -TaskName "clipbench_*" -ErrorAction SilentlyContinue | Where-Object { $_.TaskName -ne "clipbench_final_cleanup" } | ForEach-Object { Unregister-ScheduledTask -TaskName $_.TaskName -Confirm:$false }
git add work 2>&1 | Out-Null
git commit -q -m "work: final_cleanup 15:05 เก็บงานที่ค้าง (อัตโนมัติ ไม่ใช้ claude)" 2>&1 | Out-Null
git push -q origin ponraphat/work 2>&1 | Out-Null
Write-Run "จบ" "push exit=$LASTEXITCODE"
Unregister-ScheduledTask -TaskName "clipbench_final_cleanup" -Confirm:$false
