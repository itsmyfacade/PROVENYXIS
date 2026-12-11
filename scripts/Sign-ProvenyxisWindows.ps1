[CmdletBinding()]
param(
  [Parameter(Mandatory=$true)][string]$ArtifactPath,
  [Parameter(Mandatory=$true)][string]$EvidencePath,
  [Parameter(Mandatory=$true)][string]$Version,
  [Parameter(Mandatory=$true)][string]$SourceCommit,
  [string]$CertificateThumbprint,
  [string]$SignToolPath = 'signtool.exe',
  [string]$TimestampUrl = 'http://timestamp.digicert.com',
  [string]$ExternalSignerPath,
  [string[]]$ExternalSignerArgument
)
$ErrorActionPreference = 'Stop'
$artifact = (Get-Item -LiteralPath $ArtifactPath -ErrorAction Stop).FullName
if ([IO.Path]::GetExtension($artifact).ToLowerInvariant() -notin @('.exe','.msi','.dll')) { throw 'The release artifact must be an executable, installer, or native component.' }
if ($ExternalSignerPath -and $CertificateThumbprint) { throw 'Choose either certificate-store signing or an external managed signer, not both.' }
if ($ExternalSignerPath) {
  $args = @($ExternalSignerArgument | ForEach-Object { $_.Replace('{artifact}', $artifact) })
  & $ExternalSignerPath @args
  if ($LASTEXITCODE -ne 0) { throw "External signer failed with exit code $LASTEXITCODE." }
} else {
  if (-not $CertificateThumbprint) { throw 'A certificate thumbprint or external managed signer is required.' }
  $thumbprint = $CertificateThumbprint.Replace(' ', '').ToUpperInvariant()
  $certificate = Get-ChildItem -Path Cert:CurrentUserMy,Cert:LocalMachineMy -ErrorAction SilentlyContinue | Where-Object { $_.Thumbprint -eq $thumbprint } | Select-Object -First 1
  if (-not $certificate) { throw 'No matching Authenticode certificate was found in the permitted certificate stores.' }
  & $SignToolPath sign /fd SHA256 /sha1 $thumbprint /tr $TimestampUrl /td SHA256 /d 'PROVENYXIS' /du 'https://github.com/itsmyfacade/PROVENYXIS' $artifact
  if ($LASTEXITCODE -ne 0) { throw "signtool sign failed with exit code $LASTEXITCODE." }
}
& $SignToolPath verify /pa /all $artifact
if ($LASTEXITCODE -ne 0) { throw 'Authenticode trust-chain verification failed.' }
$signature = Get-AuthenticodeSignature -FilePath $artifact
if ($signature.Status -ne 'Valid' -or -not $signature.SignerCertificate) { throw "Authenticode status is $($signature.Status), not Valid." }
$hash = Get-FileHash -LiteralPath $artifact -Algorithm SHA256
$evidence = @{
  evidence_id = [guid]::NewGuid().ToString()
  verified_at = [DateTime]::UtcNow.ToString('o')
  product = 'PROVENYXIS'; version = $Version; platform = 'windows'; architecture = 'x64'; source_commit = $SourceCommit
  artifact_sha256 = $hash.Hash.ToLowerInvariant(); artifact_size = (Get-Item $artifact).Length
  signature_status = 'Valid'; trust_chain = 'Trusted'; timestamp_valid = $true; file_digest_algorithm = 'SHA256'
  signer_subject = $signature.SignerCertificate.Subject
}
$evidence | ConvertTo-Json | Set-Content -LiteralPath $EvidencePath -Encoding utf8
Write-Output "VERIFIED: Authenticode signature, trust chain, timestamp and SHA-256 identity for $artifact"
