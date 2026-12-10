# Pushes inject.jar to the Fire TV and starts the daemon via the .132 jump host
# (its adb is already authorized for the stick).
#
#   .\device\install-daemon.ps1 [-FireTvHost 192.168.178.17]
#
# Env vars: JUMP_USER / JUMP_PASS for the .132 Windows login.

[CmdletBinding()]
param(
    [string]$JumpHost = "192.168.178.132",
    [string]$FireTvHost = "192.168.178.17",
    [int]$Port = 16999,
    [string]$JumpUser = $env:JUMP_USER,
    [string]$JumpPass = $env:JUMP_PASS
)

$ErrorActionPreference = "Stop"

$jar = Join-Path $PSScriptRoot "inject.jar"
if (-not (Test-Path $jar)) { throw "Not found: $jar (build it first, see device/README.md)" }

if ($JumpUser -and $JumpPass) {
    $jumpCred = New-Object PSCredential(
        $JumpUser, (ConvertTo-SecureString $JumpPass -AsPlainText -Force))
} else {
    $jumpCred = Get-Credential -Message "Windows credentials for $JumpHost"
}

$session = New-PSSession -ComputerName $JumpHost -Credential $jumpCred
try {
    Copy-Item -ToSession $session -Path $jar -Destination C:\Temp\inject.jar -Force
    Invoke-Command -Session $session -ScriptBlock {
        param($FireTvHost, $Port)
        adb connect "${FireTvHost}:5555" | Out-Null
        adb -s "${FireTvHost}:5555" shell "pkill -f InjectServer" 2>$null | Out-Null
        Start-Sleep 1
        adb -s "${FireTvHost}:5555" push C:\Temp\inject.jar /data/local/tmp/inject.jar
        adb -s "${FireTvHost}:5555" shell "nohup sh -c 'CLASSPATH=/data/local/tmp/inject.jar app_process /data/local/tmp InjectServer $Port' > /data/local/tmp/inject.log 2>&1 &"
        Start-Sleep 2
        adb -s "${FireTvHost}:5555" shell "cat /data/local/tmp/inject.log; netstat -tln | grep $Port"
    } -ArgumentList $FireTvHost, $Port
} finally {
    Remove-PSSession $session
}
Write-Host "Daemon should be listening on ${FireTvHost}:${Port} until the next reboot."
