$ErrorActionPreference = 'Stop'
$template = Join-Path $PSScriptRoot 'collection.template'
$collection = Get-Content -LiteralPath $template -Raw -Encoding UTF8 | ConvertFrom-Json
foreach ($source in $collection.sources) {
    if ($source.id -eq 'image_source') {
        if ($source.settings.file -notmatch '^__GALLERY_ASSETS__/([a-z0-9-]+\.(jpg|png))$') {
            throw "Unexpected asset path in source: $($source.name)"
        }
        $asset = Join-Path (Join-Path $PSScriptRoot 'assets') $Matches[1]
        if (-not (Test-Path -LiteralPath $asset -PathType Leaf)) {
            throw "Missing $asset. Extract the entire ZIP into one folder."
        }
        $source.settings.file = $asset
    }
}
$filename = if ($collection.name.StartsWith('Certz Desk')) {'certz-desk.json'} else {'kardboard-code.json'}
$output = Join-Path $PSScriptRoot $filename
$body = ($collection | ConvertTo-Json -Depth 40) + "`n"
if (Test-Path -LiteralPath $output) {
    $previous = [IO.File]::ReadAllText($output) | ConvertFrom-Json
    if (($previous | ConvertTo-Json -Depth 40) -cne $body.TrimEnd("`n")) {
        throw "Will not overwrite $output. Move it out of the way or use Prepare.html."
    }
} else {
    [IO.File]::WriteAllText($output, $body, [Text.UTF8Encoding]::new($false))
}
Write-Output "Import this file in OBS (Scene Collection > Import): $output"
