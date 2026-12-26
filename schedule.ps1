# Backwards-compatible entry point. Configure with foxon.cmd config --auto on --time 08:00.
& "$PSScriptRoot\foxon.cmd" schedule
exit $LASTEXITCODE
