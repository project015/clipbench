# ตั้ง Task Scheduler: รันครั้งเดียววันนี้ หลายรอบ + ปลุกเครื่อง
$ps1 = "C:\Users\ponra\clipbench-repo\work\run_resume.ps1"
$set = New-ScheduledTaskSettingsSet -WakeToRun -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -StartWhenAvailable -ExecutionTimeLimit (New-TimeSpan -Hours 3) -MultipleInstances IgnoreNew
foreach ($t in "12:25","12:45","13:15","13:45","14:15") {
  $name = "clipbench_resume_" + ($t -replace ":","")
  $act = New-ScheduledTaskAction -Execute "powershell.exe" -Argument "-NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File `"$ps1`" -Tag $name" -WorkingDirectory "C:\Users\ponra\clipbench-repo"
  $trg = New-ScheduledTaskTrigger -Once -At ([datetime]::Today.Add([timespan]::Parse($t)))
  Register-ScheduledTask -TaskName $name -Action $act -Trigger $trg -Settings $set -Force | Out-Null
  "ตั้ง $name"
}
# งานทดสอบ (รันด้วย schtasks /run)
$act = New-ScheduledTaskAction -Execute "powershell.exe" -Argument "-NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File `"$ps1`" -Tag test -Prompt `"TEST: write the current time into work/logs/_sched_test.txt using a bash command, then edit that file to append the line EDIT_OK, then reply DONE`"" -WorkingDirectory "C:\Users\ponra\clipbench-repo"
$trg = New-ScheduledTaskTrigger -Once -At ([datetime]::Today.AddHours(23))
Register-ScheduledTask -TaskName "clipbench_test" -Action $act -Trigger $trg -Settings $set -Force | Out-Null
"ตั้ง clipbench_test"
# 15:05 เก็บงานสุดท้าย (ไม่ใช้ claude)
$act = New-ScheduledTaskAction -Execute "powershell.exe" -Argument "-NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File `"C:\Users\ponra\clipbench-repo\work\final_cleanup.ps1`"" -WorkingDirectory "C:\Users\ponra\clipbench-repo"
Register-ScheduledTask -TaskName "clipbench_final_cleanup" -Action $act -Trigger (New-ScheduledTaskTrigger -Once -At ([datetime]::Today.AddHours(15).AddMinutes(5))) -Settings $set -Force | Out-Null
"ตั้ง clipbench_final_cleanup"
