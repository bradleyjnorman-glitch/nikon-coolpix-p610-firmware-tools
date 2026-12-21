param([Parameter(Mandatory=$true)][string]$Ghidra)
$ErrorActionPreference = 'Stop'
$Source = Join-Path $env:USERPROFILE 'P610.gpr'
$SourceRep = Join-Path $env:USERPROFILE 'P610.rep'
$Root = Join-Path $env:USERPROFILE 'P610_Full_Export'
$Clone = Join-Path $Root 'project_copy'
$Out = Join-Path $Root 'export'
$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$Headless = Join-Path $Ghidra 'support\analyzeHeadless.bat'
$Program = 'P610_v1.3_expanded.bin'
function Assert-Exists($Path) { if (!(Test-Path -LiteralPath $Path)) { throw "Not found: $Path" } }
function Invoke-Ghidra($Mode) {
    $log = Join-Path $Out ($Mode + '_ghidra.log')
    $slog = Join-Path $Out ($Mode + '_script.log')
    $options = @($Clone, 'P610', '-process', $Program, '-recursive', '-noanalysis', '-max-cpu', "$Workers", '-scriptPath', $ScriptDir, '-log', $log, '-scriptlog', $slog)
    if ($Mode -eq 'export') { $options += '-readOnly' }
    $options += @('-postScript', 'ExportP610.java', $Out, $Mode, "$Workers")
    & $Headless @options
    if ($LASTEXITCODE -ne 0) { throw "Ghidra $Mode exited with code $LASTEXITCODE. See $log" }
}
function New-Zip($Folder, $Zip) {
    Add-Type -AssemblyName System.IO.Compression.FileSystem
    $temp = $Zip + '.building'
    if (Test-Path -LiteralPath $temp) { Remove-Item -LiteralPath $temp -Force }
    [System.IO.Compression.ZipFile]::CreateFromDirectory($Folder, $temp, [System.IO.Compression.CompressionLevel]::Optimal, $false)
    # Read the completed central directory before replacing an old archive.
    $archive = [System.IO.Compression.ZipFile]::OpenRead($temp)
    try { if ($archive.Entries.Count -eq 0) { throw "Empty archive: $temp" } } finally { $archive.Dispose() }
    if (Test-Path -LiteralPath $Zip) { Remove-Item -LiteralPath $Zip -Force }
    Move-Item -LiteralPath $temp -Destination $Zip
}
try {
    Write-Host 'NIKON P610 - OFFLINE COMPLETE GHIDRA EXPORT' -ForegroundColor Cyan
    Write-Host 'Close the Ghidra GUI before running. The source project will not be edited.'
    Assert-Exists $Headless; Assert-Exists $Source; Assert-Exists $SourceRep; Assert-Exists (Join-Path $ScriptDir 'ExportP610.java')
    if (Test-Path -LiteralPath (Join-Path $env:USERPROFILE 'P610.lock')) { throw 'P610 project lock exists. Close Ghidra completely before trying again. Do not delete the lock.' }
    New-Item -ItemType Directory -Force -Path $Root,$Clone,$Out | Out-Null
    $RamGB = [math]::Floor((Get-CimInstance Win32_ComputerSystem).TotalPhysicalMemory / 1GB)
    $Workers = [math]::Min(12,[Environment]::ProcessorCount)
    if ($RamGB -lt 24) { $Workers = [math]::Min($Workers,6) }
    $HeapGB = [math]::Max(2,[math]::Min(16,[math]::Floor($RamGB * 0.45)))
    $env:GHIDRA_MAXMEM = "${HeapGB}G"
    $env:GHIDRA_HEADLESS_MAXMEM = "${HeapGB}G"
    Write-Host "System RAM: approximately $RamGB GB. Requested Java heap: $HeapGB GB. Decompiler workers: $Workers."
    Write-Host "Results folder: $Root"
    $drive = Get-PSDrive -Name ([IO.Path]::GetPathRoot($Root).Substring(0,1))
    if ($drive.Free -lt 2GB) { throw 'Less than 2 GB free on the output drive. Free disk space before continuing.' }
    $copyDone = Join-Path $Root 'copy.done'
    if (!(Test-Path -LiteralPath $copyDone)) {
        Write-Host '[1/4] Copying existing project...'
        Copy-Item -LiteralPath $Source -Destination (Join-Path $Clone 'P610.gpr') -Force
        & robocopy.exe $SourceRep (Join-Path $Clone 'P610.rep') /E /R:2 /W:1 /XJ /NFL /NDL /NJH /NJS /NP
        if ($LASTEXITCODE -ge 8) { throw "Project copy failed: robocopy exit $LASTEXITCODE" }
        'Copy finished' | Set-Content -LiteralPath $copyDone
    } else { Write-Host '[1/4] Reusing existing private project copy.' }
    $analysisDone = Join-Path $Root 'analysis.done'
    $analysisSummary = Join-Path $Out 'analysis_summary.txt'
    if (!(Test-Path -LiteralPath $analysisDone)) {
        Write-Host '[2/4] Full enabled-analyzer pass on the copied project...'
        if (Test-Path -LiteralPath $analysisSummary) { Remove-Item -LiteralPath $analysisSummary -Force }
        Invoke-Ghidra 'analyze'
        Assert-Exists $analysisSummary
        'Headless analysis ended' | Set-Content -LiteralPath $analysisDone
    } else { Assert-Exists $analysisSummary; Write-Host '[2/4] Analysis already completed.' }
    $complete = Join-Path $Out 'EXPORT_COMPLETE.txt'
    Write-Host '[3/4] Exporting and decompiling all identified functions. This can take hours.'
    # Always recombine/revalidate on restart. Successfully exported functions are reused.
    if (Test-Path -LiteralPath $complete) { Remove-Item -LiteralPath $complete -Force }
    Invoke-Ghidra 'export'
    Assert-Exists $complete
    Assert-Exists (Join-Path $Out 'P610_all_functions.c')
    Assert-Exists (Join-Path $Out 'instructions.tsv')
    Assert-Exists (Join-Path $Out 'xrefs.tsv')
    Get-Content -LiteralPath $complete | Write-Host
    Copy-Item -LiteralPath (Join-Path $ScriptDir 'ExportP610.java') -Destination $Out -Force
    Copy-Item -LiteralPath (Join-Path $ScriptDir 'Run_P610_Export.ps1') -Destination $Out -Force
    Copy-Item -LiteralPath (Join-Path $ScriptDir 'README.md') -Destination $Out -Force
    Write-Host '[4/4] Compressing the private research export...'
    $zip = Join-Path $Root 'P610_Firmware_Export.zip'
    New-Zip $Out $zip
    Write-Host "Research ZIP ready: $zip" -ForegroundColor Green
    Write-Host 'Creating separate locally retained project archive...'
    try { New-Zip $Clone (Join-Path $Root 'P610_Analyzed_Project.zip') }
    catch { Write-Warning "Research ZIP is ready, but project archive failed: $_. The copied project remains in $Clone." }
    Write-Host 'FINISHED. Keep P610_Firmware_Export.zip locally. Keep the project archive locally.' -ForegroundColor Green
    explorer.exe /select,"$zip"
    exit 0
} catch {
    Write-Host "STOPPED: $($_.Exception.Message)" -ForegroundColor Red
    Write-Host "No changes were made to the original firmware or original Ghidra project. Don't delete the results folder. Review the error and logs."
    exit 1
}
