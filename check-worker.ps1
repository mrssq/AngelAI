$tokens=$null
$parseErrors=$null
$null=[Management.Automation.Language.Parser]::ParseFile((Join-Path $PSScriptRoot 'angel\Guest.ps1'),[ref]$tokens,[ref]$parseErrors)
if ($parseErrors.Count) { $parseErrors; exit 1 }
"Worker parsed with PowerShell $($PSVersionTable.PSVersion)"
