# Use only the scoring function. No playback session or app command is involved.
$ErrorActionPreference = 'Stop'
$assembly = [Reflection.Assembly]::LoadFrom((Join-Path $PSScriptRoot 'SessionHost.exe'))
$rank = $assembly.GetType('SessionHost').GetMethod('Rank',[Reflection.BindingFlags]'NonPublic,Static')
function Get-PlayerRank([string]$Id,[int]$State,[bool]$Current,[bool]$Same,[string]$Preference='') {
    return $rank.Invoke($null,[object[]]@($Id,$State,1,$Current,$Same,$Preference))
}
$apple = 'AppleInc.AppleMusicWin_test'
$cloud = 'cloudmusic.exe'
foreach ($pair in @(@($cloud,$apple),@($apple,$cloud),@('Spotify.exe',$apple))) {
    $prior,$other = $pair
    if ((Get-PlayerRank $prior 5 $false $true) -le (Get-PlayerRank $other 5 $true $false)) {
        throw "Paused session changed away from $prior"
    }
    if ((Get-PlayerRank $prior 5 $true $true) -ge (Get-PlayerRank $other 4 $false $false)) {
        throw "A paused session displaced $other"
    }
}
if ((Get-PlayerRank $apple 4 $false $false) -le (Get-PlayerRank $cloud 4 $true $true)) {
    throw 'Simultaneous playback priority'
}
if ((Get-PlayerRank $cloud 4 $true $true 'apple') -ne -1 -or
    (Get-PlayerRank $apple 4 $true $true '=cloudmusic.exe') -ne -1 -or
    (Get-PlayerRank $cloud 5 $true $false 'system') -le (Get-PlayerRank $apple 5 $false $true 'system')) {
    throw 'Explicit session preference'
}
Write-Output 'Playing, paused, simultaneous and pinned player priorities OK'
