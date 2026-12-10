[CmdletBinding()]
param(
  [Parameter(Mandatory=$true)][string]$ArtifactPath,
  [Parameter(Mandatory=$true)][string]$CertificateThumbprint,
  [string]$SignToolPath = 'signtool.exe',
  [string]$TimestampUrl = 'http://timestamp.digicert.com'
)
$ErrorActionPreference = 'Stop'
$artifact = (Get-Item -LiteralPath $ArtifactPath).FullName
$thumbprint = $CertificateThumbprint.Replace(' ', '').ToUpperInvariant()
$certificate = Get-ChildItem -Path Cert:\CurrentUser\My | Where-Object { $_.Thumbprint -eq $thumbprint } | Select-Object -First 1
if (-not $certificate) { throw "No matching Authenticode certificate was found in the current user's certificate store." }
& $SignToolPath sign /fd SHA256 /sha1 $thumbprint /tr $TimestampUrl /td SHA256 /d 'PROVENYXIS' /du 'https://github.com/itsmyfacade/PROVENYXIS' $artifact
if ($LASTEXITCODE -ne 0) { throw "signtool sign failed with exit code $LASTEXITCODE." }
& $SignToolPath verify /pa /all $artifact
if ($LASTEXITCODE -ne 0) { throw "signtool verification failed with exit code $LASTEXITCODE." }
Write-Output 'VERIFIED: Authenticode SHA-256 signature and timestamp.'
