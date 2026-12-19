$ErrorActionPreference = 'Stop'
$path = Join-Path $PSScriptRoot '.env'
if (Test-Path -LiteralPath $path) { throw 'Keeping existing .env. See README for manual setup.' }

function New-LocalSecret {
    $bytes = [byte[]]::new(32)
    $rng = [Security.Cryptography.RandomNumberGenerator]::Create()
    try { $rng.GetBytes($bytes) } finally { $rng.Dispose() }
    return [BitConverter]::ToString($bytes).Replace('-', '')
}

$settings = Get-Content -LiteralPath (Join-Path $PSScriptRoot '.env.example') | ForEach-Object {
    switch -Regex ($_) {
        '^(ORG_ID|OPERATOR_ID)=$' { $_ + [guid]::NewGuid().ToString() }
        '^(OPERATOR_TOKEN|POSTGRES_PASSWORD|APP_PASSWORD)=$' { $_ + (New-LocalSecret) }
        default { $_ }
    }
}
$settings | Out-File -LiteralPath $path -NoClobber -Encoding ascii
Write-Output 'Created private local .env.'
