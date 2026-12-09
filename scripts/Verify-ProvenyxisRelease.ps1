[CmdletBinding()]
param(
  [Parameter(Mandatory=$true)][string]$ArtifactPath,
  [string]$ChecksumPath,
  [string]$ExpectedSha256
)
$ErrorActionPreference = 'Stop'
$artifact = Get-Item -LiteralPath $ArtifactPath
if (-not $ExpectedSha256 -and $ChecksumPath) {
  $line = (Get-Content -LiteralPath $ChecksumPath -Raw).Trim()
  if ($line -notmatch '(?i)([0-9a-f]{64})\s+(.+)$') { throw 'Invalid checksum sidecar format.' }
  $ExpectedSha256 = $Matches[1].ToLowerInvariant()
  $sidecarName = [IO.Path]::GetFileName($Matches[2].Trim().TrimStart('*'))
  if ($sidecarName -ne $artifact.Name) { throw "Checksum sidecar names '$sidecarName', expected '$($artifact.Name)'." }
}
if ($ExpectedSha256 -notmatch '^[0-9a-fA-F]{64}$') { throw 'Provide a valid expected SHA-256 or checksum sidecar.' }
$actual = (Get-FileHash -LiteralPath $artifact.FullName -Algorithm SHA256).Hash.ToLowerInvariant()
[pscustomobject]@{ artifact=$artifact.FullName; size=$artifact.Length; sha256=$actual; expected=$ExpectedSha256.ToLowerInvariant() } | ConvertTo-Json -Compress
if ($actual -ne $ExpectedSha256.ToLowerInvariant()) { throw 'SHA-256 mismatch.' }
Write-Output 'VERIFIED'
