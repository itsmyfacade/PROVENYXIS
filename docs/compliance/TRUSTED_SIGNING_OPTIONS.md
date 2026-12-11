# Trusted desktop signing options

Verification date: 2026-12-10. Prices and eligibility can change; Founder
should confirm them at enrollment.

## Windows Authenticode

Microsoft Artifact Signing (formerly Trusted Signing) is the preferred managed
option for external Windows distribution. Microsoft documents Basic at
9.99 USD per month for 5,000 signatures, Premium at 99.99 USD per month for
100,000 signatures, and 0.005 USD per signature above quota. A paid Azure
subscription and identity validation are required. Individual availability is
region-limited, so eligibility must be confirmed before purchase.

- Official pricing: https://learn.microsoft.com/azure/trusted-signing/how-to-change-sku
- Official setup: https://learn.microsoft.com/en-us/azure/artifact-signing/quickstart
- Official signing overview: https://learn.microsoft.com/azure/trusted-signing/overview

The local signing script is `scripts/Sign-ProvenyxisWindows.ps1`. It requires a
Founder-controlled certificate or signing integration, SHA-256 file digest
signing, RFC 3161 timestamping and post-signature verification. No certificate,
Azure account or private signing credential is stored here.

Traditional OV certificates remain a possible alternative, but current price,
identity validation, issuance policy and SmartScreen reputation must be checked
with the selected CA. A self-signed certificate is suitable only for disposable
testing, not public distribution.

## macOS Developer ID and notarization

Apple's Developer ID certificates for software distributed outside the Mac App
Store require Apple Developer membership and Account Holder access. The Apple
Developer Program is 99 USD per membership year. The Enterprise Program is 299
USD per year and is intended for eligible organizations distributing privately
to employees, not ordinary public downloads.

- Official enrollment and pricing: https://developer.apple.com/help/account/membership/program-enrollment
- Official program details: https://developer.apple.com/programs/
- Official Developer ID certificates: https://developer.apple.com/help/account/certificates/create-developer-id-certificates

The local workflow is `scripts/Sign-ProvenyxisMacOS.sh`. It signs nested code
before the app bundle, enables hardened runtime, verifies the bundle, and can
submit and staple through `notarytool` when a Founder-configured keychain
profile is supplied. No Apple credentials or signing identity are present in
the repository. Native macOS execution remains required for actual acceptance.

## Founder actions

1. Choose an eligible Windows signing provider and establish certificate or
   managed Artifact Signing identity custody.
2. Enroll the Apple Developer Program if macOS distribution is required, then
   create Developer ID Application and, if needed, Developer ID Installer
   certificates.
3. Store signing credentials in a protected CI or release environment and
   authorize the release gate only after independent signature verification.
