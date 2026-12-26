"""Manage just this installation's daily task through Windows ScheduledTasks."""
import os
import subprocess
import sys
from pathlib import Path
from settings import ROOT

# Only constant code is passed to -Command. All variable input is passed as data.
COMMAND = r"""
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [Text.Encoding]::UTF8
$name = $env:FO_TASK
$root = $env:FO_ROOT
$script = Join-Path $root 'main.py'
$old = Get-ScheduledTask -TaskPath '\' | Where-Object { $_.TaskName -eq $name }
if ($old) {
    $act = $old.Actions[0]
    $matchesRoot = ($act.WorkingDirectory -eq $root) -and
        ($act.Arguments -in @('-X utf8 main.py', ('-X utf8 "' + $script + '"')))
    if (!$matchesRoot -or $old.Actions.Count -ne 1 -or $act.Execute -ne $env:FO_PY) {
        throw 'Task belongs to another directory or interpreter. Check Windows Task Scheduler.'
    }
}
if ($env:FO_ENABLED -eq 'off') {
    if ($old -and $old.State -ne 'Disabled') {
        Disable-ScheduledTask -InputObject $old | Out-Null
    }
    Write-Output 'OFF'
    exit 0
}
$time = [datetime]::ParseExact($env:FO_TIME, 'HH:mm', [cultureinfo]::InvariantCulture)
$trigger = New-ScheduledTaskTrigger -Daily -At $time
if (!$old) {
    $action = New-ScheduledTaskAction -Execute $env:FO_PY -Argument '-X utf8 main.py' -WorkingDirectory $root
    $options = New-ScheduledTaskSettingsSet -StartWhenAvailable -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -MultipleInstances IgnoreNew -ExecutionTimeLimit (New-TimeSpan -Minutes 10) -RestartCount 2 -RestartInterval (New-TimeSpan -Minutes 15)
    Register-ScheduledTask -TaskName $name -Action $action -Trigger $trigger -Settings $options | Out-Null
} else {
    if ($old.Triggers.Count -ne 1 -or $old.Triggers[0].DaysInterval -ne 1 -or
        $old.Triggers[0].StartBoundary.Substring(11,5) -ne $env:FO_TIME -or !$old.Triggers[0].Enabled) {
        Set-ScheduledTask -TaskName $name -TaskPath '\' -Trigger $trigger | Out-Null
    }
    if ($old.State -eq 'Disabled') {
        Enable-ScheduledTask -TaskName $name -TaskPath '\' | Out-Null
    }
}
$next = (Get-ScheduledTaskInfo -TaskName $name -TaskPath '\').NextRunTime
Write-Output ('ON ' + $next.ToString('yyyy-MM-dd HH:mm'))
"""


def apply_schedule(settings):
    if sys.platform != 'win32':
        raise ValueError('内置任务管理支持 Windows。其他系统请用 cron 或系统计划任务执行 main.py。')
    env = {k:v for k,v in os.environ.items() if k.upper() not in ('DEEPSEEK_API_KEY','FOXON_AI_KEY')}
    env.update(FO_TASK=settings.task, FO_ROOT=str(ROOT), FO_PY=str(Path(sys.executable).resolve()),
               FO_TIME=settings.time, FO_ENABLED='on' if settings.auto else 'off')
    exe = Path(os.environ['SystemRoot'])/'System32/WindowsPowerShell/v1.0/powershell.exe'
    result = subprocess.run([str(exe),'-NoProfile','-NonInteractive','-Command',COMMAND],
                            capture_output=True, encoding='utf8',errors='replace',env=env,timeout=60)
    if result.returncode:
        raise RuntimeError('无法同步任务，请检查当前用户权限及任务路径。\n'+result.stderr.strip())
    return result.stdout.strip()
