#requires -Version 5.1

[CmdletBinding()]
param(
    [ValidatePattern('^[0-9]+\.[0-9]+\.[0-9]+(?:-[0-9A-Za-z.-]+)?$')]
    [string] $Version = '1.1.0',
    [string] $OutputDirectory,
    [switch] $SkillsOnly
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$root = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..'))
if ([string]::IsNullOrWhiteSpace($OutputDirectory)) {
    $channel = if ($SkillsOnly) { 'skills-only' } else { 'release' }
    $OutputDirectory = Join-Path $root "artifacts/$channel/$Version"
}
$output = [IO.Path]::GetFullPath($OutputDirectory)
if (Test-Path -LiteralPath $output) { throw "Release output already exists: $output" }
$releaseNotes = Join-Path $root "docs/releases/$Version.md"
if (-not (Test-Path -LiteralPath $releaseNotes -PathType Leaf) -and $Version -notmatch '-dev(?:\.[0-9]+)?$') {
    throw "Missing tracked release notes: $releaseNotes"
}
$stage = Join-Path $output 'staging'
New-Item -ItemType Directory -Force -Path $stage | Out-Null
$pythonVersion = $Version
if ($Version -match '^(.+)-dev(?:\.([0-9]+))?$') {
    $developmentNumber = if ([string]::IsNullOrWhiteSpace($Matches[2])) { '0' } else { $Matches[2] }
    $pythonVersion = "$($Matches[1]).dev$developmentNumber"
}

function Copy-Engine([string] $destination) {
    New-Item -ItemType Directory -Force -Path (Join-Path $destination 'src') | Out-Null
    Copy-Item -LiteralPath (Join-Path $root 'src/validated_world') -Destination (Join-Path $destination 'src') -Recurse -Force
    Copy-Item -LiteralPath (Join-Path $root 'pyproject.toml') -Destination $destination -Force
    Copy-Item -LiteralPath (Join-Path $root 'packaging/plugin/README.md') -Destination $destination -Force
    Copy-Item -LiteralPath (Join-Path $root 'docs/document_format.md') -Destination $destination -Force
    $policyDirectory = Join-Path $destination 'docs'
    New-Item -ItemType Directory -Path $policyDirectory -Force | Out-Null
    foreach ($guide in @('privacy', 'terms', 'support')) {
        Copy-Item -LiteralPath (Join-Path $root "docs/$guide.md") -Destination $policyDirectory -Force
    }
    $projectFile = Join-Path $destination 'pyproject.toml'
    $projectText = [IO.File]::ReadAllText($projectFile)
    $projectText = [regex]::Replace($projectText, '(?m)^version = "[^"]+"(?=\r?$)', "version = `"$pythonVersion`"")
    [IO.File]::WriteAllText($projectFile, $projectText, [Text.UTF8Encoding]::new($false))
    $initFile = Join-Path $destination 'src/validated_world/__init__.py'
    $initText = [IO.File]::ReadAllText($initFile)
    $initText = [regex]::Replace($initText, '(?m)^__version__ = "[^"]+"(?=\r?$)', "__version__ = `"$pythonVersion`"")
    [IO.File]::WriteAllText($initFile, $initText, [Text.UTF8Encoding]::new($false))
}

$skill = Join-Path $stage 'validated-world-skill'
New-Item -ItemType Directory -Force -Path $skill | Out-Null
Get-ChildItem -LiteralPath (Join-Path $root 'skills/validated-world') -Force |
    Copy-Item -Destination $skill -Recurse -Force
Copy-Item -LiteralPath (Join-Path $root 'LICENSE') -Destination $skill -Force
Copy-Engine $skill

$plugin = Join-Path $stage 'validated-world-plugin'
Copy-Item -LiteralPath (Join-Path $root 'packaging/plugin') -Destination $plugin -Recurse -Force
if ($SkillsOnly) { Remove-Item -LiteralPath (Join-Path $plugin 'mcp.json') }
Copy-Item -LiteralPath (Join-Path $root 'LICENSE') -Destination (Join-Path $plugin 'LICENSE') -Force
# Each skill is an independently installable unit. Copy the complete generated
# skill, including application source, rather than relying on plugin siblings.
$pluginSkill = Join-Path $plugin 'skills/validated-world'
Get-ChildItem -LiteralPath $skill -Force |
    Copy-Item -Destination $pluginSkill -Recurse -Force
Copy-Item -LiteralPath (Join-Path $root 'docs/document_format.md') -Destination $plugin -Force
$pluginPolicyDirectory = Join-Path $plugin 'docs'
New-Item -ItemType Directory -Path $pluginPolicyDirectory -Force | Out-Null
foreach ($guide in @('privacy', 'terms', 'support')) {
    Copy-Item -LiteralPath (Join-Path $root "docs/$guide.md") -Destination $pluginPolicyDirectory -Force
}
foreach ($manifestRelative in @('plugin.json', '.codex-plugin/plugin.json')) {
    $manifestPath = Join-Path $plugin $manifestRelative
    $manifestText = [IO.File]::ReadAllText($manifestPath)
    $manifestText = [regex]::Replace($manifestText, '"version":\s*"[^"]+"', "`"version`": `"$Version`"")
    [IO.File]::WriteAllText($manifestPath, $manifestText, [Text.UTF8Encoding]::new($false))
    $manifest = Get-Content -LiteralPath $manifestPath -Raw | ConvertFrom-Json
    if ($manifest.version -ne $Version) { throw "Plugin manifest version does not match requested version: $($manifest.version)" }
}

# Helpers and plugin resources can acquire caches too, not just src.
# Remove only inspected generated caches inside this new staging allocation.
$stagePrefix = [IO.Path]::GetFullPath($stage).TrimEnd('\', '/') + [IO.Path]::DirectorySeparatorChar
foreach ($cache in @(Get-ChildItem -LiteralPath $stage -Directory -Filter '__pycache__' -Recurse -Force)) {
    if (-not (Test-Path -LiteralPath $cache.FullName)) { continue }
    $cachePath = [IO.Path]::GetFullPath($cache.FullName)
    if (-not $cachePath.StartsWith($stagePrefix, [StringComparison]::OrdinalIgnoreCase) -or
        $cache.Attributes.HasFlag([IO.FileAttributes]::ReparsePoint)) {
        throw "Unsafe staged cache path: $cachePath"
    }
    $entries = @(Get-ChildItem -LiteralPath $cachePath -Recurse -Force)
    foreach ($entry in $entries) {
        if ($entry.PSIsContainer -or $entry.Attributes.HasFlag([IO.FileAttributes]::ReparsePoint) -or
            $entry.Extension -notin @('.pyc', '.pyo')) {
            throw "Unexpected staged cache contents: $($entry.FullName)"
        }
    }
    Remove-Item -LiteralPath $cachePath -Recurse -Force
}

$forbidden = @('*.mcp.json', '*.dll', '*.exe', '*.vw.db', '*.key', '.env*')
foreach ($file in Get-ChildItem -LiteralPath $stage -File -Recurse -Force) {
    foreach ($pattern in $forbidden) {
        if ($file.Name -like $pattern -and $file.Name -ne '.env.example') { throw "Forbidden release file: $($file.FullName)" }
    }
}
New-Item -ItemType Directory -Force -Path $output | Out-Null
Add-Type -AssemblyName System.IO.Compression.FileSystem
[IO.Compression.ZipFile]::CreateFromDirectory($skill, (Join-Path $output "validated-world-skill-$Version.zip"), [IO.Compression.CompressionLevel]::Optimal, $false)
[IO.Compression.ZipFile]::CreateFromDirectory($plugin, (Join-Path $output "validated-world-plugin-$Version.zip"), [IO.Compression.CompressionLevel]::Optimal, $false)
$notesOutput = Join-Path $output "RELEASE_NOTES-$Version.md"
if (Test-Path -LiteralPath $releaseNotes -PathType Leaf) {
    Copy-Item -LiteralPath $releaseNotes -Destination $notesOutput
}
else {
    [IO.File]::WriteAllText($notesOutput, "# ValidatedWorld $Version`n`nDevelopment build for validation; not a published release.`n", [Text.UTF8Encoding]::new($false))
}
$hashLines = @(Get-ChildItem -LiteralPath $output -File | Where-Object { $_.Extension -eq '.zip' -or $_.FullName -eq $notesOutput } | Sort-Object Name | Get-FileHash -Algorithm SHA256 | ForEach-Object { "$($_.Hash.ToLowerInvariant())  $([IO.Path]::GetFileName($_.Path))" })
[IO.File]::WriteAllText((Join-Path $output 'SHA256SUMS.txt'), (($hashLines -join "`n") + "`n"), [Text.UTF8Encoding]::new($false))
Write-Output "Packages created in $output"
