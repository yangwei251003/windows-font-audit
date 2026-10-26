# Default preview. Applying requires explicit selection, verified backup and confirmation.
[CmdletBinding(SupportsShouldProcess=$true, ConfirmImpact='High')]
param(
    [Parameter(Mandatory=$true)][string]$ListFile,
    [string]$BackupDirectory,
    [switch]$Apply,
    [string]$Confirmation
)
$ErrorActionPreference = 'Stop'
if (-not $env:WINDIR) { throw 'This command requires Windows.' }
$fontRoot = [IO.Path]::GetFullPath((Join-Path $env:WINDIR 'Fonts')).TrimEnd('\')
$protectedPattern = '^(arial|calibri|cambria|candara|comic|consola|constan|corbel|cour|frank|gabriola|georgia|impact|lucon|malgun|marlett|micross|mingliu|msjh|msyh|msyi|pala|seg|sim|sylfaen|symbol|tahoma|times|trebuc|verdana|webdings|wingding|yu|cm|stix|dejavumath|noto|deng)'
$entries = @(); $seen = @{}
foreach ($line in (Get-Content -LiteralPath $ListFile -Encoding UTF8)) {
    $line = $line.Trim()
    if (-not $line -or $line.StartsWith('#')) { continue }
    $parts = $line -split ' \| '
    if ($parts.Count -ne 2 -or -not $parts[0].Trim() -or -not $parts[1].Trim()) { throw 'Invalid plan line.' }
    $name = $parts[0].Trim()
    if ($name -match '[/\\:]' -or $name -in @('.', '..')) { throw 'Use a plain filename only.' }
    if ([IO.Path]::GetExtension($name).ToLowerInvariant() -notin @('.ttf','.otf','.ttc','.fon')) { throw 'Unsupported extension.' }
    if ($name -match $protectedPattern) { throw 'Protected/system/math font family.' }
    $key = $name.ToLowerInvariant()
    if ($seen.ContainsKey($key)) { throw 'Duplicate font filename.' }
    $seen[$key] = $true
    $filePath = [IO.Path]::GetFullPath((Join-Path $fontRoot $name))
    if ([IO.Path]::GetDirectoryName($filePath) -ne $fontRoot) { throw 'Target escaped Windows Fonts.' }
    $fileItem = Get-Item -LiteralPath $filePath
    if ($fileItem.PSIsContainer -or ($fileItem.Attributes -band [IO.FileAttributes]::ReparsePoint)) { throw 'Expected a regular file.' }
    $entries += [PSCustomObject]@{ Filename=$name; File=$filePath; Sha256=(Get-FileHash -LiteralPath $filePath -Algorithm SHA256).Hash }
}
if ($entries.Count -eq 0) { throw 'No selected fonts.' }
$entries | Select-Object Filename,File,Sha256 | Format-Table -AutoSize
if (-not $Apply) {
    Write-Output 'PREVIEW ONLY: registry and reboot schedule were not changed. Manual dependency review is still required.'
    return
}
if ($Confirmation -cne 'REMOVE USER-SELECTED FONTS') { throw 'Explicit confirmation phrase is required.' }
if (-not $BackupDirectory) { throw 'A verified backup directory is required.' }
$backupRoot = (Get-Item -LiteralPath $BackupDirectory).FullName.TrimEnd('\')
if ($backupRoot -eq $fontRoot -or $backupRoot.StartsWith($fontRoot+'\',[StringComparison]::OrdinalIgnoreCase)) { throw 'Backup must be outside Windows Fonts.' }
$manifestPath = Join-Path $backupRoot 'manifest.json'
$manifest = Get-Content -LiteralPath $manifestPath -Raw -Encoding UTF8 | ConvertFrom-Json
if ($manifest.verified -ne $true -or $manifest.schema_version -ne 1 -or $manifest.font_root -ne $fontRoot) { throw 'Backup manifest does not match Windows Fonts.' }
foreach ($entry in $entries) {
    $backupRecords = @($manifest.entries | Where-Object { $_.filename -eq $entry.Filename })
    if ($backupRecords.Count -ne 1) { throw 'Missing or duplicate backup manifest entry.' }
    $record = $backupRecords[0]
    if ($record.backup_filename -ne $entry.Filename -or $record.original_path -ne $entry.File) { throw 'Backup path mismatch.' }
    $backupPath = [IO.Path]::GetFullPath((Join-Path $backupRoot $entry.Filename))
    if ([IO.Path]::GetDirectoryName($backupPath) -ne $backupRoot) { throw 'Backup path escaped its directory.' }
    if ($record.sha256 -ne $entry.Sha256 -or (Get-FileHash -LiteralPath $backupPath -Algorithm SHA256).Hash -ne $entry.Sha256) { throw 'Backup/source integrity mismatch.' }
}
$identity = [Security.Principal.WindowsIdentity]::GetCurrent()
$principal = New-Object Security.Principal.WindowsPrincipal($identity)
if (-not $principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) { throw 'Apply requires an administrator PowerShell session.' }
if (-not $PSCmdlet.ShouldProcess(($entries.Filename -join ', '),'Unregister selected font entries and schedule file deletion at reboot')) { return }
# Back up registry keys before changing registrations. Keep these files private.
& reg.exe export 'HKLM\SOFTWARE\Microsoft\Windows NT\CurrentVersion\Fonts' (Join-Path $backupRoot 'font-hklm.reg') /y | Out-Null
if ($LASTEXITCODE -ne 0) { throw 'HKLM font registry backup failed.' }
& reg.exe export 'HKCU\Software\Microsoft\Windows NT\CurrentVersion\Fonts' (Join-Path $backupRoot 'font-hkcu.reg') /y | Out-Null
if ($LASTEXITCODE -ne 0) { throw 'HKCU font registry backup failed.' }
Add-Type -TypeDefinition @'
using System;
using System.Runtime.InteropServices;
public static class FontAuditNative {
    [DllImport("kernel32.dll", CharSet=CharSet.Unicode, SetLastError=true)]
    public static extern bool MoveFileEx(string existing, string destination, int flags);
}
'@
foreach ($entry in $entries) {
    foreach ($registryPath in @('HKLM:\SOFTWARE\Microsoft\Windows NT\CurrentVersion\Fonts','HKCU:\Software\Microsoft\Windows NT\CurrentVersion\Fonts')) {
        $properties = Get-ItemProperty -LiteralPath $registryPath
        foreach ($property in $properties.PSObject.Properties) {
            if ($property.Name.StartsWith('PS')) { continue }
            $registered = [string]$property.Value
            if ([IO.Path]::IsPathRooted($registered)) { $registered = [IO.Path]::GetFullPath($registered) }
            else { $registered = [IO.Path]::GetFullPath((Join-Path $fontRoot $registered)) }
            if ($registered -eq $entry.File) { Remove-ItemProperty -LiteralPath $registryPath -Name $property.Name }
        }
    }
    # API appends the reboot operation; it does not replace other pending operations.
    if (-not [FontAuditNative]::MoveFileEx($entry.File,$null,4)) {
        throw ('Scheduling failed after registration changes; inspect backups and current state. Win32 error: '+[Runtime.InteropServices.Marshal]::GetLastWin32Error())
    }
}
Write-Output 'Selected files were scheduled for deletion at reboot. No reboot was initiated. Keep the verified backup and registry exports private.'
