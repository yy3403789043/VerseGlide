param([string]$zig="zig",[switch]$Tests,[switch]$Bundle)
$ErrorActionPreference="Stop"
Set-Location $PSScriptRoot
if(!(Test-Path '.\.venv\Scripts\python.exe')){
 python -m venv .venv
 if($LASTEXITCODE){throw 'Use Python 3.13 x64'}
}
$py=".\.venv\Scripts\python.exe"
& $py -m pip install -r requirements.txt
if($LASTEXITCODE){throw 'dependencies'}
if($zig -eq 'zig' -and (Test-Path '.\.venv\Lib\site-packages\ziglang\zig.exe')){$zig='.\.venv\Lib\site-packages\ziglang\zig.exe'}
$fx="$env:WINDIR\Microsoft.NET\Framework64\v4.0.30319"
$md="$env:WINDIR\System32\WinMetadata"
& "$fx\csc.exe" /nologo /utf8output /r:"$fx\System.Runtime.InteropServices.WindowsRuntime.dll" /optimize+ /target:winexe /out:SessionHost.exe /r:"$fx\System.Runtime.dll" /r:"$fx\System.Runtime.WindowsRuntime.dll" /r:"$md\Windows.Foundation.winmd" /r:"$md\Windows.Media.winmd" /r:"$md\Windows.Storage.winmd" SessionHost.cs
if($LASTEXITCODE){throw 'SessionHost'}
& "$fx\csc.exe" /nologo /utf8output /optimize+ /target:winexe /out:ApplePanel.exe /r:"$fx\WPF\UIAutomationClient.dll" /r:"$fx\WPF\UIAutomationTypes.dll" /r:"$fx\WPF\WindowsBase.dll" ApplePanel.cs
if($LASTEXITCODE){throw 'ApplePanel'}
if(!(Test-Path '.\amll.json.gz')){
 & $py -B -X utf8 update_index.py
 if($LASTEXITCODE){Write-Warning 'AMLL unavailable. Run update_index.py later. Other providers still work.'}
}
if($Tests){
& "$fx\csc.exe" /nologo /utf8output /r:"$fx\System.Runtime.InteropServices.WindowsRuntime.dll" /optimize+ /out:TrialPlayer.exe /r:"$fx\System.Runtime.dll" /r:"$fx\System.Runtime.WindowsRuntime.dll" /r:"$md\Windows.Foundation.winmd" /r:"$md\Windows.Media.winmd" /r:"$md\Windows.Storage.winmd" TrialPlayer.cs
 if($LASTEXITCODE){throw 'TrialPlayer'}
}
& $py -B icon.py
if($LASTEXITCODE){throw 'icon'}
$extra=@()
$resources="icon.rc"
if($Bundle){
 $resources="bundle.rc"
 & $py -B -X utf8 shaders.py
 if($LASTEXITCODE){throw "shaders"}
 & $py -B -X utf8 package.py
 if($LASTEXITCODE){throw "runtime"}
 $extra=@('-DBUNDLED','-lcabinet','-lbcrypt')
}
& $zig cc @extra -O2 -s -fno-exceptions -fno-rtti live.cpp $resources "-Wl,/subsystem:windows" -o VerseGlide.exe -ldcomp -ld3d11 -ldxgi -ld3dcompiler_47 -lshell32 -lgdi32 -luser32 -lole32 -luuid -ld2d1 -ldwrite -lcomdlg32
if($LASTEXITCODE){throw "build"}
if($Bundle -and (Get-Item VerseGlide.exe).Length -le (Get-Item runtime.bin).Length){throw "Missing embedded runtime"}

if($Tests){
 & $zig cc -O2 -UNDEBUG -s -fno-exceptions -fno-rtti ui_check.cpp -o ui_check.exe -ldcomp -ld3d11 -ldxgi -ld3dcompiler_47 -lshell32 -lgdi32 -luser32 -lole32 -luuid -ld2d1 -ldwrite -lcomdlg32
 if($LASTEXITCODE){throw "UI test build"}
 & .\ui_check.exe
 if($LASTEXITCODE){throw "UI language and layout tests"}
}
